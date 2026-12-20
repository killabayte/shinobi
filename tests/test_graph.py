"""The graph of `shinobi.py graph`, over invented repositories. No test runs the code of a fixture."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "skills/shinobi/scripts/shinobi.py"
CASES = ROOT / "improve/cases"


class Graph(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.env = {**{key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "SHINOBI_"))},
                    "SHINOBI_HOME": str(self.base / "runs"), "PYTHONDONTWRITEBYTECODE": "1"}

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=A", "-c", "user.email=a@example.com", *args],
                              check=True, capture_output=True, text=True, env=self.env).stdout

    def repo(self, files, name="project"):
        folder = self.base / name
        folder.mkdir()
        self.git(folder, "init", "-q", "-b", "main")
        self.write(folder, files)
        self.git(folder, "add", "-A")
        self.git(folder, "commit", "-qm", "one")
        return folder

    def write(self, folder, files):
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_bytes(text.encode())

    def tool(self, *args, stdin="", code=0, **env):
        result = subprocess.run([sys.executable, str(TOOL), *map(str, args)], input=stdin, text=True, capture_output=True,
                                env={**self.env, **env})
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout) if not code else result.stderr

    def run_for(self, *repos):
        return self.tool("init", *(part for repo in repos for part in ("--repo", repo)), "--offline", stdin="Trace it.")["run"]

    def ask(self, files, *question, **env):
        """Ask about one fresh repository."""
        number = len(list(self.base.iterdir()))
        return self.tool("graph", self.run_for(self.repo(files, f"project-{number}")), *question, **env)

    def names(self, answer, key="consumers"):
        self.assertEqual(answer["status"], "ok", answer)
        return {row["node"].partition(":")[2] for row in answer[key]}

    def case(self, name):
        return {path.relative_to(CASES / name / "project").as_posix(): path.read_text(encoding="utf-8")
                for path in (CASES / name / "project").rglob("*") if path.is_file() and "__pycache__" not in path.parts}

    # ---- the two fixtures of the issue

    def test_python_consumers_with_their_path_and_source(self):
        repo = self.repo(self.case("rounding"))
        run = self.run_for(repo)
        answer = self.tool("graph", run, "consumers", "boxoffice/money.py::settle")
        rows = {row["node"]: row for row in answer["consumers"]}
        self.assertEqual(set(rows), {
            "1:boxoffice/orders.py::order_total", "1:boxoffice/pricing/__init__.py", "1:boxoffice/refunds.py::refund",
            "1:boxoffice/cli.py::main", "1:boxoffice/cli.py", "1:boxoffice/report.py::evening",
            "1:tests/test_orders.py::Orders.test_cash_is_rounded", "1:tests/test_orders.py::Orders.test_card_is_exact",
            "1:tests/test_report.py::Report.test_evening"})
        # `refund` knows the function by the name that the package gives it: the use, the import and the second name.
        refund = rows["1:boxoffice/refunds.py::refund"]
        self.assertEqual(refund["at"], ["1:boxoffice/refunds.py:9", "1:boxoffice/refunds.py:1", "1:boxoffice/pricing/__init__.py:2"])
        test, report = rows["1:tests/test_report.py::Report.test_evening"], rows["1:boxoffice/report.py::evening"]
        self.assertEqual((test["via"], report["via"], test["test"]), (report["n"], refund["n"], True))
        self.assertNotIn("inferred", json.dumps(answer["consumers"]))
        self.assertEqual(answer["repos"]["1"]["head"], self.git(repo, "rev-parse", "HEAD").strip())
        # Every place can be pinned with `read`, in the file that the graph saw.
        for row in answer["consumers"]:
            for place in row["at"]:
                number, path, lines = place.split(":")
                start, _, end = lines.partition("-")
                item, = self.tool("read", run, number, path, start, end or start).values()
                self.assertTrue(item["sha256"].startswith(answer["sha256_starts"][f"1:{path}"]))
        path = self.tool("graph", run, "path", "evening", "boxoffice/money.py::settle")
        self.assertEqual([(row["source"], row["target"]) for row in path["links"]],
                         [("1:boxoffice/report.py::evening", "1:boxoffice/refunds.py::refund"),
                          ("1:boxoffice/refunds.py::refund", "1:boxoffice/money.py::settle")])
        # A path runs from the user to what it uses, and never the other way.
        self.assertEqual(self.tool("graph", run, "path", "boxoffice/money.py::settle", "evening")["status"], "no path")
        # The same name in another module is another symbol, and a bare name does not choose between them.
        other = self.names(self.tool("graph", run, "consumers", "boxoffice/disputes.py::settle"))
        self.assertEqual(other, {"boxoffice/cli.py::main", "boxoffice/cli.py", "tests/test_disputes.py::Disputes.test_settle_closes"})
        both = self.tool("graph", run, "consumers", "settle")
        self.assertEqual((both["status"], both["candidates"]),
                         ("ambiguous", ["1:boxoffice/disputes.py::settle", "1:boxoffice/money.py::settle"]))
        used = self.names(self.tool("graph", run, "dependencies", "refund"), "dependencies")
        self.assertEqual(used, {"boxoffice/money.py::settle", "boxoffice/money.py::STEP", "boxoffice/refunds.py::FULL_REFUND_DAYS"})

    def test_terraform_module_with_two_consumers(self):
        answer = self.ask(self.case("retention"), "consumers", "modules/queue::var.retention_seconds")
        rows = {row["node"].partition(":")[2]: row for row in answer["consumers"]}
        self.assertEqual(rows["envs/production::module.orders.retention_seconds"]["kind"], "takes_default")
        self.assertEqual(rows["envs/staging::module.orders.retention_seconds"]["kind"], "sets_input")
        checks = {name for name, row in rows.items() if row.get("test")}
        self.assertEqual(checks, {"envs/production::check.alarm_rings_before_the_weekend_is_over",
                                  "envs/staging::check.alarm_rings_the_same_day"})
        self.assertFalse([name for name in rows if name.startswith("archive")])
        archive = self.names(self.ask(self.case("retention"), "consumers", "archive/modules/queue::var.retention_seconds"))
        self.assertEqual({name.partition("::")[0] for name in archive}, {"archive/modules/queue", "archive"})

    def test_a_setting_of_one_call_never_reaches_the_other(self):
        files = {"service/main.tf": 'variable "timeout" {}\nresource "a_job" "this" {\n  wait = var.timeout\n}\n'
                                    'output "wait" {\n  value = a_job.this.wait\n}\n',
                 "main.tf": 'variable "staging_timeout" {}\nvariable "production_timeout" {}\n'
                            'module "staging" {\n  source  = "./service"\n  timeout = var.staging_timeout\n}\n'
                            'module "production" {\n  source  = "./service"\n  timeout = var.production_timeout\n}\n'
                            'output "staging" {\n  value = module.staging.wait\n}\noutput "production" {\n  value = module.production.wait\n}\n'}
        for one, other in (("staging", "production"), ("production", "staging")):
            answer = self.ask(files, "consumers", f"var.{one}_timeout")
            found = self.names(answer)
            self.assertIn(f".::output.{one}", found)
            self.assertFalse([name for name in found if other in name], answer)
            self.assertEqual({row.get("call") for row in answer["consumers"] if "service" in row["node"]}, {f"1:.::module.{one}"})
            self.assertEqual(self.ask(files, "path", f"output.{one}", f"var.{other}_timeout")["status"], "no path")
        shared = self.names(self.ask(files, "consumers", "service::var.timeout"))
        self.assertLessEqual({".::output.staging", ".::output.production"}, shared)
        # What an output depends on stays with its own call too.
        used = self.names(self.ask(files, "dependencies", "output.staging"), "dependencies")
        self.assertIn(".::var.staging_timeout", used)
        self.assertNotIn(".::var.production_timeout", used)

    # ---- Python

    def test_python_scopes(self):
        files = {"mail.py": "def send():\n    pass\n", "__init__.py": "", "use.py": """\
