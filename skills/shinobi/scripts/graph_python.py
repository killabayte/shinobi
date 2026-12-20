"""Python definitions, imports and uses by lexical scope. Parses source text and never imports it."""
import ast
import builtins
from collections import namedtuple
import posixpath
import re
import warnings

from graph import Link, Node, Open, node_id

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
ASSIGNMENTS = (ast.Assign, ast.AnnAssign, ast.AugAssign)
SIMPLE = (*FUNCTIONS, ast.ClassDef, *ASSIGNMENTS, ast.Import, ast.ImportFrom, ast.Expr)
PLAIN = (ast.Constant, ast.expr_context, ast.operator, ast.cmpop, ast.boolop, ast.unaryop)
TEST = re.compile(r"(^|/)(tests?|testing)/|(^|/)(test_[^/]*|conftest|[^/]*_test)\.py$")
SEVERAL = "the name is bound in more than one way"
UNKNOWN = "the receiver is not known"
SETS = "the function sets the name, and not all that it uses has to reach the value"
BLIND = "a base class that the graph cannot read may define the name"
DEEP = 80  # Names that one lookup follows through imports and base classes.
Import = namedtuple("Import", "module name level line")  # `name` is None when the statement binds the module itself.
Names = namedtuple("Names", "bound globals nonlocals stars lines")
Use = namedtuple("Use", "owner head rest kind line end guess")
Stop = namedtuple("Stop", "why maybe")  # Why a name leads nowhere, and what it may mean.


def both(*reasons):
    return "; ".join(dict.fromkeys(filter(None, reasons))) or None


UNREAD = Stop("the graph could not read the module", ())


class Scope:
    def __init__(self, parent, kind, owner, names, self_name=None, makes=False):
        self.parent, self.kind, self.owner, self.names = parent, kind, owner, names
        self.self_name, self.makes = self_name, makes  # `self` or `cls` of a method, and whether calling it makes an object.
        self.ready = {}  # In a class body: the names bound so far, and whether that is sure.

    def inner(self, name):
        """The full name of what this scope defines. A name that it declares global belongs to the module."""
        return name if self.kind == "module" or name in self.names.globals else f"{self.owner}.{name}"


def names_bound(nodes, scope_name):
    """Every name that a scope binds anywhere in its body: Python treats it as local from the first line on.

    Names that the body declares global or nonlocal come apart, with what the body binds to them."""
    bound, outer, stars, lines, stack = {}, {ast.Global: set(), ast.Nonlocal: set()}, [], {}, list(nodes)

    def add(name, what, line):
        bound.setdefault(name, []).append(what)
        lines.setdefault(name, set()).add(line)

    while stack:
        node = stack.pop()
        if isinstance(node, PLAIN):
            continue
        if isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            if not isinstance(node, ast.Lambda):
                add(node.name, ("def", scope_name(node.name)), node.lineno)
            stack += outside(node)
            continue
        if isinstance(node, ast.AnnAssign) and node.value is None:  # It binds nothing. `x: int` makes x local, `(x): int` not.
            if node.simple:
                bound.setdefault(node.target.id, []).append(("field", scope_name(node.target.id)))
            continue
        if isinstance(node, COMPREHENSIONS):
            stack += [part.target for part in ast.walk(node) if isinstance(part, ast.NamedExpr)]
            continue
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                add(alias.asname or top, ("import", Import(alias.name if alias.asname else top, None, 0, node.lineno)), node.lineno)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                spec = Import(node.module or "", alias.name, node.level, node.lineno)
                if alias.name == "*":
                    stars.append(spec)
                else:
                    add(alias.asname or alias.name, ("import", spec), node.lineno)
        elif type(node) in outer:
            outer[type(node)].update(node.names)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            add(node.id, ("value", scope_name(node.id)), node.lineno)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Del):  # It makes the name local and gives it nothing.
            bound.setdefault(node.id, []).append(("value", scope_name(node.id)))
        elif isinstance(node, ast.ExceptHandler) and node.name:
            add(node.name, ("value", scope_name(node.name)), node.lineno)
        elif type(node).__name__ in ("MatchAs", "MatchStar", "MatchMapping"):
            name = getattr(node, "name", None) or getattr(node, "rest", None)
            if name:
                add(name, ("value", scope_name(name)), node.lineno)
        stack += ast.iter_child_nodes(node)
    for name, what in bound.items():
        bound[name] = [each for each in what if each[0] != "field"] or what
    away = [{name: bound.get(name) for name in outer[kind]} for kind in (ast.Global, ast.Nonlocal)]
    return Names({name: what for name, what in bound.items() if name not in away[0] and name not in away[1]}, *away, stars, lines)


