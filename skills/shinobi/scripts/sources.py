"""Read scoped Git working trees. Never execute project code or follow symlinks."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

LIMIT = 2 * 1024 * 1024
PRIVATE = re.compile(
    r"(^|/)(\.git|\.shogun|\.shinobi|\.env([.-].*)?|\.aws|\.ssh|\.gnupg|\.kube|"
    r"\.npmrc|\.netrc|\.pypirc|\.docker|kubeconfig|id_(rsa|ed25519)|"
    r"[^/]*(credential|secret|\.tfstate)[^/]*|[^/]*\.(key|pem|p12|pfx|jks|tfvars))(/|$)", re.I)
KEY = (r"(?<![a-z0-9])(?:[a-z0-9]+[_-])*(?:password|passwd|api[_-]?key|access[_-]?token|client[_-]?secret|"
       r"secret[_-]access[_-]key|secret|token)['\"]?[ \t]*[:=][ \t]*")
SENSITIVE = re.compile(
    r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|"
    r"(?<![A-Za-z0-9])(?:gh[pousr]_|github_pat_|sk-|xox[abprs]-)[A-Za-z0-9_-]{20,}|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|://[^/\s]+:[^/\s]+@|"
    r"(?i:\bbearer[ \t]+[A-Za-z0-9._~+/-]{20,})|"
    # A key name, optionally prefixed, then a literal: quoted (not a template or variable), or holding
    # a digit, or filling its line without being a dotted reference such as var.db_password.
    # Lines may end in CRLF.
    r"(?i:" + KEY + r"(?:['\"](?![{$%<])[^'\"\s]{10,}['\"]|(?=[\w/+=.-]*\d)[\w/+=.-]{10,}))|"
    r"(?im:^[ \t]*(?:export[ \t]+|-[ \t]+)?['\"]?" + KEY +
    r"(?![A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+[ \t\r]*$)[\w/+=-][\w/+=.-]{9,}[ \t\r]*$)")


class Refused(ValueError):
    """A file that Shinobi does not read. `why` names the rule without naming the file."""

    def __init__(self, why, message):
        super().__init__(message)
        self.why = why


def clean(value, label="text"):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError(f"Expected nonempty {label}")
    if SENSITIVE.search(value):
        raise ValueError(f"Possible credential in {label}. Redact it first.")
    return value


def public_url(value):
    url = urlsplit(clean(value, "source URL"))
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or any(c.isspace() for c in value) or url.password):
        raise ValueError("Use a canonical HTTPS source URL without credentials")
    return value


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    # A repository's own config can name an fsmonitor hook, which `ls-files` and `status` would run.
    proc = subprocess.run(["git", "-C", str(root), "--no-optional-locks", "-c", "core.fsmonitor=", *args],
                          capture_output=True, env=env, timeout=40)
    if proc.returncode:
        raise ValueError(f"Cannot read Git repository at {root} with {args[0]}")
    return proc.stdout


def repository(path):
    root = Path(path).expanduser().resolve(strict=True)
    top = Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel")).rstrip("\n")).resolve()
    if top != root:
        raise ValueError(f"Pass the repository root explicitly: {top}")
    return {"root": str(root), "head": git(root, "rev-parse", "--revs-only", "HEAD").decode().strip()}


def tracked(root):
    return {os.fsdecode(name) for name in git(root, "ls-files", "-z", "--cached").split(b"\0") if name}


def private(name):
    return bool(PRIVATE.search(name) or SENSITIVE.search(name))


def screened(root, names, name):
    """The exact text of an eligible file and the hash of its bytes."""
    path = Path(root) / name
    if Path(name).is_absolute() or ".." in Path(name).parts or name not in names:
        raise ValueError(f"{name} is not a tracked file of this repository")
    if private(name):
        raise Refused("private path", f"{name} matches a private path rule. Cite it as internal evidence (I1) "
                                      "by path and line, without the value, or ask the user.")
    if path.resolve() != path or not path.is_file():
        raise Refused("not an ordinary file", f"{name} is a symlink or not an ordinary file")
    raw = path.read_bytes() if path.stat().st_size <= LIMIT else b"\x00"
    if b"\x00" in raw:
        raise Refused("binary or larger than 2 MiB", f"{name} is binary or larger than 2 MiB")
    text = raw.decode("utf-8")
    # A handoff gives Shogun the whole file, not just the cited lines.
    if SENSITIVE.search(text):
        raise Refused("possible credential", f"{name} holds a possible credential. Cite it as internal evidence (I1) "
                                             "by path and line, without the value.")
    return text, hashlib.sha256(raw).hexdigest()


def read(root, names, name):
    text, digest = screened(root, names, name)
    return text.splitlines(), digest


def uncommitted(root, names):
    """Cited files whose working copy differs from HEAD."""
    if not names:
        return set()
    out = git(root, "status", "--porcelain", "-z", "--untracked-files=no", "--", *names)
    return {os.fsdecode(entry[3:]) for entry in out.split(b"\0") if len(entry) > 3}


def selection(repos, index, name, start, end, cache=None):
    if not isinstance(index, int) or isinstance(index, bool) or not 1 <= index <= len(repos):
        raise ValueError("Use a 1-based repository number")
    root = repos[index-1]["root"]
    if cache is None:
        cache = {}
    if root not in cache:
        cache[root] = tracked(root)
    lines, digest = read(root, cache[root], clean(name, "file name"))
    if (type(start) != int or type(end) != int or not 1 <= start <= end <= len(lines)
            or end - start >= 120):
        raise ValueError("Choose 1 to 120 existing lines, starting at line 1")
    excerpt = clean("\n".join(lines[start-1:end]), "excerpt")
    if len(excerpt) > 12000:
        raise ValueError("Select a shorter excerpt")
    return {"repo": index, "path": name, "start": start, "end": end, "sha256": digest,
            "excerpt": excerpt}
