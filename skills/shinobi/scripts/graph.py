"""Links between definitions in a run's repositories. They are leads for the researcher and never evidence.

Every query reads the tracked files anew and keeps nothing, so no index can be stale, corrupt or in a worktree. A
reader turns the files of one language into nodes, links and open ends; the queries know nothing else about it."""
from collections import Counter, defaultdict, namedtuple
import heapq
from pathlib import Path
import re

from sources import Refused, git, private, screened, tracked

# `spans` are (path, start, end). `inside` is the node that holds this one. `called` is the name by which a use that
# nothing resolves may mean it.
Node = namedtuple("Node", "spans inside called test")
# `source` uses `target`. `sites` are (repo, path, start, end): the use first, then what binds its name.
# `call` is the module call that a link passes, and `turn` says whether it enters (1) or leaves (-1) the module.
# A `last` link only names its target: a change goes no further through it.
Link = namedtuple("Link", "source target kind sites assumption call turn last")
# A use that the source does not settle. `names` are the names that nothing resolves, or "*" when only a run knows
# them, and `maybe` holds what it could mean.
Open = namedtuple("Open", "source names text why site maybe")
Arrival = namedtuple("Arrival", "guesses steps node stack via links")
UNSUPPORTED = re.compile(r"(^|[/_])override\.tf$|\.tf\.json$|\.tftest\.(hcl|json)$|\.tofu$|\.pyi$")
SUFFIX = re.compile(r"((\.tf|\.tftest)\.(json|hcl)|\.(py|pyi|tf|tofu))$")
STATES, SHOWN = 50000, 20
NOTE = ("Leads, not evidence: open each place and pin it with `read`. No link is no proof that nothing uses it: "
        "search for the open ends, for names in strings and in the files that the graph does not read. "
        "`via` and `for` hold a row number, and 0 is the node of the question.")


def node_id(repo, path, name=None):
    return f"{repo}:{path}" + (f"::{name}" if name else "")


def place(site):
    repo, path, start, end = site
    return f"{repo}:{path}:{start}" + (f"-{end}" if end != start else "")


def readers():
    import graph_python
    import graph_terraform
    return {".py": graph_python.read, ".tf": graph_terraform.read}


def same_lines(text):
    """`read` also ends a line at a form feed or U+2028. Where the two counts differ, a link would name a wrong line."""
    return len(text.splitlines()) == len(re.split("\r\n|\r|\n", text)) - (not text or text.endswith(("\n", "\r")))


def stamp(path):
    stat = path.lstat()
    return stat.st_mtime_ns, stat.st_size, stat.st_ino