from mail import send
def direct():
    return send()
def parameter(send):
    return send()
def later():
    send()
    send = print
def loop():
    return [send for send in range(3)]
def closure():
    def inner():
        return send()
    return inner
class Box:
    def send(self):
        pass
    def method(self):
        return send()
    copy = send
def renamed():
    global send
    return send()
def walrus():
    if (send := 3):
        return send
handler = lambda: send()
"""}
        answer = self.ask(files, "consumers", "mail.py::send")
        self.assertEqual({row["node"].partition("::")[2] for row in answer["consumers"] if row["via"] == 0},
                         {"direct", "closure.inner", "Box.method", "renamed", "handler"})

    def test_python_imports(self):
        files = {"shop/__init__.py": "from .money import total as amount\n", "shop/money.py": "def total():\n    pass\n",
                 "shop/deep/__init__.py": "", "shop/deep/a.py": "from ..money import total\nx = total()\n",
                 "b.py": "import shop.money as m\ndef b():\n    return m.total()\n",
                 "c.py": "import shop.money\ndef c():\n    return shop.money.total()\n",
                 "d.py": "def d():\n    from shop import amount\n    return amount()\n",
                 "e.py": "from shop.money import total\n",
                 "either.py": "try:\n    from shop.money import total\nexcept ImportError:\n    total = None\ndef f():\n    return total()\n",
                 "star.py": "from shop.money import *\ndef g():\n    return total()\n",
                 "other/money.py": "def total():\n    pass\ndef h():\n    return total()\n"}
        answer = self.ask(files, "consumers", "shop/money.py::total")
        rows = {row["node"].partition(":")[2]: row for row in answer["consumers"]}
        self.assertEqual(set(rows), {"shop/__init__.py", "shop/deep/a.py::x", "b.py::b", "c.py::c", "d.py::d", "e.py", "either.py"})
        self.assertEqual((rows["either.py"]["kind"], rows["either.py"]["at"]), ("imports", ["1:either.py:2"]))
        self.assertEqual((rows["e.py"]["kind"], rows["d.py::d"]["at"]), ("imports", ["1:d.py:3", "1:d.py:2", "1:shop/__init__.py:1"]))
        # What the source leaves open is an open end and never a consumer.
        self.assertEqual({(end["at"], end["why"]) for end in answer["open_ends"]},
                         {("1:either.py:6", "the name is bound in more than one way"), ("1:star.py:3", "a star import may bring the name")})
        self.assertIn("1:star.py:1 from ... import *: a star import hides which names it brings", answer["coverage"]["run_time_names"])

    def test_python_objects(self):
        files = {"cart.py": """\
class Base:
    def total(self):
        return 1
class Cart(Base):
    def __init__(self):
        self.rate = rate()
    def price(self):
        return self.total()
def rate():
    return 2
def made():
    return Cart().total()
def unknown(cart):
    return cart.total()
def by_name(cart):
    return getattr(cart, "total")()
def chosen(cart, name):
    return getattr(cart, name)()
