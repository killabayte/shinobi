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
import json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
if sys.argv[1:] == ["--version"]:
    version = os.environ.get("REPLAY_VERSION", "9.8.7 (Claude Code)")
    sys.exit(print(version) if version else "no such release")
sys.stdout.reconfigure(line_buffering=True)
base = Path(os.environ["REPLAY_FIXTURE"])
variant = "planted" if any(Path(name).exists() for name in ("boxoffice/jobs.py",)) or \\
    "v1.4.0" in "".join(path.read_text() for path in Path(".").glob("envs/production/main.tf")) else "sound"
case = "rounding" if Path("boxoffice").is_dir() else "retention"
sandbox, policy = os.environ.get("REPLAY_SANDBOX", "on"), os.environ.get("REPLAY_POLICY", "none")
if sandbox == "broken":
    sys.exit("the sandbox cannot start")

def report(trigger, sources=(), helper="none", applied="none"):
    """What the session says of its managed settings, in a delivery of log events as Claude Code sends them."""
    def text(value):
        return {"stringValue": value}
    values = {"textual": "", "object": {}}.get(policy, [text(item) for item in sources])  # an empty list, or not a list
    said = {"event.name": text("managed_settings_resolved"), "managed_settings.trigger": text(trigger),
            "managed_settings.sources": {"arrayValue": {"values": values}},
            "managed_settings.helper.state": text(helper), "managed_settings.helper.applied": text(applied)}
    attributes = [{"key": key, "value": value} for key, value in said.items()]
    if policy == "twice":  # the sources stand twice, and only the last list is empty
        attributes.insert(0, {"key": "managed_settings.sources", "value": {"arrayValue": {"values": [text("remote")]}}})
    records = [{"body": text("claude_code.plugin_loaded"), "attributes": [{"key": "event.name", "value": text("plugin_loaded")}]},
               {"body": text("claude_code.managed_settings_resolved"), "attributes": attributes}]
    body = json.dumps({"resourceLogs": [{"scopeLogs": [{"logRecords": records}]}]}) if policy != "garbled" else "{"
    urllib.request.urlopen(urllib.request.Request(os.environ["OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"], data=body.encode(),
                                                  headers={"Content-Type": "application/json"})).read()

# While it waits for input, the session reports its managed settings and answers the runner's `initialize`.
if policy != "silent" and sandbox != "torn":
    report("startup", ["remote"] if policy == "remote" else [], *(("ok", "output") if policy == "helper" else ()))
asked = json.loads(sys.stdin.readline())
(base / f"start-{case}-{variant}").write_text(json.dumps(asked))
# Its answer is a success with the id of the question, unless the case is an answer of another kind or to another question.
print(json.dumps({"type": "result" if sandbox == "result" else "control_response", "response": {
    "subtype": "error" if sandbox == "refused" else "success",
    "request_id": "another" if sandbox == "stranger" else asked["request_id"],
    "response": {"account": {"email": "someone@example.com"}, **({} if sandbox == "silent" else {
        "sandbox_enabled": "true" if sandbox == "word" else sandbox != "off"})}}}))
if sandbox == "dies":
    sys.exit("the session ended early")
if sandbox == "torn":
    # The runner's refusal of a question shows that it has read the answer above. Only then comes a byte that is no
    # UTF-8, which ends the runner's reading, and after it the report of the managed settings, a good one.
    print(json.dumps({"type": "control_request", "request_id": "early", "request": {"subtype": "can_use_tool"}}))
    (base / f"early-{case}-{variant}").write_text(sys.stdin.readline())
    sys.stdout.buffer.write(b"\\xff\\n")
    sys.stdout.buffer.flush()
    time.sleep(0.5)
    report("startup")
line = sys.stdin.readline()
if sandbox == "torn":  # before anything is parsed: did the runner send a message or close the input?
    (base / f"next-{case}-{variant}").write_text("a message" if line else "the end of the input")
if not line:  # the runner closed the input and sent no request
    sys.exit()
