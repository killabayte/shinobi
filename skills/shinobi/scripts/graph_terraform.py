"""Terraform definitions and references in native .tf files. Reads text and never runs Terraform or fetches a module.

A module is its folder. A link into or out of a module names the call it goes through, so that a path never enters
through one call and leaves through another."""
from collections import namedtuple
import posixpath
import re

from graph import Link, Node, Open, node_id

Token = namedtuple("Token", "kind value line")
Block = namedtuple("Block", "type labels attributes blocks start end")
Attribute = namedtuple("Attribute", "name tokens start end")
SCAN = re.compile(r"(?P<space>[ \t\r]+)|(?P<nl>\n)|(?P<comment>#[^\n]*|//[^\n]*|/\*.*?\*/)|(?P<heredoc><<-?(?P<tag>[\w-]+)[ \t\r]*\n)|"
                  r"(?P<id>[^\W\d][\w-]*)|(?P<number>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)|(?P<string>\")|(?P<punct>=>|==|!=|<=|>=|&&|\|\||\.\.\.|[^\w\s])", re.S)
CLOSING = {"(": ")", "[": "]", "{": "}"}
BUILT_IN = ("each", "count", "path", "self", "terraform")
SETTINGS = ("source", "version", "providers", "depends_on")  # What a module call says about itself and not to the module.


class Key(str):
    """A literal key in brackets, as in `module.each["blue"]`."""


class Unreadable(ValueError):
    def __init__(self, line):
        super().__init__(line)
        self.lineno = line


def template(text, at, line, end, escapes=True):
    """Read a string body up to `end` and return its interpolated tokens, the literal text (or None) and the position.

    A heredoc has no escapes: its backslash is a character like any other."""
    tokens, literal, plain = [], [], True
    while at < len(text):
        if end(at):
            return tokens, "".join(literal) if plain else None, at, line
        if text.startswith(("$${", "%%{"), at):
            literal.append(text[at:at + 3])
            at += 3
        elif text.startswith(("${", "%{"), at):
            inner, at, line = tokenize(text, at + 2, line, "}")
            inner = inner[1:] if inner and inner[0].value == "~" else inner  # `%{~` strips the space before it.
            tokens += [Token("punct", "(", line), *inner, Token("punct", ")", line)]
            plain = False
        else:
            size = 2 if escapes and text[at] == "\\" else 1
            literal.append(text[at:at + size])
            line += text.count("\n", at, at + size)
            at += size
    raise Unreadable(line)


def tokenize(text, at=0, line=1, close=None):
    tokens, depth = [], 0
    while at < len(text):
        if close and not depth and text[at] == close:
            return tokens, at + 1, line
        found = SCAN.match(text, at)
        if not found or text.startswith("/*", at) and found.lastgroup != "comment":
            raise Unreadable(line)
        kind, value, at = found.lastgroup, found.group(), found.end()
        if kind == "tag" or found.group("heredoc"):
            stop = re.compile(r"[ \t]*" + re.escape(found.group("tag")) + r"[ \t\r]*(?=\n|$)")
            inner, _, at, after = template(text, at, line + 1, lambda i: text[i - 1] == "\n" and stop.match(text, i), escapes=False)
            tokens.append(Token("string", (inner, None), line))
            at, line = stop.match(text, at).end(), after
        elif kind == "string":
            inner, literal, at, after = template(text, at, line, lambda i: text[i] == '"')
            if after != line:
                raise Unreadable(line)  # A quoted string stays on its line.
            tokens.append(Token("string", (inner, literal), line))
            at += 1
        elif kind == "nl":
            tokens.append(Token("nl", "\n", line))
            line += 1
        elif kind in ("id", "number", "punct"):
            depth += (value == "{") - (value == "}")
            tokens.append(Token(kind, value, line))
        else:
            line += value.count("\n")
    if close:
        raise Unreadable(line)
    return tokens