def outside(node):
    """The expressions of a function, class or lambda that run in the scope around it."""
    if isinstance(node, ast.ClassDef):
        return [*node.decorator_list, *node.bases, *node.keywords]
    args = node.args
    found = [*args.defaults, *filter(None, args.kw_defaults)]
    if not isinstance(node, ast.Lambda):
        found += [*node.decorator_list, *filter(None, [node.returns, *(arg.annotation for arg in ast.walk(args) if isinstance(arg, ast.arg))])]
    return found


def chain(node):
    """`a.b.c` as its names, or None for an expression that has no fixed name at its start."""
    names = []
    while isinstance(node, ast.Attribute):
        names.append(node.attr)
        node = node.value
    return [node.id, *reversed(names)] if isinstance(node, ast.Name) else None


def pairs(target, value):
    """(name, value, guess) for each name that an assignment binds, with the part of the value that it gets."""
    if isinstance(target, ast.Name):
        return [(target.id, value, None)]
    if not isinstance(target, (ast.Tuple, ast.List)):
        return []
    if isinstance(value, (ast.Tuple, ast.List)) and len(value.elts) == len(target.elts) and \
            not any(isinstance(part, ast.Starred) for part in (*value.elts, *target.elts)):
        return [row for one, other in zip(target.elts, value.elts) for row in pairs(one, other)]
    return [(part.id, value, "the value is unpacked into several names") for part in ast.walk(target)
            if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store)]


