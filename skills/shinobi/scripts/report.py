"""Turn evidence into a short brief and a verifiable, self-contained index."""
from datetime import date, datetime, timezone
import json
from pathlib import Path
import re

from sources import clean, public_url, selection, uncommitted

KINDS = ("fact", "requirement", "risk", "alternative", "conflict", "assumption")
# How far an existing option meets the request. A brief never says that nothing exists.
COVERAGE = {"full": "full coverage", "partial": "partial coverage", "none": "no confirmed match"}


def check_local(repos, sources):
    cache, paths = {}, []
    for key, old in sources.items():
        if old["kind"] != "local":
            continue
        data = selection(repos, old["repo"], old["path"], old["start"], old["end"], cache)
        if old["sha256"] != data["sha256"] or data["excerpt"] != old["excerpt"]:
            raise ValueError(f"Source {key} changed. Read it again and submit a revised report.")
        paths.append(Path(repos[old["repo"]-1]["root"]) / old["path"])
    return list(dict.fromkeys(paths))


def drifted(repos, sources):
    """The local sources that no longer match what was pinned, without stopping at the first."""
    stale, cache = [], {}
    for key, old in sources.items():
        if old["kind"] != "local":
            continue
        try:
            data = selection(repos, old["repo"], old["path"], old["start"], old["end"], cache)
        except (OSError, ValueError):
            stale.append(key)
            continue
        if old["sha256"] != data["sha256"] or data["excerpt"] != old["excerpt"]:
            stale.append(key)
    return stale


def external(key, item):
    if not re.fullmatch(r"[WPI][1-9]\d*", key):
        raise ValueError("Use W1, P1 or I1 for web, academic or internal evidence")
    kind = {"W": "web", "P": "paper", "I": "internal"}[key[0]]
    result = {"kind": kind}
    for field in ("title", "locator", "version", "accessed", "note"):
        result[field] = clean(item[field], field).strip()
    if date.fromisoformat(result["accessed"]) > datetime.now(timezone.utc).date():
        raise ValueError("Source access date is in the future")
    if kind != "internal":
        public_url(result["locator"])
        if item.get("quote") is not None:
            result["quote"] = clean(item["quote"], "quote").strip()
            if len(result["quote"]) > 400:
                raise ValueError(f"Keep the quote of {key} within 400 characters")
    return result


def render(state, payload):
    clean(json.dumps(payload, ensure_ascii=False), "research report")
    if not isinstance(payload, dict) or not isinstance(payload.get("no_match", {}), dict):
        raise ValueError("Expected an object with optional no_match mapping")
    summary = clean(payload["summary"], "summary")
    sources = {f"T{i}": dict(turn, kind="user") for i, turn in enumerate(state["turns"], 1)}
    other = payload["sources"]
    if not isinstance(other, dict):
        raise ValueError("sources must be an object")
    for key, item in other.items():
        sources[key] = external(key, item)
    web = any(v["kind"] in ("web", "paper") for v in sources.values())
    if web and state["offline"]:
        raise ValueError("Offline research cannot claim public search results")
    if not web:
        clean(payload.get("web_skip"), "reason in web_skip for no web sources")
    lines = ["# Shinobi research", "", summary, "", "## Findings", ""]
    used = set()
    findings = payload["findings"]
    if not isinstance(findings, list) or not findings:
        raise ValueError("Supply at least one sourced finding")
    for item in findings:
        kind = item["kind"]
        if kind not in KINDS:
            raise ValueError("Use one of these finding kinds: " + ", ".join(KINDS))
        refs = item["refs"]
        if not isinstance(refs, list) or not refs:
            raise ValueError("Every finding needs references")
        for key in refs:
            if key in state["local"]:
                sources[key] = dict(state["local"][key])
            if key not in sources:
                raise ValueError(f"Unknown evidence ID {key}")
            used.add(key)
        cited = {sources[key]["kind"] for key in refs}
        if kind == "fact" and cited == {"user"}:
            # Keep the brief faithful when the researcher mislabels a requirement.
            kind = item["kind"] = "requirement"
        if kind == "requirement" and "user" not in cited:
            raise ValueError("A requirement cites the user turn that states it")
        if kind == "conflict" and len(set(refs)) < 2:
            raise ValueError("Name both sides of a conflict")
        label = kind.title()
        if "coverage" in item:
            if kind != "alternative" or item["coverage"] not in COVERAGE:
                raise ValueError("Only an alternative takes coverage, one of: " + ", ".join(COVERAGE))
            if "user" not in cited or cited == {"user"}:
                raise ValueError("Coverage cites the user turn it answers and a source beyond the user's words")
            label += ", " + COVERAGE[item["coverage"]]
        claim, impact = clean(item["claim"]), clean(item["impact"])
        lines += [f"- **{label}** [{', '.join(refs)}] {claim} {impact}"]
    if set(other) - used:
        raise ValueError("Cite each external source or remove unused entries")
    lines += ["", "## Coverage", ""]
    if not web:
        lines += ["- Public research skipped. " + payload["web_skip"]]
    for i, repo in enumerate(state["repos"], 1):
        if not any(v.get("repo") == i for v in sources.values()):
            note = clean(payload.get("no_match", {}).get(str(i)), f"no_match reason for repo {i}")
            lines += [f"- Repository {i} had no cited files. {note}"]
        else:
            lines += [f"- Repository {i} ({Path(repo['root']).name})"]
    if not isinstance(payload["gaps"], list):
        raise ValueError("gaps must be an array")
    blockers = []
    if payload["gaps"]:
        lines += ["", "## Remaining uncertainty", ""]
    for gap in payload["gaps"]:
        if type(gap["blocking"]) is not bool:
            raise ValueError("blocking must be a boolean")
        question, impact = clean(gap["question"]), clean(gap["impact"])
        if gap["blocking"]:
            blockers.append(question)
        lines += [f"- {'Blocking' if gap['blocking'] else 'Advisory'} — {question} {impact}"]
    for i, repo in enumerate(state["repos"], 1):
        cited = [v for v in sources.values() if v["kind"] == "local" and v["repo"] == i]
        dirty = uncommitted(repo["root"], sorted({v["path"] for v in cited}))
        for item in cited:
            item["committed"] = item["path"] not in dirty
    lines += ["", "## Evidence", "", "See evidence.json for excerpts and original requests.", ""]
    for key, item in sources.items():
        if item["kind"] == "local":
            loc = f"repo {item['repo']}, {item['path']} lines {item['start']}–{item['end']}"
            loc += "" if item["committed"] else " (uncommitted change)"
        elif item["kind"] == "user":
            loc = f"User message {key[1:]}"
        else:
            loc = f"{item['title']} ({item['version']}, accessed {item['accessed']}) — {item['locator']}"
            loc += f' — "{item["quote"]}"' if item.get("quote") else ""
        lines.append(f"- [{key}] {loc}")
    brief = "\n".join(lines) + "\n"
    if len(brief) > 16000:
        raise ValueError("Keep the brief within 16000 characters. Move details into source notes.")
    check_local(state["repos"], sources)
    index = {"schema": "shinobi/v1", "repos": state["repos"], "sources": sources,
             "findings": findings, "gaps": payload["gaps"], "summary": summary,
             "web_skip": payload.get("web_skip") if not web else None,
             "no_match": payload.get("no_match", {})}
    return brief, index, blockers
