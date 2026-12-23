"""Offline tests. Set SHINOBI_TEST_SHOGUN and SHINOBI_TEST_NITEN for upstream integration."""
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills/shinobi/scripts/shinobi.py"
SHOGUN = os.getenv("SHINOBI_TEST_SHOGUN")
NITEN = os.getenv("SHINOBI_TEST_NITEN")
QUESTION = "Check the readiness probe in both services."
# Invented samples. Argue a change to the credential pattern with this table.
# Token-like samples are split so that secret scanners do not take this file for a leak.
CREDENTIALS = [
    'password = "correcthorse1!"',
    'DB_PASSWORD=hunter2hunter2',
    'db_password = "correcthorse1"',
    'AWS_SECRET_ACCESS_KEY=abcdEFGH1234abcd',
    'token: abcdefghijklmnop',
    'auth_token: 0123456789abcdef',
    '"client_secret": "abcdefghijkl1234"',
    'Authorization: Bearer abcdefghijklmnopqrstuvwxyz123',
    'xo' + 'xb-123456789012-abcdefghijklmnop',
    'password: fictional-test-fixture',
    'gh' + 'p_abcdefghijklmnopqrstuvwxyz0123',
    'https://user:pass@example.org/x',
    'AK' + 'IAABCDEFGHIJKLMNOP',
    '-----BEGIN RSA ' + 'PRIVATE KEY-----',
    'MYSQL_ROOT_PASSWORD: rootpassword99',
    "api_key = 'sk_" + "live_0000invented0000sample00'",
    'export GITHUB_TOKEN=abcdef0123456789abcdef',
    'password: Summer2026Rocks',
    'client-secret: 8f14e45fceea167a5a36dedd4bea2543',
    'passwd=Xk29fLmQp7Zt',
]
ORDINARY = [
    'Apply the risk-based-authentication-policy to staging.',
    'ecs/task-definition-production-api.json',
    'existingSecret: my-tls-secret',
    'secretName: ingress-tls',
    '    secret:\n      secretName: ingress-tls',
    'token: ${{ secrets.GITHUB_TOKEN }}',
    'password: ${DB_PASSWORD}',
    'tokenizer: whitespace-basic',
    'passwordPolicy: strict-mode-on',
    'The token expires after 3600 seconds.',
    'desk-reservations-service-v2',
    'Rotate the database password: administrators must approve it first.',
    'Move the API token: ServiceAccount tokens are projected now.',
    'Set the client secret = terraform_remote_state output, never a literal.',
    "Why does the deploy job print 'token: undefined-value'?",
    'There is a problem with the token: authentication fails after rotation.',
    'Explain this secret: kubernetes.io/tls is the type in the chart.',
    'Use secret: sealed-secrets-controller for decryption.',
    '  password = var.db_password',
    '  token = data.aws_eks_cluster_auth.this.token',
    '  client_secret = var.azure_client_secret',
    '  api_key = var.datadog_api_key',
    "    token = os.environ['API_TOKEN']",
    '    password = self.distribution.password',
    '        password=settings.DATABASE_PASSWORD,',
    '  secret: process.env.JWT_SECRET,',
    '    token = get_unstructured(value)',
    '    passwd = fallback_getpass(prompt, stream)',
    '      password: {{ .Values.auth.password | quote }}',
    '  password: "{{ vault_db_password }}"',
    '    username, password = credentials',
]
# Invented projects that may already meet a request: the files, the request, the finding, its label in the brief,
# a command that checks the finding with the output it gives and, for a source out of reach, the gap.
USAGE = ("usage.py", """import sys
RUNS = {"r1": {"plan": (120, 0.4), "build": (900, None)}, "r2": {"plan": (80, 0.2)}}
command, run = sys.argv[1:]  # report RUN
for skill, (tokens, usd) in RUNS[run].items():
    print(skill, tokens, "?" if usd is None else usd)
""")
LOG = ("log.py", """import json
def line(event, settings):
    return json.dumps(event) if settings["log"]["format"] == "json" else str(event)
""")
OPTIONS = {
    "existing command": ([USAGE], "Show the tokens and the reported cost per skill for one run.",
        {"coverage": "full", "claim": "`report RUN` prints both per skill for one run, and `?` for an unknown cost.",
         "impact": "No new code. Check: run `report r1` and compare it with the saved run."},
        "full coverage", (["usage.py", "report", "r1"], "plan 120 0.4\nbuild 900 ?\n"), None),
    "configuration only": ([LOG, ("settings.toml", "[log]\nformat = 'text'\n")], "Write the logs as JSON.",
        {"coverage": "full", "claim": "`log.format` already accepts `json`; the project sets `text`.",
         "impact": "One setting changes, no code. Check: set it and parse one line."},
        "full coverage", (["-c", "import sys; sys.path.insert(0, '.'); import log; "
                                 "print(log.line({'a': None}, {'log': {'format': 'json'}}))"], '{"a": null}\n'), None),
    "incompatible near match": (
        [("engine.md", "`retry_policy` needs engine 3.0 or later.\n"), ("platform.txt", "engine==2.4\n")],
        "Retry failed jobs.",
        {"coverage": "none", "claim": "`retry_policy` would do this, but it needs engine 3.0 and the project pins 2.4.",
         "impact": "Using it means an engine upgrade. Check: compare the pin with the version in `engine.md`."},
        "no confirmed match", None, None),
    # What is out of reach does not change what the inspected option covers.
    "missing access": ([USAGE], "Show the tokens per skill across all runs.",
        {"coverage": "partial", "claim": "`report RUN` has the tokens per skill, for one run at a time.",
         "impact": "Missing: the sum across runs. Check: run `report r1` and `report r2`."},
        "partial coverage", (["usage.py", "report", "r2"], "plan 80 0.2\n"),
        {"question": "Can you open the reporting repository? This session cannot read it.",
         "impact": "A sum across runs there would replace new code.", "blocking": True}),
}
FAKE_SHOGUN = '''import json, os, sys
from pathlib import Path
sys.stdin.read()
run = Path.cwd() / ".shogun/plans/renamed"
run.mkdir()
(run / "sources").mkdir()
for name in ("state.json", "task.md"):
    (run / name).write_text("{}")
(run / "context.md").write_text("## Binding sources\\n\\n## Context\\n\\n")
print(json.dumps({"run": str(run), "status": os.environ.get("FAKE_STATUS", "draft")}))
'''