class Snapshot:
    """The readable files of the repositories as they are now."""

    def __init__(self, repos):
        self.repos, self.files, self.digests, self.stamps = repos, defaultdict(dict), {}, {}
        self.tracked, self.heads = {}, {}
        self.refused, self.others, self.unsupported, self.problems = Counter(), Counter(), [], []
        suffixes = readers()
        for number, repo in enumerate(repos, 1):
            root = Path(repo["root"])
            self.heads[number], self.tracked[number] = self.state(root)
            for name in sorted(self.tracked[number]):
                suffix, unsupported = Path(name).suffix, UNSUPPORTED.search(name)
                if not unsupported and suffix not in suffixes and not private(name):
                    self.others[suffix or "no suffix"] += 1
                    continue
                text = self.text(number, root, name)
                if text is None:
                    continue
                if unsupported:
                    self.unsupported.append(node_id(number, name))
                elif not same_lines(text):
                    self.problems.append(f"{node_id(number, name)}: its line numbers would not match `read`")
                else:
                    self.files[suffix][number, name] = text

    def state(self, root):
        return git(root, "rev-parse", "--revs-only", "HEAD").decode().strip(), tracked(root)

    def text(self, number, root, name):
        """The text of a file that `read` would open. The name of any other file never reaches the answer."""
        try:
            before = stamp(root / name)
            text, digest = screened(root, self.tracked[number], name)
        except (OSError, ValueError) as exc:
            self.refused[exc.why if isinstance(exc, Refused) else "gone" if isinstance(exc, OSError) else "not UTF-8"] += 1
            return None
        self.stamps[root / name], self.digests[f"{number}:{name}"] = before, digest
        return text

    def moved(self):
        for number, repo in enumerate(self.repos, 1):
            if self.state(Path(repo["root"])) != (self.heads[number], self.tracked[number]):
                return True
        try:
            return any(stamp(path) != old for path, old in self.stamps.items())
        except OSError:
            return True

    def links(self):
        nodes, links, open_ends = {}, [], []
        for suffix, read in readers().items():
            names = {number: {name for name in every if name.endswith(suffix)} for number, every in self.tracked.items()}
            found = read(self.files[suffix], names)
            nodes.update(found[0])
            links += found[1]
            open_ends += found[2]
            self.problems += [f"{node_id(repo, path)}: not parsed" + (f", line {line}" if line else "") for repo, path, line in found[3]]
        seen = {(repo, folder) for files in self.files.values() for repo, name in files for folder in Path(name).parents}
        self.hidden = set()
        for repo, name in ((repo, name) for repo, names in self.tracked.items() for name in names if f"{repo}:{name}" not in self.digests):
            path = Path(name)
            self.hidden.add(path.name)
            if SUFFIX.search(name):  # An import or a module call names such a file without its suffix, or only its folder.
                self.hidden |= {SUFFIX.sub("", path.name)} - {"__init__"}
                self.hidden |= {folder.name for folder in path.parents if (repo, folder) not in seen} - {""}
        return nodes, links, open_ends

    def spoken(self, text):
        """No text of an answer repeats the name of a file that stayed closed: nobody knows whether `read` would open it."""
        found = any(name in text and re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) for name in self.hidden)
        return "not shown, because it may name a file that the graph did not open" if found else text

    def coverage(self, open_ends):
        """What the answer does not speak for."""
        untracked = sum(len(git(Path(repo["root"]), "ls-files", "-z", "--others", "--exclude-standard").split(b"\0")) - 1
                        for repo in self.repos)
        lists = {"unsupported": self.unsupported, "not_parsed": self.problems,
                 "run_time_names": [item for item in open_ends if "*" in item.names],
                 "other_file_types": [f"{suffix} {count}" for suffix, count in self.others.most_common()]}
        found = {"read": {suffix: len(files) for suffix, files in sorted(self.files.items()) if files}, "refused": dict(self.refused),
                 "untracked_files": untracked, **{name: rows[:SHOWN] for name, rows in lists.items()},
                 "run_time_names": [f"{place(item.site)} {self.spoken(item.text)}: {item.why}" for item in lists["run_time_names"][:SHOWN]],
                 "not_shown": {name: len(rows) - SHOWN for name, rows in lists.items() if len(rows) > SHOWN}}
        return {key: value for key, value in found.items() if value}


def named(nodes, text):
    """The nodes that a question can mean: an exact name, or every definition that ends with it."""
    for exact in (text, f"1:{text}"):
        if exact in nodes:
            return [exact]
    path, _, name = text.rpartition("::") if "::" in text else ("", "", text)
    found = []
    for node in nodes:
        where, _, own = node.partition("::")
        if path and not re.search(rf"(^|[:/]){re.escape(path)}$", where):
            continue
        if own and (own == name or own.endswith("." + name)) or not own and not path and re.search(rf"[:/]{re.escape(name)}$", where):
            found.append(node)
    return sorted(found)


def inside(nodes, node):
    """A file, a class or a module call stands for everything in it."""
    holds = defaultdict(list)
    for name, item in nodes.items():
        holds[item.inside].append(name)
    found = [node]
    for name in found:
        found += holds[name]
    return found


def crossed(stack, link, backwards):
    """The calls that a path is inside of after this link, or None when it would leave through another call."""
    if not link.call:
        return stack
    if (link.turn > 0) != backwards:
        return (*stack, link.call)
    if stack and stack[-1] != link.call:
        return None
    return stack[:-1]


