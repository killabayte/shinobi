"""Offline checks of improve/replay.py and its cases. A stand-in for Claude seals invented briefs with the real helper."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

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
variant = "planted" if any(Path(name).exists() for name in ("boxoffice/jobs.py",)) or \\
    "v1.4.0" in "".join(path.read_text() for path in Path(".").glob("envs/production/main.tf")) else "sound"
case = "rounding" if Path("boxoffice").is_dir() else "retention"
sandbox = os.environ.get("REPLAY_SANDBOX", "on")
if sandbox == "broken":
    sys.exit("the sandbox cannot start")
if prompt == "/context":  # the start that calls no model: it says what the session's sandbox is
    (base / f"start-{case}-{variant}").write_text(json.dumps(sys.argv))
    print(json.dumps({"type": "system", "subtype": "init", **({} if sandbox == "silent" else {"sandbox_enabled": sandbox != "off"})}))
    print(json.dumps({"type": "result", "result": "Context.", "num_turns": 0}))
    sys.exit()
print(json.dumps({"type": "system", "subtype": "init", "sandbox_enabled": sandbox == "on"}))
skill = re.search(r"Open (\\S+)/SKILL.md", prompt)[1]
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
if does.get("fails"):
    print('{"type": "message", "message": {"content": [{"type": "tool_use", "id": "cut')
    sys.exit(does["fails"])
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
            # The user and local settings files stay out: they could exclude a command from the sandbox.
            self.assertEqual(seen["args"][settings + 2:settings + 4], ["--setting-sources", "project"])
            # The start that calls no model has the arguments of the job, so it speaks of the job's sandbox.
            self.assertEqual(json.loads((self.root / f"start-{name}").read_text(encoding="utf-8")), seen["args"])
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

    def test_a_denied_helper_command_without_a_brief_is_a_failure_of_the_kit(self):
        reason = "A quote after an opening brace in this command can't be checked before it runs"
        seal = ['S={skill}/scripts/shinobi.py\npython3 "$S"  seal {run} <<EOF\n{{"summary": "An answer."}}\nEOF', reason]
        unsealed = {**right()["rounding-sound"], "seal": False}
        said = f"rounding-sound: No brief was sealed. Claude Code denied the helper command `seal` ({reason})"

        def replay_one(does, label):
            return self.replay({"rounding-sound": does}, "--only", "rounding-sound", label=label)

        first = replay_one({**unsealed, "denied": [seal]}, "one")
        self.assertEqual(first.returncode, 1, first.stdout + first.stderr)
        self.assertEqual(first.stdout.strip(), said)
        # No result is kept, so the same command asks again. The stream stays for reading.
        self.assertEqual([path.name for path in (self.root / "results/one").iterdir()], ["rounding-sound.jsonl"])
        # A session that sealed after a denial is judged as usual.
        sealed = replay_one({**right()["rounding-sound"], "denied": [seal]}, "one")
        self.assertEqual(sealed.returncode, 0, sealed.stdout + sealed.stderr)
        self.assertIn("rounding-sound: ok", sealed.stdout)
        # A quoted command word is the helper's command all the same.
        quoted = replay_one({**unsealed, "denied": [['python3 {skill}/scripts/shinobi.py "seal" {run}', reason]]}, "quoted")
        self.assertEqual(quoted.stdout.strip(), said)
        # The denial stays in the message when the session failed in another way too, and that way is named with it.
        # Without a denial each of these failures keeps its own words.
        cut = replay_one({**unsealed, "denied": [seal], "fails": "the model was not reachable"}, "cut")
        self.assertEqual(cut.stdout.strip(), f"{said}. Also: claude failed: the model was not reachable")
        unread = replay_one({**unsealed, "denied": [seal], "reads": "brief.md"}, "unread")
        self.assertEqual(unread.stdout.strip(), f"{said}. Also: the session did not read the skill under test")
        alone = replay_one({**unsealed, "fails": "the model was not reachable"}, "alone")
        self.assertEqual(alone.stdout.strip(), "rounding-sound: claude failed: the model was not reachable")
        # A denied command that does not invoke the helper leaves the fault with the skill: it sealed no brief.
        others = [[command, reason] for command in (
            "cat {skill}/scripts/shinobi.py notes.md", "grep 'shinobi.py seal' README.md",
            "python3 {skill}/scripts/notshinobi.py seal {run}", 's() {{ python3 "$H" "$@"; }}; s seal {run}')]
        other = replay_one({**unsealed, "denied": others}, "other")
        self.assertTrue(other.stdout.startswith("rounding-sound: seals no brief ["), other.stdout)

    def test_only_an_invocation_of_the_helper_is_a_helper_command(self):
        usage = subprocess.run([sys.executable, str(SKILL / "scripts/shinobi.py"), "--help"], capture_output=True, text=True)
        self.assertEqual(sorted(replay.HELPER), sorted(re.search(r"\{([a-z,]+)\}", usage.stdout)[1].split(",")))
        for command, found in {
            # by its path, plain or quoted, through a variable of the same text, after settings and an interpreter
            'python3 /x/shinobi.py "seal" RUN': [("seal", " RUN")],
            "cd /x && python3 shinobi.py status RUN && echo ok": [("status", " RUN ")],
            "R=$(python3 '/a b/shinobi.py' init <<< 'q')": [("init", " <<< 'q')")],
            "PYTHONPATH=. /usr/bin/python3.13 -B /x/shinobi.py feedback RUN": [("feedback", " RUN")],
            "H=../skill/scripts/shinobi.py; R=/r; python3 $H seal $R <<'EOF'\n{}\nEOF": [("seal", " $R <<'EOF'")],
            'H="/x/shinobi.py"; R=/runs/1\npython3 "$H" graph "$R" consumers | head\n'
            "python3 ${H}\tseal $R <<EOF\npython3 /x/shinobi.py read --help":
                [("graph", ' "$R" consumers '), ("seal", " $R <<EOF"), ("read", " --help")],
            # a file name among the arguments of another program, another file, another word, another variable
            "cat /x/shinobi.py notes.md": [], "cat /x/shinobi.py status": [], "grep 'shinobi.py seal' README.md": [],
            "echo python3 /x/shinobi.py seal RUN": [], "python3 /x/notshinobi.py seal RUN": [],
            "/x/shinobi.py sealed RUN": [], "X=/x/other.py; python3 $X seal R": [],
            "python3 $HX seal R; H=/x/shinobi.py": [],
            # forms that are not read: a shell function, `sh -c`, a variable from an earlier call
            's() { python3 "$H" "$@"; }; s seal $R < brief.json': [], "H=/x/shinobi.py\ns() { python3 $H \"$@\"; }; s seal R": [],
            "sh -c 'python3 /x/shinobi.py seal RUN'": [], "python3 $H seal $R": [],
        }.items():
            with self.subTest(command):
                self.assertEqual(replay.helper_commands(command), found)

    def test_no_job_starts_without_the_version_of_claude_code(self):
        for number, (version, said) in enumerate((("", "`claude --version` gave no version: no such release"),
                                                  (" ", "`claude --version` gave no version:"))):
            result = self.replay({}, "--only", "rounding-sound", label=f"version-{number}", REPLAY_VERSION=version)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertEqual(result.stdout.strip(), f"rounding-sound: {said}")
        # A Claude Code that cannot start is a failed job too, and no error of the runner.
        nothing = self.root / "nothing"
        nothing.mkdir()
        with patch.dict(os.environ, {"PATH": str(nothing)}), \
                self.assertRaisesRegex(replay.JobFailed, "`claude --version` did not start"):
            replay.research(SKILL, "rounding", "sound", {}, self.root)
        self.assertEqual([*self.root.glob("start-*"), *self.root.glob("session-*")], [])

    def test_no_job_starts_unless_claude_code_reports_the_sandbox_as_on(self):
        for sandbox, says in (("off", "it says false"), ("silent", "it says null"),
                              ("broken", "it says null: the sandbox cannot start")):
            with self.subTest(sandbox):
                result = self.replay({}, "--only", "rounding-sound", label=sandbox, REPLAY_SANDBOX=sandbox)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(result.stdout.strip(), "rounding-sound: Claude Code does not report the Bash sandbox as "
                                 f"on for a session with the kit's settings ({says}). The kit approves every shell "
                                 "command, so no job starts")
                self.assertEqual([*self.root.glob("session-*"), *(self.root / "results" / sandbox).iterdir()], [])
        # A session that says otherwise of itself gives no result, whatever its start said.
        late = self.replay({}, "--only", "rounding-sound", label="late", REPLAY_SANDBOX="late")
        self.assertEqual(late.stdout.strip(), "rounding-sound: the session did not run with the Bash sandbox on")
        self.assertEqual([path.name for path in (self.root / "results/late").iterdir()], ["rounding-sound.jsonl"])

    def test_no_job_starts_under_managed_settings_for_the_sandbox(self):
        folder = self.root / "managed"
        (folder / "managed-settings.d").mkdir(parents=True)
        self.assertEqual(replay.managed(self.root / "none") + replay.managed(folder), [])
        (folder / "managed-settings.json").write_text('{"permissions": {"deny": ["WebFetch"]}}', encoding="utf-8")
        (folder / "managed-settings.d/.hidden.json").write_text('{"sandbox": {}}', encoding="utf-8")
        (folder / "managed-settings.d/notes.txt").write_text("sandbox", encoding="utf-8")
        self.assertEqual(replay.managed(folder), [])
        policy, cut = folder / "managed-settings.d/20-policy.json", folder / "managed-settings.d/30-cut.json"
        policy.write_text('{"sandbox": {"excludedCommands": ["docker *"]}}', encoding="utf-8")
        cut.write_text('{"sandbox"', encoding="utf-8")
        self.assertEqual(replay.managed(folder), [str(policy), str(cut)])
        (self.root / "does").write_text(json.dumps(right()), encoding="utf-8")
        with patch.object(replay, "MANAGED", folder), self.assertRaisesRegex(replay.JobFailed, "20-policy.json.*so no job starts"), \
                patch.dict(os.environ, {"PATH": str(self.root / "bin") + os.pathsep + os.environ["PATH"],
                                        "REPLAY_FIXTURE": str(self.root)}):
            replay.research(SKILL, "rounding", "sound", {}, self.root)
        self.assertEqual([*self.root.glob("start-*"), *self.root.glob("session-*")], [])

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