class Module:
    """What one file defines, imports and uses, before any name is followed into another file."""

    def __init__(self, text):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(text)
        self.spans, self.classes, self.bases, self.uses, self.open, self.imports = {}, {}, {}, [], [], []
        self.guess, self.nonlocals = None, re.search(r"\bnonlocal\b", text)
        self.names = names_bound(tree.body, lambda name: name)
        for spec in self.names.stars:
            self.open.append((None, ["*"], "from ... import *", "a star import hides which names it brings", spec.line))
        self.body(tree.body, Scope(None, "module", None, self.names))

    def span(self, name, node):
        first = min([node.lineno, *(part.lineno for part in getattr(node, "decorator_list", []))])
        self.spans.setdefault(name, []).append((first, node.end_lineno))

    def body(self, nodes, scope):
        for node in nodes:
            self.visit(node, scope, scope.owner)

    def lookup(self, scope, name):
        """The scope that binds a name, and how. The names of the module stay open until the files are joined."""
        direct = scope
        while scope.kind != "module" and name not in scope.names.globals:
            if name in scope.names.bound and scope.kind == "function":
                return scope, scope.names.bound[name]
            if name in scope.names.bound and scope is direct:
                if name not in scope.ready:
                    break  # A class body that has not bound the name yet, or only annotated it, looks in the module.
                return scope, scope.names.bound[name] + ([] if scope.ready[name] else [("maybe", name)])
            scope = scope.parent
        while scope.kind != "module":
            scope = scope.parent
        return scope, None

    def use(self, node, scope, owner, kind, names):
        where, bound = self.lookup(scope, names[0])
        rest, text, guess = names[1:], ".".join(names), self.guess
        if bound is None:
            head = ("module", names[0])
        elif len(set(bound)) > 1 and {what[0] for what in bound} != {"value"}:
            return self.unknown(owner, names, text, SEVERAL, node)
        elif bound[0][0] in ("value", "field") and where.kind == "function":
            if where.self_name == names[0] and rest:
                head, rest = ("self", where.parent.owner, rest[0]), rest[1:]
            elif where.self_name == names[0] and where.makes and kind == "calls":
                head, guess = ("def", where.parent.owner), "`cls` may be a subclass"
            else:
                return self.unknown(owner, rest, text, UNKNOWN, node) if rest else None
        else:
            head = bound[0]
        self.uses.append(Use(owner, head, rest, kind, node.lineno, node.end_lineno, guess))

    def unknown(self, owner, names, text, why, node):
        self.open.append((owner, names, text, why, node.lineno))

    def visit(self, node, scope, owner):
        if isinstance(node, FUNCTIONS):
            return self.function(node, scope)
        if isinstance(node, ast.ClassDef):
            return self.class_body(node, scope)
        if isinstance(node, ast.Lambda):
            for part in outside(node):
                self.visit(part, scope, owner)
            names = self.arguments(node.args, names_bound([node.body], lambda name: name))
            return self.visit(node.body, Scope(scope, "function", scope.owner, names), owner)
        if isinstance(node, COMPREHENSIONS):
            return self.comprehension(node, scope, owner)
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.name != "*":
                    spec = Import(alias.name, None, 0, node.lineno) if isinstance(node, ast.Import) else \
                        Import(node.module or "", alias.name, node.level, node.lineno)
                    self.imports.append((owner, spec, node.end_lineno))
            return None
        if isinstance(node, ast.AnnAssign) and node.value is None and not (node.simple and scope.kind != "function"):
            # It assigns nothing, so only its parts are read. `name: type` in a module or a class still declares a field.
            target = node.target
            for part in (node.annotation, *([] if isinstance(target, ast.Name) else [target.value]),
                         *([target.slice] if isinstance(target, ast.Subscript) else [])):
                self.visit(part, scope, owner)
            return None
        if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):  # It reads the name before it binds it.
            name = node.target.id
            self.use(node.target, scope, owner if scope.kind == "function" else scope.inner(name), "references", [name])
        if isinstance(node, ASSIGNMENTS) and scope.kind != "function":
            return self.assign(node, scope, owner)
        if isinstance(node, ast.Call):
            return self.call(node, scope, owner)
        if isinstance(node, ast.Attribute):
            names = chain(node)
            if names:
                return self.use(node, scope, owner, "references" if isinstance(node.ctx, ast.Load) else "assigns", names)
            if isinstance(node.value, ast.Call) and chain(node.value.func):
                self.instance(node, node.value, scope, owner, "references")
            else:
                self.unknown(owner, [node.attr], f"(...).{node.attr}", UNKNOWN, node)
            return self.visit(node.value, scope, owner)
        if isinstance(node, ast.Name):
            return self.use(node, scope, owner, "references", [node.id]) if isinstance(node.ctx, ast.Load) else None
        for child in ast.iter_child_nodes(node):
            self.visit(child, scope, owner)
        return None

    def assign(self, node, scope, owner):
        """An assignment in a module or a class: each name that it binds is a definition."""
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        rows = [(scope.inner(name), value, guess) for target in targets for name, value, guess in pairs(target, node.value)]
        for name in dict.fromkeys(name for name, _, _ in rows):
            self.span(name, node)
        for name, value, guess in rows or [(owner, node.value, None)]:
            before, self.guess = self.guess, guess or self.guess
            if value is not None:
                self.visit(value, scope, name)
            self.guess = before
        for part in (*targets, *filter(None, [getattr(node, "annotation", None)])):
            self.visit(part, scope, rows[0][0] if rows else owner)  # A target may hold `settings.x` or `table[key()]`.

    def instance(self, node, inner, scope, owner, kind):
        """`C().name`: C may be a class, which only the join can tell. `super().name` looks in the bases."""
        names = chain(inner.func)
        _, bound = self.lookup(scope, names[0])
        if names == ["super"] and bound is None:
            while scope.kind != "class" and scope.parent:
                scope = scope.parent
            head, rest = ("super", scope.owner, node.attr), []
        elif bound is None or len(set(bound)) == 1 and bound[0][0] in ("def", "import"):
            head, rest = ("module", names[0]) if bound is None else bound[0], [*names[1:], "()", node.attr]
        else:
            return self.unknown(owner, [node.attr], f"{'.'.join(names)}().{node.attr}", UNKNOWN, node)
        if head[1]:
            self.uses.append(Use(owner, head, rest, kind, node.lineno, node.end_lineno, self.guess))

    def call(self, node, scope, owner):
        func, names = node.func, chain(node.func)
        if names:
            self.use(func, scope, owner, "calls", names)
            if names[-1] == "getattr" and len(node.args) > 1:
                name = node.args[1].value if isinstance(node.args[1], ast.Constant) else None
                self.unknown(owner, [name if isinstance(name, str) else "*"], "getattr(...)", "the name is looked up at run time", node)
            elif names[-1] in ("import_module", "__import__"):
                self.unknown(owner, ["*"], f"{names[-1]}(...)", "the module is chosen at run time", node)
            elif names in (["eval"], ["exec"]):
                self.unknown(owner, ["*"], f"{names[0]}(...)", "the code is made at run time", node)
        elif isinstance(func, ast.Attribute):
            if isinstance(func.value, ast.Call) and chain(func.value.func):
                self.instance(func, func.value, scope, owner, "calls")
            else:
                self.unknown(owner, [func.attr], f"(...).{func.attr}", UNKNOWN, func)
            self.visit(func.value, scope, owner)
        else:
            self.visit(func, scope, owner)
        for part in (*node.args, *node.keywords):
            self.visit(part, scope, owner)

    def arguments(self, args, names):
        """The names of a body together with its parameters."""
        for arg in (*getattr(args, "posonlyargs", []), *args.args, *args.kwonlyargs, args.vararg, args.kwarg):
            if arg:
                names.bound.setdefault(arg.arg, []).append(("value", arg.arg))
        return names

    def outer(self, names, function=None):
        """A body that binds a global name binds it for the whole module, and a function that does so gives it a value."""
        for name in [name for name, what in names.globals.items() if {each[0] for each in what or ()} - {"field"}]:
            known = [each for each in self.names.bound.get(name, []) if each[0] != "field"]
            self.names.bound[name] = [*known, ("value", name)]
            for line in sorted(names.lines.get(name, ())) if function else ():
                self.spans.setdefault(name, []).append((line, line))
                self.uses.append(Use(name, ("def", function), [], "value_from", line, line, SETS))
        return names

    def function(self, node, scope):
        name, args = scope.inner(node.name), node.args
        self.span(name, node)
        for part in outside(node):
            self.visit(part, scope, name)
        names = self.outer(names_bound(node.body, lambda inner: f"{name}.{inner}"), name)
        first = next((arg.arg for arg in [*getattr(args, "posonlyargs", []), *args.args]), None)
        wrappers = [chain(part) for part in node.decorator_list]
        receiver = first if scope.kind == "class" and ["staticmethod"] not in wrappers and first not in names.bound else None
        self.arguments(args, names)
        for inner in ast.walk(node) if self.nonlocals else ():
            if isinstance(inner, (*FUNCTIONS, ast.ClassDef)) and inner is not node:
                for key, what in names_bound(inner.body, lambda inner: inner).nonlocals.items():
                    if what and key in names.bound:
                        names.bound[key].append(("value", key))  # An inner function binds it again.
        makes = ["classmethod"] in wrappers or node.name in ("__new__", "__init_subclass__", "__class_getitem__")
        self.body(node.body, Scope(scope, "function", name, names, receiver, makes))

    def class_body(self, node, scope):
        name = scope.inner(node.name)
        self.span(name, node)
        if name in self.classes:
            self.bases[name].insert(0, None)  # Two classes share the name, so what it inherits is not sure.
        bases = self.bases.setdefault(name, [])
        for base in node.bases:
            names = chain(base)
            if names:
                self.use(base, scope, name, "inherits", names)
                _, bound = self.lookup(scope, names[0])
                bases.append((("module", names[0]) if bound is None else bound[0], names[1:])
                             if bound is None or len(set(bound)) == 1 else None)
            else:
                bases.append(None)
                self.visit(base, scope, name)
        for part in (*node.decorator_list, *node.keywords):
            self.visit(part, scope, name)
        names = self.outer(names_bound(node.body, lambda inner: f"{name}.{inner}"))
        own = self.classes.setdefault(name, {})
        for key, what in names.bound.items():
            own.setdefault(key, []).extend(what)
        inside = Scope(scope, "class", name, names)
        for part in node.body:
            simple, now = isinstance(part, SIMPLE), names_bound([part], lambda inner: inner).bound
            now = [key for key, what in now.items() if {each[0] for each in what} != {"field"}]
            if not simple:
                inside.ready.update({key: False for key in now})
            self.visit(part, inside, name)
            inside.ready.update({key: True for key in now if simple})
        for key, sure in inside.ready.items():
            if not sure and key in names.bound:
                own[key].append(("maybe", key))

    def comprehension(self, node, scope, owner):
        targets = [part for generator in node.generators for part in ast.walk(generator.target)]
        bound = {part.id: [("value", part.id)] for part in targets if isinstance(part, ast.Name)}
        inner = Scope(scope, "function", scope.owner, Names(bound, {}, {}, [], {}))
        self.visit(node.generators[0].iter, scope, owner)
        for number, generator in enumerate(node.generators):
            for part in ([generator.iter] if number else []) + generator.ifs:
                self.visit(part, inner, owner)
        for part in ([node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]):
            self.visit(part, inner, owner)