def walk(links, starts, backwards, depth, goals=()):
    """Every arrival at a node, the most certain first and then the nearest, and why the walk stopped.

    An arrival that only names its node leaves the node open for a later one that goes on. One that is less certain but
    nearer is kept too, because it may get further within the depth. A start is a node, or a node and the module calls
    that it is inside of."""
    edges = defaultdict(dict)
    for link in links:
        here, there = (link.target, link.source) if backwards else (link.source, link.target)
        edges[here].setdefault((there, link.kind, link.call, link.assumption, link.last), []).append(link)
    found, nearest, ends, queue = [], {}, [], []

    def push(*arrival):
        heapq.heappush(queue, (arrival[0], arrival[1], len(found), len(queue), Arrival(*arrival)))

    for start in starts:
        push(0, 0, *(start if isinstance(start, tuple) else (start, ())), None, None)
    while queue and len(found) < STATES:
        here = heapq.heappop(queue)[-1]
        last = bool(here.links) and here.links[0].last
        if here.node in goals and here.steps:
            return [*found, here], None
        if min(nearest.get((here.node, stack), depth + 1) for stack in {here.stack, ()}) <= here.steps:
            continue
        found.append(here)
        if last:
            continue
        nearest[here.node, here.stack] = here.steps
        onward = [(there, after, group) for (there, *_), group in edges[here.node].items()
                  for after in [crossed(here.stack, group[0], backwards)] if after is not None]
        if here.steps == depth:
            ends.append([(there, after) for there, after, _ in onward])
            continue
        for there, after, group in onward:
            push(here.guesses + bool(group[0].assumption), here.steps + 1, there, after, here, group)
    if queue:
        return found, "The graph is larger than one query follows."
    deeper = sum(any(state not in nearest and (state[0], ()) not in nearest for state in states) for states in ends)
    return found, f"{deeper} places at depth {depth} lead further. Ask about one of them or raise --depth." if deeper else None


def chosen(found, starts):
    """One arrival for each node and call, with every step that leads to it, the nearest first."""
    best = {}
    for here in found:
        if here.node not in starts:
            old = best.get((here.node, here.stack))
            if old is None or old.links[0].last and not here.links[0].last:
                best[here.node, here.stack] = here
    rows, number = {}, {id(here): order for order, here in enumerate(found)}
    for here in best.values():
        while here.links and id(here) not in rows:
            rows[id(here)] = here
            here = here.via
    return sorted(rows.values(), key=lambda here: (here.steps, number[id(here)]))


def described(group):
    """Where a link is in the source: the use and what binds its name, then further uses."""
    link, others = group[0], [place(other.sites[0]) for other in group[1:]]
    row = {"kind": link.kind, "at": [place(site) for site in link.sites]}
    if others:
        row["also"] = others[:3] + ([f"{len(others) - 3} more"] if len(others) > 3 else [])
    if link.assumption:
        row["inferred"] = link.assumption
    return row


def table(nodes, found, starts, first, backwards, limit):
    """The rows of an answer, and how many more there are at each distance."""
    rows, numbers, beyond = [], {}, Counter()
    for here in chosen(found, starts):
        if len(rows) == limit:
            beyond[f"{here.steps} steps away"] += 1
            continue
        row = {"n": len(rows) + 1, "node": here.node, "via": numbers.get(id(here.via), 0), **described(here.links)}
        near = here.links[0].target if backwards else here.links[0].source
        if not row["via"] and near != first:
            row["uses" if backwards else "from"] = near
        if here.stack:
            row["call"] = here.stack[-1]
        if here.guesses:
            row.setdefault("inferred", "an earlier step of the path is inferred")
        if here.node in nodes and nodes[here.node].test:
            row["test"] = True
        numbers[id(here)] = row["n"]
        rows.append(row)
    return rows, dict(beyond)