def parse(tokens, at=0, closed=True):
    """The attributes and blocks of a body, up to its closing brace or, for a file, to the end."""
    attributes, blocks = [], []
    while True:
        while at < len(tokens) and tokens[at].kind == "nl":
            at += 1
        if at == len(tokens):
            if closed:
                raise Unreadable(tokens[-1].line if tokens else 1)
            return attributes, blocks, at
        token = tokens[at]
        if token.value == "}" and closed:
            return attributes, blocks, at
        if token.kind != "id":
            raise Unreadable(token.line)
        at += 1
        if at < len(tokens) and tokens[at].value == "=":
            start, stack = at + 1, []
            at = start
            while at < len(tokens):
                value = tokens[at].value
                if not stack and (tokens[at].kind == "nl" or value == "}"):
                    break
                if tokens[at].kind == "punct" and value in CLOSING:
                    stack.append(CLOSING[value])
                elif tokens[at].kind == "punct" and value in CLOSING.values() and (not stack or stack.pop() != value):
                    raise Unreadable(tokens[at].line)
                at += 1
            if stack or at == start:
                raise Unreadable(token.line)
            attributes.append(Attribute(token.value, tokens[start:at], token.line, tokens[at - 1].line))
            continue
        labels = []
        while at < len(tokens) and (tokens[at].kind == "id" or tokens[at].kind == "string" and tokens[at].value[1] is not None):
            labels.append(tokens[at].value if tokens[at].kind == "id" else tokens[at].value[1])
            at += 1
        if at == len(tokens) or tokens[at].value != "{":
            raise Unreadable(token.line)
        inner, nested, at = parse(tokens, at + 1)
        blocks.append(Block(token.value, labels, inner, nested, token.line, tokens[at].line))
        at += 1


def closing(tokens, at):
    """The index of the bracket that closes the one at `at`."""
    depth = 0
    for end in range(at, len(tokens)):
        if tokens[end].kind == "punct":
            depth += (tokens[end].value in CLOSING) - (tokens[end].value in CLOSING.values())
        if not depth:
            return end
    return len(tokens)


def loop(tokens, at):
    """(names, index after `in`) when a `for` starts at `at`, or None."""
    while at < len(tokens) and tokens[at].kind == "nl":
        at += 1
    names = []
    for end in range(at + 1, len(tokens)):
        if tokens[end].kind == "id" and tokens[end].value == "in" and names:
            return (frozenset(names), end + 1) if tokens[at].value == "for" else None
        if tokens[end].kind == "id":
            names.append(tokens[end].value)
        elif tokens[end].value not in (",", "\n"):
            return None
    return None


def references(tokens, bound=frozenset()):
    """(parts, line) of every reference in an expression, without the names that a `for` binds.

    A part is a name, a literal key, or None for a key that only a run knows."""
    at, around = 0, []
    while at < len(tokens):
        token, dotted = tokens[at], at and tokens[at - 1].value == "."
        each = loop(tokens, at + 1) if token.kind == "punct" and token.value in CLOSING else None
        if token.kind == "string":
            yield from references(token.value[0], bound)
        elif each:
            names, start = each
            end = closing(tokens, at)
            if token.value == "(":  # `%{ for x in y }` holds up to its `%{ endfor }`.
                yield from references(tokens[start:end], bound)
                around.append(bound)
                bound = bound | names
            else:
                middle, choices, depth = start, 0, 0
                while middle < end and not (tokens[middle].value == ":" and not depth and not choices):
                    if tokens[middle].kind == "punct":
                        value = tokens[middle].value
                        depth += (value in CLOSING) - (value in CLOSING.values())
                        choices += 0 if depth else (value == "?") - (value == ":")
                    middle += 1
                yield from references(tokens[start:middle], bound)
                yield from references(tokens[middle + 1:end], bound | names)
            at = end
        elif token.value == "endfor" and around:
            bound = around.pop()
        elif token.kind == "id" and not dotted:
            parts = [token.value]
            while at + 1 < len(tokens):
                if tokens[at + 1].value == "." and at + 2 < len(tokens) and (tokens[at + 2].kind in ("id", "number") or tokens[at + 2].value == "*"):
                    parts.append(tokens[at + 2].value if tokens[at + 2].kind == "id" else None)
                    at += 2
                elif tokens[at + 1].value == "[" and tokens[at + 1].kind == "punct":
                    end = closing(tokens, at + 1)
                    key = tokens[at + 2:end]
                    yield from references(key, bound)
                    literal = len(key) == 1 and key[0].kind == "string" and key[0].value[1] is not None
                    parts.append(Key(key[0].value[1]) if literal else None)
                    at = end
                else:
                    break
            call = len(parts) == 1 and at + 1 < len(tokens) and tokens[at + 1].value == "("
            if not call and token.value not in bound:
                yield parts, token.line
        at += 1


