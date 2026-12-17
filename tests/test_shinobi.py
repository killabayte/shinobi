"""Offline tests. Set SHINOBI_TEST_SHOGUN and SHINOBI_TEST_NITEN for upstream integration."""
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
MOCK_CODEX = '''#!/usr/bin/env python3
import json, sys
from pathlib import Path
args = sys.argv
prompt = sys.stdin.read()
model = args[args.index("--model")+1]
assert model == "gpt-6.3-astra", model
if "--search" in args:
    assert "read-only" in args and "--ephemeral" in args
    assert "public question" in prompt and "readiness probe" not in prompt
    assert not Path("values.yaml").exists()
    print(json.dumps({"type":"item.completed","item":{"type":"web_search"}}))
    result = {"leads":[{"title":"Docs","url":"https://example.org/docs","relevance":"Release notes"}],
              "uncertainty":"Verify version."}
else:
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
        self.env = dict(os.environ, SHINOBI_HOME=str(self.base / "state"),
                        SHINOBI_AGENT_DIR=str(self.base / "agents"), CLAUDE_CONFIG_DIR=str(self.base / "config"), GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_CONFIG_NOSYSTEM="1", PATH=str(self.base) + os.pathsep + os.environ["PATH"])
        self.env.update(json.loads(self.cmd(sys.executable, ROOT / "tools/session.py", "candidate", "--show")))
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

    def cmd(self, *args, data="", fail=False):
        p = subprocess.run(list(map(str, args)), input=data, text=True, cwd=self.base,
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

    def test_scan_and_read(self):
        self.capture()
        results = self.cli("scan", "READINESS")
        self.assertEqual([r["hits"][0]["line"] for r in results], [2, 2])
        self.assertNotIn("never print", str(results))
        self.assertEqual([len(r["hits"]) for r in results], [1, 1])
        self.assertEqual(Path(self.run_id).stat().st_mode & 0o777, 0o700)
        for name in (".env", "link", "../ops/values.yaml", "/etc/hosts", ".git/config"):
            self.cli("read", 1, name, 1, 1, fail=True)
        self.cli("read", 1, "values.yaml", 1, 3, fail=True)
        self.cli("read", 0, "values.yaml", 1, 1, fail=True)

    def test_dirty_worktree_and_drift(self):
        self.capture()
        (self.ops / "values.yaml").write_text("kind: Deployment\nreadinessProbe: false\n")
        self.assertIn("changed", self.cli("seal", data=self.payload, fail=True))
        self.assertIn("false", self.cli("read", 2, "values.yaml", 2, 2)["L3"]["excerpt"])
        self.payload["findings"][0]["refs"][2] = "L3"
        self.cli("seal", data=self.payload)
        (self.ops / "values.yaml").write_text("kind: Service\nreadinessProbe: false\n")
        self.assertIn("changed", self.cli("handoff", fail=True))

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
        sealed = self.cli("seal", data=self.payload)
        self.assertEqual(json.loads(Path(sealed["evidence"]).read_text())["sources"]["P1"]["kind"], "paper")
        self.payload["findings"][1]["refs"] = ["P1"]
        self.assertIn("both sides", self.cli("seal", data=self.payload, fail=True))

    def test_session_launcher(self):
        fake = self.base / "claude"
        fake.write_text('#!/usr/bin/env python3\nimport json, os, sys\n'
                        'print(json.dumps([sys.argv[1:], os.environ["NITEN_REVIEW_MODEL"], '
                        'os.environ["SHOGUN_REVIEWER"]]))\n')
        fake.chmod(0o700)
        argv, niten, shogun = json.loads(self.cmd(sys.executable, ROOT / "tools/session.py", "stable"))
        self.assertEqual(argv, ["--model", "claude-opus-5-5", "--effort", "high"])
        self.assertEqual(niten, "gpt-6.2-astra")
        self.assertEqual(niten, shogun)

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
        self.cli("seal", data=self.payload)

    def test_offline(self):
        self.run_id = self.cli("init", "--repo", self.app, "--offline", data=QUESTION)["run"]
        self.assertIn("Offline", self.cli("seal", data=self.payload, fail=True))

    def fake_claude(self):
        fake = self.base / "claude"
        fake.write_bytes((ROOT/"tests/fake_claude.py").read_bytes())
        fake.chmod(0o700)
        return self.base/"plugin-state"

    def test_single_session(self):
        state = self.fake_claude()
        state.write_text("enabled")
        cfg=self.base/"solo.json"
        cfg.write_text(json.dumps({"shinobi":json.loads((ROOT/"models.json").read_text())["shinobi"]}))
        for mode in ([], ["--offline","--config",str(cfg)]):
            result = subprocess.run([sys.executable, ROOT/"tools/session.py", "--shinobi", *mode],
                                    cwd=self.app, env=self.env, capture_output=True, text=True, check=True)
            args = json.loads(result.stdout)
            self.assertEqual(args[:4],["--model","claude-opus-5-5","--effort","xhigh"])
            self.assertNotIn("codex",str(args).lower())
            self.assertIn("Exa",args[args.index("--append-system-prompt")+1])
            self.assertIn("Agent,Task,WebSearch",args[-1])
            self.assertEqual("WebFetch" in args[-1],bool(mode))

    def test_missing_or_disabled_exa(self):
        state = self.fake_claude()
        for status in ("missing","disabled"):
            if status=="disabled":
                state.write_text(status)
                self.cmd(sys.executable,ROOT/"install.py",fail=True)
                self.assertFalse((self.base/"config/skills/shinobi").exists())
            result=subprocess.run([sys.executable,ROOT/"tools/session.py","--shinobi"],
                                  cwd=self.app,env=self.env,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn(status,result.stderr)

    def test_install(self):
        state = self.fake_claude()
        legacy = self.base/"agents/skills/shinobi"
        legacy.parent.mkdir(parents=True)
        legacy.symlink_to(ROOT/"skills/shinobi")
        cmd = (sys.executable, ROOT / "install.py")
        self.cmd(*cmd)
        self.cmd(*cmd)
        self.assertFalse(legacy.is_symlink())
        self.assertEqual(state.read_text(),"enabled")
        link = self.base / "config/skills/shinobi"
        self.assertTrue((link / "SKILL.md").is_file())
        self.cmd(*cmd, "--uninstall")
        link.mkdir()
        self.cmd(*cmd, fail=True)
        self.cmd(*cmd, "--uninstall", fail=True)
        self.assertTrue(link.is_dir())

    def test_profiles(self):
        app = (sys.executable, ROOT / "tools/session.py")
        stable = json.loads(self.cmd(*app, "stable", "--show"))
        self.assertEqual(stable["NITEN_REVIEW_MODEL"], "gpt-6.2-astra")
        self.assertEqual(self.env["NITEN_REVIEW_MODEL"], self.env["SHOGUN_REVIEWER"])
        self.assertEqual(self.env["SHINOBI_MODEL"], "claude-opus-5-5")
        self.cmd(*app, "not-a-profile", "--show", fail=True)

    @unittest.skipUnless(SHOGUN and NITEN, "supply upstream helper paths")
    def test_full_pipeline(self):
        self.fake_codex()
        self.env.update(SHINOBI_SHOGUN=SHOGUN, NITEN_SHOGUN=SHOGUN, NITEN_CODEX=str(self.base / "codex"))
        self.capture()
        self.cli("turn", data="Keep staging in scope.")
        self.cli("seal", data=self.payload)
        result = self.cli("handoff")
        run = Path(result["shogun_run"])
        self.assertTrue(self.cli("handoff")["reused"])
        self.assertEqual(run.parent, self.app / ".shogun/plans")
        self.assertIn("Keep staging in scope.", (run / "context.md").read_text())
        self.assertEqual((run / "task.md").read_text(), QUESTION)
        self.assertTrue((run / "sources/shinobi/evidence.json").is_file())
        self.assertEqual(len([p for p in (run / "sources").iterdir() if p.is_symlink()]), 2)
        self.assertEqual(result["reviewer"], "gpt-6.3-astra")
        def sh(command):
            return json.loads(self.cmd(sys.executable, SHOGUN, command, run))
        def ni(command, *args):
            return json.loads(self.cmd(sys.executable, NITEN, command, run, *args, data="Fixture passed"))
        self.assertEqual(sh("status")["status"], "draft")
        (run / "plan.md").write_text("## Stage 1: Verify probes\nCheck: inspect probes. Expect: enabled.\n")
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


if __name__ == "__main__":
    unittest.main()