prompt = json.loads(line)["message"]["content"]
print(json.dumps({"type": "system", "subtype": "init", **({} if sandbox == "mute" else {
    "sandbox_enabled": "false" if sandbox == "odd" else sandbox != "late"})}))
skill = re.search(r"Open (\\S+)/SKILL.md", prompt)[1]
does = json.loads((base / "does").read_text())[f"{case}-{variant}"]
seen = {key: os.environ.get(key) for key in ("CLAUDE_CODE_SAFE_MODE", "SHINOBI_OFFLINE", "SHINOBI_HOME", "SHINOBI_SWITCH",
                                             "SHINOBI_SHOGUN", "CLAUDE_EFFORT", "OTEL_EXPORTER_OTLP_ENDPOINT",
                                             "OTEL_EXPORTER_OTLP_LOGS_ENDPOINT", "CLAUDE_CODE_ENABLE_TELEMETRY")}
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

# A sandboxed command wants a host that is not allowed, and Claude Code asks the runner, as it would ask a person.
answers = []
for number, kind in enumerate(("can_use_tool", "hook_callback")):
    print(json.dumps({"type": "control_request", "request_id": f"q{number}", "request": {
        "subtype": kind, "tool_name": "SandboxNetworkAccess", "input": {"host": "example.com"}}}))
    answers.append(json.loads(sys.stdin.readline()))
(base / f"answers-{case}-{variant}").write_text(json.dumps(answers))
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
    if does.get("cut") == "character":  # the output ends inside a character of two bytes
        sys.stdout.flush()
        sys.stdout.buffer.write('{"type": "message", "message": "caf\u00e9'.encode("utf-8")[:-1])
        sys.stdout.buffer.flush()
    else:
        print('{"type": "message", "message": {"content": [{"type": "tool_use", "id": "cut')
    sys.exit(does["fails"])
if policy == "late":  # a policy arrives while the session works
    report("change", ["remote"])