""", "till.py": "class Till:\n    def total(self):\n        pass\n"}
        answer = self.ask(files, "consumers", "cart.py::Base.total")
        rows = {row["node"].partition("::")[2]: row for row in answer["consumers"]}
        self.assertEqual(set(rows), {"Cart.price", "made"})
        self.assertIn("subclass", rows["Cart.price"]["inferred"])
        self.assertIn("object of the class", rows["made"]["inferred"])
        self.assertEqual({end["at"] for end in answer["open_ends"]}, {"1:cart.py:14", "1:cart.py:16"})
        self.assertEqual(answer["coverage"]["run_time_names"], ["1:cart.py:18 getattr(...): the name is looked up at run time"])
        # Whoever makes an object runs its constructor.
        self.assertIn("cart.py::made", self.names(self.ask(files, "consumers", "cart.py::rate")))

    def test_import_roots(self):
        files = {"tools/run.py": "from helper import go\ngo()\n", "tools/helper.py": "def go():\n    pass\n",
                 "src/shop/__init__.py": "", "src/shop/a.py": "def a():\n    pass\n", "tests/test_a.py": "from shop.a import a\na()\n",
                 "twice.py": "def t():\n    pass\n", "src/twice.py": "def t():\n    pass\n", "q.py": "from twice import t\nt()\n"}
        answer = self.ask(files, "consumers", "tools/helper.py::go")
        self.assertIn("import path", answer["consumers"][0]["inferred"])
        self.assertNotIn("inferred", self.ask(files, "consumers", "src/shop/a.py::a")["consumers"][0])
        unclear = self.ask(files, "consumers", "src/twice.py::t")
        self.assertEqual((unclear["consumers"], unclear["open_ends"][0]["why"]), ([], "more than one file fits the import"))
        # One repository with several projects: a test finds its own project, and a file of another project only may mean it.
        many = {f"{name}/app/{file}": text for name in ("web", "job") for file, text in
                (("__init__.py", ""), ("a.py", "def a():\n    pass\n"))}
        many.update({"web/tests/test_a.py": "from app.a import a\ndef test():\n    a()\n", "tools/x.py": "from app.a import a\na()\n"})
        answer = self.ask(many, "consumers", "web/app/a.py::a")
        self.assertEqual(self.names(answer), {"web/tests/test_a.py::test"})
        self.assertIn("folder above", answer["consumers"][0]["inferred"])
        self.assertEqual({(end["at"], end["text"]) for end in answer["open_ends"]},
                         {("1:tools/x.py:1", "from app.a import a"), ("1:tools/x.py:2", "a")})

    def test_python_bindings(self):
        files = {"m.py": "def a():\n    pass\ndef b():\n    pass\ndef c():\n    pass\n",
                 "pkg/__init__.py": "from m import (a,\n               b)\na()\n",
                 "names.py": "from m import a\none = two = a()\nthree, four = a(), 1\nfor five in [a()]:\n    pass\n",
                 "use.py": "import names\nfrom names import two, five\ndef u():\n    return two, names.three, five\n",
                 "rebound.py": "from m import c\ndef swap():\n    global c\n    c = print\ndef r():\n    c()\n"}
        rows = {row["node"].partition(":")[2]: row for row in self.ask(files, "consumers", "m.py::a")["consumers"]}
        self.assertEqual({name for name, row in rows.items() if not row["via"]},
                         {"pkg/__init__.py", "names.py", "names.py::one", "names.py::two", "names.py::three"})
        self.assertIn("use.py::u", rows)
        # One statement brings two names, and only one of them is used.
        row, = self.ask(files, "consumers", "m.py::b")["consumers"]
        self.assertEqual((row["node"], row["kind"], row["at"]), ("1:pkg/__init__.py", "imports", ["1:pkg/__init__.py:1-2"]))
        rebound = self.ask(files, "consumers", "m.py::c")
        self.assertEqual([(end["text"], end["at"]) for end in rebound["open_ends"]], [("c", "1:rebound.py:6")])
        self.assertNotIn("rebound.py::r", self.names(rebound))

    def test_python_never_picks_between_meanings(self):
        """Each case: the files, a name and what uses or stops it. No link may lead to another definition of the name."""
        f = "def f():\n    pass\n"
        cases = {
            "a class body looks in the module until it binds the name":
                ({"a.py": f + "class C:\n    x = f()\n    def f(self):\n        pass\n    y = f\n"},
                 {"a.py::f": {"C.x"}, "C.f": {"C.y"}}, ()),
            "a class body that may have bound it":
                ({"a.py": f + "class C:\n    if 1:\n        f = print\n    x = f()\n"}, {"a.py::f": set()}, ("f",)),
            "global skips the functions around it":
                ({"a.py": f, "b.py": f, "c.py": "from a import f\ndef outer():\n    from b import f\n    def inner():\n"
                                                "        global f\n        return f()\n    return inner, f\n"},
                 {"a.py::f": {"outer.inner"}, "b.py::f": {"outer"}}, ()),
            "an inner function binds it again":
                ({"a.py": f, "c.py": "def outer():\n    from a import f\n    def swap():\n        nonlocal f\n        f = print\n"
                                     "    swap()\n    return f()\n"}, {"a.py::f": {"outer"}}, ("f",)),
            "a class that becomes another":
                ({"a.py": "class X:\n    def go(self):\n        pass\nclass Y(X):\n    pass\nX = Y\ndef u():\n    X.go(None)\n"},
                 {"X.go": set()}, ("X.go",)),
            "a method that the file replaces":
                ({"a.py": f + "class C:\n    def go(self):\n        pass\nC.go = f\ndef u():\n    C.go()\n"}, {"C.go": {""}}, ("C.go",)),
            "a star import after the name":
                ({"a.py": f, "b.py": f, "p/__init__.py": "from a import f\nfrom b import *\n", "u.py": "from p import f\nf()\n"},
                 {"a.py::f": {""}, "b.py::f": set()}, ("f", "from p import f")),
            "a star import that cannot bring the name":
                ({"a.py": f, "b.py": "x = 1\n", "p/__init__.py": "from a import f\nfrom b import *\n", "u.py": "from p import f\nf()\n"},
                 {"a.py::f": {""}}, ()),
            "two base classes":
                ({"a.py": "class X:\n    def go(self):\n        pass\nclass A(X):\n    pass\nclass B(X):\n    def go(self):\n        pass\n"
                          "class C(A, B):\n    pass\ndef u(c):\n    C.go(c)\n"}, {"X.go": set(), "B.go": set()}, ("C.go",)),
            "the first of two unrelated base classes":
                ({"a.py": "class A:\n    def go(self):\n        pass\nclass B:\n    def go(self):\n        pass\n"
                          "class C(A, B):\n    pass\ndef u(c):\n    C.go(c)\n"}, {"A.go": {"u"}, "B.go": set()}, ()),
            "a class that imports the name of a method":
                ({"a.py": f, "c.py": "class B:\n    def f(self):\n        pass\nclass C(B):\n    from a import f\ndef u():\n    C.f()\n"},
                 {"a.py::f": {"u", "C"}, "B.f": set()}, ()),
            "a package before a file of its name":
                ({"p/__init__.py": "", "p/m.py": f, "p/m/__init__.py": f, "p/u.py": "from .m import f\nf()\n"},
                 {"p/m/__init__.py::f": {""}, "p/m.py::f": set()}, ()),
            "an annotation makes no object":
                ({"a.py": f + "class C:\n    def __init__(self):\n        f()\n    def __post_init__(self):\n        f()\n"
                              "def look(c: C):\n    pass\ndef make():\n    return C()\n"},
                 {"C.__init__": {"make"}, "C.__post_init__": set()}, ()),
            "the defaults of a lambda":
                ({"a.py": f + "def g():\n    return lambda x=f(): x\n"}, {"a.py::f": {"g"}}, ()),
            "a method that is handed on":
                ({"a.py": "class A:\n    def go(self):\n        pass\ndef g(x):\n    return x.go\n"}, {"A.go": set()}, ("x.go",)),
            "a second way to make an object":
                ({"a.py": "class A:\n    def __init__(self):\n        pass\n    @classmethod\n    def new(cls):\n        return cls()\n"},
                 {"A.__init__": {"A.new"}}, ()),
            "a later base that comes first in Python's order":
                ({"a.py": "class S:\n    pass\nclass X:\n    def go(self):\n        pass\nclass A(S, X):\n    pass\nclass B(S):\n"
                          "    def go(self):\n        pass\nclass C(A, B):\n    pass\ndef u(c):\n    C.go(c)\n"},
                 {"X.go": set(), "B.go": set()}, ("C.go",)),
            "a base class from outside":
                ({"a.py": "from lib import Far\nclass A(Far):\n    pass\nclass B:\n    def go(self):\n        pass\nclass C(A, B):\n    pass\n"
                          "class D(object, B):\n    pass\ndef u(c):\n    C.go(c)\ndef v(d):\n    D.go(d)\n"}, {"B.go": {"v"}}, ("C.go",)),
            "a declaration without a value":
                ({"a.py": "class A:\n    def go(self):\n        pass\nclass B(A):\n    go: object\ndef u(b):\n    B.go(b)\n"
                          "class D:\n    rate: float\n    def use(self):\n        return self.rate\n"},
                 {"A.go": set(), "B.go": set(), "D.rate": {"D.use"}}, ("B.go",)),
            "a method that may not exist":
                ({"a.py": "class A:\n    def go(self):\n        pass\nclass B(A):\n    if False:\n        def go(self):\n            pass\n"
                          "def u(b):\n    B.go(b)\n"}, {"A.go": set(), "B.go": set()}, ("B.go",)),
            "a file that replaces what it inherits":
                ({"a.py": "class A:\n    def go(self):\n        pass\ndef u(a):\n    A.go(a)\n",
                  "b.py": "from a import A\nclass B(A):\n    pass\nB.go = print\ndef v(b):\n    B.go(b)\n",
                  "c.py": "from b import B\ndef w(b):\n    B.go(b)\n"}, {"A.go": {"u", ""}}, ("B.go",)),
            "a file that replaces a name of another module":
                ({"a.py": f, "b.py": "import a\na.f = print\ndef u():\n    a.f()\n", "c.py": "import a\ndef v():\n    a.f()\n"},
                 {"a.py::f": {"", "v"}}, ("a.f",)),
            "a package that binds the name of its module":
                ({"p/__init__.py": "from . import b as a\nfrom . import a as again\n", "p/a.py": f, "p/b.py": f,
                  "u.py": "from p import again\nagain.f()\n"}, {"p/a.py::f": set()}, ("again.f",)),
            "a star import of a package that lists its names":
                ({"p/__init__.py": "__all__ = ['s']\n", "p/s.py": f, "old.py": f,
                  "q.py": "import old as s\nfrom p import *\n", "u.py": "from q import s\ns.f()\n"}, {"old.py::f": set()}, ("s.f",)),
            "a class body that binds a global name":
                ({"a.py": f + "class C:\n    global\tf\n    f = print\ndef u():\n    f()\n"}, {"a.py::f": set()}, ("f",)),
            "a class body that may bind a global name":
                ({"a.py": "class B:\n    rate = 1\nclass C(B):\n    global rate\n    if True:\n        rate = 2\nseen = C.rate\n"},
                 {"B.rate": {"seen"}}, ()),
            "a class body that sets a global name":
                ({"a.py": "rate = 0\ndef price():\n    pass\nclass C:\n    global rate\n    rate = price()\nused = rate\n"},
                 {"price": {"rate"}, "a.py::rate": {"used"}}, ()),
            "a function that sets a global name":
                ({"a.py": "rate: int\ndef price():\n    pass\ndef init():\n    global rate\n    new = price()\n    rate = new\nused = rate\n"},
                 {"price": {"init"}, "init": {"rate"}, "a.py::rate": {"used"}}, ()),
            "a function that counts in a global name":
                ({"a.py": "def price():\n    pass\ncount = price()\ndef bump():\n    global count\n    count += 1\n    new = 1\n    new += 1\n"},
                 {"a.py::count": {"bump"}, "bump": {"count"}, "price": {"count"}}, ()),
            "a class body that counts from a global name":
                ({"a.py": "count = 0\nclass C:\n    count += 1\n    count += 1\n"}, {"a.py::count": {"C.count"}}, ()),
            "a function that only declares or deletes a global name":
                ({"a.py": "rate = 0\ndef a():\n    global rate\n    (rate): int\ndef b():\n    global rate\n    del rate\nused = rate\n"},
                 {"a.py::rate": {"used"}, "a": set(), "b": set()}, ()),
            "a class body that counts after an annotation":
                ({"a.py": "count = 3\nclass C:\n    count: int\n    count += 1\n"}, {"a.py::count": {"C.count"}}, ()),
            "an annotation in parentheses":
                ({"a.py": "def rate():\n    pass\ndef read():\n    (rate): int\n    return rate()\n"
                          "def local():\n    rate: int\n    return rate()\n"}, {"rate": {"read"}}, ()),
            "a module that counts in an imported name":
                ({"b.py": "count = 0\n", "a.py": "from b import count\ncount += 1\n"}, {"b.py::count": {""}}, ("count",)),
            "an annotation in a class inside a function":
                ({"q.py": "def rate():\n    pass\ndef factory():\n    def rate():\n        pass\n    class Quote:\n        rate: int\n"
                          "        default = rate()\n    return Quote\n"}, {"q.py::rate": {"factory.Quote.default"}, "factory.rate": set()}, ()),
            "annotations that assign nothing":
                ({"a.py": "rate = 0\ndef rate_now():\n    pass\n", "b.py": "import a\nclass Money:\n    pass\n(rate): Money\na.rate_now: object\n"
                          "def total():\n    return a.rate_now()\n"}, {"Money": {""}, "a.py::rate_now": {"total"}}, ()),
            "what a function from outside returns":
                ({"a.py": "class U:\n    profile: object\ndef show(users):\n    return next(users).profile\n"},
                 {"U.profile": set()}, ("(...).profile",)),
            "an attribute on the way to another":
                ({"a.py": "class U:\n    profile: object\ndef show(user: U):\n    return user.profile.name\n"},
                 {"U.profile": set()}, ("user.profile.name",)),
            "assignment expressions":
                ({"a.py": f + "run = lambda: ((f := print), f())\ndef u():\n    def v(x=(f := print)):\n        pass\n    f()\n"},
                 {"a.py::f": set()}, ()),
            "a package that brings its own module":
                ({"p/__init__.py": "from . import a\n", "p/a.py": f, "u.py": "import p\np.a.f()\n"}, {"p/a.py::f": {""}}, ()),
        }
        deleted = cases["a function that only declares or deletes a global name"][0]
        self.assertEqual(self.ask(deleted, "consumers", "a.py::rate")["defined"], ["1:a.py:1"])
        for label, (files, wanted, loose) in cases.items():
            with self.subTest(label):
                ends = set()
                for name, users in wanted.items():
                    answer = self.ask(files, "consumers", name)
                    self.assertEqual({row["node"].partition("::")[2] for row in answer["consumers"] if row["via"] == 0}, users)
                    ends |= {end["text"] for end in answer["open_ends"]}
                self.assertEqual(ends, set(loose))

    def test_two_repositories_are_not_joined_by_a_name(self):
        one = self.repo({"shop/__init__.py": "", "shop/a.py": "def a():\n    pass\n"}, "one")
        two = self.repo({"use.py": "from shop.a import a\na()\n"}, "two")
        answer = self.tool("graph", self.run_for(one, two), "consumers", "1:shop/a.py::a")
        self.assertEqual(answer["consumers"], [])
        self.assertIn("another repository has a module of this name", answer["open_ends"][0]["why"])
        self.assertEqual(set(answer["repos"]), {"1", "2"})

    def test_only_source_makes_a_call(self):
        files = {"a.py": "def ghost():\n    pass\ndef real():\n    pass\n",
                 "b.py": "from a import ghost, real\n# note\u2028ghost()\nreal()\n",
                 "c.py": "from a import ghost\ndef broken(:\n    ghost()\n"}
        answer = self.ask(files, "consumers", "a.py::ghost")
        self.assertEqual(answer["consumers"], [])
        self.assertEqual(answer["coverage"]["not_parsed"], ["1:b.py: its line numbers would not match `read`", "1:c.py: not parsed, line 2"])

    # ---- Terraform

    def test_terraform_text(self):
        files = {"main.tf": '''variable "x" {
  default = 1
}
# var.x in a comment
/* var.x
   again */
output "plain" { value = "var.x" }
output "escaped" { value = "$${var.x}" }
output "real" { value = "a ${var.x} b" }
output "nested" { value = "${join(",", ["${var.x}"])}" }
output "lines" {
  value = <<-EOT
    C:\\$${var.x}
    var.x
    $${var.x}
  EOT
}
output "path" {
  value = <<EOT
C:\\${var.x}
EOT
}
output "filled" {
  value = <<EOT
    %{ if var.x > 0 }yes%{ endif }
EOT
}
output "loop" { value = [for x in [1, 2] : x.y] }
locals {
  many = {
    x = var.x
    "y" = 2
  }
}
resource "a_b" "c" {
  dynamic "rule" {
    for_each = local.many
    content { port = rule.value }
  }
  lifecycle {
    precondition {
      condition = (
        var.x > 0
      )
    }
  }
}
'''}
        answer = self.ask(files, "consumers", "var.x")
        self.assertEqual({row["node"].partition("::")[2]: row["at"][0] for row in answer["consumers"]},
                         {"output.real": "1:main.tf:9", "output.nested": "1:main.tf:10", "output.path": "1:main.tf:20",
                          "output.filled": "1:main.tf:25", "local.many": "1:main.tf:31", "a_b.c": "1:main.tf:43"})

    def test_terraform_calls(self):
        files = {"m/main.tf": 'variable "a" {}\noutput "o" {\n  value = var.a\n}\n',
                 "main.tf": 'variable "v" {}\nmodule "each" {\n  source   = "./m"\n  for_each = toset(["blue"])\n  a        = var.v\n}\n'
                            'module "far" {\n  source = "git::https://example.com/m.git?ref=v1"\n  a = 1\n}\n'
                            'module "out" {\n  source = "../elsewhere"\n}\n'
                            'output "one" {\n  value = module.each["blue"].o\n}\noutput "some" {\n  value = module.each[var.v].o\n}\n'
                            'output "wrong" {\n  value = module.each.o\n}\noutput "all" {\n  value = module.each\n}\n'
                            'output "far" {\n  value = module.far.o\n}\noutput "after" {\n  value      = 1\n  depends_on = [module.each]\n}\n'
                            'data "terraform_remote_state" "net" {\n  backend = "s3"\n}\noutput "net" {\n  value = data.terraform_remote_state.net.outputs.id\n}\n'}
        answer = self.ask(files, "consumers", "m::output.o")
        rows = {row["node"].partition("::")[2]: row for row in answer["consumers"]}
        self.assertEqual({name for name, row in rows.items() if row["via"] == 0}, {"output.one", "output.some", "output.all"})
        self.assertIn("whole module object", rows["output.all"]["inferred"])
        self.assertEqual([end["why"] for end in answer["open_ends"]], ["a call with count or for_each has no single output"])
        module = self.ask(files, "consumers", "m")
        self.assertIn(".::module.each", self.names(module))
        # A module from elsewhere with the same name is a hint and never a consumer.
        self.assertNotIn(".::module.far", self.names(module))
        self.assertIn("1:main.tf:8", [end["at"] for end in module["open_ends"]])
        self.assertIn("output.after", {row["node"].partition("::")[2] for row in self.ask(files, "consumers", "module.each")["consumers"]})
        state = self.ask(files, "dependencies", "output.net")
        self.assertIn("belongs to another configuration", state["open_ends"][0]["why"])
        out = self.ask(files, "dependencies", "module.out")
        self.assertEqual((out["dependencies"], out["open_ends"][0]["why"]), ([], "the graph read no .tf file in that folder"))

    def test_terraform_providers_and_closed_folders(self):
        marker = "hunter2" + "hunter2"
        files = {"main.tf": 'provider "a" {}\nprovider "a" {\n  alias = "east"\n}\nresource "a_b" "c" {\n  provider = a.east\n}\n'
                            'module "m" {\n  source = "./m"\n  x      = 1\n  providers = {\n    a = a.east\n  }\n}\n'
                            'output "o" {\n  value = module.m.y\n}\n',
                 "m/main.tf": f'variable "x" {{}}\nlocals {{\n  password = "{marker}1"\n}}\noutput "y" {{\n  value = var.x\n}}\n'}
        east = self.ask(files, "consumers", "provider.a.east")
        self.assertEqual(self.names(east), {".::a_b.c", ".::module.m", ".::output.o"})
        # The default provider is another one, and the left side of `providers` names one of the module.
        self.assertEqual(self.names(self.ask(files, "consumers", ".::provider.a")), set())
        self.assertIn("without naming it", east["open_ends"][0]["why"])
        # The only file of the module is refused, so its input and its output lead nowhere, and the answer says so.
        closed = self.ask(files, "dependencies", ".")
        self.assertEqual(closed["coverage"]["refused"], {"possible credential": 1})
        self.assertEqual({(end["at"], end["why"]) for end in closed["open_ends"]},
                         {("1:main.tf:9", "the graph read no .tf file in that folder"),
                          ("1:main.tf:1", "resources and modules can use a provider without naming it"),
                          ("1:main.tf:2", "resources and modules can use a provider without naming it")})

    def test_terraform_names_that_look_alike(self):
        files = {"m/main.tf": 'variable "a" {}\nvariable "b" {}\noutput "record" {\n  value = { value = var.a }\n}\n'
                              'output "value" {\n  value = var.b\n}\n',
                 "main.tf": 'variable "staging" {}\nvariable "production" {}\nvariable "key" {}\n'
                            'module "s" {\n  source = "./m"\n  a = var.staging\n  b = var.production\n}\n'
                            'output "picked" {\n  value = module.s["record"].value\n}\noutput "open" {\n  value = module.s[var.key]\n}\n'
                            'resource "terraform_data" "x" {}\noutput "loop" {\n  value = [for terraform_data in [{ x = 1 }] : terraform_data.x]\n}\n'
                            'output "each" {\n  value = { for k, v in true ? terraform_data.x : {} : k => v.x }\n}\n'
                            'resource "a_b" "old" {\n  lifecycle {\n    ignore_changes = [set_up[0].size]\n  }\n}\n'
                            'moved {\n  from = a_b.gone\n  to   = a_b.old\n}\n'
                            'output "text" {\n  value = "%{~ for terraform_data in [] ~}${terraform_data.x}%{ endfor }"\n}\n'
                            'output "after" {\n  value = "%{ for v in [] }${v.x}%{ endfor }${terraform_data.x.id}"\n}\n'
                            'locals {\n  provider = terraform_data.x\n  ignore_changes = 1\n  depends_on = terraform_data.x\n}\n'
                            'output "order" {\n  value = local.depends_on\n}\n'
                            'resource "a_b" "c" {\n  dynamic "terraform_data" {\n    for_each = [var.key]\n    content {\n'
                            '      y = terraform_data.x\n    }\n  }\n}\n'}
        self.assertEqual(self.ask(files, "path", "output.picked", "var.production")["status"], "no path")
        self.assertEqual([row["target"] for row in self.ask(files, "path", "output.picked", "var.staging")["links"]],
                         ["1:m::output.record", "1:m::var.a", "1:.::module.s.a", "1:.::var.staging"])
        self.assertEqual(self.names(self.ask(files, "consumers", "terraform_data.x")),
                         {".::output.each", ".::output.after", ".::local.provider", ".::local.depends_on", ".::output.order"})
        self.assertEqual([end["text"] for end in self.ask(files, "dependencies", ".")["open_ends"]], ["module.s.*"])
        self.assertIn("only a run knows", self.ask(files, "path", "output.open", "var.staging")["open_ends"][0]["why"])

    def test_terraform_calls_that_repeat(self):
        files = {"m/main.tf": 'variable "x" {}\noutput "v" {\n  value = var.x\n}\noutput "fixed" {\n  value = 1\n}\n',
                 "main.tf": 'variable "regions" {}\nvariable "n" {}\nmodule "a" {\n  source   = "./m"\n  for_each = var.regions\n  x = each.value\n}\n'
                            'module "b" {\n  source = "./m"\n  count  = var.n\n  x = count.index\n  depends_on = [module.a]\n}\n'
                            'output "a" {\n  value = module.a["eu"].v\n}\noutput "b" {\n  value = module.b[*].v\n}\n'
                            'output "first" {\n  value = module.b.0.fixed\n}\n'}
        self.assertEqual(self.names(self.ask(files, "consumers", "var.regions")),
                         {".::module.a", ".::module.a.for_each", ".::module.a.x", ".::output.a", ".::module.b", "m::var.x", "m::output.v"})
        self.assertEqual([row["target"] for row in self.ask(files, "path", "output.b", "var.n")["links"]],
                         ["1:.::module.b", "1:.::module.b.count", "1:.::var.n"])
        # A constant output still comes from its call, and the order of two calls carries no value.
        self.assertIn(".::output.first", self.names(self.ask(files, "consumers", "module.b")))
        self.assertEqual(self.ask(files, "path", "output.first", "var.regions")["status"], "no path")

    def test_unsupported_configuration_is_reported(self):
        files = {"main.tf": 'variable "v" {}\n', "more.tf.json": "{}", "x_override.tf": 'variable "v" {}\n',
                 "a.tftest.hcl": 'run "a" {}\n', "broken.tf": 'output "o" {\n  value = var.v\n', "values.yaml": "v: 1\n"}
        answer = self.ask(files, "consumers", "var.v")
        self.assertEqual(answer["consumers"], [])
        self.assertEqual(answer["coverage"], {"read": {".tf": 2}, "other_file_types": [".yaml 1"],
                                              "unsupported": ["1:a.tftest.hcl", "1:more.tf.json", "1:x_override.tf"],
                                              "not_parsed": ["1:broken.tf: not parsed, line 2"]})

    # ---- freshness, privacy and bounds

    def test_every_answer_reads_the_files_as_they_are(self):
        repo = self.repo({"pkg/__init__.py": "", "pkg/a.py": "def f():\n    pass\n", "pkg/b.py": "from .a import f\nf()\n"})
        run = self.run_for(repo)
        ask = lambda name="pkg/a.py::f": self.tool("graph", run, "consumers", name)
        self.assertEqual(self.names(ask()), {"pkg/b.py"})
        # The same size and the same time, so nothing but the content tells.
        use, stat = repo / "pkg/b.py", (repo / "pkg/b.py").stat()
        use.write_text("from .a import g\ng()\n")
        os.utime(use, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertEqual(self.names(ask()), set())
        self.git(repo, "checkout", "-q", "--", ".")
        # A file that moves keeps its bytes, and its relative import means something else.
        self.write(repo, {"other/__init__.py": "", "other/a.py": "def f():\n    pass\n"})
        self.git(repo, "add", "-A")
        self.git(repo, "mv", "pkg/b.py", "other/b.py")
        self.assertEqual((self.names(ask()), self.names(ask("other/a.py::f"))), (set(), {"other/b.py"}))
        self.git(repo, "commit", "-qm", "two")
        self.git(repo, "checkout", "-q", "-b", "side", "HEAD~1")
        self.assertEqual(self.names(ask()), {"pkg/b.py"})
        self.assertEqual(ask("other/a.py::f")["status"], "unknown")
        (repo / "pkg/b.py").unlink()
        gone = ask()
        self.assertEqual((self.names(gone), gone["coverage"]["refused"]), (set(), {"gone": 1}))
        # An untracked consumer is outside the graph, and the answer says that there is one.
        self.write(repo, {"new.py": "from pkg.a import f\nf()\n"})
        self.assertEqual((self.names(ask()), ask()["coverage"]["untracked_files"]), (set(), 1))

    def test_private_material_stays_out(self):
        marker = "hunter2" + "hunter2"
        files = {"a.py": "def f():\n    pass\n", "b.py": f"from a import f\nf()\npassword = '{marker}1'\n",
                 "secrets.py": "from a import f\nf()\n", "prod.tfvars": "x = 1\n"}
        repo = self.repo(files)
        (repo / "link.py").symlink_to(self.base / "outside.py")
        self.git(repo, "add", "-A")
        answer = self.tool("graph", self.run_for(repo), "consumers", "a.py::f")
        self.assertEqual((answer["consumers"], answer["coverage"]["refused"]),
                         ([], {"possible credential": 1, "not an ordinary file": 1, "private path": 2}))
        for word in (marker, "secrets.py", "b.py", "tfvars.", "link.py"):
            self.assertNotIn(word, json.dumps(answer))
        # Neither a question nor an open end names a closed file or folder.
        files = {"secrets/foo.pyi": "", "secrets/a.tftest.hcl": "", "secrets/override.tf": "", "secrets/main.tf": 'output "o" {}\n',
                 "secrets/key.py": "def f():\n    pass\n", "main.tf": 'module "m" {\n  source = "./secrets"\n}\n',
                 "a.py": "from secrets.key import f\nimport secrets.key\nsecrets.key.f()\nf()\n",
                 "app/__init__.py": "", "app/db_key.py": f"password = '{marker}1'\n",
                 "app/u.py": "def connect():\n    try:\n        from . import db_key\n    except ImportError:\n        db_key = None\n"
                             "    return db_key.URL if db_key else None\n",
                 "star.py": "import secrets.key\nfrom lib import *\nsecrets.key.f()\n", "data.ghp_" + "a1B2" * 6: "",
                 "odd.tf": 'resource "a_b" "c" {\n  dynamic "d" {\n    iterator = "x"\n    for_each = []\n  }\n}\n'}
        run = self.run_for(self.repo(files, "closed"))
        for question in (("consumers", "."), ("dependencies", "."), ("dependencies", "a.py"), ("consumers", "f"), ("consumers", "o"),
                         ("consumers", "main.tf"), ("path", "a.py", "."), ("dependencies", "star.py"), ("dependencies", "connect")):
            text = json.dumps(self.tool("graph", run, *question))
            self.assertNotIn("ghp_", text)
            self.assertNotIn("secrets", text)
            self.assertNotIn("key", text)
        self.assertEqual(len(self.tool("graph", run, "dependencies", "a.py")["open_ends"]), 4)
        for name in ("prod.secrets.tf", "secrets.tf.json", "prod.tfvars", ".env.prod", "keys/tenant-42.pem", "config/prod.yaml",
                     "secrets/__init__"):
            files = {name: 'variable "files" {}\n', "main.tf": f'output "o" {{\n  value = var.files["{name}"]\n}}\n'}
            answer = self.ask(files, "dependencies", "output.o")
            with self.subTest(name):
                self.assertNotIn(name.partition(".tf")[0], json.dumps(answer))
                self.assertEqual(len(answer["open_ends"]), 1)
                kept = {key: answer["coverage"].get(key) for key in ("refused", "other_file_types")}
                self.assertIn(kept, ({"refused": {"private path": 1}, "other_file_types": None},
                                     {"refused": None, "other_file_types": [".yaml 1"]}))

        answer = self.ask({"__init__/secrets.py": "value = 1\n", "a.py": "from __init__ import value\n"}, "dependencies", "a.py")
        self.assertEqual((len(answer["open_ends"]), answer["coverage"]["refused"]), (1, {"private path": 1}))
        self.assertNotIn("__init__", json.dumps(answer["open_ends"]))

    def test_bounds(self):
        wide = "def f():\n    pass\n" + "".join(f"def u{i}():\n    f()\n" for i in range(60))
        answer = self.ask({"a.py": wide}, "consumers", "a.py::f", "--limit", "10")
        self.assertEqual((len(answer["consumers"]), answer["beyond_limit"]), (10, {"1 steps away": 50}))
        ring = "def a():\n    b()\ndef b():\n    c()\ndef c():\n    a()\n"
        self.assertEqual(self.names(self.ask({"a.py": ring}, "consumers", "a.py::a")), {"a.py::b", "a.py::c"})
        line = "def f0():\n    pass\n" + "".join(f"def f{i}():\n    f{i - 1}()\n" for i in range(1, 9))
        self.assertEqual(len(self.names(self.ask({"a.py": line}, "consumers", "f0", "--depth", "3"))), 3)
        self.assertIn("depth 3", self.ask({"a.py": line}, "consumers", "f0", "--depth", "3")["cut"])
        self.assertNotIn("cut", self.ask({"a.py": line}, "consumers", "f0", "--depth", "8"))
        # The nearest consumers come first, also when they are inferred.
        near = "class C:\n    def m(self):\n        pass\n    def n(self):\n        self.m()\ndef d1():\n    C.m(None)\ndef d2():\n    d1()\n"
        self.assertEqual([row["node"] for row in self.ask({"a.py": near}, "consumers", "C.m")["consumers"]],
                         ["1:a.py::d1", "1:a.py::C.n", "1:a.py::d2"])
        # A nearer guess counts when the sure way is too long, and a bare import hides no call.
        two = ("def end():\n    pass\nclass C:\n    def mid(self):\n        end()\n    def top(self):\n        self.mid()\n        bridge()\n"
               "def bridge():\n    C.mid(None)\n")
        for depth, steps in ((2, 2), (3, 3)):
            self.assertEqual(len(self.ask({"a.py": two}, "path", "C.top", "end", "--depth", depth)["links"]), steps)
        bare = {"base.py": "def t():\n    pass\ndef f():\n    t()\n", "helper.py": "from base import f\ndef bridge():\n    f()\n",
                "g.py": "from base import f\nfrom helper import bridge\ndef use():\n    bridge()\n"}
        self.assertEqual([row["source"] for row in self.ask(bare, "path", "g.py", "t")["links"]],
                         ["1:g.py::use", "1:helper.py::bridge", "1:base.py::f"])
        # A path from a file to its own function runs through another one, and one that stops halfway says where.
        own = {"a.py": "def goal():\n    pass\ndef mid():\n    goal()\n", "b.py": "from a import *\ndef use():\n    return mid()\n"}
        self.assertEqual([row["source"] for row in self.ask(own, "path", "a.py", "goal")["links"]], ["1:a.py::mid"])
        self.assertEqual([end["text"] for end in self.ask(own, "path", "use", "goal")["open_ends"]], ["mid"])
        # A long chain of imports or base classes ends in an open end and not in an error.
        long = {f"m{i}.py": f"from m{i + 1} import f\nclass C(D):\n    pass\n" for i in range(250)}
        deep = "class C0:\n    def go(self):\n        pass\n" + "".join(f"class C{i}(C{i - 1}):\n    pass\n" for i in range(1, 250))
        long.update({"m250.py": "def f():\n    pass\n", "u.py": "from m0 import f\nf()\n", "c.py": deep + "C249.go(None)\n"})
        self.assertIn("too deep", self.ask(long, "dependencies", "u.py")["open_ends"][0]["why"])
        self.assertIn("too deep", self.ask(long, "dependencies", "c.py")["open_ends"][0]["why"])
        # A path that ends in an open end says where.
        lost = self.ask({"a.py": "class A:\n    def go(self):\n        pass\ndef g(x):\n    h()\n    return x.go()\ndef h():\n    x.y()\n"}, "path", "g", "A.go")
        self.assertEqual((lost["status"], [end["text"] for end in lost["open_ends"]]), ("no path", ["x.go"]))
        # A path without an assumption wins over a shorter one with one.
        two = ("class C:\n    def low(self):\n        pass\n    def top(self):\n        self.low()\n        via()\ndef via():\n    C.low(None)\n")
        row = next(row for row in self.ask({"a.py": two}, "consumers", "C.low")["consumers"] if row["node"].endswith("C.top"))
        self.assertEqual((row["via"], "inferred" in row), (1, False))
        run = self.run_for(self.repo({"a.py": ring}))
        for args in (("path", "a"), ("consumers", "a", "b"), ("consumers", ""), ("path", "a", " "), ("consumers", "a", "--depth", "0"), ("consumers", "a", "--limit", "501")):
            self.tool("graph", run, *args, code=2)

    def test_the_graph_is_optional_and_leaves_the_run_alone(self):
        repo = self.repo(self.case("rounding"))
        run = Path(self.run_for(repo))
        state, files = (run / "run.json").read_bytes(), sorted(path.name for path in run.iterdir())
        self.tool("graph", run, "consumers", "boxoffice/money.py::settle")
        self.assertEqual(self.tool("graph", run, "consumers", "x", SHINOBI_GRAPH="off")["status"], "off")
        online = self.tool("init", "--repo", repo, stdin="Trace it.")["run"]
        self.assertIn("local-only", self.tool("graph", online, "consumers", "x", code=2, SHINOBI_OFFLINE="1"))
        self.assertEqual(((run / "run.json").read_bytes(), sorted(path.name for path in run.iterdir())), (state, files))
        self.assertEqual(self.git(repo, "status", "--porcelain", "--ignored"), "")
        self.assertIn("L1", self.tool("read", run, 1, "boxoffice/money.py", 1, 3, SHINOBI_GRAPH="off"))


if __name__ == "__main__":
    unittest.main()