class Join:
    """Follow names from file to file. A name reaches a target only when the source leaves one choice."""

    def __init__(self, modules, tracked):
        self.modules, self.tracked, self.places = modules, tracked, {}
        self.known, self.active = {}, set()
        self.patched, self.viewers = {}, set()  # (class or module, name) -> the files that assign to it, and all of these.
        self.folders = {repo: {posixpath.dirname(path) for path in paths} for repo, paths in tracked.items()}
        self.ends = {repo: {} for repo in tracked}  # The files by the last part of their module name.
        for repo, paths in tracked.items():
            for folder in list(self.folders[repo]):
                while folder:
                    folder = posixpath.dirname(folder)
                    self.folders[repo].add(folder)
            for path in sorted(paths):
                name = path[:-len("/__init__.py")] if path.endswith("/__init__.py") else path[:-3]
                self.ends[repo].setdefault(posixpath.basename(name), []).append(path)

    def once(self, key, find):
        """Answer each question once. A circle or a long chain ends in an open end, also for the names that lead to it."""
        if key not in self.known:
            if key in self.active or len(self.active) >= DEEP:
                return Stop("the imports or base classes go round in a circle or too deep", ())
            self.active.add(key)
            self.known[key] = find()
            self.active.remove(key)
        return self.known[key]

    def at(self, repo, stem):
        """The file or the folder of a dotted module name below one import root. A package hides a file of its name."""
        for path in (posixpath.join(stem, "__init__.py"), stem + ".py"):
            if path in self.tracked[repo]:
                return path
        return stem + "/" if stem in self.folders[repo] else None

    def locate(self, repo, importer, spec):
        """(path, assumption) of a module, a Stop, or None when it is not part of these repositories."""
        key = repo, posixpath.dirname(importer), spec.module, spec.level
        if key not in self.places:
            self.places[key] = self.search(*key)
        return self.places[key]

    def search(self, repo, folder, module, level):
        parts = [part for part in module.split(".") if part]
        if level:
            for _ in range(level - 1):
                if not folder:
                    return Stop("the relative import leaves the repository", ())
                folder = posixpath.dirname(folder)
            path = self.at(repo, posixpath.join(folder, *parts)) if parts or folder else self.at(repo, "") or "/"
            return (path, None) if path else Stop("the imported module is not here", ())
        top = folder
        while posixpath.join(top, "__init__.py") in self.tracked[repo] and top:
            top = posixpath.dirname(top)
        stem, found = "/".join(parts), {}
        for root, assumption in (("", None), ("src", None), (top, None if top != folder else
                                                             "the folder of the importing file is on the import path")):
            path = self.at(repo, posixpath.join(root, stem))
            if path and not (path.endswith("/") and len(parts) == 1 and root == top != ""):
                found.setdefault(path, assumption)
        while not found and folder:  # `backend/tests/a.py` imports `app` from `backend/app`.
            folder = posixpath.dirname(folder)
            for root in (folder, posixpath.join(folder, "src")):
                path = self.at(repo, posixpath.join(root, stem))
                if path and not path.endswith("/"):
                    found.setdefault(path, "a folder above the importing file is on the import path")
        if len(found) == 1:
            return next(iter(found.items()))
        if found:
            return Stop("more than one file fits the import", tuple((repo, path, None) for path in found))
        elsewhere = [(other, path, None) for other in self.tracked if other != repo
                     for path in [self.at(other, stem) or self.at(other, "src/" + stem)] if path]
        if elsewhere:
            return Stop("another repository has a module of this name, and nothing here shows that it is this one", tuple(elsewhere))
        fits = [(repo, path, None) for path in self.ends[repo].get(parts[-1] if parts else "", ())
                if path.endswith((f"/{stem}.py", f"/{stem}/__init__.py"))]
        return Stop("a module of this name is elsewhere in the repository", tuple(fits)) if fits else None

    def member(self, repo, path, name):
        """What `name` means in a module: (node, sites, assumption), a Stop, or None when the module does not say."""
        return self.once((repo, path, name), lambda: self.meaning(repo, path, name))

    def submodule(self, repo, path, name):
        folder = path if path.endswith("/") else posixpath.dirname(path) if posixpath.basename(path) == "__init__.py" else None
        found = None if folder is None else self.at(repo, posixpath.join(folder, name).lstrip("/"))
        return found and ((repo, found, None), [], None)

    def meaning(self, repo, path, name):
        module = self.modules.get((repo, path))
        if module is None:
            return self.submodule(repo, path, name) if path.endswith("/") else UNREAD._replace(maybe=((repo, path, None),))
        bound, last = module.names.bound.get(name, []), max(module.names.lines.get(name, [0]))
        stars = [star for star in module.names.stars if star.line > last and self.brings(repo, path, star, name)]
        if not bound:
            return self.submodule(repo, path, name) or (Stop("a star import may bring the name", ()) if stars else None)
        targets = [self.follow(repo, path, what[1]) if what[0] == "import" else ((repo, path, name), [], None)
                   for what in dict.fromkeys(bound)]
        nodes = {target[0] if target and not isinstance(target, Stop) else None for target in targets}
        if not stars and (len(targets) == 1 or len(nodes) == 1 and nodes != {None} or all(target is None for target in targets)):
            if len({what[0] for what in bound}) == 1:
                return targets[0]
        return Stop(SEVERAL, tuple(nodes - {None}))

    def brings(self, repo, path, star, name):
        """Whether a star import can bind a name. Only a module that was read, without stars of its own, can say no."""
        place = self.locate(repo, path, star)
        module = None if place is None or isinstance(place, Stop) else self.modules.get((repo, place[0]))
        return module is None or bool(module.names.stars) or name in module.names.bound or "__all__" in module.names.bound

    def follow(self, repo, path, spec):
        place = self.locate(repo, path, spec)
        if place is None or isinstance(place, Stop):
            return place
        target, assumption = place
        site = (repo, path, spec.line, spec.line)
        if spec.name is None:
            return (repo, target, None), [site], assumption
        found = self.beside(repo, path, spec) if target == path else self.member(repo, target, spec.name)
        if found is None:
            return Stop("the module does not define the name", ((repo, target, None),))
        if isinstance(found, Stop):
            return found
        node, sites, inner = found
        return node, [site, *sites], both(assumption, inner)

    def beside(self, repo, path, spec):
        """`from . import a` in a package means the file beside it, unless the package binds the name in another way."""
        names = self.modules[repo, path].names
        others = [what for what in names.bound.get(spec.name, ()) if what[0] != "import" or what[1][:3] != spec[:3]]
        found = self.submodule(repo, path, spec.name)
        if others or any(self.brings(repo, path, star, spec.name) for star in names.stars):
            return Stop(SEVERAL, found[:1] if found else ())
        return found

    def is_class(self, node):
        repo, path, name = node
        return name is not None and (repo, path) in self.modules and name in self.modules[repo, path].classes

    def base(self, owner, entry):
        """The class that a base names, with its sites and assumption, or None when the graph cannot tell."""
        found = entry and self.resolve(*owner[:2], *entry)
        return found[:3] if found and not isinstance(found, Stop) and not found[3] and self.is_class(found[0]) else None

    def replaced(self, owner, name, viewer):
        """The file of a class, or the file that uses it, assigns something else to the name."""
        files = self.patched.get((owner, name), ())
        return owner[:2] in files or viewer in files

    def attribute(self, owner, name, viewer, own=True):
        """A name of a class, or of its bases: (node, sites, assumption, class that holds it), a Stop or None."""
        viewer = viewer if viewer in self.viewers else None
        return self.once(("attribute", owner, name, viewer, own), lambda: self.holder(owner, name, viewer, own))

    def holder(self, owner, name, viewer, own):
        (repo, path, label), module = owner, self.modules[owner[:2]]
        bound = set(module.classes[label].get(name, ())) if own else set()
        kinds, node = {what[0] for what in bound}, (repo, path, f"{label}.{name}")
        if kinds == {"value"}:
            return node, [], None, owner
        if bound and kinds != {"field"}:
            if len(bound) > 1 or self.replaced(owner, name, viewer):
                return Stop(SEVERAL, (node,))
            if kinds == {"def"}:
                return node, [], None, owner
            found = self.follow(repo, path, next(iter(bound))[1])
            return found if isinstance(found, Stop) else (*found, owner) if found else Stop("the name comes from outside", ())
        found = self.inherited(owner, name, viewer)
        if bound:  # `name: type` declares a field. The value can still come from a base class.
            return Stop(SEVERAL, (node, *(found.maybe if isinstance(found, Stop) else found[:1]))) if found else (node, [], None, owner)
        if found and not isinstance(found, Stop) and own and self.replaced(owner, name, viewer):
            return Stop(SEVERAL, (found[0],))
        return found

    def inherited(self, owner, name, viewer):
        hits, blind = [], False
        for entry in self.modules[owner[:2]].bases[owner[2]]:
            base = self.base(owner, entry)
            if base:
                hit = self.attribute(base[0], name, viewer)
            else:  # Of the classes outside, only those of Python itself say what they define.
                plain = entry and entry[0][0] == "module" and not entry[1] and getattr(builtins, entry[0][1], None)
                hit = None if isinstance(plain, type) and not hasattr(plain, name) else Stop(BLIND, ())
            if isinstance(hit, Stop):
                blind = blind or hit
            elif hit:
                hits.append((hit[0], [*base[1], *hit[1]], both(base[2], hit[2]), hit[3], base[0]))
                if blind:
                    break
        if blind:
            return blind._replace(maybe=tuple({*blind.maybe, *(hit[0] for hit in hits)}))
        # What the first base defines itself wins. What it inherits can lose to a later base.
        if len({hit[0] for hit in hits}) > 1 and hits[0][3] != hits[0][4]:
            return Stop("more than one base class defines the name", tuple(hit[0] for hit in hits))
        return hits[0][:4] if hits else None

    def resolve(self, repo, path, head, rest):
        """(node, sites, assumption, names that stay unread, why they do), a Stop, or None for something outside."""
        kind, viewer = head[0], (repo, path)
        if kind in ("self", "super"):
            found = self.attribute((repo, path, head[1]), head[2], viewer, own=kind == "self")
            if found is None or isinstance(found, Stop):
                return found or Stop(UNKNOWN, ())
            found = (*found[:2], both("`self` may be an object of a subclass" if kind == "self" else
                                      "`super()` follows the class of the object", found[2]))
        elif kind in ("def", "value"):
            found = (repo, path, head[1]), [], None
        else:
            found = self.follow(repo, path, head[1]) if kind == "import" else self.member(repo, path, head[1])
        if found is None or isinstance(found, Stop):
            return found
        (node, sites, assumption), rest, stop = found, list(rest), Stop(UNKNOWN, ())
        while rest:
            made = rest[0] == "()"
            if node[2] is None:
                step = self.member(*node[:2], rest[0]) or Stop("the module does not define the name", (node,))
                if self.replaced(node, rest[0], viewer):
                    step = Stop(SEVERAL, step.maybe if isinstance(step, Stop) else step[:1])
            else:
                step = self.attribute(node, rest[made], viewer) if self.is_class(node) and len(rest) > made else None
            if step is None or isinstance(step, Stop):
                stop = step or stop
                break
            if made:
                assumption, rest = both(assumption, "the call returns an object of the class"), rest[1:]
            node, sites, assumption, rest = step[0], [*sites, *step[1]], both(assumption, step[2]), rest[1:]
        return node, sites, assumption, rest, stop