if does.get("result", True):
    print(json.dumps({"type": "result", "result": "Done.", "duration_ms": 61000, "num_turns": 9, "total_cost_usd": 0.5,
                      "usage": {"input_tokens": 1000, "cache_creation_input_tokens": 2000, "output_tokens": 3000,
                                "cache_read_input_tokens": 90000}}))
    sys.stdin.read()  # a session ends when its input does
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
             "--results", str(self.root / "results"), *args], capture_output=True, text=True, timeout=300,
            env={**os.environ, "PATH": str(self.root / "bin") + os.pathsep + os.environ["PATH"],
                 "REPLAY_FIXTURE": str(self.root), "PYTHONDONTWRITEBYTECODE": "1", **env})

    def session(self, name):
        return json.loads((self.root / f"session-{name}").read_text(encoding="utf-8"))

    def test_right_briefs_pass_and_results_are_kept(self):
        first = self.replay({}, SHINOBI_SHOGUN="/elsewhere", CLAUDE_EFFORT="low",
                            OTEL_EXPORTER_OTLP_ENDPOINT="http://collector.example.com", CLAUDE_CODE_ENABLE_TELEMETRY="0")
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
            # Every shell command is approved, and the settings ask for the sandbox with no retry outside it.
            allowed, settings = seen["args"].index("--allowedTools"), seen["args"].index("--settings")
            self.assertEqual(seen["args"][allowed + 1:settings], ["Bash"])
            self.assertEqual(json.loads(seen["args"][settings + 1]), {"sandbox": {
                "enabled": True, "allowUnsandboxedCommands": False, "failIfUnavailable": True}})
            # The user and local settings files stay out: they could exclude a command from the sandbox.
            self.assertEqual(seen["args"][settings + 2:settings + 4], ["--setting-sources", "project"])
            # The session takes its input as messages, and before the request it was asked to say how it started.
            self.assertEqual(seen["args"][-2:], ["--input-format", "stream-json"])
            self.assertEqual(json.loads((self.root / f"start-{name}").read_text(encoding="utf-8")),
                             {"type": "control_request", "request_id": "start", "request": {"subtype": "initialize"}})
            # Its log events go to the runner's listener, whatever the caller's environment says of them.
            self.assertRegex(seen["env"]["OTEL_EXPORTER_OTLP_LOGS_ENDPOINT"], r"^http://127\.0\.0\.1:\d+/v1/logs$")
            self.assertEqual((seen["env"]["OTEL_EXPORTER_OTLP_ENDPOINT"], seen["env"]["CLAUDE_CODE_ENABLE_TELEMETRY"]), (None, "1"))
            # The kept stream has the session's events and not its answer to the runner, which names the account.
            stream = (self.root / f"results/one/{name}.jsonl").read_text(encoding="utf-8")
            self.assertEqual((stream.count('"subtype": "init"'), "control_response" in stream, "someone@" in stream),
                             (1, False, False))
            # What the session asked of the runner got a no at once, and the question stays in the stream.
            no = "Nobody answers a question in this session, and the runner permits nothing that Claude Code asks about."
            self.assertEqual(json.loads((self.root / f"answers-{name}").read_text(encoding="utf-8")), [
                {"type": "control_response", "response": {"subtype": "success", "request_id": "q0",
                                                          "response": {"behavior": "deny", "message": no}}},
                {"type": "control_response", "response": {"subtype": "error", "request_id": "q1", "error": no}}])
            self.assertEqual(stream.count('"type": "control_request"'), 2)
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
        # The same when the output ends inside a character, which the runner cannot read to its end: the job ends,
        # the events before that stay, and the denial is named with both failures.
        torn = replay_one({**unsealed, "denied": [seal], "fails": "the model was not reachable", "cut": "character"}, "torn")
        self.assertRegex(torn.stdout.strip(), "^" + re.escape(said) + r"\. Also: the runner could not read the session's "
                         r"output to its end \(UnicodeDecodeError: [^\n]*\); claude failed: the model was not reachable$")
        self.assertEqual([path.name for path in (self.root / "results/torn").iterdir()], ["rounding-sound.jsonl"])
        self.assertIn("permission_denied", (self.root / "results/torn/rounding-sound.jsonl").read_text(encoding="utf-8"))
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
            "R=$(python3 '/a b/shinobi.py' init <<< 'q')": [("init", " <<< 'q'")],
            "PYTHONPATH=. /usr/bin/python3.13 -B /x/shinobi.py feedback RUN": [("feedback", " RUN")],
            "H=../skill/scripts/shinobi.py; R=/r; python3 $H seal $R <<'EOF'\n{}\nEOF": [("seal", " $R <<'EOF'")],
            # an invocation with a here-document counts, and what stands in the document does not
            'H="/x/shinobi.py"; R=/runs/1\npython3 "$H" graph "$R" consumers | head\n'
            "python3 ${H}\tseal $R <<EOF\npython3 /x/shinobi.py read --help\nEOF\npython3 /x/shinobi.py status $R":
                [("graph", ' "$R" consumers '), ("seal", " $R <<EOF"), ("status", " $R")],
            "cat <<-'END' > notes.md; python3 /x/shinobi.py init\n\tpython3 /x/shinobi.py seal RUN\n\tEND\n"
            "python3 /x/shinobi.py turn RUN": [("init", ""), ("turn", " RUN")],
            "cat <<EOF\npython3 /x/shinobi.py seal RUN": [],
            # a line that a backslash continues, a comment, and a here-string
            "cd /x && \\\n  python3 shinobi.py seal RUN # ; python3 shinobi.py detach RUN": [("seal", " RUN ")],
            "# python3 /x/shinobi.py seal RUN\npython3 /x/shinobi.py read RUN 1 a.py 1 2 <<< 'x; y'":
                [("read", " RUN 1 a.py 1 2 <<< 'x; y'")],
            # the reading takes quoted text as one word and looks for no command in it: a separator there starts
            # none, and a command substitution in double quotes, which the shell would run, is not read
            "grep -F 'example; python3 /x/shinobi.py seal RUN' README.md": [],
            'echo "see: `python3 /x/shinobi.py seal RUN`; python3 /x/shinobi.py seal RUN"': [],
            "printf '%s\\n' \"a | python3 /x/shinobi.py status RUN\"": [],
            # a variable holds what the commands before its use gave it, and nothing that comes later
            'H=/x/other.py; python3 "$H" seal RUN; H=/x/shinobi.py': [],
            "H=/x/shinobi.py; H=/x/other.py; python3 $H seal RUN": [],
            "H=/x/other.py; H='/a b/shinobi.py'; python3 \"${H}\" seal RUN": [("seal", " RUN")],
            "H=/x/shinobi.py python3 $H seal RUN": [], "export H=/x/shinobi.py; python3 $H seal RUN": [],
            # a file name among the arguments of another program, another file, another word, another variable
            "cat /x/shinobi.py notes.md": [], "cat /x/shinobi.py status": [], "grep 'shinobi.py seal' README.md": [],
            "echo python3 /x/shinobi.py seal RUN": [], "python3 /x/notshinobi.py seal RUN": [],
            "/x/shinobi.py sealed RUN": [], "X=/x/other.py; python3 $X seal R": [],
            "python3 $HX seal R; H=/x/shinobi.py": [],
            # forms that are not read: a shell function, `sh -c`, a variable from an earlier call
            's() { python3 "$H" "$@"; }; s seal $R < brief.json': [], "H=/x/shinobi.py\ns() { python3 $H \"$@\"; }; s seal R": [],
            "sh -c 'python3 /x/shinobi.py seal RUN'": [], "python3 $H seal $R": [],
            "if python3 /x/shinobi.py status RUN; then echo ok; fi": [],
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

    def test_a_session_gets_no_request_before_it_reports_the_sandbox_and_no_policy(self):
        clean = '[{"trigger": "startup", "helper.state": "none", "helper.applied": "none", "sources": []}]'
        remote = clean.replace("[]", '["remote"]')
        unanswered = "It gave no successful answer to the runner's question about its start"
        for label, env, says in (
                ("off", {"REPLAY_SANDBOX": "off"}, f"Of the sandbox it says false, of its managed settings {clean}."),
                ("silent", {"REPLAY_SANDBOX": "silent"}, f"Of the sandbox it says null, of its managed settings {clean}."),
                # The sandbox is on, and a policy that the runner cannot read applies: it could let a command out.
                ("remote", {"REPLAY_POLICY": "remote"}, f"Of the sandbox it says true, of its managed settings {remote}."),
                ("helper", {"REPLAY_POLICY": "helper"}, "Of the sandbox it says true, of its managed settings "
                 + clean.replace('"none", "helper.applied": "none"', '"ok", "helper.applied": "output"') + "."),
                ("garbled", {"REPLAY_POLICY": "garbled"}, "Of the sandbox it says true, of its managed settings [null]."),
                # A list of sources that is no list is not an empty one, and neither is the last of two.
                ("textual", {"REPLAY_POLICY": "textual"}, "Of the sandbox it says true, of its managed settings "
                 + clean.replace("[]", "null") + "."),
                ("object", {"REPLAY_POLICY": "object"}, "Of the sandbox it says true, of its managed settings "
                 + clean.replace("[]", "null") + "."),
                ("twice", {"REPLAY_POLICY": "twice"}, "Of the sandbox it says true, of its managed settings [null]."),
                # Only a success that answers the runner's own question says anything of the sandbox, and only with
                # true or false: an answer to another question, an error, another kind of event and a word do not.
                ("stranger", {"REPLAY_SANDBOX": "stranger"}, f"{unanswered}, of its managed settings {clean}."),
                ("refused", {"REPLAY_SANDBOX": "refused"}, f"{unanswered}, of its managed settings {clean}."),
                ("result", {"REPLAY_SANDBOX": "result"}, f"{unanswered}, of its managed settings {clean}."),
                ("word", {"REPLAY_SANDBOX": "word"}, f'Of the sandbox it says "true", of its managed settings {clean}.')):
            with self.subTest(label):
                (self.root / "start-rounding-sound").unlink(missing_ok=True)
                result = self.replay({}, "--only", "rounding-sound", label=label, **env)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertEqual(result.stdout.strip(), "rounding-sound: Claude Code did not report, before it got the "
                                 f"request, that the Bash sandbox is on and that no managed settings apply. {says} The "
                                 "kit approves every shell command, so the session got no request")
                # The session was asked how it started and got nothing else: it left no stream and no result.
                self.assertTrue((self.root / "start-rounding-sound").is_file())
                self.assertEqual([*self.root.glob("session-*"), *(self.root / "results" / label).iterdir()], [])
        # A session that ends before it answers, and one that never reports its managed settings, get none either.
        (self.root / "does").write_text(json.dumps(right()), encoding="utf-8")
        here = {"PATH": str(self.root / "bin") + os.pathsep + os.environ["PATH"], "REPLAY_FIXTURE": str(self.root)}
        for env, says in (({"REPLAY_SANDBOX": "broken"}, f"{unanswered}, of its managed settings nothing, and it ended "
                                                         "with exit code 1. The kit"),
                          ({"REPLAY_POLICY": "silent"}, "it says true, of its managed settings nothing. The kit")):
            with self.subTest(env), patch.object(replay, "START", 2), patch.dict(os.environ, {**here, **env}), \
                    self.assertRaisesRegex(replay.JobFailed, re.escape(says)):
                replay.research(SKILL, "rounding", "sound", {}, self.root)
            self.assertEqual(list(self.root.glob("session-*")), [])
        # The session answers `initialize`, then the runner's reading of its output fails, and then the report of the
        # managed settings comes in, a good one. Both reports are there, but nothing would read what the session does
        # with a request, so it gets none: its next read is the end of its input.
        torn = self.replay({}, "--only", "rounding-sound", label="torn", REPLAY_SANDBOX="torn")
        self.assertEqual(torn.returncode, 1, torn.stdout + torn.stderr)
        self.assertRegex(torn.stdout.strip(), "^rounding-sound: The runner could not read the session's output before "
                         r"sending the request \(UnicodeDecodeError: [^\n]*\)\. Of the sandbox it says true, of its "
                         "managed settings " + re.escape(clean) + r"\. The kit approves every shell command, so the "
                         "session got no request$")
        self.assertIn(replay.NOBODY, (self.root / "early-rounding-sound").read_text(encoding="utf-8"))
        self.assertEqual((self.root / "next-rounding-sound").read_text(encoding="utf-8"), "the end of the input")
        self.assertEqual([*self.root.glob("session-*"), *(self.root / "results/torn").iterdir()], [])
        # Without a listener for its reports no session starts.
        for path in self.root.glob("start-*"):
            path.unlink()
        with patch.object(replay, "ThreadingHTTPServer", side_effect=OSError("no address")), \
                patch.dict(os.environ, here), self.assertRaisesRegex(
                    replay.JobFailed, "^the runner could not listen on 127.0.0.1 for what the session reports: no address$"):
            replay.research(SKILL, "rounding", "sound", {}, self.root)
        self.assertEqual(list(self.root.glob("start-*")), [])

    def test_a_session_that_ends_or_changes_after_a_good_start_gives_no_result(self):
        # It reports a good start and ends at once with an error: nothing works on the request, and the job fails.
        dies = self.replay({}, "--only", "rounding-sound", label="dies", REPLAY_SANDBOX="dies")
        self.assertEqual(dies.returncode, 1, dies.stdout + dies.stderr)
        self.assertRegex(dies.stdout.strip(), "^rounding-sound: (claude failed: the session ended early|Claude Code did "
                         "not report, .* and it ended with exit code 1. The kit approves every shell command, so the "
                         "session got no request)$")
        self.assertEqual(list(self.root.glob("session-*")), [])
        self.assertFalse((self.root / "results/dies/rounding-sound.json").exists())
        # After a good start the session's own `init` event says otherwise of the sandbox, does not say, or says a
        # word where only true counts. The stream stays, and no result is kept.
        for sandbox, said in (("late", "the session said that it ran without the Bash sandbox"),
                              ("mute", "the session did not say whether it ran with the Bash sandbox on"),
                              ("odd", 'the session said of the Bash sandbox what the runner cannot read: "false"')):
            result = self.replay({}, "--only", "rounding-sound", label=sandbox, REPLAY_SANDBOX=sandbox)
            self.assertEqual(result.stdout.strip(), f"rounding-sound: {said}")
            self.assertEqual([path.name for path in (self.root / "results" / sandbox).iterdir()], ["rounding-sound.jsonl"])
        # The runner receives a further report while the session works. Its commands have run, and the result is not kept.
        late = self.replay({}, "--only", "rounding-sound", label="policy", REPLAY_POLICY="late")
        self.assertEqual(late.stdout.strip(), "rounding-sound: the runner received a further report of the session's "
                         'managed settings after its start ([{"trigger": "change", "helper.state": "none", '
                         '"helper.applied": "none", "sources": ["remote"]}]), so a policy may have changed while its '
                         "commands ran")
        self.assertEqual([path.name for path in (self.root / "results/policy").iterdir()], ["rounding-sound.jsonl"])
        # A session that stops without a result is no result.
        cut = self.replay({"rounding-sound": {**right()["rounding-sound"], "result": False}}, "--only", "rounding-sound", label="cut")
        self.assertEqual(cut.stdout.strip(), "rounding-sound: the session ended without a result")

    def test_what_a_session_says_of_its_managed_settings(self):
        def delivery(**said):
            return {"resourceLogs": [{"scopeLogs": [{"logRecords": [
                {"attributes": [{"key": "event.name", "value": {"stringValue": "user_prompt"}}]},
                {"attributes": [{"key": "event.name", "value": {"stringValue": "managed_settings_resolved"}},
                                *({"key": f"managed_settings.{key}", "value": value} for key, value in said.items())]}]}]}]}

        def text(value):
            return {"stringValue": value}
        start = {"trigger": text("startup"), "helper.state": text("none"), "helper.applied": text("none")}
        # As Claude Code 2.1.357 sent it, and the same with the empty list left out as the encoding allows.
        for sources in ({"arrayValue": {"values": []}}, {"arrayValue": {}}):
            self.assertEqual(replay.policies(delivery(**start, sources=sources)), [replay.UNMANAGED])
        for said in (delivery(**start, sources={"arrayValue": {"values": [text("file"), text("plist")]}}),
                     delivery(**start), delivery(**start, sources=text("")),
                     # `values` that is no list, a list of something else than texts, and an array that is no object
                     delivery(**start, sources={"arrayValue": {"values": ""}}),
                     delivery(**start, sources={"arrayValue": {"values": {}}}),
                     delivery(**start, sources={"arrayValue": {"values": [{"intValue": 1}]}}),
                     delivery(**start, sources={"arrayValue": []}),
                     delivery(**{**start, "helper.applied": {"boolValue": False}}, sources={"arrayValue": {"values": []}}),
                     delivery(**{**start, "helper.state": text("exit_nonzero")}, sources={"arrayValue": {"values": []}}),
                     delivery(**{**start, "trigger": text("change")}, sources={"arrayValue": {"values": []}}),
                     delivery(sources={"arrayValue": {"values": []}})):
            found = replay.policies(said)
            self.assertEqual(len(found), 1)
            self.assertNotEqual(found[0], replay.UNMANAGED)
        self.assertEqual(replay.policies({"resourceLogs": []}), [])
        # An event that holds an attribute twice has no reading: the listener counts it as a report that says nothing.
        twice = delivery(**start, sources={"arrayValue": {"values": [text("remote")]}})
        twice["resourceLogs"][0]["scopeLogs"][0]["logRecords"][1]["attributes"].append(
            {"key": "managed_settings.sources", "value": {"arrayValue": {"values": []}}})
        with self.assertRaisesRegex(ValueError, "stands twice"):
            replay.policies(twice)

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
