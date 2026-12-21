"""A read-only view of code paths for people: where a request enters, what each step uses, who uses it and which tests
reach it. It asks the graph of `shinobi.py graph`, writes nothing and runs no code of the repositories it reads.

    python3 explore.py [--repo ROOT ...] entries [TEXT]
    python3 explore.py [--repo ROOT ...] outline NODE [--back] [--depth N] [--limit N]
    python3 explore.py [--repo ROOT ...] serve [--port N]

Research never loads this file: the researcher asks `shinobi.py graph`, which knows nothing of it."""
import argparse
import ast
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import parse_qs, urlsplit
import warnings

from graph import Snapshot, crossed, named, node_id, place, walk
from sources import git, repository

HERE = Path(__file__).resolve().parent
ASSETS = {"": ("view.html", "text/html"), "view.js": ("view.js", "text/javascript"), "view.css": ("view.css", "text/css")}
CALLBACKS = {"func", "handler", "callback", "command", "cmd", "action"}  # `set_defaults` keywords that name a handler.
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; "
       "form-action 'none'; frame-ancestors 'none'")
# What a link says, from the user to what it uses.
VERBS = {"calls": "calls", "constructs": "creates an object and runs", "references": "refers to", "assigns": "sets",
         "imports": "imports", "uses_module": "calls the module", "depends_on": "waits for", "reads_output": "reads",
         "sets_input": "sets the input", "value_from": "takes its value from", "takes_default": "takes the default of"}
LEGEND = ("A link names the lines where the source uses something. Direct: the source leaves one choice. "
          "Inferred: the link rests on the assumption shown. \"Refers to\" is a use other than a plain call: "
          "the code may pass it on, store it or call what it returns. A link does not prove what runs: read the lines.")
TESTS = ("Tests with a static path to a step: the graph cannot tell which branch a test takes, "
         "so a path does not prove that the test runs the step.")
MENTIONS = "Text mentions in tests: a name or a command in the text of a test. Not a link."
# Calls whose meaning the standard library fixes. A method on an object of unknown type counts only as inferred.
READS = {"open": "opens a file", "input": "reads the terminal", "json.load": "reads JSON from a file",
         "tomllib.load": "reads TOML from a file", "csv.reader": "reads CSV", "csv.DictReader": "reads CSV",
         "pickle.load": "reads a pickle", "os.getenv": "reads an environment variable",
         "os.environ.get": "reads an environment variable", "sys.stdin.read": "reads standard input",
         "sys.stdin.readline": "reads standard input"}
WRITES = {"print": "prints", "sys.stdout.write": "writes to standard output", "sys.stderr.write": "writes to standard error",
          "json.dump": "writes JSON to a file", "pickle.dump": "writes a pickle", "csv.writer": "writes CSV"}
METHODS = {"read_text": ("reads", "reads a file"), "read_bytes": ("reads", "reads a file"),
           "write_text": ("writes", "writes a file"), "write_bytes": ("writes", "writes a file")}
SHOWN = 20


def now():
    return datetime.now(timezone.utc)


def chain(node):
    names = []
    while isinstance(node, ast.Attribute):
        names.append(node.attr)
        node = node.value
    return [node.id, *reversed(names)] if isinstance(node, ast.Name) else None