def entries(tokens):
    """The values of an object expression, such as `{ aws = aws.east }`."""
    at, end = 1, closing(tokens, 0)
    while at < end:
        stop = next((i for i in range(at, end) if tokens[i].kind == "nl" or tokens[i].value == ","), end)
        equals = next((i for i in range(at, stop) if tokens[i].value in ("=", ":")), None)
        if equals is not None:
            yield tokens[equals + 1:stop]
        at = stop + 1


def literal(tokens):
    return tokens[0].value[1] if len(tokens) == 1 and tokens[0].kind == "string" else None


def name_of(block):
    prefix = {"resource": [], "variable": ["var"]}.get(block.type, [block.type])
    alias = [literal(item.tokens) for item in block.attributes if block.type == "provider" and item.name == "alias"]
    return ".".join([*prefix, *block.labels, *filter(None, alias)])


class Module:
    """A folder: what it declares, the expressions of each definition, its module calls and the variables with a default."""

    def __init__(self):
        self.declared, self.locals, self.owned, self.calls, self.defaults = {}, [], [], {}, set()

    def add(self, path, attributes, blocks):
        for block in blocks:
            if block.type == "locals":
                for item in block.attributes:
                    self.declare(f"local.{item.name}", path, item)
                    self.locals.append((f"local.{item.name}", path, item.tokens))
                continue
            name = name_of(block)
            self.declare(name, path, block)
            for nested in block.blocks if block.type == "check" else []:
                if nested.type == "data":
                    self.declare(name_of(nested), path, nested)
            if block.type == "variable" and any(item.name == "default" for item in block.attributes):
                self.defaults.add(name)
            if block.type == "module":
                self.calls[name] = (path, block)
            else:
                self.owned.append((name, path, block.attributes, block.blocks))

    def declare(self, name, path, item):
        self.declared.setdefault(name, []).append((path, item.start, item.end))

    def outputs(self):
        return [name for name in self.declared if name.startswith("output.")]


