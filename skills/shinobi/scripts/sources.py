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
SENSITIVE = re.compile(
    r"-----BEGIN (?:[A-Z ]+ )?PRIVATE KEY-----|(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]{20,}|"
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|://[^/\s]+:[^/\s]+@|"
    r"(?i:\b(?:password|api[_-]?key|access[_-]?token|client[_-]?secret)\b\s*[:=]\s*['\"]?[\w/+=.-]{10,})")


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
    proc = subprocess.run(["git", "-C", str(root), "--no-optional-locks", *args],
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


def read(root, names, name):
    path = Path(root) / name
    if (name not in names or PRIVATE.search(name) or Path(name).is_absolute()
            or ".." in Path(name).parts or path.resolve() != path or not path.is_file()
            or path.stat().st_size > LIMIT):
        raise ValueError("Use a tracked, ordinary, non-sensitive text file under the chosen root")
    raw = path.read_bytes()
    if b"\x00" in raw or len(raw) > LIMIT:
        raise ValueError("Binary or oversized file")
    return raw.decode("utf-8").splitlines(), hashlib.sha256(raw).hexdigest()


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


def scan(repos, term, limit):
    """At most one hit per text file, separately bounded per repository."""
    if not 1 <= limit <= 200:
        raise ValueError("limit must be between 1 and 200")
    result = []
    for i, repo in enumerate(repos, 1):
        hits, skipped = [], 0
        names = tracked(repo["root"])
        for name in sorted(names):
            if PRIVATE.search(name) or SENSITIVE.search(name):
                skipped += 1
                continue
            if not term:
                hits.append({"path": name})
            else:
                try:
                    lines, digest = read(repo["root"], names, name)
                except (OSError, ValueError, RuntimeError):
                    skipped += 1
                    continue
                for n, line in enumerate(lines, 1):
                    if term.casefold() in line.casefold() and not SENSITIVE.search(line):
                        hits.append({"path": name, "line": n, "text": line[:240], "sha256": digest})
                        break
            if len(hits) == limit:
                break
        result.append({"repo": i, "hits": hits, "skipped": skipped, "limit_reached": len(hits) == limit})
    return result
