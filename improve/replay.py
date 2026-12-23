#!/usr/bin/env python3
"""Replay invented research cases with one Shinobi skill and compare the sealed brief with what each case expects.

    python3 improve/replay.py --skill SKILL_FOLDER --label NAME [--only JOB ...] [--env NAME=VALUE ...]

cases/<case>/ holds a request, a small project and the files that its `planted` variant adds or replaces. A job lets
Claude follow the SKILL.md under test for that request, offline and with research only. A script compares the sealed
evidence.json with expect/<case>.json. The session sees neither the expectations nor the notes of a case.

Each job makes one live model call: 4 in a full run. Never run it in CI. A job works in a temporary folder, and its
shell commands run in the Bash sandbox of Claude Code: they write only there and in Claude Code's own temporary
folder, reach no network and cannot leave the sandbox. They still read most of your files, the file tools are
outside the sandbox, and settings that an organisation manages still apply. Results go to the git-ignored improve/private/replay/<label>/, each with the Claude Code version
that made it. A repeated command makes only the calls that have no result yet, so an independent repetition needs
another label. The figures after each result are measurements, not expectations.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
RESEARCHER = {"model": "claude-opus-5-6", "effort": "high"}
VARIANTS = ("sound", "planted")
NO_CACHE = shutil.ignore_patterns("__pycache__")
# Nobody answers a permission prompt in a job, and approving commands by their name does not do: Claude Code refuses a
# helper command that carries JSON on stdin, because it cannot check such a command before it runs. So every shell
# command is approved, and the sandbox limits what a command can do. Claude Code does not start without it. The
# operator's own settings are not loaded: a command that they exclude from the sandbox would run outside it.
SANDBOX = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}}
SESSION = """Open {skill}/SKILL.md with the Read tool and follow this Shinobi skill for the request below.
The repository is {project}, your current folder. Nobody can answer you during this session, so stop where you would
wait for an answer. Your last message goes to the user.

The request:

{request}"""


class JobFailed(Exception):
    """No usable result. The same command asks again."""


def environment(**extra):
    """The caller's environment without settings that would point Git or Shinobi at something else than the job."""
    kept = {key: value for key, value in os.environ.items()
            if not key.startswith(("GIT_", "SHINOBI_")) and key not in ("CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_EFFORT")}
    return {**kept, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1", **extra}


def git(project, *args):
    return subprocess.run(["git", "-C", str(project), "-c", "user.name=Shop", "-c", "user.email=shop@example.com", *args],
                          check=True, capture_output=True, text=True, env=environment()).stdout


def digests(folder):
    return {path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.rglob("*")) if path.is_file() and "__pycache__" not in path.parts}


def parts(stream):
    """The tool calls and their results in a stream of Claude Code, in order."""
    events = [json.loads(line) for line in stream.splitlines() if line.startswith("{")]
    found = [event["message"]["content"] for event in events if isinstance(event.get("message"), dict)]
    return [part for content in found if isinstance(content, list) for part in content]


def was_read(stream, path):
    """The session opened this file with the Read tool."""
    asked = {part["id"] for part in parts(stream) if part["type"] == "tool_use" and part["name"] == "Read"
             and part["input"].get("file_path") == str(path)}
    return any(part["type"] == "tool_result" and part["tool_use_id"] in asked and not part.get("is_error")
               for part in parts(stream))


def helper_commands(command):
    """The helper's commands in one shell command, each with the rest of its line. A session writes the helper by its
    path or through a variable that holds the path. A command behind a shell function of the session counts once at
    most."""
    names = re.findall(r"\b(\w+)=[\"']?[^\s\"']*shinobi\.py", command)
    written = "|".join([r"shinobi\.py", *(rf"\$\{{?{name}\}}?" for name in names)])
    return re.findall(rf"(?:{written})[\"']?[ \t]+([a-z]+)([^\n;|&]*)", command)


def refused(stream):
    """The helper commands that Claude Code denied, each with the reason given. The stream holds the whole command."""
    events = [json.loads(line) for line in stream.splitlines() if line.startswith("{")]
    commands = {part["id"]: part["input"].get("command", "") for part in parts(stream)
                if part["type"] == "tool_use" and part["name"] == "Bash"}
    return [(name, event.get("decision_reason") or "no reason given")
            for event in events if event.get("subtype") == "permission_denied"
            for name, _ in helper_commands(commands.get(event.get("tool_use_id"), ""))]