class Reader:
    """Links and open ends of one module. `modules` holds every folder with a tracked .tf file."""

    def __init__(self, repo, folder, modules, nodes, links, open_ends):
        self.repo, self.folder, self.modules = repo, folder, modules
        self.module, self.nodes, self.links, self.open_ends = modules[repo, folder], nodes, links, open_ends
        self.targets = {}

    def node(self, name):
        return node_id(self.repo, self.folder, name)

    def link(self, source, target, kind, site, call=None, turn=0, last=False, assumption=None):
        self.links.append(Link(source, target, kind, ((self.repo, *site),), assumption, call and self.node(call), turn, last))

    def unknown(self, source, text, why, path, line, maybe=()):
        self.open_ends.append(Open(self.node(source), frozenset(), text, why, (self.repo, path, line, line), tuple(maybe)))

    def child(self, call):
        return self.modules[self.repo, self.targets[call]] if call in self.targets else None

    def within(self, call, name=None):
        return node_id(self.repo, self.targets[call], name)

    def read(self):
        for call, (path, block) in self.module.calls.items():
            self.source(call, path, block)
        for owner, path, tokens in self.module.locals:
            self.refer(owner, path, tokens)
        for owner, path, attributes, blocks in self.module.owned:
            self.walk(owner, path, attributes, blocks, "top")
        for call, (path, block) in self.module.calls.items():
            self.call(call, path, block)
        for name, places in self.module.declared.items():
            path, start, _ = places[0]
            if name.startswith("data.terraform_remote_state."):
                self.unknown(name, name, "the state belongs to another configuration, which nothing here names for sure", path, start)
            if name.startswith("provider."):
                self.unknown(name, name, "resources and modules can use a provider without naming it", path, start, [self.node(name)])

    def source(self, call, path, block):
        item = next((item for item in block.attributes if item.name == "source"), None)
        value, line = literal(item.tokens) if item else None, item.start if item else block.start
        if not value or not value.startswith(("./", "../")):
            # A folder of the same name may be where it came from. That is a hint for a search and never a link.
            alike = [node_id(*key) for key in self.modules if value and posixpath.basename(key[1]) in re.split(r"[/.?]", value)]
            return self.unknown(call, "source", "the module comes from outside these files", path, line, alike)
        place = posixpath.normpath(posixpath.join(self.folder, value))
        if not self.modules.get((self.repo, place)):
            return self.unknown(call, "source", "the graph read no .tf file in that folder", path, line)
        self.targets[call] = place
        return self.link(self.node(call), self.within(call), "uses_module", (path, item.start, item.end), call, 1)

    def walk(self, owner, path, attributes, blocks, kind, bound=frozenset()):
        """The attributes of a block of this kind, where "top" is a whole definition, and of the blocks in it."""
        for item in attributes:
            if kind == "lifecycle" and item.name == "ignore_changes" or item.name == "from" and owner in ("moved", "removed"):
                continue  # These name an attribute of the same block, and an address that is gone.
            if kind == "top" and item.name == "provider":
                self.provider(owner, path, item.tokens)
            else:
                order = kind == "top" and item.name == "depends_on"
                self.refer(owner, path, item.tokens, "depends_on" if order else "references", bound)
        for block in blocks:
            if block.type == "dynamic":
                named = [item.tokens[0].value for item in block.attributes
                         if item.name == "iterator" and len(item.tokens) == 1 and item.tokens[0].kind == "id"]
                self.walk(owner, path, [item for item in block.attributes if item.name != "iterator"], [], "dynamic", bound)
                self.walk(owner, path, [], block.blocks, "dynamic", bound | {*(named or block.labels)})
            else:
                inner = "top" if block.type == "data" and owner.startswith("check.") else block.type
                self.walk(owner, path, block.attributes, block.blocks, inner, bound)

    def provider(self, owner, path, tokens):
        name = literal(tokens) or "".join(token.value for token in tokens if token.kind in ("id", "punct"))
        if f"provider.{name}" in self.module.declared:
            self.link(self.node(owner), self.node(f"provider.{name}"), "references", (path, tokens[0].line, tokens[0].line))
        else:
            self.unknown(owner, name, "the provider is not configured in this module", path, tokens[0].line)

    def refer(self, owner, path, tokens, kind="references", bound=frozenset(), repeat=None):
        """Link a definition to what its expression names. `repeat` is the node behind `each` and `count` in a module call."""
        for parts, line in references(tokens, bound):
            site, text = (path, line, line), ".".join("*" if part is None else part for part in parts)
            head, last = parts[0], kind == "depends_on"
            if head in BUILT_IN:
                if repeat and head in ("each", "count"):
                    self.link(self.node(owner), self.node(repeat), kind, site)
            elif len(parts) == 1:
                continue
            elif head == "module":
                self.output(owner, f"module.{parts[1]}", parts[2:], kind, site, text)
            else:
                size = 3 if head == "data" else 2
                name = None if None in parts[:size] else ".".join(parts[:size])
                if name in self.module.declared:
                    if name != owner:
                        self.link(self.node(owner), self.node(name), kind, site, last=last)
                elif head in ("var", "local", "data") or "_" in head:
                    self.unknown(owner, text, "not declared in a file of this module that the graph read", path, line)

    def output(self, owner, call, rest, kind, site, text):
        """`module.CALL...`: the call itself, and the output that the expression takes from it."""
        if call not in self.module.calls:
            return self.unknown(owner, text, "the module call is not declared in a file that the graph read", *site[:2])
        self.link(self.node(owner), self.node(call), kind, site, last=kind == "depends_on")
        child = self.child(call)
        if kind == "depends_on" or not child:
            return None
        outputs = [self.within(call, name) for name in child.outputs()]
        if {"for_each", "count"} & {item.name for item in self.module.calls[call][1].attributes}:
            if rest and rest[0] is not None and not isinstance(rest[0], Key):
                return self.unknown(owner, text, "a call with count or for_each has no single output", *site[:2], outputs)
            rest = rest[1:]
        if not rest:
            for name in outputs:
                self.link(self.node(owner), name, "reads_output", site, call, 1,
                          assumption="the whole module object is used, so any output may be")
        elif rest[0] is None:
            self.unknown(owner, text, "only a run knows which output this is", *site[:2], outputs)
        elif f"output.{rest[0]}" in child.declared:
            self.link(self.node(owner), self.within(call, f"output.{rest[0]}"), "reads_output", site, call, 1)
        else:
            self.unknown(owner, text, "the module does not declare this output in a file that the graph read", *site[:2],
                         [self.within(call)])
        return None

    def call(self, call, path, block):
        child, given = self.child(call), {item.name: item for item in block.attributes}
        repeat = next((f"{call}.{name}" for name in ("for_each", "count") if name in given), None)
        for name, item in given.items():
            value, site = f"{call}.{name}", (path, item.start, item.end)
            if name == "providers":
                for tokens in entries(item.tokens):
                    if tokens:
                        self.provider(call, path, tokens)
            elif name in SETTINGS:
                self.refer(call, path, item.tokens, "depends_on" if name == "depends_on" else "references")
            elif value == repeat:
                self.link(self.node(call), self.node(value), "references", site)
                self.refer(value, path, item.tokens)
            else:
                self.refer(value, path, item.tokens, repeat=repeat)
                if child and f"var.{name}" in child.declared:
                    inner = self.within(call, f"var.{name}")
                    self.link(self.node(value), inner, "sets_input", site, call, 1, last=True)
                    self.link(inner, self.node(value), "value_from", site, call, -1)
                elif child:
                    self.unknown(value, f"{name} = ...", "the module does not declare this variable in a file that the graph read",
                                 path, item.start, [self.within(call)])
        for name in sorted(child.defaults) if child else []:
            if name[len("var."):] not in given:
                unset = self.node(f"{call}.{name[len('var.'):]}")
                self.nodes[unset] = Node([(path, block.start, block.end)], self.node(call), None, False)
                self.link(unset, self.within(call, name), "takes_default", (path, block.start, block.end), call, 1)


def read(files, tracked):
    """files: {(repo, path): text}. tracked: {repo: every tracked .tf path}. Returns nodes, links, open ends, problems."""
    modules, problems = {}, []
    for (repo, path), text in files.items():
        module = modules.setdefault((repo, posixpath.dirname(path) or "."), Module())
        try:
            attributes, blocks, _ = parse(tokenize(text), closed=False)
        except (Unreadable, RecursionError) as exc:
            problems.append((repo, path, getattr(exc, "lineno", None)))
            continue
        module.add(path, attributes, blocks)
    nodes, links, open_ends = {}, [], []
    for (repo, folder), module in modules.items():
        nodes[node_id(repo, folder)] = Node([], None, None, False)
        for name, places in module.declared.items():
            nodes[node_id(repo, folder, name)] = Node(places, node_id(repo, folder), None, name.startswith("check."))
        for call, (path, block) in module.calls.items():
            for item in block.attributes:
                if item.name not in SETTINGS:
                    nodes[node_id(repo, folder, f"{call}.{item.name}")] = Node([(path, item.start, item.end)],
                                                                              node_id(repo, folder, call), None, False)
    for key in modules:
        Reader(*key, modules, nodes, links, open_ends).read()
    return nodes, links, open_ends, problems
