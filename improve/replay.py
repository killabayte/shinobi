#!/usr/bin/env python3
"""Replay invented research cases with one Shinobi skill and compare the sealed brief with what each case expects.

    python3 improve/replay.py --skill SKILL_FOLDER --label NAME [--only JOB ...] [--env NAME=VALUE ...]

cases/<case>/ holds a request, a small project and the files that its `planted` variant adds or replaces. A job lets
Claude follow the SKILL.md under test for that request, offline and with research only. A script compares the sealed
evidence.json with expect/<case>.json. The runner leaves the expectations and the notes of a case out of the copied
project and of the request. It does not keep the session from reading other files of this machine.

Each job makes one live model call: 4 in a full run. Never run it in CI. A job works in a temporary folder. The
runner approves every shell command of the session and asks Claude Code to run each in its Bash sandbox, with no
unsandboxed retry. A session gets its request only after it has reported, while it waited for input, that the
sandbox is on, that no managed source delivers a policy and that no policy helper applies. improve/README.md says
what the sandbox was measured to stop, what it leaves open and what these reports do not show. Results go to the
git-ignored improve/private/replay/<label>/. A new result holds the Claude Code version that made it. A repeated
command makes only the calls that have no result yet, so an independent repetition needs another label. The figures
after each result are measurements, not expectations.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = Path(__file__).resolve().parent
RESEARCHER = {"model": "claude-opus-5-6", "effort": "high"}
VARIANTS = ("sound", "planted")
NO_CACHE = shutil.ignore_patterns("__pycache__")
# Nobody answers a permission prompt in a job. With commands approved by their name, Claude Code 2.1.357 denied a
# helper command with JSON in a here-document, because it could not check that command before it ran. So every shell
# command is approved, and these settings ask for the sandbox: on, no retry outside it, and an exit at the start when
# it cannot start. `--setting-sources project` leaves the user and local settings files out, where a command could be
# excluded from the sandbox. Managed settings outrank all of this: see `session`.
SANDBOX = {"sandbox": {"enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}}
# What a session must report of its managed settings before it gets a request: the event at its start, no source
# that delivers a policy, and no policy helper. The names are those of Claude Code's `managed_settings_resolved`.
UNMANAGED = {"trigger": "startup", "sources": [], "helper.state": "none", "helper.applied": "none"}
START = 60  # about the seconds that a session has to report its sandbox and its managed settings
NOBODY = "Nobody answers a question in this session, and the runner permits nothing that Claude Code asks about."
# The helper's commands, as scripts/shinobi.py names them.
HELPER = ("init", "turn", "read", "graph", "seal", "handoff", "status", "feedback", "detach")
SESSION = """Open {skill}/SKILL.md with the Read tool and follow this Shinobi skill for the request below.
The repository is {project}, your current folder. Nobody can answer you during this session, so stop where you would
wait for an answer. Your last message goes to the user.

The request:

{request}"""


class JobFailed(Exception):
    """No usable result. The same command asks again."""


def environment(**extra):
    """The caller's environment without settings that would point Git or Shinobi at something else than the job, or
    Claude Code's log events at another place than the runner's listener."""
    kept = {key: value for key, value in os.environ.items()
            if not key.startswith(("GIT_", "SHINOBI_", "OTEL_"))
            and key not in ("CLAUDE_CODE_EFFORT_LEVEL", "CLAUDE_EFFORT", "CLAUDE_CODE_ENABLE_TELEMETRY")}
    return {**kept, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1", **extra}


def git(project, *args):
    return subprocess.run(["git", "-C", str(project), "-c", "user.name=Shop", "-c", "user.email=shop@example.com", *args],
                          check=True, capture_output=True, text=True, env=environment()).stdout


def digests(folder):
    return {path.relative_to(folder).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(folder.rglob("*")) if path.is_file() and "__pycache__" not in path.parts}


def events(stream):
    """The events in a stream of Claude Code, in order. A line that is no JSON object is skipped: a session that
    failed can end in the middle of one."""
    found = []
    for line in stream.splitlines():
        if line.startswith("{"):
            try:
                found.append(json.loads(line))
            except ValueError:
                pass
    return [event for event in found if isinstance(event, dict)]


def parts(stream):
    """The tool calls and their results in a stream of Claude Code, in order."""
    found = [event["message"]["content"] for event in events(stream) if isinstance(event.get("message"), dict)]
    return [part for content in found if isinstance(content, list) for part in content]


def sandbox_on(stream):
    """What the first event with the subtype `init` says of the Bash sandbox, wherever it stands in the stream. Only
    True counts as on. False says that it is off, None that there is no such event or that it does not say, and any
    other value stands as it came."""
    start = next((event for event in events(stream) if event.get("subtype") == "init"), {})
    return start.get("sandbox_enabled")


def policies(data):
    """What the `managed_settings_resolved` events in one delivery of Claude Code's log events say, each as the four
    values that UNMANAGED names. A value counts only in its documented encoding: a text as `stringValue`, and the
    sources as `arrayValue` with a list of such texts in `values`. A value in any other form is None, or None in the
    list, and so equals nothing in UNMANAGED. The encoding may omit `values` when the list is empty. A repeated
    attribute in a matching event raises, as does a delivery whose records cannot be read. A readable delivery with
    no matching event returns an empty list and contributes no report."""
    def said_text(value):
        word = value.get("stringValue") if isinstance(value, dict) else None
        return word if isinstance(word, str) else None

    found = []
    for record in (record for resource in data["resourceLogs"] for scope in resource["scopeLogs"]
                   for record in scope["logRecords"]):
        pairs = [(item["key"], item["value"]) for item in record.get("attributes", [])]
        if not any(key == "event.name" and said_text(value) == "managed_settings_resolved" for key, value in pairs):
            continue
        said = dict(pairs)
        if len(said) != len(pairs):
            raise ValueError("an attribute of the event stands twice")
        sources = said.get("managed_settings.sources")
        array = sources.get("arrayValue") if isinstance(sources, dict) else None
        values = array.get("values", []) if isinstance(array, dict) else None
        found.append({**{key: said_text(said.get(f"managed_settings.{key}"))
                         for key in ("trigger", "helper.state", "helper.applied")},
                      "sources": [said_text(item) for item in values] if isinstance(values, list) else None})
    return found


class Reports:
    """A listener on 127.0.0.1 for the log events of one session. It keeps what the session says of its managed
    settings and drops every other event. A delivery that it cannot read counts as a report that says nothing."""

    def __init__(self):
        self.found = found = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                try:
                    found.extend(policies(json.loads(body)))
                except (ValueError, LookupError, TypeError, AttributeError):
                    found.append(None)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        # Asked of Claude Code. Settings that outrank the environment can send the events elsewhere: then none
        # arrives here, and the session gets no request.
        self.asks = {"CLAUDE_CODE_ENABLE_TELEMETRY": "1", "OTEL_LOGS_EXPORTER": "otlp", "OTEL_METRICS_EXPORTER": "none",
                     "OTEL_EXPORTER_OTLP_LOGS_PROTOCOL": "http/json", "OTEL_LOGS_EXPORT_INTERVAL": "1000",
                     "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT": f"http://127.0.0.1:{self.server.server_address[1]}/v1/logs"}

    def close(self):
        self.server.shutdown()
        self.server.server_close()


def was_read(stream, path):
    """The session opened this file with the Read tool."""
    asked = {part["id"] for part in parts(stream) if part["type"] == "tool_use" and part["name"] == "Read"
             and part["input"].get("file_path") == str(path)}
    return any(part["type"] == "tool_result" and part["tool_use_id"] in asked and not part.get("is_error")
               for part in parts(stream))


def simple_commands(text):
    """The simple commands in the text of one shell call, in order. One ends at `;`, `&`, `|`, a newline, a
    parenthesis or a backtick outside quotes. Quoted text stays in its command, whatever it holds. The body of a
    here-document and a comment are left out, and a backslash joins its line to the next."""
    out, now, quote, waiting, n = [], [], None, [], 0
    while n < len(text):
        char = text[n]
        if quote == "'":
            quote = None if char == "'" else quote
        elif char == "\\" and n + 1 < len(text):
            now.append("" if text[n + 1] == "\n" else text[n:n + 2])
            n += 2
            continue
        elif quote:
            quote = None if char == '"' else quote
        elif char in "'\"":
            quote = char
        elif char == "#" and (n == 0 or text[n - 1] in " \t\n;&|()`"):
            n = text.find("\n", n) if "\n" in text[n:] else len(text)
            continue
        elif text.startswith("<<<", n):
            now.append("<<<")
            n += 3
            continue
        elif text.startswith("<<", n):
            opened = re.match(r"<<(-?)[ \t]*(?:'([^'\n]*)'|\"([^\"\n]*)\"|\\?([^\s;&|<>()`'\"]+))", text[n:])
            if opened:
                waiting.append((opened[1], next(word for word in opened.groups()[1:] if word is not None)))
                now.append(opened[0])
                n += len(opened[0])
                continue
        elif char in ";&|\n()`":
            out.append("".join(now))
            now = []
            if char == "\n" and waiting:
                lines, used = text[n + 1:].split("\n"), 0
                for tabs, word in waiting:
                    while used < len(lines):
                        used += 1
                        if (lines[used - 1].lstrip("\t") if tabs else lines[used - 1]) == word:
                            break
                n += sum(len(line) + 1 for line in lines[:used])
                waiting = []
            n += 1
            continue
        now.append(char)
        n += 1
    return out + ["".join(now)]


def helper_commands(command):
    """The helper commands that the text of one shell call invokes, each with the rest of its simple command. The
    helper stands where a simple command starts, after settings of variables and a Python interpreter or alone, and
    is written as a path that ends in the file shinobi.py, or as a variable to which an earlier simple command of
    the same text assigned such a path and nothing else since. The word after it is one of the helper's commands.
    Nothing else counts: not a file name among the arguments of another program, not quoted text, not the body of a
    here-document, not a helper behind a shell function, an alias, `eval`, `xargs` or `sh -c`, inside double quotes
    or after a word such as `if`, and not a variable that `export` or an earlier call set. This reads the text and
    not what the shell ran: it knows no scope, so an assignment in parentheses counts after them too."""
    bare = r"(?:[^\s\"';|&<>()`]*/)?shinobi\.py"
    path = rf"(?:\"(?:[^\"\n]*/)?shinobi\.py\"|'(?:[^'\n]*/)?shinobi\.py'|{bare})"
    assign = r"(\w+)=(\"[^\"]*\"|'[^']*'|[^\s\"']*)"
    held, found = {}, []
    for text in simple_commands(command):
        if re.fullmatch(rf"[ \t]*(?:{assign}[ \t]*)+", text):
            held.update({name: bool(re.fullmatch(path, value)) for name, value in re.findall(assign, text)})
            continue
        via = "|".join(rf"\$(?:{name}\b|\{{{name}\}})" for name, helper in held.items() if helper)
        helper = rf"(?:{path}|\"(?:{via})\"|(?:{via}))" if via else path
        invoked = re.match(rf"[ \t]*(?:{assign}[ \t]+)*(?:(?:\S*/)?python[\d.]*(?:[ \t]+-[A-Za-z]+)*[ \t]+)?"
                           rf"{helper}[ \t]+[\"']?({'|'.join(HELPER)})[\"']?(?=[\s<>]|$)(.*)", text, re.S)
        if invoked:
            found.append(invoked.groups()[-2:])
    return found


def refused(stream):
    """The helper commands in the Bash calls that Claude Code denied, each with the reason given."""
    commands = {part["id"]: part["input"].get("command", "") for part in parts(stream)
                if part["type"] == "tool_use" and part["name"] == "Bash"}
    return [(name, event.get("decision_reason") or "no reason given")
            for event in events(stream) if event.get("subtype") == "permission_denied"
            for name, _ in helper_commands(commands.get(event.get("tool_use_id"), ""))]


def figures(stream, project, files):
    """What the session did and used. `named` holds the project files that a call names by their path, not those that a
    search reads. `helper` counts the helper commands that `helper_commands` reads in the text of the Bash calls that
    ended without an error. It is no count of what the shell ran."""
    calls = [part for part in parts(stream) if part["type"] == "tool_use"]
    worked = {part["tool_use_id"] for part in parts(stream) if part["type"] == "tool_result" and not part.get("is_error")}
    named = "\n".join(str(value) for call in calls for value in call["input"].values()).replace(f"{project}/", "")
    helper = [command for call in calls if call["name"] == "Bash" and call["id"] in worked
              for command, rest in helper_commands(call["input"]["command"]) if not {"-h", "--help"} & set(rest.split())]
    last = events(stream)[-1]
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


def session(command, project, env, prompt):
    """One session of Claude Code, which gets `prompt` only after it has said two things of itself while it waits
    for input: in a successful answer to the runner's `initialize` that the Bash sandbox is on, and in its log event
    `managed_settings_resolved` that no managed source delivers a policy and no policy helper applies. Neither
    report lists the commands that are excluded from the sandbox or says whether a retry outside it is allowed. That
    the settings in force are the runner's own is an inference from the two reports, from the settings sources that
    the runner selects and from the invented projects, which hold no settings file. Any other answer, none within
    about START seconds, a session that has ended, or output that the runner could not read by then raises before
    the prompt is sent.

    Returns the exit code, the events, what went to stderr, what the listener received of the session's managed
    settings after its start, and why the output could not be read to its end, if so. After a further report a
    policy may have changed while commands could run, which nothing here can undo. A later event that never reaches
    the listener is not seen at all.

    The answers to the runner's own question are left out of the events: they name the account."""
    try:
        reports = Reports()
    except OSError as failure:
        raise JobFailed(f"the runner could not listen on 127.0.0.1 for what the session reports: {failure}") from None
    lines, unread, answers, turn = [], [], queue.Queue(), threading.Lock()
    with tempfile.TemporaryFile("w+", encoding="utf-8") as errors:
        try:
            process = subprocess.Popen(["claude", *command, "--input-format", "stream-json"], cwd=project,
                                       env={**env, **reports.asks}, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=errors, text=True)
        except OSError as failure:
            reports.close()
            raise JobFailed(f"`claude` did not start: {failure}") from None

        def say(message):
            try:
                with turn:
                    process.stdin.write(json.dumps(message) + "\n")
                    process.stdin.flush()
            except (OSError, ValueError):
                pass  # the session has ended, and the caller sees that it gives no answer

        def read():
            try:
                for line in process.stdout:
                    event = next(iter(events(line)), {})
                    kind, asked = event.get("type"), event.get("request")
                    if kind != "control_response":
                        lines.append(line)
                    if kind in ("control_response", "result"):
                        answers.put(event)
                    if kind == "control_request":
                        # A session that takes its input as messages asks its host what it would ask a person.
                        # Nobody answers a prompt in a job, so every such question gets a no at once, and the
                        # stream keeps it.
                        permission = isinstance(asked, dict) and asked.get("subtype") == "can_use_tool"
                        refusal = ({"subtype": "success", "response": {"behavior": "deny", "message": NOBODY}}
                                   if permission else {"subtype": "error", "error": NOBODY})
                        say({"type": "control_response", "response": {**refusal, "request_id": event.get("request_id")}})
            except Exception as failure:  # output that ends inside a character, for one
                unread.append(f"{type(failure).__name__}: {failure}")
            finally:
                answers.put(None)  # the output has ended, or nothing reads it any more

        def answer(until=None):
            try:
                return answers.get(timeout=until and max(until - time.monotonic(), 0))
            except queue.Empty:
                return None

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        try:
            until = time.monotonic() + START
            say({"type": "control_request", "request_id": "start", "request": {"subtype": "initialize"}})
            # The first thing that the session answers must be its success with this question, and nothing else.
            first = answer(until) or {}
            reply = first.get("response") if first.get("type") == "control_response" else None
            answered = (isinstance(reply, dict) and reply.get("subtype") == "success"
                        and reply.get("request_id") == "start" and isinstance(reply.get("response"), dict))
            sandbox = reply["response"].get("sandbox_enabled") if answered else None
            while not reports.found and process.poll() is None and time.monotonic() < until:
                time.sleep(0.05)
            policy = list(reports.found)
            reported = sandbox is True and policy == [UNMANAGED]
            # A reader that has failed by now would not see what the session does with its request.
            if not reported or unread or process.poll() is not None:
                raise JobFailed(
                    (f"The runner could not read the session's output before sending the request ({unread[0]}). "
                     if reported and unread else
                     "Claude Code did not report, before it got the request, that the Bash sandbox is on and that no "
                     "managed settings apply. ")
                    + (f"Of the sandbox it says {json.dumps(sandbox)}" if answered
                       else "It gave no successful answer to the runner's question about its start")
                    + f", of its managed settings {json.dumps(policy) if policy else 'nothing'}"
                    + ("" if process.poll() is None else f", and it ended with exit code {process.poll()}")
                    + (f", and the runner could not read its output ({unread[0]})" if unread and not reported else "")
                    + ". The kit approves every shell command, so the session got no request")
            say({"type": "user", "message": {"role": "user", "content": prompt}})
            while (answer() or {"type": "result"}).get("type") != "result":
                pass
        finally:
            try:
                process.stdin.close()
            except OSError:
                pass
            try:
                process.wait(timeout=60)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            reader.join(timeout=10)
            process.stdout.close()
            reports.close()
            errors.seek(0)
            said_last = errors.read()
        return process.returncode, "".join(lines), said_last, reports.found[len(policy):], "".join(unread)