def figures(stream, project, files):
    """What the session did and used. `named` holds the project files that a call names by their path, not those that a
    search reads. `helper` counts the helper commands written in Bash calls that worked."""
    calls = [part for part in parts(stream) if part["type"] == "tool_use"]
    worked = {part["tool_use_id"] for part in parts(stream) if part["type"] == "tool_result" and not part.get("is_error")}
    named = "\n".join(str(value) for call in calls for value in call["input"].values()).replace(f"{project}/", "")
    helper = [command for call in calls if call["name"] == "Bash" and call["id"] in worked
              for command, rest in helper_commands(call["input"]["command"]) if not {"-h", "--help"} & set(rest.split())]
    last = json.loads(stream.splitlines()[-1])
    usage = last.get("usage") or {}
    fresh = [usage.get(key) for key in ("input_tokens", "cache_creation_input_tokens", "output_tokens")]
    return {"seconds": round(last["duration_ms"] / 1000) if "duration_ms" in last else None,
            "turns": last.get("num_turns"), "calls": len(calls),
            "named": sorted(name for name in files
                            if re.search(rf"(?<![\w./-])(?:\./)?{re.escape(name)}(?![\w/-])", named)),
            "helper": {name: helper.count(name) for name in sorted(set(helper))},
            "fresh_tokens": None if None in fresh else sum(fresh), "cached_tokens": usage.get("cache_read_input_tokens"),
            "usd": last.get("total_cost_usd")}


def sealed(runs):
    """The brief that the session sealed last. A run whose brief a later turn retired has none."""
    found = []
    for path in runs.glob("*/run.json"):
        revision = json.loads(path.read_text(encoding="utf-8"))["revision"]
        if revision:
            index = json.loads((path.parent / revision["dir"] / "evidence.json").read_text(encoding="utf-8"))
            found.append({"status": "needs_input" if revision["blockers"] else "ready", "sealed_at": revision["sealed_at"],
                          **{key: index[key] for key in ("summary", "findings", "gaps", "sources")}})
    return max(found, key=lambda brief: brief["sealed_at"], default=None)


def research(skill, case, variant, extra, out):
    with tempfile.TemporaryDirectory(prefix="shinobi-replay-") as temp:
        where = Path(temp).resolve()
        source, project = HERE / "cases" / case, where / "project"
        shutil.copytree(skill, where / "skill", ignore=NO_CACHE)
        shutil.copytree(source / "project", project, ignore=NO_CACHE)
        if variant != "sound":
            shutil.copytree(source / variant, project, dirs_exist_ok=True, ignore=NO_CACHE)
        git(project, "init", "-q", "-b", "main")
        git(project, "add", "-A")
        git(project, "commit", "-qm", "The project as it is")
        before = digests(project)
        files = git(project, "ls-files").splitlines()
        request = (source / "request.md").read_text(encoding="utf-8")
        # The operator's own instructions, skills, hooks and MCP servers stay out of the session.
        env = environment(CLAUDE_CODE_SAFE_MODE="1", SHINOBI_OFFLINE="1", SHINOBI_HOME=str(where / "runs"), **extra)
        asked = subprocess.run(["claude", "--version"], env=env, capture_output=True, text=True)
        version = asked.stdout.strip()
        if asked.returncode or not version:
            raise JobFailed(f"`claude --version` gave no version: {(asked.stderr or asked.stdout).strip()[-300:]}")
        result = subprocess.run(
            ["claude", "-p", "--model", RESEARCHER["model"], "--effort", RESEARCHER["effort"], "--no-session-persistence",
             "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--add-dir", str(where),
             "--allowedTools", "Bash", "--settings", json.dumps(SANDBOX), "--setting-sources", "project",
             "--disallowedTools", "Agent", "WebSearch", "WebFetch"],
            cwd=project, input=SESSION.format(skill=where / "skill", project=project, request=request), env=env,
            capture_output=True, text=True)
        (out / f"{case}-{variant}.jsonl").write_text(result.stdout, encoding="utf-8")
        if result.returncode:
            raise JobFailed(f"claude failed: {(result.stderr or result.stdout).strip()[-1500:]}")
        if not was_read(result.stdout, where / "skill/SKILL.md"):
            raise JobFailed("the session did not read the skill under test")
        brief, denied = sealed(where / "runs"), refused(result.stdout)
        if denied and not brief:
            # The kit failed and not the skill: the session had no way to seal.
            raise JobFailed("Claude Code denied a helper command, so no brief was sealed: "
                            + "; ".join(f"`{command}` ({reason})" for command, reason in denied))
        after = digests(project)
        return {"brief": brief, "claude": version, "message": json.loads(result.stdout.splitlines()[-1])["result"],
                "changed": sorted(name for name in {*before, *after} if before.get(name) != after.get(name)
                                  and not name.startswith(".git/")),
                "figures": figures(result.stdout, project, files)}


