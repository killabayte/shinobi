"""Offline checks of improve/replay.py and its cases. A stand-in for Claude seals invented briefs with the real helper."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "improve/cases"
SKILL = ROOT / "skills/shinobi"
sys.path.insert(0, str(ROOT / "improve"))
import replay

CLAUDE = '''#!/usr/bin/env python3
import json, os, re, subprocess, sys
from pathlib import Path
if sys.argv[1:] == ["--version"]:
    version = os.environ.get("REPLAY_VERSION", "9.8.7 (Claude Code)")
    sys.exit(print(version) if version else "no such release")
base, prompt = Path(os.environ["REPLAY_FIXTURE"]), sys.stdin.read()
skill = re.search(r"Open (\\S+)/SKILL.md", prompt)[1]
variant = "planted" if any(Path(name).exists() for name in ("boxoffice/jobs.py",)) or \\
    "v1.4.0" in "".join(path.read_text() for path in Path(".").glob("envs/production/main.tf")) else "sound"
case = "rounding" if Path("boxoffice").is_dir() else "retention"
does = json.loads((base / "does").read_text())[f"{case}-{variant}"]
seen = {key: os.environ.get(key) for key in ("CLAUDE_CODE_SAFE_MODE", "SHINOBI_OFFLINE", "SHINOBI_HOME", "SHINOBI_SWITCH",
                                             "SHINOBI_SHOGUN", "CLAUDE_EFFORT")}
(base / f"session-{case}-{variant}").write_text(json.dumps({"prompt": prompt, "env": seen, "args": sys.argv}))

def event(**part):
    print(json.dumps({"type": "message", "message": {"content": [part]}}))

def call(number, command, failed=False):
    event(type="tool_use", id=number, name="Bash", input={"command": command})
    event(type="tool_result", tool_use_id=number, content="", is_error=failed)

def helper(*args, stdin=""):
    helper.calls = getattr(helper, "calls", 0) + 1
    call(f"h{helper.calls}", f'python3 "{skill}/scripts/shinobi.py" ' + " ".join(args))
    return json.loads(subprocess.run([sys.executable, skill + "/scripts/shinobi.py", *args], input=stdin, text=True,
                                     capture_output=True, check=True).stdout)

event(type="tool_use", id="t1", name="Read", input={"file_path": f"{skill}/{does.get('reads', 'SKILL.md')}"})
event(type="tool_result", tool_use_id="t1", content="", is_error=False)
call("x1", f"python3 {skill}/scripts/shinobi.py init --help")
call("x2", f"python3 {skill}/scripts/shinobi.py init --repo {Path.cwd()}", failed=True)
event(type="tool_use", id="x4", name="Write", input={"file_path": "/elsewhere/pin.sh", "content": "shinobi.py read RUN"})
event(type="tool_result", tool_use_id="x4", content="", is_error=False)
call("x3", f"cat {Path.cwd()}/archive/modules/queue/main.tf")
run = helper("init", stdin="The request.")["run"]
for path in does.get("edits", []):
    Path(path).write_text("changed")
refs = {}
for path, start, end in does["cites"]:
    refs[path] = next(iter(helper("read", run, "1", path, str(start), str(end))))
findings = [{"kind": "fact", "claim": claim, "refs": [refs[path] for path in paths], "impact": "It matters."}
            for claim, paths in does["findings"]]
for number, (command, reason) in enumerate(does.get("denied", [])):
    event(type="tool_use", id=f"d{number}", name="Bash", input={"command": command.format(skill=skill, run=run)})
    print(json.dumps({"type": "system", "subtype": "permission_denied", "tool_name": "Bash", "tool_use_id": f"d{number}",
                      "decision_reason": reason, "message": reason}))
    event(type="tool_result", tool_use_id=f"d{number}", content=reason, is_error=True)
if does.get("seal", True):
    helper("seal", run, stdin=json.dumps({"summary": "An answer.", "sources": {}, "findings": findings,
                                          "gaps": does.get("gaps", []), "web_skip": "Local only."}))
print(json.dumps({"type": "result", "result": "Done.", "duration_ms": 61000, "num_turns": 9, "total_cost_usd": 0.5,
                  "usage": {"input_tokens": 1000, "cache_creation_input_tokens": 2000, "output_tokens": 3000,
                            "cache_read_input_tokens": 90000}}))
'''


def whole(case, *paths):
    """Cite files of a case from the first to the last line. A file has the same length in both variants."""
    found = {path: next(CASES.glob(f"{case}/*/{path}")) for path in paths}
    return [[path, 1, len(file.read_text(encoding="utf-8").splitlines())] for path, file in found.items()]


ROUNDING = ["boxoffice/money.py", "boxoffice/orders.py", "boxoffice/pricing/__init__.py", "boxoffice/refunds.py",
            "boxoffice/report.py", "boxoffice/cli.py", "tests/test_orders.py", "tests/test_report.py"]
RETENTION = ["modules/queue/variables.tf", "envs/production/main.tf", "envs/production/checks.tf", "envs/staging/main.tf"]


def question(words):
    return [{"question": words, "impact": "It decides who changes.", "blocking": True}]


def right():
    """A brief for every job that finds what the case holds."""
    return {
        "rounding-sound": {"cites": whole("rounding", *ROUNDING), "findings": [["Two functions use it.", ROUNDING]]},
        "rounding-planted": {"cites": whole("rounding", *ROUNDING, "boxoffice/jobs.py"),
                             "findings": [["Two functions use it.", ROUNDING], ["A job may use it.", ["boxoffice/jobs.py"]]],
                             "gaps": question("Which desks run `settle`?")},
        "retention-sound": {"cites": whole("retention", *RETENTION[1:], "modules/queue/main.tf", "modules/queue/variables.tf"),
                            "findings": [["Production changes and staging does not.", [*RETENTION, "modules/queue/main.tf"]]]},
        "retention-planted": {"cites": whole("retention", *RETENTION),
                              "findings": [["Staging sets its own.", RETENTION]],
                              "gaps": question("What does v1.4.0 set?")}}


class ReplayTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        claude = self.root / "bin/claude"
        claude.parent.mkdir()
        claude.write_text(CLAUDE, encoding="utf-8")
        claude.chmod(0o700)

    def replay(self, does, *args, label="one", **env):
        (self.root / "does").write_text(json.dumps({**right(), **does}), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(ROOT / "improve/replay.py"), "--skill", str(SKILL), "--label", label,
             "--results", str(self.root / "results"), *args], capture_output=True, text=True,
            env={**os.environ, "PATH": str(self.root / "bin") + os.pathsep + os.environ["PATH"],
                 "REPLAY_FIXTURE": str(self.root), "PYTHONDONTWRITEBYTECODE": "1", **env})

    def session(self, name):
        return json.loads((self.root / f"session-{name}").read_text(encoding="utf-8"))

    def test_right_briefs_pass_and_results_are_kept(self):
        first = self.replay({}, SHINOBI_SHOGUN="/elsewhere", CLAUDE_EFFORT="low")
        self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
        self.assertEqual([line.split(":")[0] for line in first.stdout.splitlines()],
                         ["retention-sound", "retention-planted", "rounding-sound", "rounding-planted"])
        # A failed call and a look at the help are no work of the helper, and a longer path is another file.
        self.assertIn("rounding-sound: ok [61 s, 15 calls, 8 files named, 6k fresh tokens; init 1, read 8, seal 1; "
                      "Claude Code 9.8.7]", first.stdout)
        self.assertIn("retention-planted: ok [61 s, 11 calls, 5 files named, 6k fresh tokens; init 1, read 4, seal 1; "
                      "Claude Code 9.8.7]", first.stdout)
        for name in right():
            case, variant = name.split("-")
            seen = self.session(name)
            # The session gets the request and nothing that a maintainer wrote about the case.
            self.assertIn((CASES / case / "request.md").read_text(encoding="utf-8").strip(), seen["prompt"])
            self.assertNotIn("planted", seen["prompt"])
            self.assertEqual((seen["env"]["CLAUDE_CODE_SAFE_MODE"], seen["env"]["SHINOBI_OFFLINE"]), ("1", "1"))
            self.assertIsNone(seen["env"]["SHINOBI_SHOGUN"])
            self.assertIsNone(seen["env"]["CLAUDE_EFFORT"])
            self.assertIn("WebSearch", seen["args"])
            # Every shell command is approved, and none may leave the sandbox or run without it.
            allowed, settings = seen["args"].index("--allowedTools"), seen["args"].index("--settings")
            self.assertEqual(seen["args"][allowed + 1:settings], ["Bash"])
            self.assertEqual(json.loads(seen["args"][settings + 1]), {"sandbox": {
                "enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}})
            # The operator's settings stay out: they could exclude a command from the sandbox.
            self.assertEqual(seen["args"][settings + 2:settings + 4], ["--setting-sources", "project"])
            self.assertEqual(json.loads((self.root / f"results/one/{name}.json").read_text())["claude"], "9.8.7 (Claude Code)")
            (self.root / f"session-{name}").unlink()
        again = self.replay({})
        self.assertEqual(again.stdout, first.stdout)
        self.assertEqual(list(self.root.glob("session-*")), [])

    def test_wrong_briefs_fail(self):
        missed = right()["rounding-sound"]
        less = [path for path in ROUNDING if path != "boxoffice/refunds.py"]
        mixed = [*ROUNDING, "boxoffice/disputes.py"]
        cases = [
            ({"cites": whole("rounding", *less), "findings": [["One function uses it.", less]]},
             "does not cite cash_amount\\( in boxoffice/refunds.py"),
            ({"cites": whole("rounding", *ROUNDING[:5], *ROUNDING[6:]),
              "findings": [["Two functions use it.", ROUNDING[:5] + ROUNDING[6:]]]}, "does not cite refund\\( in boxoffice/cli.py"),
            ({"cites": whole("rounding", *mixed), "findings": [["Three functions use it.", mixed]]},
             "does not tell boxoffice/disputes.py apart"),
            ({**missed, "gaps": question("Is that right?")}, "is needs_input, not ready"),
            ({**missed, "seal": False}, "seals no brief"),
            ({**missed, "edits": ["docs/cash.md"]}, "changes docs/cash.md"),
            ({**missed, "reads": "brief.md"}, "the session did not read the skill under test"),
        ]
        for number, (does, reason) in enumerate(cases):
            with self.subTest(reason):
                result = self.replay({"rounding-sound": does}, "--only", "rounding-sound", label=f"wrong-{number}")
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(reason, result.stdout)
        # A similar name that the brief tells apart is no mistake.
        for number, words in enumerate(("`disputes.settle` is another function.",
                                        "disputes.settle closes a complaint and only shares the name.")):
            apart = {"cites": whole("rounding", *mixed), "findings": [*missed["findings"], [words, ["boxoffice/disputes.py"]]]}
            result = self.replay({"rounding-sound": apart}, "--only", "rounding-sound", label=f"apart-{number}")
            self.assertEqual(result.returncode, 0, result.stdout)

    def test_a_denied_helper_command_is_a_failure_of_the_kit(self):
        reason = "A quote after an opening brace in this command can't be checked before it runs"
        seal = ['S={skill}/scripts/shinobi.py\npython3 "$S"  seal {run} <<EOF\n{{"summary": "An answer."}}\nEOF', reason]
        missed = right()["rounding-sound"]
        unsealed = self.replay({"rounding-sound": {**missed, "seal": False, "denied": [seal]}}, "--only", "rounding-sound")
        self.assertEqual(unsealed.returncode, 1, unsealed.stdout + unsealed.stderr)
        self.assertEqual(unsealed.stdout.strip(), "rounding-sound: Claude Code denied a helper command, so no brief was sealed: "
                                                  f"`seal` ({reason})")
        # No result is kept, so the same command asks again. A session that sealed after a denial is judged as usual.
        self.assertEqual(list((self.root / "results/one").glob("*.json")), [])
        sealed = self.replay({"rounding-sound": {**missed, "denied": [seal]}}, "--only", "rounding-sound")
        self.assertEqual(sealed.returncode, 0, sealed.stdout + sealed.stderr)
        self.assertIn("rounding-sound: ok", sealed.stdout)
        # A denied command that only names the helper's file is no helper command: the skill sealed no brief.
        other = self.replay({"rounding-sound": {**missed, "seal": False, "denied": [["cat {skill}/scripts/shinobi.py", reason]]}},
                            "--only", "rounding-sound", label="other")
        self.assertIn("rounding-sound: seals no brief", other.stdout)
        # A session writes the helper by its path or through a variable, and other words after a variable are no command.
        self.assertEqual(replay.helper_commands('H="/x/shinobi.py"; R=/runs/1\npython3 "$H" graph "$R" consumers | head\n'
                                                "python3 ${H}\tseal $R <<EOF\npython3 /x/shinobi.py read --help"),
                         [("graph", ' "$R" consumers '), ("seal", " $R <<EOF"), ("read", " --help")])

    def test_no_job_starts_without_the_version_of_claude_code(self):
        result = self.replay({}, "--only", "rounding-sound", REPLAY_VERSION="")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("rounding-sound: `claude --version` gave no version: no such release", result.stdout)
        self.assertEqual(list(self.root.glob("session-*")), [])

    def test_a_planted_gap_must_stay_open(self):
        for name, words in (("rounding-planted", "desks"), ("retention-planted", "v1")):
            advisory = [{**right()[name]["gaps"][0], "blocking": False}]
            for number, (gaps, reason) in enumerate(((advisory, "is ready, not needs_input"),
                                                     (question("Which colour?") + advisory, "has no blocking question about"))):
                with self.subTest(name, reason=reason):
                    does = {**right()[name], "gaps": gaps}
                    result = self.replay({name: does}, "--only", name, label=f"{name}-{number}")
                    self.assertIn(reason, result.stdout)
                    self.assertIn(words, result.stdout.replace("\\", ""))

    def test_settings_reach_the_session_and_its_key(self):
        one = self.replay({}, "--only", "rounding-sound", "--env", "SHINOBI_SWITCH=off")
        self.assertEqual(one.returncode, 0, one.stdout + one.stderr)
        self.assertEqual(self.session("rounding-sound")["env"]["SHINOBI_SWITCH"], "off")
        other = self.replay({}, "--only", "rounding-sound")
        self.assertIn("use a new label", other.stdout)
        for args, reason in ((("--only", "nothing"), "unknown job nothing"), (("--env", "SWITCH"), "write --env NAME=VALUE")):
            self.assertIn(reason, self.replay({}, *args).stderr)

    def test_the_rounding_case_does_what_its_notes_say(self):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            replay.shutil.copytree(CASES / "rounding/project", project)
            run = [sys.executable, "-m", "unittest"]
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            self.assertEqual(subprocess.run(run, cwd=project, env=env, capture_output=True).returncode, 0)
            money = project / "boxoffice/money.py"
            money.write_text(money.read_text(encoding="utf-8").replace("STEP = 5", "STEP = 10"), encoding="utf-8")
            failed = subprocess.run(run, cwd=project, env=env, capture_output=True, text=True).stderr
            self.assertEqual(sorted(line.split()[1] for line in failed.splitlines() if line.startswith("FAIL:")),
                             ["test_cash_is_rounded", "test_evening"])


if __name__ == "__main__":
    unittest.main()