def read(files, tracked):
    """files: {(repo, path): text}. tracked: {repo: every tracked Python path}. Returns nodes, links, open ends, problems."""
    modules, problems = {}, []
    for key, text in files.items():
        try:
            modules[key] = Module(text)
        except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
            problems.append((*key, getattr(exc, "lineno", None)))
    nodes, links, open_ends, join = {}, [], [], Join(modules, tracked)
    for (repo, path), module in modules.items():
        test = bool(TEST.search(path))
        nodes[node_id(repo, path)] = Node([(path, 1, max(1, len(files[repo, path].splitlines())))], None, None, test)
        for name, spans in module.spans.items():
            outer = name.rpartition(".")[0]
            nodes[node_id(repo, path, name)] = Node([(path, *span) for span in spans], node_id(repo, path, outer or None),
                                                    name.rpartition(".")[2], test)

    def target(node):
        repo, path, name = node
        spans = modules[repo, path].spans
        return node_id(repo, path, next((part for part in (name, (name or "").split(".")[0]) if part in spans), None))

    patched = {}
    for changes in (True, False):  # What an assignment replaces must be known before a use is followed.
        join.known.clear()
        join.patched, join.viewers = ({}, set()) if changes else (patched, set().union(*patched.values()))
        for (repo, path), module in modules.items():
            used = set()

            def source(owner):
                return node_id(repo, path, owner)

            def unknown(owner, names, text, why, line, maybe=()):
                open_ends.append(Open(source(owner), frozenset(names), text, why, (repo, path, line, line),
                                      tuple(node_id(*node) for node in maybe)))

            def link(owner, node, kind, sites, assumption, text, last=False):
                if node[:2] not in modules:
                    if not node[1].endswith("/"):
                        unknown(owner, ["*"], text, UNREAD.why, sites[0][2], [node])
                elif target(node) != source(owner):
                    links.append(Link(source(owner), target(node), kind, tuple(sites), assumption, None, 0, last))

            for use in module.uses:
                if (use.kind == "assigns") != changes:
                    continue
                kind, what = use.head[0], use.head[1]
                if changes:
                    place = ((repo, path, what), [], None, []) if kind == "self" else join.resolve(repo, path, use.head, use.rest[:-1])
                    if place and not isinstance(place, Stop) and not place[3]:
                        patched.setdefault((place[0], [*use.head, *use.rest][-1]), set()).add((repo, path))
                found = join.resolve(repo, path, use.head, use.rest)
                if found is None:  # From outside, except for what an object from there can be: `next(users).profile`.
                    if "()" in use.rest:
                        rest = use.rest[use.rest.index("()") + 1:]
                        unknown(use.owner, rest, f"(...).{'.'.join(rest)}", UNKNOWN, use.line)
                    continue
                first = f"{kind}.{use.head[2]}" if kind in ("self", "super") else what if kind != "import" else what.name or what.module
                text = ".".join([first, *use.rest]).replace(".()", "()")
                if isinstance(found, Stop):
                    unknown(use.owner, [*first.split("."), *use.rest], text, found.why, use.line, found.maybe)
                    continue
                node, sites, assumption, rest, stop = found
                used.update([what] if kind != "module" else [spec for _, spec in module.names.bound.get(what, ())])
                if rest:
                    unknown(use.owner, rest, text, stop.why, use.line, stop.maybe)
                sites, assumption = [(repo, path, use.line, use.end), *sites], both(use.guess, assumption)
                link(use.owner, node, "references" if rest else use.kind, sites, assumption, text)
                for made in ("__init__", "__new__") if use.kind == "calls" and not rest and join.is_class(node) else ():
                    hit = join.attribute(node, made, (repo, path))
                    if isinstance(hit, Stop) and hit.maybe:
                        unknown(use.owner, [made], text, hit.why, use.line, hit.maybe)
                    elif hit and not isinstance(hit, Stop):
                        link(use.owner, hit[0], "constructs", [*sites, *hit[1]], both(assumption, hit[2]), text)
            if changes:
                continue
            for owner, spec, end in module.imports:
                found = join.follow(repo, path, spec)
                text = f"import {spec.module}" if spec.name is None else f"from {'.' * spec.level}{spec.module} import {spec.name}"
                if isinstance(found, Stop):
                    unknown(owner, [spec.name or spec.module], text, found.why, spec.line, found.maybe)
                elif found and spec not in used:
                    link(owner, found[0], "imports", [(repo, path, spec.line, end), *found[1][1:]], found[2], text, last=True)
            for owner, names, text, why, line in module.open:
                unknown(owner, names, text, why, line)
    return nodes, links, open_ends, problems