def own(body):
    """The nodes of a body that run in its own scope: nested functions and classes are steps of their own."""
    stack = list(body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        yield node
        stack += ast.iter_child_nodes(node)


def bound(body):
    """Names that a body binds itself, so that `open` there is not the built-in one."""
    names = set()
    for node in own(body):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            names.add(node.id)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names |= {alias.asname or alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.arguments):
            names |= {arg.arg for arg in ast.walk(node) if isinstance(arg, ast.arg)}
    names |= {node.name for node in body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    return names


def imported(tree):
    """What each name of the module means when an import binds it: `j` -> `json`, `load` -> `json.load`."""
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            for alias in node.names:
                found[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return found


def mode(call):
    """`reads`, `writes` or both for a call of `open`, and whether the mode is a literal."""
    given = call.args[1] if len(call.args) > 1 else next((kw.value for kw in call.keywords if kw.arg == "mode"), None)
    if given is None:
        return ["reads"], None
    if not isinstance(given, ast.Constant) or not isinstance(given.value, str):
        return ["reads", "writes"], "the mode is computed"
    roles = (["reads"] if "r" in given.value or "+" in given.value else []) + (["writes"] if set("wax+") & set(given.value) else [])
    return roles or ["reads"], None


class Python:
    """Roles, docstrings and commands of one Python file, from its text alone."""

    def __init__(self, view, repo, path, text):
        self.view, self.repo, self.path = view, repo, path
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
        self.imports = imported(tree)
        file = node_id(repo, path)
        self.doc(file, tree)
        if posixpath_name(path) == "__main__.py":
            self.role(file, "entry", f"runs with `python -m {posixpath_parent(path).replace('/', '.')}`", 1)
        self.scope(file, tree.body, "", set())

    def at(self, line):
        return place((self.repo, self.path, line, line))

    def role(self, node, kind, why, line, inferred=None):
        if node in self.view.nodes:
            row = {"role": kind, "why": why, "at": self.at(line)}
            self.view.roles[node].append({**row, "inferred": inferred} if inferred else row)

    def doc(self, node, tree):
        first = next((line.strip() for line in (ast.get_docstring(tree) or "").splitlines() if line.strip()), None)
        if first and node in self.view.nodes:
            self.view.docs[node] = first[:240]

    def scope(self, node, body, prefix, outer, args=None):
        names = outer | bound(body) | {arg.arg for arg in (ast.walk(args) if args else ()) if isinstance(arg, ast.arg)}
        parsers = defaultdict(list)  # Each binding of a name in this scope: its line, and NAME when it is `add_parser("NAME")`.
        plain = {}
        for item in own(body):
            if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
                plain[id(item.targets[0])] = self.command(item.value)
        for item in own(body):
            if isinstance(item, ast.Name) and not isinstance(item.ctx, ast.Load):
                parsers[item.id].append((item.lineno, plain.get(id(item))))
        for item in own(body):
            if isinstance(item, ast.Call):
                self.call(node, item, names, parsers)
            if isinstance(item, ast.If) and not prefix and self.main_block(item.test):
                self.role(node, "entry", "runs when Python starts this file as a script", item.lineno)
                self.started(node, item.body)
        for item in body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                inner = node_id(self.repo, self.path, prefix + item.name)
                self.doc(inner, item)
                if not prefix and item.name == "main" and not isinstance(item, ast.ClassDef):
                    self.role(inner, "entry", "a function named main", item.lineno, "by its name only")
                if isinstance(item, ast.ClassDef):
                    self.scope(inner, item.body, prefix + item.name + ".", names)
                else:
                    self.scope(inner, item.body, prefix + item.name + ".", names, item.args)

    @staticmethod
    def main_block(test):
        if not isinstance(test, ast.Compare) or len(test.comparators) != 1 or not isinstance(test.ops[0], ast.Eq):
            return False
        sides = [test.left, test.comparators[0]]
        return any(isinstance(side, ast.Name) and side.id == "__name__" for side in sides) and \
            any(isinstance(side, ast.Constant) and side.value == "__main__" for side in sides)

    @staticmethod
    def command(value):
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr == "add_parser" \
                and value.args and isinstance(value.args[0], ast.Constant) and isinstance(value.args[0].value, str):
            return value.args[0].value
        return None

    def started(self, node, body):
        """What the `__main__` block of a file calls, outside its `else`."""
        lines = range(body[0].lineno, body[-1].end_lineno + 1)
        for (there, kind, *_), group in self.view.edges[False][node].items():
            if kind == "calls" and any(link.sites[0][1] == self.path and link.sites[0][2] in lines for link in group):
                self.role(there, "entry", f"called when Python starts {posixpath_name(self.path)} as a script", group[0].sites[0][2])

    def call(self, node, call, names, parsers):
        if isinstance(call.func, ast.Attribute) and call.func.attr == "set_defaults":
            self.registered(node, call, self.parser_of(call.func.value, call.lineno, parsers))
            return
        parts = chain(call.func)
        if parts:
            head = parts[0]
            meant = self.imports.get(head) if head in names else head  # A name bound otherwise means no library.
            full = ".".join([meant, *parts[1:]]) if meant else None
            if full == "open":
                roles, inferred = mode(call)
                for kind in roles:
                    self.role(node, kind, "opens a file to read" if kind == "reads" else "opens a file to write", call.lineno, inferred)
            elif full in READS:
                self.role(node, "reads", f"{READS[full]} (`{full}`)", call.lineno)
            elif full in WRITES:
                self.role(node, "writes", f"{WRITES[full]} (`{full}`)", call.lineno)
            elif len(parts) > 1 and parts[-1] in METHODS:
                kind, why = METHODS[parts[-1]]
                self.role(node, kind, f"{why} (`.{parts[-1]}`)", call.lineno, "by the method name only")
        elif isinstance(call.func, ast.Attribute) and call.func.attr in METHODS:
            kind, why = METHODS[call.func.attr]
            self.role(node, kind, f"{why} (`.{call.func.attr}`)", call.lineno, "by the method name only")

    def parser_of(self, value, line, parsers):
        """The command of the parser in `value.set_defaults(...)`: `add_parser("NAME")` itself, or the last binding of
        the name before the line. None when that binding is something else or shares its line with another one."""
        if isinstance(value, ast.Call):
            return self.command(value)
        before = sorted((row for row in parsers.get(value.id, ()) if row[0] < line), key=lambda row: row[0]) \
            if isinstance(value, ast.Name) else []
        latest = [command for at, command in before if at == before[-1][0]] if before else []
        return latest[0] if len(latest) == 1 else None

    def registered(self, node, call, command):
        """`parser.set_defaults(func=handler)`: the handler runs when the command line asks for it."""
        lines = range(call.lineno, call.end_lineno + 1)
        for keyword in call.keywords:
            name = chain(keyword.value)
            if not name or keyword.arg not in CALLBACKS:
                continue
            for (there, kind, *_), group in self.view.edges[False][node].items():
                if kind == "references" and there.rpartition("::")[2].rpartition(".")[2] == name[-1] and \
                        any(link.sites[0][1] == self.path and link.sites[0][2] in lines for link in group):
                    why = f"handles the `{command}` command" if command else "the default handler of a command line"
                    self.role(there, "entry", f"{why} (`set_defaults({keyword.arg}=...)`)", call.lineno)
                    if command:
                        self.view.commands[there].add(command)


def posixpath_name(path):
    return path.rpartition("/")[2]


def posixpath_parent(path):
    return path.rpartition("/")[0] or "."


class View:
    """One reading of the repositories, and the answers that the outline and the page give from it."""

    def __init__(self, repos):
        self.repos = repos
        self.read()

    def read(self):
        self.reading = None  # Which reading an answer comes from. None until this one is complete.
        for _ in range(2):
            snapshot = Snapshot(self.repos)
            nodes, links, open_ends = snapshot.links()
            if not snapshot.moved():
                break
        else:
            raise ValueError("The repositories changed while they were read. Ask again when they are still.")
        self.snapshot, self.nodes, self.links, self.read_at = snapshot, nodes, links, now()
        self.edges = {False: defaultdict(dict), True: defaultdict(dict)}
        for link in links:
            for back in (False, True):
                here, there = (link.target, link.source) if back else (link.source, link.target)
                self.edges[back][here].setdefault((there, link.kind, link.call, link.assumption, link.last), []).append(link)
        self.ends = defaultdict(list)
        for item in open_ends:
            self.ends[item.source].append(item)
        self.texts = {(repo, path): text for files in snapshot.files.values() for (repo, path), text in files.items()}
        self.lines = {}
        for cache in ("spans", "holds"):
            if hasattr(self, cache):
                delattr(self, cache)
        self.roles, self.docs, self.commands = defaultdict(list), {}, defaultdict(set)
        for (repo, path), text in snapshot.files[".py"].items():
            try:
                Python(self, repo, path, text)
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                pass  # The graph lists it under `not_parsed`.
        self.terraform()
        for rows in self.roles.values():
            rows.sort(key=lambda row: self.spot(row["at"])["start"] if row.get("at") else 0)
        self.coverage = snapshot.coverage(open_ends)
        self.changed = self.differ()
        self.reading = secrets.token_hex(8)

    def terraform(self):
        called = {link.target for link in self.links if link.kind == "uses_module"}
        folders = {node_id(repo, posixpath_parent(path)) for repo, path in self.snapshot.files[".tf"]}
        for node, item in self.nodes.items():
            folder, _, name = node.partition("::")
            if folder not in folders:
                continue
            line = item.spans[0][1] if item.spans else 1
            row = {"at": place((int(folder.partition(":")[0]), item.spans[0][0], line, line))} if item.spans else {}
            if not name and node not in called:
                self.roles[node].append({"role": "entry", "why": "a root module: no module call in these repositories uses it"})
            elif name.startswith("data."):
                self.roles[node].append({"role": "reads", "why": "a data source: it reads from outside the configuration", **row})
            elif name.startswith("output."):
                self.roles[node].append({"role": "writes", "why": "an output: a result of the module", **row})

    def differ(self):
        """How many files that the view read differ from each repository's HEAD. `ls-tree` runs no helper of the project."""
        counts = {}
        for number, repo in enumerate(self.repos, 1):
            head = self.snapshot.heads[number]
            committed = {}
            if head:
                for row in git(Path(repo["root"]), "ls-tree", "-r", "-z", head).split(b"\0"):
                    if b"\t" in row:
                        meta, name = row.split(b"\t", 1)
                        committed[os.fsdecode(name)] = meta.split()[-1].decode()
            if any(len(blob) != 40 for blob in committed.values()):
                counts[number] = None  # Not SHA-1 object ids: no comparison.
                continue
            count = 0
            for (owner, path), text in self.texts.items():
                if owner == number:
                    raw = text.encode("utf-8")
                    blob = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
                    count += committed.get(path) != blob
            counts[number] = count
        return counts

    # What every answer shares.

    def label(self, node):
        return node.partition(":")[2] if len(self.repos) == 1 else node

    def site(self, site):
        repo, path, start, end = site
        shown = place(site)
        return {"place": shown.partition(":")[2] if len(self.repos) == 1 else shown, "file": node_id(repo, path),
                "start": start, "end": end}

    def spot(self, text):
        repo, _, rest = text.partition(":")
        path, _, lines = rest.rpartition(":")
        start, _, end = lines.partition("-")
        return self.site((int(repo), path, int(start), int(end or start)))

    def revision(self):
        rows = []
        for number, repo in enumerate(self.repos, 1):
            head = self.snapshot.heads[number]
            rows.append({"repo": number, "name": Path(repo["root"]).name, "head": head or None, "differ": self.changed[number]})
        return rows

    def gaps(self):
        """What the view does not speak for, as sentences."""
        found, rows = self.coverage, []
        if found.get("refused"):
            rows.append("Files refused by the rules for private files: " +
                        ", ".join(f"{count} ({why})" for why, count in sorted(found["refused"].items())))
        if found.get("untracked_files"):
            rows.append(f"Files that Git does not track: {found['untracked_files']}, never read")
        if found.get("other_file_types"):
            rows.append("Other kinds of file, not read: " + ", ".join(found["other_file_types"]))
        for key, text in (("unsupported", "Eligible files that no reader parses"), ("not_parsed", "Files that could not be parsed")):
            if found.get(key):
                rows.append(f"{text}: " + ", ".join(self.label(item) for item in found[key]))
        if found.get("run_time_names"):
            rows.append(f"Names that only a run knows: {len(found['run_time_names'])}")
        if found.get("not_shown"):
            rows.append("Rows not shown: " + ", ".join(f"{key} {count}" for key, count in found["not_shown"].items()))
        return rows

    def current(self):
        return not self.snapshot.moved()

    # Steps.

    def find(self, text, limit=50):
        text = text.strip().lower()
        if not text:
            return self.entries()
        rows = []
        for node in self.nodes:
            shown = self.label(node).lower()
            if text in shown:
                name = shown.rpartition("::")[2].rpartition(".")[2]
                rows.append(((name != text, not name.startswith(text), len(shown), shown), node))
        return [self.row(node) for _, node in sorted(rows)[:limit]]

    def entries(self):
        rows = [node for node, roles in self.roles.items() if any(role["role"] == "entry" for role in roles)
                and node in self.nodes and not self.nodes[node].test]
        return [self.row(node) for node in sorted(rows, key=lambda node: (not self.commands.get(node), self.label(node)))]

    def row(self, node):
        found = {"node": node, "label": self.label(node), "roles": self.roles.get(node, [])}
        if self.nodes[node].test:
            found["test"] = True
        return found

    def resolve(self, text):
        found = named(self.nodes, text)
        if len(found) != 1:
            shown = ", ".join(self.label(node) for node in found[:SHOWN])
            raise ValueError(f"{text} names {len(found)} definitions: {shown}" if found else
                             f"No definition is called {text}. Write path::name, a path or a name.")
        return found[0]

    def sentence(self, source, kind, target):
        return f"{self.label(source)} {VERBS.get(kind, kind.replace('_', ' '))} {self.label(target)}"

    def onward(self, node, stack, back):
        rows = []
        for (there, kind, call, assumption, last), group in self.edges[back][node].items():
            after = crossed(stack, group[0], back)
            if after is None:
                continue
            source, target = (there, node) if back else (node, there)
            others = [place(link.sites[0]) for link in group[1:]]
            row = {"node": there, "label": self.label(there), "kind": kind, "says": self.sentence(source, kind, target),
                   "at": [self.site(site) for site in group[0].sites], "stack": list(after)}
            if others:
                row["also"] = [self.spot(text) for text in others[:3]]
                row["more"] = max(0, len(others) - 3)
            if assumption:
                row["inferred"] = assumption
            if last:
                row["last"] = True
            if call:
                row["call"] = self.label(call)
            if self.nodes.get(there) and self.nodes[there].test:
                row["test"] = True
            rows.append(((bool(assumption), bool(last), *group[0].sites[0][:3], kind), row))
        # One row for each step that follows: the most certain link to it, then the first in the source.
        best = {}
        for key, row in sorted(rows, key=lambda pair: pair[0]):
            first = best.setdefault((row["node"], tuple(row["stack"])), (key, row))[1]
            if first is not row:
                first.setdefault("other_links", []).append({"says": row["says"], "at": row["at"][:1], **({"inferred": row["inferred"]} if row.get("inferred") else {})})
        return [row for _, row in sorted(best.values(), key=lambda pair: (pair[0][2:5], pair[1]["label"]))]

    def children(self, node, stack=()):
        """The definitions directly inside a file, class, Terraform module or module call, in source order."""
        rows = []
        for there in self.held().get(node, ()):
            places = self.step_places(there)
            rows.append({"node": there, "label": self.label(there), "kind": "contains", "says": f"{self.label(node)} contains {self.label(there)}",
                         "at": places[:1], "stack": list(stack), "roles": self.roles.get(there, []),
                         **({"test": True} if self.nodes[there].test else {})})
        return rows

    def held(self):
        if not hasattr(self, "holds"):
            self.holds = defaultdict(list)
            for node, item in self.nodes.items():
                if item.inside:
                    self.holds[item.inside].append(node)
            for nodes in self.holds.values():
                nodes.sort(key=lambda node: (self.nodes[node].spans[:1], node))
        return self.holds

    def loose(self, node):
        """The open ends of a step: unresolved calls first."""
        rows = []
        for item in self.ends.get(node, []):
            repo, path, line, _ = item.site
            text = self.snapshot.spoken(item.text)
            lines = self.source_lines(repo, path)
            called = text == item.text and 0 < line <= len(lines) and f"{item.text}(" in lines[line - 1]
            rows.append({"at": self.site(item.site), "text": text, "why": item.why, "call": called})
        return sorted(rows, key=lambda row: (not row["call"], row["at"]["start"]))

    def step_places(self, node):
        return [self.site((int(node.partition(":")[0]), *span)) for span in self.nodes[node].spans]

    def source_lines(self, repo, path):
        if (repo, path) not in self.lines:
            self.lines[repo, path] = self.texts[repo, path].splitlines()
        return self.lines[repo, path]

    def step(self, node, stack=(), last=False):
        within, queue = [node], [node]
        for there in queue:  # A file, a class or a module stands for everything in it.
            queue += self.held().get(there, [])
            within += self.held().get(there, [])
        tests = self.tests([(there, tuple(stack)) for there in dict.fromkeys(within)])
        found = {**self.row(node), "defined": self.step_places(node), "says": self.docs.get(node),
                 "open_ends": self.loose(node), "tests": tests, "contains": self.children(node, tuple(stack))[:200],
                 "contains_not_shown": max(0, len(self.held().get(node, ())) - 200),
                 "mentions": self.mentions(node, {row["node"] for row in tests["rows"]})}
        if last:
            found["stops"] = ("The link to this step only names it, so a change goes no further through it. "
                              "Start from here to follow it on its own.")
            found["uses"], found["used_by"] = [], []
        else:
            found["uses"], found["used_by"] = self.onward(node, tuple(stack), False), self.onward(node, tuple(stack), True)
        return found

    def tests(self, starts, depth=8):
        """Tests with a static path to one of the starts, the nearest first, with the steps of the path. A start is a
        node and the module calls that it is inside of, so that a test of another call does not count."""
        starts = set(starts)
        found, cut = walk(self.links, sorted(starts), True, depth)
        rows, seen = [], set()
        for here in found:
            if here.node in seen or (here.node, here.stack) in starts or not (self.nodes.get(here.node) and self.nodes[here.node].test):
                continue
            seen.add(here.node)
            path, step = [], here
            while step.via is not None:
                link = step.links[0]
                path.append({"says": self.sentence(link.source, link.kind, link.target), "at": self.site(link.sites[0])})
                step = step.via
            row = {"node": here.node, "label": self.label(here.node), "reaches": step.node, "reaches_label": self.label(step.node),
                   "reaches_stack": list(step.stack), "path": path}
            if here.guesses:
                row["inferred"] = "a step of the path is inferred"
            rows.append(row)
        holders = {self.nodes[row["node"]].inside for row in rows}
        rows = [row for row in rows if row["node"] not in holders]
        return {"rows": rows[:SHOWN], "not_shown": max(0, len(rows) - SHOWN),
                **({"cut": f"The search went {depth} links back: a test further away is not listed." if "lead further" in cut else
                    "The graph is larger than one search follows: some tests may be missing."} if cut else {})}

    def mentions(self, node, skip=None):
        """Lines of test files that name the step or its command in text, outside the tests with a static path."""
        if not node.partition("::")[0].endswith(".py"):
            return {"rows": [], "not_shown": 0}
        if "::" in node:
            name = node.rpartition("::")[2].rpartition(".")[2]
            words = [re.compile(rf"(?<![\w]){re.escape(name)}(?![\w])")] if len(name) > 2 else []
        else:  # A module: by its dotted name, as `python -m` gets it, or by its path. Its stem alone is too common.
            path = node.partition(":")[2]
            dotted = re.sub(r"(/__init__|/__main__)?\.py$", "", path).replace("/", ".")
            words = [re.compile(rf"(?<![\w./]){re.escape(text)}(?![\w/])") for text in {path, dotted} if "." in text.strip(".")]
        words += [re.compile(rf"(['\"]){re.escape(command)}\1") for command in sorted(self.commands.get(node, ()))]
        statics = {row["node"] for row in self.tests([node])["rows"]} if skip is None else skip
        held = {test.partition("::")[0] for test in statics}  # Their imports are no news.
        rows = []
        for (repo, path) in sorted(self.snapshot.files[".py"]):
            file = node_id(repo, path)
            if not words or file not in self.nodes or not self.nodes[file].test:
                continue
            for number, line in enumerate(self.source_lines(repo, path), 1):
                if any(word.search(line) for word in words):
                    owner = self.holder(repo, path, number)
                    if owner not in statics and self.nodes[owner].inside not in statics and not (owner == file and file in held):
                        rows.append({"at": self.site((repo, path, number, number)), "in": self.label(owner),
                                     "text": line.strip()[:160]})
        return {"rows": rows[:SHOWN], "not_shown": max(0, len(rows) - SHOWN)}

    def holder(self, repo, path, line):
        """The innermost definition that holds a line of a file."""
        if not hasattr(self, "spans"):
            self.spans = defaultdict(list)
            for node, item in self.nodes.items():
                for where, start, end in item.spans:
                    if "::" in node:
                        self.spans[int(node.partition(":")[0]), where].append((end - start, start, end, node))
            for rows in self.spans.values():
                rows.sort()
        return next((node for _, start, end, node in self.spans[repo, path] if start <= line <= end), node_id(repo, path))

    def source(self, file, start, end):
        repo, _, path = file.partition(":")
        key = (int(repo), path) if repo.isdigit() else None
        if key not in self.texts:
            raise KeyError("The view did not read this file.")
        lines = self.source_lines(*key)
        start, end = max(1, start), min(len(lines), end)
        if start > end:
            raise KeyError("The file has no such lines.")
        end = min(end, start + 199)
        return {"file": file, "label": self.label(file), "start": start, "end": end,
                "lines": [[number, lines[number - 1]] for number in range(start, end + 1)]}

    def info(self):
        return {"reading": self.reading, "repos": self.revision(), "read_at": self.read_at.isoformat(timespec="seconds"), "gaps": self.gaps(),
                "legend": LEGEND, "tests_note": TESTS, "mentions_note": MENTIONS, "entries": self.entries()}


class Outline:
    """A code path as indented text: no picture needed."""

    def __init__(self, view, node, back=False, depth=6, limit=40):
        self.view, self.back, self.depth, self.limit = view, back, depth, limit
        self.numbers, self.seen, self.count, self.out, self.cut, self.deeper = {}, {}, 0, [], 0, 0
        self.start = view.resolve(node)

    def text(self):
        view = self.view
        title = "who uses" if self.back else "what it uses"
        out = [f"Code path from {view.label(self.start)}: {title}, step by step", f"Read {view.read_at:%Y-%m-%d %H:%M:%S} UTC."]
        for row in view.revision():
            state = f"at commit {row['head'][:12]}" if row["head"] else "with no commit"
            differ = f"; {row['differ']} of the files read differ from it" if row["differ"] else ""
            out.append(f"Repository {row['repo']} {row['name']} {state}{differ}.")
        out += [f"Not covered: {gap}." for gap in view.gaps()]
        out += ["", LEGEND, ""]
        self.out = out
        self.visit(self.start, (), {}, 0, None, False)
        if self.cut:
            out.append(f"{self.cut} more steps are not shown. Raise --limit or start from one of the steps.")
        if self.deeper:
            out.append(f"{self.deeper} steps at depth {self.depth} lead further. Raise --depth or start from one of them.")
        keys = list(self.numbers)
        starts = list(dict.fromkeys(node for node, _ in keys))
        tests = view.tests(keys)
        out += ["", TESTS]
        steps = [key for key in keys if view.nodes[key[0]].test]
        for key in steps:
            out.append(f"- {view.label(key[0])} is step {self.numbers[key]} of this path")
        steps = [node for node, _ in steps]
        for row in tests["rows"]:
            reach = f"step {self.numbers[row['reaches'], tuple(row['reaches_stack'])]}, {row['reaches_label']}"
            out.append(f"- {row['label']} reaches {reach}" + (f" (inferred: {row['inferred']})" if row.get("inferred") else ""))
            for link in row["path"]:
                out.append(f"    {link['says']} · {link['at']['place']}")
        if not tests["rows"] and not steps:
            out.append("- none found")
        if tests["not_shown"]:
            out.append(f"- {tests['not_shown']} more")
        if tests.get("cut"):
            out.append(f"- {tests['cut']}")
        statics = {row["node"] for row in tests["rows"]} | set(steps)
        out += ["", MENTIONS]
        lines, more = {}, []
        for node in starts:
            if node == self.start or any(role["role"] == "entry" for role in view.roles.get(node, [])):
                found = view.mentions(node, statics)
                for row in found["rows"]:
                    lines.setdefault(row["at"]["place"], (row, []))[1].append(str(self.number(node)))
                if found["not_shown"]:
                    more.append(f"- {found['not_shown']} more for step {self.number(node)}")
        for row, steps in lines.values():
            out.append(f"- {row['at']['place']} in {row['in']}: {row['text']}  (for step{'s' * (len(steps) > 1)} {', '.join(steps)})")
        out += more or (["- none found"] if not lines else [])
        return "\n".join(out) + "\n"

    def number(self, node):
        return min(number for (there, _), number in self.numbers.items() if there == node)

    def visit(self, node, stack, ancestors, level, via, guessed):
        view, pad, key = self.view, "  " * level, (node, stack)
        last = bool(via and via.get("last"))
        if via is None:
            defined = ", ".join(site["place"] for site in view.step_places(node))
            line = view.label(node) + (f" · defined at {defined}" if defined else "")
        else:
            line = via["says"] + (" · " + ", ".join(site["place"] for site in via["at"]) if via["at"] else "")
            if via["kind"] != "contains":
                line += f" · inferred: {via['inferred']}" if via.get("inferred") else \
                    " · direct, after an inferred step" if guessed else " · direct"
            if via.get("call"):
                line += f" · inside the module call {via['call']}"
        if key in ancestors:
            self.out.append(f"{pad}↺ {line} · a cycle: back to step {ancestors[key]}")
            return
        before = self.seen.get(key)
        # A step that only named its target, or that the depth cut off, opens again when a path can take it further.
        if before and not (before["last"] and not last or level < before["level"] and before["deep"]):
            self.out.append(f"{pad}→ {line} · shown at step {before['number']}")
            return
        if self.count >= self.limit:
            self.cut += 1
            return
        self.count += 1
        number = self.numbers[key] = self.count
        self.seen[key] = record = {"number": number, "level": level, "last": last, "deep": False}
        self.out.append(f"{pad}{number}. {line}")
        if via is not None:
            defined = ", ".join(site["place"] for site in view.step_places(node))
            if defined and via["kind"] != "contains":
                self.out.append(f"{pad}   {view.label(node)} is defined at {defined}")
        for role in view.roles.get(node, []):
            name = {"entry": "Entry point", "reads": "Reads data", "writes": "Produces output"}[role["role"]]
            where = f" at {view.spot(role['at'])['place']}" if role.get("at") else ""
            self.out.append(f"{pad}   {name}: {role['why']}{where}" + (f" (inferred {role['inferred']})" if role.get("inferred") else ""))
        if view.nodes[node].test:
            self.out.append(f"{pad}   A test")
        if view.docs.get(node):
            self.out.append(f"{pad}   The code says: “{view.docs[node]}”")
        ends = view.loose(node)
        for row in ends[:3]:
            kind = "an unresolved call" if row["call"] else "an open end"
            self.out.append(f"{pad}   ? {kind} at {row['at']['place']}: {row['text']} ({row['why']})")
        if len(ends) > 3:
            self.out.append(f"{pad}   ? and {len(ends) - 3} more open ends")
        if last:
            self.out.append(f"{pad}   The link only names it: a change goes no further through it.")
            return
        onward = view.onward(node, stack, self.back)
        # The question stands for everything inside a file or class; a Terraform module links only through its contents.
        if level == 0 or not onward and not view.nodes[node].spans:
            onward += view.children(node, stack)
        if level >= self.depth:
            record["deep"] = bool(onward)
            self.deeper += bool(onward)
            return
        deeper = self.deeper
        for row in onward:
            self.visit(row["node"], tuple(row["stack"]), {**ancestors, key: number}, level + 1, row,
                       guessed or bool(via and via.get("inferred")))
        record["deep"] = self.deeper > deeper


def make_server(view, port=0):
    """A server on the loopback address that answers only requests with its token and its own Host header."""
    token = secrets.token_urlsafe(24)
    server = HTTPServer(("127.0.0.1", port), Handler)
    server.view, server.token = view, token
    server.hosts = {f"127.0.0.1:{server.server_address[1]}", f"localhost:{server.server_address[1]}"}
    server.assets = {name: ((HERE / file).read_bytes(), kind) for name, (file, kind) in ASSETS.items()}
    return server


class Handler(BaseHTTPRequestHandler):
    server_version = "shinobi-explore"
    sys_version = ""

    def log_message(self, *args):
        pass  # The request line holds the token.

    def do_GET(self):
        self.answer(False)

    def do_POST(self):
        self.answer(True)

    def send(self, status, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        for name, value in (("Content-Type", f"{kind}; charset=utf-8"), ("Content-Length", str(len(data))),
                            ("Content-Security-Policy", CSP), ("X-Content-Type-Options", "nosniff"),
                            ("Referrer-Policy", "no-referrer"), ("Cache-Control", "no-store"), ("X-Frame-Options", "DENY")):
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def answer(self, post):
        server, url = self.server, urlsplit(self.path)
        parts = url.path.split("/")
        if self.headers.get("Host") not in server.hosts or len(parts) < 3 or \
                not hmac.compare_digest(parts[1].encode(), server.token.encode()):
            return self.send(404, {"error": "not found"})
        rest, query = "/".join(parts[2:]), {key: values[0] for key, values in parse_qs(url.query).items()}
        view = server.view
        try:
            if not post and rest in server.assets:
                return self.send(200, *server.assets[rest])
            if post and rest == "api/refresh":
                # Another tab may have read the changed files already: then this page only needs that reading.
                if view.reading in (None, query.get("reading")) or not view.current():
                    view.read()
                return self.send(200, {**view.info(), "checked": now().isoformat(timespec="seconds")})
            if post or not rest.startswith("api/"):
                return self.send(404, {"error": "not found"})
            # A page that still shows an earlier reading is stale too, even when another tab has refreshed the view.
            if view.reading is None or rest != "api/info" and query.get("reading") != view.reading or not view.current():
                return self.send(409, {"stale": True, "error": "The files changed after the view read them. Refresh to read them again."})
            if rest == "api/info":
                body = view.info()
            elif rest == "api/find":
                body = {"rows": view.find(query.get("q", ""))}
            elif rest == "api/step":
                node = query.get("node", "")
                stack = json.loads(query.get("stack", "[]"))
                if node not in view.nodes or not isinstance(stack, list) or \
                        not all(isinstance(item, str) and item in view.nodes for item in stack):
                    return self.send(404, {"error": "The view knows no such step. Refresh or search again."})
                body = view.step(node, tuple(stack), query.get("last") == "1")
            elif rest == "api/source":
                body = view.source(query.get("file", ""), int(query.get("start", "1")), int(query.get("end", query.get("start", "1"))))
            else:
                return self.send(404, {"error": "not found"})
            return self.send(200, {**body, "checked": now().isoformat(timespec="seconds")})
        except KeyError as exc:
            return self.send(404, {"error": str(exc.args[0]) if exc.args else "not found"})
        except (OSError, ValueError) as exc:
            return self.send(400 if isinstance(exc, ValueError) else 500, {"error": str(exc)})


def toplevel():
    return Path(os.fsdecode(git(Path.cwd(), "rev-parse", "--show-toplevel")).rstrip("\n"))


def bounded(low, high):
    def check(text):
        value = int(text)
        if not low <= value <= high:
            raise argparse.ArgumentTypeError(f"choose {low} to {high}")
        return value
    return check


def parser():
    top = argparse.ArgumentParser(prog="explore.py", description="Read-only view of code paths, for people.")
    top.add_argument("--repo", action="append", default=[], help="a Git repository root; default: the current one")
    commands = top.add_subparsers(dest="command", required=True)
    entries = commands.add_parser("entries", help="list the entry points, or the definitions whose name holds TEXT")
    entries.add_argument("text", nargs="?", default="")
    outline = commands.add_parser("outline", help="print a code path as indented text")
    outline.add_argument("node", help="path::name, a path or a name")
    outline.add_argument("--back", action="store_true", help="follow who uses it instead of what it uses")
    outline.add_argument("--depth", type=bounded(1, 30), default=6)
    outline.add_argument("--limit", type=bounded(1, 500), default=40)
    serve = commands.add_parser("serve", help="serve the view on 127.0.0.1 until Ctrl-C")
    serve.add_argument("--port", type=bounded(0, 65535), default=0)
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        repos = [repository(root) for root in args.repo or [toplevel()]]
        if len({repo["root"] for repo in repos}) != len(repos):
            raise ValueError("Name each repository once")
        view = View(repos)
        if args.command == "entries":
            rows = view.find(args.text)
            for row in rows:
                roles = "; ".join(role["why"] for role in row["roles"] if role["role"] == "entry")
                print(row["label"] + (f" · {roles}" if roles else ""))
            if not rows:
                print("Nothing found.")
        elif args.command == "outline":
            sys.stdout.write(Outline(view, args.node, args.back, args.depth, args.limit).text())
        else:
            server = make_server(view, args.port)
            print(f"Open http://127.0.0.1:{server.server_address[1]}/{server.token}/ in a browser. "
                  "The address holds a key: share it with nobody. Stop with Ctrl-C.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    except (OSError, ValueError) as exc:
        print(f"explore: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