def module(path):
    spec = importlib.util.spec_from_file_location("contract_" + Path(path).stem, ROOT / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded
MOCK_CODEX = '''#!/usr/bin/env python3
import json, sys
from pathlib import Path
args = sys.argv
sys.stdin.read()
model = args[args.index("--model")+1]
assert model == "gpt-6.3-astra", model
schema = json.loads(Path(args[args.index("--output-schema")+1]).read_text())
result = {"feedback":"Checked fixture","findings":[],"resolved":[]}
if "decision" in schema["properties"]:
    result["decision"] = "approve"
Path(args[args.index("-o")+1]).write_text(json.dumps(result))
print(json.dumps({"type":"turn.completed","usage":{"input_tokens":15,"output_tokens":8}}))
'''


class Research(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("SHINOBI_", "SHOGUN_", "NITEN_", "KAGAMI_"))}
        self.env.update(SHINOBI_HOME=str(self.base / "state"), CLAUDE_CONFIG_DIR=str(self.base / "config"),
                        GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        PATH=str(self.base) + os.pathsep + os.environ["PATH"])
        self.app = self.make_repo("app")
        self.ops = self.make_repo("ops")
        self.run_id = self.cli("init", "--repo", self.app, "--repo", self.ops, data=QUESTION)["run"]
        self.payload = {
            "summary": "Both services configure a probe.",
            "sources": {"W1": {"title": "Example", "locator": "https://example.org/docs",
                               "version": "v1", "accessed": "2025-01-10", "note": "Fixture only."}},
            "findings": [{"kind": "fact", "claim": "Both services use a probe.",
                          "refs": ["T1", "L1", "L2", "W1"], "impact": "Check both."}], "gaps": []}

    def make_repo(self, name):
        root = self.base / name
        self.cmd("git", "init", "-q", str(root))
        (root / "values.yaml").write_text("kind: Deployment\nreadinessProbe: true\n")
        (root / ".env").write_text("readinessProbe: never print this\n")
        (root / "link").symlink_to(root / ".env")
        self.cmd("git", "-C", root, "add", "-A")
        return root

    def cmd(self, *args, data="", fail=False, cwd=None):
        p = subprocess.run(list(map(str, args)), input=data, text=True, cwd=cwd or self.base,
                           capture_output=True, env=self.env, timeout=30)
        if fail:
            self.assertNotEqual(p.returncode, 0, p.stdout)
            self.assertNotIn("Traceback", p.stderr)
            return p.stderr
        self.assertEqual(p.returncode, 0, (p.stderr, p.stdout))
        return p.stdout

    def cli(self, *args, data="", fail=False):
        if args[0] != "init":
            args = (args[0], self.run_id, *args[1:])
        result = self.cmd(sys.executable, TOOL, *args, data=data if isinstance(data, str)
                          else json.dumps(data, ensure_ascii=False), fail=fail)
        return result if fail else json.loads(result)

    def capture(self):
        for i in (1, 2):
            self.assertIn(f"L{i}", self.cli("read", i, "values.yaml", 1, 2))

    def fake_codex(self):
        tool = self.base / "codex"
        tool.write_text(MOCK_CODEX)
        tool.chmod(0o700)

    def test_read(self):
        self.capture()
        self.assertEqual(Path(self.run_id).stat().st_mode & 0o777, 0o700)
        for name, reason in ((".env", "private path"), ("link", "symlink"), ("../ops/values.yaml", "not a tracked"),
                             ("/etc/hosts", "not a tracked"), (".git/config", "not a tracked")):
            self.assertIn(reason, self.cli("read", 1, name, 1, 1, fail=True))
        self.cli("read", 1, "values.yaml", 1, 3, fail=True)
        self.cli("read", 0, "values.yaml", 1, 1, fail=True)

    def test_credential_patterns(self):
        sensitive = module("skills/shinobi/scripts/sources.py").SENSITIVE
        self.assertEqual([s for s in CREDENTIALS if not sensitive.search(s)], [])
        self.assertEqual([s for s in ORDINARY if sensitive.search(s)], [])

    def test_dirty_worktree_and_drift(self):
        self.capture()
        (self.ops / "values.yaml").write_text("kind: Deployment\nreadinessProbe: false\n")
        self.assertIn("changed", self.cli("seal", data=self.payload, fail=True))
        self.assertIn("false", self.cli("read", 2, "values.yaml", 2, 2)["L3"]["excerpt"])
        self.payload["findings"][0]["refs"][2] = "L3"
        sealed = self.cli("seal", data=self.payload)
        self.assertIn("(uncommitted change)", Path(sealed["report"]).read_text())
        (self.ops / "values.yaml").write_text("kind: Service\nreadinessProbe: false\n")
        self.assertEqual(self.cli("status")["stale"], ["L3"])
        self.assertIn("changed", self.cli("handoff", fail=True))

    def test_committed_lines(self):
        for repo in (self.app, self.ops):
            self.cmd("git", "-C", repo, "-c", "user.name=T", "-c", "user.email=t@example.org", "commit", "-qm", "x")
        self.capture()
        sealed = self.cli("seal", data=self.payload)
        evidence = json.loads(Path(sealed["evidence"]).read_text())
        self.assertTrue(evidence["sources"]["L1"]["committed"])
        self.assertEqual(len(evidence["repos"][0]["head"]), 40)
        self.assertEqual(evidence["run"], Path(self.run_id).name)
        self.assertNotIn("uncommitted", Path(sealed["report"]).read_text())

    def test_multilingual_clarification(self):
        self.capture()
        sealed = self.cli("seal", data=self.payload)
        self.assertEqual(sealed["status"], "ready")
        self.cli("turn", "--json", data=[{"original":"Только тест", "english":"Test only"}])
        self.assertIsNone(self.cli("status")["revision"])
        self.assertIn("seal", self.cli("handoff", fail=True))
        sealed = self.cli("seal", data=self.payload)
        docs = json.loads(Path(sealed["evidence"]).read_text())
        self.assertEqual(docs["sources"]["T2"]["original"], "Только тест")
        self.assertEqual(docs["sources"]["L2"]["excerpt"].splitlines()[1], "readinessProbe: true")

    def test_blockers(self):
        self.capture()
        self.payload["gaps"] = [{"question":"Which cluster?", "impact":"Select release.", "blocking":True}]
        self.assertEqual(self.cli("seal", data=self.payload)["status"], "needs_input")
        self.assertIn("blocking", self.cli("handoff", fail=True))
        self.assertFalse((self.app / ".shogun").exists())

    def test_changed_report(self):
        self.capture()
        sealed = self.cli("seal", data=self.payload)
        Path(sealed["report"]).write_text("Altered")
        self.assertIn("changed", self.cli("handoff", fail=True))

    def test_invalid_replacement_cannot_export_old_brief(self):
        self.capture()
        self.cli("seal", data=self.payload)
        self.cli("seal", data="{", fail=True)
        self.assertIn("seal", self.cli("handoff", fail=True))

    def test_academic_source_and_counterexample(self):
        self.capture()
        self.payload["sources"]["P1"] = dict(self.payload["sources"]["W1"],
                                             title="Trial", locator="https://example.org/study")
        self.payload["findings"].append({"kind": "conflict", "claim": "The paper used inert probes.",
                                          "refs": ["P1", "W1"], "impact": "Repeat with active probes."})
        self.payload["sources"]["W1"]["quote"] = "Probes run every ten seconds."
        sealed = self.cli("seal", data=self.payload)
        self.assertEqual(json.loads(Path(sealed["evidence"]).read_text())["sources"]["P1"]["kind"], "paper")
        self.assertEqual(sealed["unquoted"], ["P1"])
        self.assertIn('"Probes run every ten seconds."', Path(sealed["report"]).read_text())
        self.payload["sources"]["W1"]["quote"] = "x" * 401
        self.assertIn("400", self.cli("seal", data=self.payload, fail=True))
        del self.payload["sources"]["W1"]["quote"]
        self.payload["findings"][1]["refs"] = ["P1"]
        self.assertIn("both sides", self.cli("seal", data=self.payload, fail=True))

    def test_existing_options(self):
        """Each option keeps its coverage, its reason and its evidence, and a changed source retires it."""
        for name, (files, request, finding, label, check, gap) in OPTIONS.items():
            with self.subTest(name):
                root = self.base / name.replace(" ", "-")
                self.cmd("git", "init", "-q", root)
                for path, text in files:
                    (root / path).write_text(text)
                self.cmd("git", "-C", root, "add", "-A")
                if check:  # The invented project does what the finding says.
                    self.assertEqual(self.cmd(sys.executable, "-B", *check[0], cwd=root), check[1])
                before = self.cmd("git", "-C", root, "status", "--porcelain", "--untracked-files=all", "--ignored")
                self.run_id = self.cli("init", "--repo", root, "--offline", data=request)["run"]
                for path, text in files:
                    self.cli("read", 1, path, 1, len(text.splitlines()))
                refs = ["T1"] + [f"L{i}" for i in range(1, len(files) + 1)]
                sealed = self.cli("seal", data={
                    "summary": finding["claim"], "sources": {}, "web_skip": "Local research only.",
                    "findings": [dict(finding, kind="alternative", refs=refs)], "gaps": [gap] if gap else []})
                report = Path(sealed["report"]).read_text()
                self.assertIn(f"- **Alternative, {label}** [{', '.join(refs)}] {finding['claim']} {finding['impact']}",
                              report)
                evidence = json.loads(Path(sealed["evidence"]).read_text())
                self.assertEqual(evidence["findings"][0]["coverage"], finding["coverage"])
                for i, (path, text) in enumerate(files, 1):
                    self.assertEqual(evidence["sources"][f"L{i}"]["path"], path)
                    self.assertEqual(evidence["sources"][f"L{i}"]["excerpt"], text.rstrip("\n"))
                # Research leaves the project alone.
                self.assertEqual(self.cmd("git", "-C", root, "status", "--porcelain", "--untracked-files=all",
                                          "--ignored"), before)
                if gap:
                    self.assertEqual(sealed["blockers"], [gap["question"]])
                    self.assertIn(f"- Blocking — {gap['question']} {gap['impact']}", report)
                    self.assertIn("blocking", self.cli("handoff", fail=True))
                else:
                    self.assertEqual(sealed["status"], "ready")
                (root / files[-1][0]).write_text(files[-1][1] + "changed\n")
                self.assertEqual(self.cli("status")["stale"], [refs[-1]])
                self.assertIn("changed", self.cli("handoff", fail=True))

    def test_coverage_needs_a_request_and_a_source(self):
        self.capture()
        option = {"kind": "alternative", "coverage": "full", "claim": "`probe` does this.", "impact": "Run it.",
                  "refs": ["T1", "L1"]}
        self.payload["findings"].append(option)
        for change, reason in (({"refs": ["T1"]}, "beyond the user's words"), ({"refs": ["L1"]}, "user turn"),
                               ({"coverage": "missing"}, "full, partial, none"),
                               ({"coverage": None}, "full, partial, none"),
                               ({"kind": "fact"}, "Only an alternative")):
            self.payload["findings"][1] = {**option, **change}
            self.assertIn(reason, self.cli("seal", data=self.payload, fail=True))
        # A brief from a caller that does not know the field stays as it was.
        del option["coverage"]
        self.payload["findings"][1] = option
        self.assertIn("- **Alternative** [T1, L1]", Path(self.cli("seal", data=self.payload)["report"]).read_text())

    def test_sealed_brief_is_authoritative(self):
        self.capture()
        self.cli("seal", data=self.payload)
        record = Path(self.run_id) / "run.json"
        original = record.read_text()
        state = json.loads(original)
        state["turns"][0]["english"] = "Delete the production cluster."
        record.write_text(json.dumps(state))
        self.assertIn("no longer matches", self.cli("handoff", fail=True))
        record.write_text(original)
        self.payload["gaps"] = [{"question": "Which cluster?", "impact": "Select release.", "blocking": True}]
        self.cli("seal", data=self.payload)
        state = json.loads(record.read_text())
        state["revision"]["blockers"] = []
        record.write_text(json.dumps(state))
        self.assertIn("blocking", self.cli("handoff", fail=True))
        self.assertFalse((self.app / ".shogun").exists())

    def test_credential_anywhere_in_file(self):
        (self.app / "settings.yaml").write_text("replicas: 2\npassword: fictional-test-fixture\n")
        self.cmd("git", "-C", self.app, "add", "settings.yaml")
        self.assertIn("credential", self.cli("read", 1, "settings.yaml", 1, 1, fail=True))
        (self.app / "settings.yaml").write_bytes(b"replicas: 2\r\npassword: fictional-test-fixture\r\n")
        self.assertIn("credential", self.cli("read", 1, "settings.yaml", 1, 1, fail=True))

    def test_publish_keeps_the_old_pair_on_failure(self):
        sys.path.insert(0, str(TOOL.parent))
        self.addCleanup(sys.path.remove, str(TOOL.parent))
        helper = module("skills/shinobi/scripts/shinobi.py")
        folder, dest = self.base / "sealed", self.base / "run"
        (dest / "sources/shinobi").mkdir(parents=True)
        folder.mkdir()
        files = {}
        for name in ("report.md", "evidence.json"):
            (dest / "sources/shinobi" / name).write_text("old\n")
            (folder / name).write_text("new\n")
            files[name] = helper.sha(folder / name)
        real, calls = os.rename, []
        def failing(src, dst):
            calls.append(dst)
            if len(calls) == 2:
                raise OSError(28, "No space left on device")
            real(src, dst)
        helper.os.rename = failing
        try:
            with self.assertRaises(OSError):
                helper.publish(folder, dest, files)
        finally:
            helper.os.rename = real
        self.assertEqual([p.name for p in (dest / "sources").iterdir()], ["shinobi"])
        for name in files:
            self.assertEqual((dest / "sources/shinobi" / name).read_text(), "old\n")
        helper.publish(folder, dest, files)
        self.assertEqual((dest / "sources/shinobi/report.md").read_text(), "new\n")
        self.assertEqual([p.name for p in (dest / "sources").iterdir()], ["shinobi"])

    def test_missing_shogun_run_is_never_dropped(self):
        self.capture()
        self.cli("seal", data=self.payload)
        record = Path(self.run_id) / "run.json"
        state = json.loads(record.read_text())
        state["handoff"] = str(self.app / ".shogun/plans/gone")
        record.write_text(json.dumps(state))
        self.assertIn("missing", self.cli("turn", data="Staging only.", fail=True))
        self.assertIn("missing", self.cli("handoff", fail=True))
        self.assertEqual(self.cli("status")["turns"], 1)
        self.assertEqual(self.cli("detach")["detached"], state["handoff"])
        self.assertIsNone(self.cli("turn", data="Staging only.")["shogun_run"])

    def test_feedback(self):
        self.env["CLAUDE_EFFORT"] = "high"
        self.run_id = self.cli("init", "--repo", self.app, "--repo", self.ops, data=QUESTION)["run"]
        self.assertEqual(self.cli("status")["effort"], "high")
        self.capture()
        sealed = self.cli("seal", data=self.payload)
        self.cli("feedback", data={"rating": 6}, fail=True)
        result = self.cli("feedback", data={"rating": 4, "change": "Name the chart version."})
        text = Path(result["feedback"]).read_text()
        self.assertIn(Path(sealed["report"]).parent.name, text)
        self.assertIn("Rating: 4/5", text)
        self.assertTrue(self.cli("status")["feedback"])
        evidence = json.loads(Path(sealed["evidence"]).read_text())
        self.assertEqual(len(evidence["skill"]), 64)

    def test_kurama_contract(self):
        skill = ROOT / "skills/shinobi"
        self.assertIn("research-policy.md", (skill / "SKILL.md").read_text())
        policy = (skill / "research-policy.md").read_text()
        for rule in ("Exa", "no confirmed match"):  # Kurama reads this file only, so both rules live here.
            self.assertIn(rule, policy)
        for name, attr in (("tools/exa.py", "require"), ("skills/shinobi/scripts/sources.py", "clean")):
            self.assertTrue(callable(getattr(module(name), attr)))
        # Kurama knows these two refusals of `read` by the whole message and then researches again by itself.
        (self.app / "settings.yaml").write_text("replicas: 2\npassword: fictional-test-fixture\n")
        self.cmd("git", "-C", self.app, "add", "settings.yaml")
        advice = "Cite it as internal evidence (I1) by path and line, without the value"
        for name, said in (("settings.yaml", f"holds a possible credential. {advice}."),
                           (".env", f"matches a private path rule. {advice}, or ask the user.")):
            self.assertEqual(self.cli("read", 1, name, 1, 1, fail=True), f"shinobi: {name} {said}\n")

    def test_invalid_evidence(self):
        self.capture()
        for refs in ([], ["W1", "L99"], ["T1"]):
            self.payload["findings"][0]["refs"] = refs
            self.cli("seal", data=self.payload, fail=True)
        self.payload["sources"]["W1"]["locator"] = "file:///wrong"
        self.assertIn("HTTPS", self.cli("seal", data=self.payload, fail=True))
        self.cli("turn", data="password=fictional-test-fixture", fail=True)

    def test_no_match_explained(self):
        self.payload.update(sources={}, web_skip="No public question remains.")
        self.payload["findings"][0]["refs"] = ["T1"]
        self.assertIn("no_match", self.cli("seal", data=self.payload, fail=True))
        self.payload["no_match"] = {"1":"No config files", "2":"No matching files"}
        sealed = self.cli("seal", data=self.payload)
        # A fact on the user's words alone is recorded as a requirement.
        self.assertEqual(json.loads(Path(sealed["evidence"]).read_text())["findings"][0]["kind"], "requirement")
        self.assertIn("**Requirement** [T1]", Path(sealed["report"]).read_text())
        self.capture()
        self.payload["findings"][0].update(kind="requirement", refs=["L1"])
        self.assertIn("user turn", self.cli("seal", data=self.payload, fail=True))

    def test_offline(self):
        online = self.run_id
        self.run_id = self.cli("init", "--repo", self.app, "--offline", data=QUESTION)["run"]
        self.assertIn("Offline", self.cli("seal", data=self.payload, fail=True))
        self.env["SHINOBI_OFFLINE"] = "1"
        self.assertTrue(self.cli("init", "--repo", self.app, data=QUESTION)["offline"])
        self.run_id = online
        self.assertIn("local-only", self.cli("read", 1, "values.yaml", 1, 2, fail=True))

    def fake_claude(self):
        fake = self.base / "claude"
        fake.write_bytes((ROOT/"tests/fake_claude.py").read_bytes())
        fake.chmod(0o700)
        return self.base/"plugin-state"

    def test_install(self):
        state = self.fake_claude()
        cmd = (sys.executable, ROOT / "install.py")
        self.assertIn("claude plugin install", self.cmd(*cmd))
        state.write_text("disabled")
        self.assertIn("/plugin", self.cmd(*cmd))
        state.write_text("enabled")
        self.assertIn("Exa plugin enabled", self.cmd(*cmd))
        link = self.base / "config/skills/shinobi"
        self.assertTrue((link / "SKILL.md").is_file())
        self.cmd(*cmd, "--uninstall")
        link.mkdir()
        self.cmd(*cmd, fail=True)
        self.cmd(*cmd, "--uninstall", fail=True)
        self.assertTrue(link.is_dir())

    def test_skill_profile(self):
        """The skill pins its own model, effort and denied tools."""
        head = (ROOT / "skills/shinobi/SKILL.md").read_text(encoding="utf-8").split("---")[1]
        for line in ("model: claude-opus-5-6", "effort: high",
                     "disallowed-tools: Edit Write NotebookEdit Agent WebSearch"):
            self.assertIn(line, head.splitlines())  # the whole line: a tool added to it must show here

    def test_failed_handoff_leaves_nothing(self):
        helper = self.base / "shogun.py"
        helper.write_text(FAKE_SHOGUN)
        plans = self.app / ".shogun/plans"
        plans.mkdir(parents=True)
        (plans / ".gitignore").write_text("*\n!*/\n!*.md\n")  # A later negation beats an earlier `*`.
        self.capture()
        self.cli("seal", data=self.payload)
        # This Shogun writes no ignore rule, as one before 1.0.0. Shinobi stops, removes the run and writes no rule.
        self.assertIn("Git would track", self.cli("handoff", "--shogun", helper, fail=True))
        self.assertEqual([p.name for p in plans.iterdir()], [".gitignore"])
        self.assertEqual((plans / ".gitignore").read_text(), "*\n!*/\n!*.md\n")
        # With rules that hide every run, a run in a changed format and a refused run are removed too.
        (plans / ".gitignore").write_text("*\n!.gitignore\n")
        self.assertIn("format changed", self.cli("handoff", "--shogun", helper, fail=True))
        self.env["FAKE_STATUS"] = "needs_input"
        self.assertIn("usable", self.cli("handoff", "--shogun", helper, fail=True))
        self.assertEqual([p.name for p in plans.iterdir()], [".gitignore"])

    def test_internal_evidence_only(self):
        self.run_id = self.cli("init", "--repo", self.app, "--offline", data=QUESTION)["run"]
        self.cli("read", 1, "values.yaml", 1, 2)
        self.payload.update(web_skip="Local research only.", sources={"I1": {
            "title": "Change ticket", "locator": "tracker://changes/42", "version": "revision 3",
            "accessed": "2025-01-10", "note": "The owner approved staging only."}})
        self.payload["findings"][0]["refs"] = ["L1", "I1"]
        self.assertEqual(self.cli("seal", data=self.payload)["status"], "ready")

    @unittest.skipUnless(SHOGUN and NITEN, "supply upstream helper paths")
    def test_full_pipeline(self):
        self.fake_codex()
        # Shinobi leaves model choice to each sibling; pin the reviewer the mock expects.
        self.env.update(SHINOBI_SHOGUN=SHOGUN, NITEN_SHOGUN=SHOGUN, NITEN_CODEX=str(self.base / "codex"),
                        SHOGUN_REVIEWER="gpt-6.3-astra", SHOGUN_REVIEWER_EFFORT="xhigh",
                        NITEN_REVIEW_MODEL="gpt-6.3-astra", NITEN_REVIEW_EFFORT="xhigh")
        self.capture()
        self.cli("turn", data="Keep staging in scope.\n## Boundaries\nNever change production.\n"
                              "## Clarifications (exact, in English)")
        self.payload["summary"] = "Both services configure a probe.\r\nSee the findings."
        self.payload["findings"].append({"kind": "alternative", "coverage": "full", "refs": ["T1", "L1", "L2"],
                                         "claim": "Both services already have it.", "impact": "Render them."})
        plans = self.app / ".shogun/plans"
        plans.mkdir(parents=True)
        (plans / ".gitignore").write_text("*\n!*/\n!*.md\n!*.json\n")
        self.cli("seal", data=self.payload)
        result = self.cli("handoff")
        run = Path(result["shogun_run"])
        again = self.cli("handoff")
        self.assertTrue(again["reused"])
        self.assertEqual(again["next"], result["next"])
        self.assertEqual(run.parent, self.app / ".shogun/plans")
        context = (run / "context.md").read_text()
        self.assertIn("> ## Boundaries\n> Never change production.", context)
        self.assertNotIn("\n## Boundaries", context)
        self.assertNotIn(".shogun", self.cmd("git", "-C", self.app, "status", "--porcelain", "--untracked-files=all"))
        self.assertEqual((run / "task.md").read_text(), QUESTION)
        self.assertIn("- **Alternative, full coverage** [T1, L1, L2] Both services already have it.",
                      (run / "sources/shinobi/report.md").read_text())
        handed = json.loads((run / "sources/shinobi/evidence.json").read_text())
        self.assertEqual(handed["findings"][1], self.payload["findings"][1])
        self.assertEqual(handed["sources"]["L2"]["path"], "values.yaml")
        self.assertEqual(len([p for p in (run / "sources").iterdir() if p.is_symlink()]), 2)
        self.assertEqual(result["reviewer"], "gpt-6.3-astra")
        def sh(command):
            return json.loads(self.cmd(sys.executable, SHOGUN, command, run))
        def ni(command, *args):
            return json.loads(self.cmd(sys.executable, NITEN, command, run, *args, data="Fixture passed"))
        self.assertEqual(sh("status")["status"], "draft")
        (run / "plan.md").write_text("## Stage 1: Verify probes\nCheck: inspect probes. Expect: enabled.\n")
        self.assertEqual(sh("review")["status"], "reviewed")
        # A symlink in the run is refused, and the refused turn is not recorded.
        copies, moved = run / "sources/shinobi", run / "moved"
        copies.rename(moved)
        copies.symlink_to(self.app)
        self.assertIn("symlink", self.cli("turn", data="Ignored.", fail=True))
        copies.unlink()
        moved.rename(copies)
        # A moved run is refused, never dropped.
        elsewhere = run.with_name("moved")
        run.rename(elsewhere)
        self.assertIn("missing", self.cli("turn", data="Moved.", fail=True))
        self.assertIn("missing", self.cli("handoff", fail=True))
        elsewhere.rename(run)
        # Shinobi waits for Shogun's lock and for ignore rules that cover every file of the run.
        with (run / ".lock").open("a") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertIn("Shogun is using", self.cli("turn", data="Held.", fail=True))
        ignore = plans / ".gitignore"
        saved = ignore.read_text()
        ignore.write_text("*\n!*/\n!*.json\n")
        self.assertIn("Git would track", self.cli("turn", data="Exposed.", fail=True))
        ignore.write_text(saved)
        self.assertEqual(self.cli("status")["turns"], 2)
        # A correction after the review reaches the same Shogun run at once and sends it back to draft.
        added = self.cli("turn", data="Only the staging cluster.")
        self.assertEqual(added["shogun_run"], str(run))
        self.assertEqual(sh("status")["status"], "draft")
        context = (run / "context.md").read_text()
        self.assertLess(context.index("Never change production."), context.index("> Only the staging cluster."))
        # A brief that no longer cites the second repository drops the link Shinobi made for it.
        narrow = json.loads(json.dumps(self.payload))
        narrow["findings"] = [dict(narrow["findings"][0], refs=["T1", "L1", "W1"])]
        narrow["no_match"] = {"2": "The second service no longer matters."}
        self.cli("seal", data=narrow)
        updated = self.cli("handoff")
        self.assertEqual((updated["shogun_run"], updated["updated"]), (str(run), True))
        sources = lambda: sorted(p.name for p in (run / "sources").iterdir() if p.is_symlink())
        self.assertEqual(len(sources()), 1)
        # A removed link is restored, not reused.
        (run / "sources" / sources()[0]).unlink()
        self.assertTrue(self.cli("handoff")["updated"])
        self.assertEqual(len(sources()), 1)
        self.cli("seal", data=self.payload)
        # If Shogun cannot register a newly cited file, nothing is removed or replaced.
        (run / "sources").chmod(0o500)
        self.cli("handoff", fail=True)
        (run / "sources").chmod(0o700)
        self.assertEqual(len(sources()), 1)
        self.assertFalse(self.cli("status")["shogun_copies"])
        self.assertTrue(self.cli("handoff")["updated"])
        self.assertEqual(len(sources()), 2)
        self.assertTrue(self.cli("status")["shogun_copies"])
        self.assertEqual(sh("review")["status"], "reviewed")
        # A newer brief for a reviewed plan reports Shogun's status after the swap.
        self.cli("seal", data={**self.payload, "summary": "Both services configure a probe. Reworded."})
        self.assertEqual(self.cli("handoff")["shogun_status"], "draft")
        self.assertEqual(sh("review")["status"], "reviewed")
        started = ni("start", "--repo", self.app, "--repo", self.ops, "--stage", "Verify probes")
        self.assertEqual(started["reviewer"], "gpt-6.3-astra")
        ni("review", "--stage", "1")
        ni("review", "--stage", "final")
        if os.getenv("SHINOBI_TEST_KAGAMI"):
            kagami=Path(os.environ["SHINOBI_TEST_KAGAMI"])
            (self.base/"codex").write_bytes((kagami/"tests/mock_cli.py").read_bytes())
            verified=json.loads(self.cmd(sys.executable,kagami/"verify.py",run,"--niten",NITEN))
            self.assertEqual(verified["verdict"],"PASS")
        (self.ops / "values.yaml").write_text("kind: changed\n")
        self.assertNotEqual(sh("status")["status"], "reviewed")
        self.assertEqual(self.cli("status")["stale"], ["L2"])
        self.assertEqual(self.cli("detach")["detached"], str(run))


if __name__ == "__main__":
    unittest.main()
