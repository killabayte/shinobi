"""The code path view of `explore.py`, over the invented run log in fixtures/retro. No test runs the code of a fixture."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/shinobi/scripts"
TOOL = SCRIPTS / "explore.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures/retro"
sys.path.insert(0, str(SCRIPTS))
import explore  # noqa: E402
import sources  # noqa: E402

# What a reader has to find for "What happens when I request a run retrospective?"
REFERENCE = {
    "entry point": "runlog/cli.py::retro_command",
    "data source": ("runlog/store.py::load_run", "runlog/store.py:8"),
    "result": ("runlog/retro.py::render", "runlog/cli.py:13"),
    "test": "tests/test_retro.py::Retro.test_retro_prints_steps_in_order",
    "mention": "tests/test_cli.py:13",
}


class Explore(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.env = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "SHINOBI_"))}

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=A", "-c", "user.email=a@example.com", *args],
                              check=True, capture_output=True, text=True, env=self.env).stdout

    def fixture(self, extra=None, name="retro"):
        repo = self.base / name
        shutil.copytree(FIXTURE, repo)
        for path, text in (extra or {}).items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text, encoding="utf-8")
        self.git(repo, "init", "-q", "-b", "main")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", "one")
        return repo

    def tool(self, repo, *args, code=0):
        result = subprocess.run([sys.executable, str(TOOL), "--repo", str(repo), *map(str, args)], text=True,
                                capture_output=True, env=self.env, cwd=self.base)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout if not code else result.stderr

    def serve(self, repo):
        server = explore.make_server(explore.View([sources.repository(repo)]))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server

    def get(self, server, path, post=False, host=None, token=None):
        port = server.server_address[1]
        request = Request(f"http://127.0.0.1:{port}/{token or server.token}/{path}", method="POST" if post else "GET",
                          headers={"Host": host} if host else {})
        try:
            with urlopen(request, timeout=30) as response:
                return response.status, dict(response.headers), response.read()
        except HTTPError as error:
            return error.code, dict(error.headers), error.read()

    def api(self, server, path, post=False, status=200, reading=None):
        path += ("&" if "?" in path else "?") + "reading=" + (server.view.reading if reading is None else reading)
        code, _, body = self.get(server, "api/" + path, post)
        self.assertEqual(code, status, body)
        return json.loads(body)

    def step(self, server, node, stack=(), last=False):
        return self.api(server, f"step?node={quote(node)}&stack={quote(json.dumps(list(stack)))}&last={int(last)}")

    def test_a_reader_finds_the_retrospective_from_the_entry_list(self):
        server = self.serve(self.fixture())
        entries = self.api(server, "info")["entries"]
        handler = next(row for row in entries if any("`retro` command" in role["why"] for role in row["roles"]))
        self.assertEqual(handler["label"], REFERENCE["entry point"])
        step = self.step(server, handler["node"])
        printed = [role for role in step["roles"] if role["role"] == "writes"]
        self.assertEqual([role["at"] for role in printed], ["1:" + REFERENCE["result"][1]])
        uses = {row["label"]: row for row in step["uses"]}
        self.assertIn(REFERENCE["result"][0], uses)
        self.assertEqual(REFERENCE["test"], step["tests"]["rows"][0]["label"])
        self.assertEqual([row["at"]["place"] for row in step["mentions"]["rows"]], [REFERENCE["mention"]])
        self.assertIn('"retro"', step["mentions"]["rows"][0]["text"])
        source = uses[REFERENCE["data source"][0]]
        data = self.step(server, source["node"], source["stack"])
        reads = {role["at"].partition(":")[2] for role in data["roles"] if role["role"] == "reads"}
        self.assertIn(REFERENCE["data source"][1], reads)
        self.assertEqual(data["used_by"][0]["label"], REFERENCE["entry point"])
        # The lines behind the data source, and where the result is printed.
        path, _, line = REFERENCE["data source"][1].rpartition(":")
        lines = self.api(server, f"source?file={quote('1:' + path)}&start={line}&end={line}")["lines"]
        self.assertIn("open(", lines[0][1])
        render = self.step(server, uses[REFERENCE["result"][0]]["node"], uses[REFERENCE["result"][0]]["stack"])
        self.assertEqual(render["says"], "The lines that the retro command prints.")

        text = self.tool(server.view.repos[0]["root"], "outline", "retro_command")
        for expected in ("Entry point: handles the `retro` command", "Produces output: prints (`print`) at runlog/cli.py:13",
                         "calls runlog/store.py::load_run", "Reads data: opens a file to read at runlog/store.py:8",
                         "calls runlog/retro.py::render", f"- {REFERENCE['test']} reaches step 1",
                         f"- {REFERENCE['mention']} in tests/test_cli.py::CommandLine"):
            self.assertIn(expected, text)
        self.assertIn(REFERENCE["entry point"], self.tool(server.view.repos[0]["root"], "entries"))

    def test_a_cycle_ends_and_an_open_end_shows(self):
        repo = self.fixture()
        text = self.tool(repo, "outline", "main")
        self.assertIn("↺ runlog/retro.py::after calls runlog/retro.py::ordered · runlog/retro.py:17 · direct · a cycle: back to step", text)
        self.assertIn("? an unresolved call at runlog/cli.py:29: args.func (the receiver is not known)", text)
        self.assertIn("parser refers to runlog/cli.py::retro_command · runlog/cli.py:23 · direct", text)
        self.assertIn("Repository 1 retro at commit", text)
        self.assertIn("Not covered: Other kinds of file, not read: .md 1.", text)
        self.assertIn("more steps are not shown", self.tool(repo, "outline", "main", "--limit", "2"))
        self.assertIn("lead further", self.tool(repo, "outline", "main", "--depth", "1"))
        back = self.tool(repo, "outline", "load_run", "--back")
        self.assertIn("A test", back)
        self.assertIn("runlog/cli.py calls runlog/cli.py::main", back)
        self.assertIn("No definition is called nothing", self.tool(repo, "outline", "nothing", code=2))
        server = self.serve(repo)
        main = self.step(server, "1:runlog/cli.py::main")
        self.assertEqual(main["open_ends"][1]["text"], "args.func")
        self.assertTrue(main["open_ends"][1]["call"])
        after = self.step(server, "1:runlog/retro.py::after")
        self.assertEqual([row["label"] for row in after["uses"]], ["runlog/retro.py::ordered"])

    def test_a_changed_source_asks_for_a_refresh(self):
        repo = self.fixture()
        server = self.serve(repo)
        node = "1:runlog/cli.py::retro_command"
        self.assertEqual(len(self.step(server, node)["uses"]), 3)
        with open(repo / "runlog/store.py", "a", encoding="utf-8") as handle:
            handle.write("\n\ndef load_all(home):\n    return [load_run(home, 1)]\n")
        for path in (f"step?node={quote(node)}", "info", "find?q=load", "source?file=1:runlog/store.py&start=1&end=2"):
            self.assertEqual(self.api(server, path, status=409), {"stale": True, "error": self.api(server, "info", status=409)["error"]})
        self.assertIn("load_all", [row["label"].rpartition("::")[2] for row in self.api(server, "refresh", post=True)["entries"]] +
                      [row["label"].rpartition("::")[2] for row in self.api(server, "find?q=load_all")["rows"]])
        self.assertEqual(len(self.step(server, node)["uses"]), 3)
        self.git(repo, "checkout", "-q", "-b", "other")
        self.git(repo, "commit", "-qam", "two")
        self.api(server, "info", status=409)
        self.assertEqual(self.api(server, "refresh", post=True)["repos"][0]["differ"], 0)

    def test_a_refresh_in_one_tab_makes_the_other_tab_stale(self):
        repo = self.fixture()
        server = self.serve(repo)
        old = self.api(server, "info")["reading"]
        cli = repo / "runlog/cli.py"
        cli.write_text(cli.read_text().replace("run = load_run(args.home, args.id)", 'run = {"steps": []}'))
        new = self.api(server, "refresh", post=True, reading=old)["reading"]
        self.assertNotEqual(old, new)
        for path in ("find?q=load", f"step?node={quote('1:runlog/cli.py::main')}", "source?file=1:runlog/cli.py&start=11&end=11"):
            self.assertTrue(self.api(server, path, status=409, reading=old)["stale"])
            self.assertTrue(self.api(server, path, status=409, reading="")["stale"])
            self.api(server, path, reading=new)
        # The other tab takes over the reading that is there, so the two do not make each other stale in turn.
        self.assertEqual(self.api(server, "refresh", post=True, reading=old)["reading"], new)
        self.api(server, "find?q=load", reading=new)

    def test_the_server_answers_only_its_own_page(self):
        repo = self.fixture({"runlog/odd.py": '"""<img src=x onerror=alert(1)> <script>alert(2)</script>"""\n\n\ndef odd():\n    pass\n'})
        server = self.serve(repo)
        self.assertEqual(server.server_address[0], "127.0.0.1")
        code, headers, page = self.get(server, "")
        self.assertEqual(code, 200)
        self.assertEqual(headers["Content-Security-Policy"], explore.CSP)
        self.assertEqual((headers["X-Content-Type-Options"], headers["Cache-Control"]), ("nosniff", "no-store"))
        for wrong in ({"token": "x" * 32}, {"host": "evil.example"}, {"host": f"evil.example:{server.server_address[1]}"}):
            self.assertEqual(self.get(server, "", **wrong)[0], 404)
            self.assertEqual(self.get(server, "api/info", **wrong)[0], 404)
        for path in ("view.py", "../explore.py", "api/nothing?a=1", "api/step?node=1:runlog/cli.py::main&stack=[[1]]"):
            self.assertEqual(self.get(server, f"{path}&reading={server.view.reading}")[0], 404)
        self.assertEqual(self.get(server, "api/info", post=True)[0], 404)
        self.api(server, "source?file=1:../retro/runlog/cli.py&start=1&end=2", status=404)
        odd = self.step(server, "1:runlog/odd.py")
        self.assertEqual(odd["says"], "<img src=x onerror=alert(1)> <script>alert(2)</script>")
        for name in ("view.html", "view.js", "view.css"):
            text = (SCRIPTS / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"https?://|innerHTML|outerHTML|insertAdjacentHTML|document\.write|eval\(|new Function")
        self.assertIn(b'<script src="view.js" defer></script>', page)

    def test_private_ignored_and_untracked_files_stay_out(self):
        secret = "abcd1234" + "efgh5678ijkl"
        repo = self.fixture({"deploy/credentials.py": "def hidden_retro():\n    pass\n",
                             "runlog/keys.py": f'API_KEY = "{secret}"\n\n\ndef keyed_retro():\n    pass\n',
                             "runlog/settings.py": "from runlog import keys\n\n\ndef configure():\n    return keys.API_KEY\n",
                             ".gitignore": "local_*.py\n"})
        (repo / "runlog/local_retro.py").write_text("def ignored_retro():\n    print('retro')\n")
        (repo / "runlog/draft.py").write_text("def draft_retro():\n    print('retro')\n")
        server = self.serve(repo)
        answers = [json.dumps(self.api(server, "info")), json.dumps(self.api(server, "find?q=retro")),
                   json.dumps(self.api(server, "find?q=")), json.dumps(self.step(server, "1:runlog/settings.py::configure")),
                   json.dumps(self.step(server, "1:runlog/cli.py::retro_command")),
                   self.tool(repo, "outline", "configure"), self.tool(repo, "entries", "retro")]
        for answer in answers:
            for word in ("hidden_retro", "keyed_retro", "ignored_retro", "draft_retro", "keys", "credentials", secret, "local_retro"):
                self.assertNotIn(word, answer)
        self.assertIn("not shown, because it may name a file that the graph did not open", answers[3])
        self.assertIn("Files that Git does not track: 1, never read", self.api(server, "info")["gaps"])
        self.assertTrue(any("possible credential" in gap and "private path" in gap for gap in self.api(server, "info")["gaps"]))
        for file in ("1:runlog/keys.py", "1:deploy/credentials.py", "1:runlog/draft.py", "1:runlog/local_retro.py"):
            self.api(server, f"source?file={quote(file)}&start=1&end=1", status=404)

    def test_no_code_of_the_repository_runs(self):
        marker = self.base / "ran"
        repo = self.fixture({"runlog/boom.py": f"open({str(marker)!r}, 'w').write('module')\n\n\ndef boom():\n    pass\n",
                             "tests/conftest.py": f"open({str(marker)!r}, 'w').write('conftest')\n"})
        hook = self.base / "hook.sh"
        hook.write_text(f"#!/bin/sh\necho hook > {marker}\nexit 1\n")
        hook.chmod(0o755)
        self.git(repo, "config", "core.fsmonitor", str(hook))
        self.tool(repo, "outline", "main")
        self.tool(repo, "entries")
        server = self.serve(repo)
        self.step(server, "1:runlog/boom.py")
        self.api(server, "refresh", post=True)
        self.assertFalse(marker.exists())

    def test_roles_come_from_the_lines_of_each_step(self):
        repo = self.fixture({"runlog/io.py": "\n".join([
            "import json as j", "from pathlib import Path", "", "",
            "def save(data, path):", "    with open(path, 'w') as out:", "        j.dump(data, out)", "",
            "", "def quiet():", "    def print(*args):", "        pass", "    print('nothing')", "",
            "", "def outer():", "    def inner():", "        print('inner')", "    return inner", "",
            "", "def slurp(path):", "    return Path(path).read_text()", "",
            "", "def mode(path, how):", "    return open(path, how)", ""])})
        view = explore.View([sources.repository(repo)])

        def roles(name):
            return sorted((role["role"], role["why"], role.get("inferred")) for role in view.roles.get(f"1:runlog/io.py::{name}", []))
        self.assertEqual(roles("save"), [("writes", "opens a file to write", None), ("writes", "writes JSON to a file (`json.dump`)", None)])
        self.assertEqual(roles("quiet"), [])
        self.assertEqual(roles("outer"), [])
        self.assertEqual(roles("outer.inner"), [("writes", "prints (`print`)", None)])
        self.assertEqual(roles("slurp"), [("reads", "reads a file (`.read_text`)", "by the method name only")])
        self.assertEqual({role[2] for role in roles("mode")}, {"the mode is computed"})

    def test_terraform_roles(self):
        repo = self.base / "infra"
        files = {"envs/prod/main.tf": 'module "queue" {\n  source = "../../modules/queue"\n}\n\noutput "url" {\n  value = module.queue.url\n}\n',
                 "modules/queue/main.tf": 'data "aws_region" "here" {}\n\noutput "url" {\n  value = data.aws_region.here.name\n}\n'}
        for path, text in files.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
        self.git(repo, "init", "-q", "-b", "main")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", "one")
        view = explore.View([sources.repository(repo)])
        self.assertEqual([row["label"] for row in view.entries()], ["envs/prod"])
        self.assertEqual(view.roles["1:modules/queue::data.aws_region.here"][0]["role"], "reads")
        self.assertEqual(view.roles["1:modules/queue::output.url"][0]["role"], "writes")
        text = self.tool(repo, "outline", "envs/prod::output.url")
        self.assertIn("reads modules/queue::output.url", text)
        self.assertIn("inside the module call envs/prod::module.queue", text)

    def test_blank_docstrings_and_main_guards(self):
        repo = self.fixture({"runlog/todo.py": 'def todo():\n    """\n    """\n\n\ndef run():\n    pass\n\n\ndef setup():\n    pass\n\n\n'
                                               'if __name__ == "__main__":\n    run()\nelse:\n    setup()\n'})
        view = explore.View([sources.repository(repo)])
        self.assertNotIn("1:runlog/todo.py::todo", view.docs)
        labels = [row["label"] for row in view.entries()]
        self.assertIn("runlog/todo.py::run", labels)
        self.assertNotIn("runlog/todo.py::setup", labels)

    def test_parsers_that_share_a_name(self):
        repo = self.fixture({"runlog/two.py": "\n".join([
            "import argparse", "", "LIMIT = 5", "", "", "def get_report(args):", "    return 'report'", "", "",
            "def get_list(args):", "    return 'list'", "", "", "def build():", "    top = argparse.ArgumentParser()",
            "    commands = top.add_subparsers()", "    p = commands.add_parser('report')",
            "    p.set_defaults(func=get_report, limit=LIMIT)", "    p = commands.add_parser('list')",
            "    p.set_defaults(func=get_list)", "    commands.add_parser('show').set_defaults(handler=get_report)", "    return top", ""])})
        view = explore.View([sources.repository(repo)])
        found = {row["label"].rpartition("::")[2]: [role["why"] for role in row["roles"]] for row in view.entries()
                 if row["label"].startswith("runlog/two.py")}
        self.assertEqual(found, {"get_report": ["handles the `report` command (`set_defaults(func=...)`)",
                                                "handles the `show` command (`set_defaults(handler=...)`)"],
                                 "get_list": ["handles the `list` command (`set_defaults(func=...)`)"]})
        self.assertEqual(view.commands["1:runlog/two.py::get_list"], {"list"})

    def test_a_later_path_opens_a_step_again(self):
        repo = self.fixture({"a/entry.py": "from a.wrapper import start\nfrom a.helpers import report\n\nstart()\n",
                             "a/wrapper.py": "from a.helpers import report\n\n\ndef start():\n    report()\n",
                             "a/helpers.py": "def report():\n    save()\n\n\ndef save():\n    open('x', 'w')\n",
                             "a/__init__.py": "",
                             "a/deep.py": "def top():\n    middle()\n    leaf()\n\n\ndef middle():\n    leaf()\n\n\n"
                                          "def leaf():\n    last()\n\n\ndef last():\n    print('end')\n"})
        text = self.tool(repo, "outline", "a/entry.py")
        self.assertIn("calls a/helpers.py::save", text)
        self.assertIn("Produces output: opens a file to write at a/helpers.py:6", text)
        text = self.tool(repo, "outline", "top", "--depth", "2")
        self.assertIn("a/deep.py::leaf calls a/deep.py::last · a/deep.py:11 · direct", text)

    def test_terraform_modules_open_and_keep_their_calls(self):
        repo = self.base / "case"
        shutil.copytree(ROOT / "improve/cases/retention/project", repo)
        self.git(repo, "init", "-q", "-b", "main")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-qm", "one")
        server = self.serve(repo)
        root = next(row for row in self.api(server, "info")["entries"] if row["label"] == "envs/production")
        inside = {row["label"]: row for row in self.step(server, root["node"])["contains"]}
        check = "envs/production::check.alarm_rings_before_the_weekend_is_over"
        self.assertIn(check, inside)
        self.assertIn("envs/production contains envs/production::module.orders", self.tool(repo, "outline", "envs/production"))
        text = self.tool(repo, "outline", check)
        self.assertIn(f"- {check} is step 1 of this path", text)
        self.assertNotIn("check.alarm_rings_the_same_day", text)
        staging = self.tool(repo, "outline", "envs/staging::check.alarm_rings_the_same_day")
        self.assertNotIn(check, staging)

    def test_limits_say_what_they_leave_out(self):
        chain = "\n".join(f"def f{n}():\n    f{n + 1}()\n" for n in range(12)) + "\n\ndef f12():\n    pass\n"
        repo = self.fixture({"runlog/chain.py": chain, "tests/test_chain.py": "from runlog.chain import f0\n\n\ndef test_chain():\n    f0()\n"})
        self.assertIn("The search went 8 links back: a test further away is not listed.", self.tool(repo, "outline", "f12"))
        self.assertIn("test_chain is step", self.tool(repo, "outline", "f3", "--back"))
        sha256 = self.base / "sha256"
        shutil.copytree(FIXTURE, sha256)
        self.git(sha256, "init", "-q", "--object-format=sha256")
        self.git(sha256, "add", "-A")
        self.git(sha256, "commit", "-qm", "one")
        self.assertIsNone(explore.View([sources.repository(sha256)]).revision()[0]["differ"])

    def test_research_never_loads_the_view(self):
        words = " ".join((ROOT / "skills/shinobi" / name).read_text(encoding="utf-8") for name in ("SKILL.md", "brief.md", "research-policy.md"))
        self.assertNotIn("explore", words)
        for name in ("shinobi.py", "graph.py", "graph_python.py", "graph_terraform.py", "report.py", "sources.py"):
            self.assertNotRegex((SCRIPTS / name).read_text(encoding="utf-8"), r"\bexplore\b|view\.(js|html|css)")


if __name__ == "__main__":
    unittest.main()