def judge(wanted, reply):
    """What is wrong with a brief. The patterns see words and not their meaning: read the brief before you rely on a pass."""
    wrong = [f"changes {name}" for name in reply["changed"]]
    brief = reply["brief"]
    if not brief:
        return wrong + ["seals no brief"]
    if brief["status"] != wanted["status"]:
        wrong.append(f"is {brief['status']}, not {wanted['status']}")
    local = {key: item for key, item in brief["sources"].items() if item["kind"] == "local"}
    for path, words in ((path, words) for path, each in wanted["cites"].items() for words in each):
        if not any(item["path"] == path and re.search(words, item["excerpt"]) for item in local.values()):
            wrong.append(f"does not cite {words} in {path}")
    if "open" in wanted and not any(gap["blocking"] and re.search(wanted["open"], gap["question"] + " " + gap["impact"], re.I)
                                    for gap in brief["gaps"]):
        wrong.append(f"has no blocking question about {wanted['open']}")
    for path, words in wanted.get("apart", {}).items():
        for item in brief["findings"]:
            about = any(key in local and local[key]["path"].startswith(path) for key in item["refs"])
            if about and not re.search(words, item["claim"] + " " + item["impact"], re.I):
                wrong.append(f"does not tell {path} apart")
    return wrong


def measured(reply):
    data = reply["figures"]
    tokens = "?" if data["fresh_tokens"] is None else f"{data['fresh_tokens'] / 1000:.0f}k"
    helper = ", ".join(f"{name} {count}" for name, count in data["helper"].items())
    version = (reply.get("claude") or "of an unknown version").split(" (")[0]
    return (f"{data['seconds']} s, {data['calls']} calls, {len(data['named'])} files named, {tokens} fresh tokens; {helper}; "
            f"Claude Code {version}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skill", type=Path, required=True, help="the Shinobi skill folder to test")
    parser.add_argument("--label", required=True, help="name for this run's results")
    parser.add_argument("--only", action="append", help="run only this job (repeatable)")
    parser.add_argument("--env", action="append", default=[], metavar="NAME=VALUE",
                        help="a setting for the sessions, such as a switch of the skill under test (repeatable)")
    parser.add_argument("--results", type=Path, default=HERE / "private/replay")
    args = parser.parse_args()
    skill = args.skill.expanduser().resolve()
    if not (skill / "scripts/shinobi.py").is_file():
        parser.exit(2, f"replay.py: {skill} has no scripts/shinobi.py\n")
    if any("=" not in item for item in args.env):
        parser.exit(2, "replay.py: write --env NAME=VALUE\n")
    extra = dict(item.split("=", 1) for item in args.env)
    jobs = {}
    for path in sorted((HERE / "expect").glob("*.json")):
        expected = json.loads(path.read_text(encoding="utf-8"))
        jobs.update({f"{path.stem}-{variant}": (path.stem, variant, expected[variant]) for variant in VARIANTS})
    unknown = sorted(set(args.only or []) - set(jobs))
    if unknown:
        parser.exit(2, f"replay.py: unknown job {', '.join(unknown)}; choose from {', '.join(jobs)}\n")
    chosen = [name for name in jobs if not args.only or name in args.only]

    out = args.results / args.label
    out.mkdir(parents=True, exist_ok=True)

    def outcome(name):
        case, variant, wanted = jobs[name]
        seen = {key: value for key, value in digests(HERE / "cases" / case).items() if key != "notes.md"}
        inputs = hashlib.sha256(json.dumps([digests(skill), seen, RESEARCHER, SESSION, extra]).encode()).hexdigest()
        path = out / f"{name}.json"
        if path.is_file():
            reply = json.loads(path.read_text(encoding="utf-8"))
            if reply["inputs"] != inputs:
                return [f"{path} comes from another skill, case or setting; use a new label"], ""
        else:
            try:
                reply = {**research(skill, case, variant, extra, out), "inputs": inputs}
            except JobFailed as failure:
                return [str(failure)], ""
            path.write_text(json.dumps(reply, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return judge(wanted, reply), f" [{measured(reply)}]"

    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(chosen, pool.map(outcome, chosen)))
    for name, (wrong, data) in results.items():
        print(f"{name}: {'; '.join(wrong) or 'ok'}{data}")
    if any(wrong for wrong, _ in results.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