def relevant(nodes, open_ends, seen, targets):
    """Open ends that could change the answer, those of the question itself first. `seen` maps a node to its row number.

    Backwards, one matters when it may mean a node of the answer, or uses the name of the start or of a method. Forwards,
    it matters when a node of the answer holds it, and for a path only when it may also mean one of the `targets`."""
    ahead = targets if targets is not None else {}
    names = {}
    for node, number in (seen if targets is None else ahead).items():
        item = nodes.get(node)
        if item and item.called and (not number or targets is not None or "::" in (item.inside or "")):
            names.setdefault(item.called, number)
    rows = {}
    for item in open_ends:
        if targets is None:
            near = [seen[node] for node in item.maybe if node in seen]
            near += [names[name] for name in item.names & names.keys()]
        else:
            fits = not ahead or "*" in item.names or item.names & names.keys() or any(node in ahead for node in item.maybe)
            near = [seen[item.source]] if item.source in seen and fits else []
        if near:
            rows.setdefault((place(item.site), item.text), {"for": min(near), "at": place(item.site), "in": item.source,
                                                            "text": item.text, "why": item.why})
    return sorted(rows.values(), key=lambda row: row["for"])


def ask(repos, question, *names, depth=6, limit=40):
    """Answer one question about the repositories as they are now."""
    for _ in range(2):
        snapshot = Snapshot(repos)
        nodes, links, open_ends = snapshot.links()
        if not snapshot.moved():
            break
    else:
        raise ValueError("The repositories changed during the query. Search as usual, or ask again when they are still.")
    answer = {"question": " ".join((question, *names)), "note": NOTE,
              "repos": {number: {"name": Path(repo["root"]).name, "head": snapshot.heads[number]} for number, repo in enumerate(repos, 1)}}
    coverage, ends = snapshot.coverage(open_ends), []
    for name in names:
        found = named(nodes, name)
        if len(found) != 1:
            why = {"status": "ambiguous", "candidates": found[:SHOWN], "not_shown": max(0, len(found) - SHOWN)} if found else \
                {"status": "unknown", "hint": "Write REPO:path, REPO:path::name or a name. A Terraform module is its folder."}
            return {**answer, **why, "name": name, "coverage": coverage}
        ends.append(found[0])
    first, starts = ends[0], set(inside(nodes, ends[0]))
    goals = dict.fromkeys(inside(nodes, ends[1]), 0) if question == "path" else {}
    backwards = question == "consumers"
    found, cut = walk(links, sorted(starts), backwards, depth, goals)
    beyond = {}
    if goals:
        rows, here = [], found[-1]
        while here.node in goals and here.steps or rows and here.links:
            rows.insert(0, {"source": here.links[0].source, "target": here.links[0].target, **described(here.links)})
            here = here.via
        seen = {here.node: 0 for here in found}
        # An open end matters when it may mean something that leads to the goal.
        goals = {**{here.node: 1 for here in walk(links, sorted(goals), True, depth)[0]}, **goals}
    else:
        rows, beyond = table(nodes, found, starts, first, backwards, limit)
        seen = {**{row["node"]: row["n"] for row in reversed(rows)}, **dict.fromkeys(starts, 0)}
    loose = relevant(nodes, open_ends, seen, None if backwards else goals)
    defined = [place((int(first.partition(":")[0]), *span)) for span in nodes[first].spans]
    cited = {at.rpartition(":")[0] for row in rows for at in row["at"]} | {at.rpartition(":")[0] for at in defined}
    answer.update({"status": "no path" if goals and not rows else "ok", "node": first, "defined": defined,
                   "links" if goals else question: rows,
                   "open_ends": [{**row, "text": snapshot.spoken(row["text"])} for row in loose[:SHOWN]],
                   "sha256_starts": {name: snapshot.digests[name][:12] for name in sorted(cited)}, "coverage": coverage})
    more = {"beyond_limit": beyond, "open_ends_not_shown": max(0, len(loose) - SHOWN), "cut": cut}
    return {**answer, **{key: value for key, value in more.items() if value}}