def research(skill, case, variant, extra, out):
    # The operator's own instructions, skills, hooks and MCP servers stay out of the session.
    env = environment(CLAUDE_CODE_SAFE_MODE="1", SHINOBI_OFFLINE="1", **extra)
    try:
        asked = subprocess.run(["claude", "--version"], env=env, capture_output=True, text=True)
    except OSError as failure:
        raise JobFailed(f"`claude --version` did not start: {failure}") from None
    version = asked.stdout.strip()
    if asked.returncode or not version:
        raise JobFailed(f"`claude --version` gave no version: {(asked.stderr or asked.stdout).strip()[-300:]}")
    with tempfile.TemporaryDirectory(prefix="shinobi-replay-") as temp:
        where = Path(temp).resolve()
        env["SHINOBI_HOME"] = str(where / "runs")
        command = ["-p", "--model", RESEARCHER["model"], "--effort", RESEARCHER["effort"], "--no-session-persistence",
                   "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
                   "--add-dir", str(where), "--allowedTools", "Bash", "--settings", json.dumps(SANDBOX),
                   "--setting-sources", "project", "--disallowedTools", "Agent", "WebSearch", "WebFetch"]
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
        code, stream, errors, later, unread = session(
            command, project, env, SESSION.format(skill=where / "skill", project=project, request=request))
        (out / f"{case}-{variant}.jsonl").write_text(stream, encoding="utf-8")
        last, on = (events(stream) or [{}])[-1], sandbox_on(stream)
        ended = f"claude failed: {(errors or stream).strip()[-1500:]}" if code else ""
        failed = (f"the runner could not read the session's output to its end ({unread})" + (f"; {ended}" if ended else "")
                  if unread else ended if ended
                  else f"the runner received a further report of the session's managed settings after its start "
                       f"({json.dumps(later)}), so a policy may have changed while its commands ran" if later
                  else "the session said that it ran without the Bash sandbox" if on is False
                  else "the session did not say whether it ran with the Bash sandbox on" if on is None
                  else f"the session said of the Bash sandbox what the runner cannot read: {json.dumps(on)}" if on is not True
                  else "the session ended without a result" if last.get("type") != "result"
                  else "" if was_read(stream, where / "skill/SKILL.md")
                  else "the session did not read the skill under test")
        brief = sealed(where / "runs")
        denied = [] if brief else refused(stream)
        if denied:
            # Both are facts of this session. Whether the denial is why no brief was sealed, the stream does not say.
            raise JobFailed("No brief was sealed. Claude Code denied the helper command "
                            + "; ".join(f"`{name}` ({reason})" for name, reason in denied)
                            + (f". Also: {failed}" if failed else ""))
        if failed:
            raise JobFailed(failed)
        after = digests(project)
        return {"brief": brief, "claude": version, "message": last["result"],
                "changed": sorted(name for name in {*before, *after} if before.get(name) != after.get(name)
                                  and not name.startswith(".git/")),
                "figures": figures(stream, project, files)}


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
