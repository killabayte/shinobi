#!/usr/bin/env python3
"""Launch the Shogun and Niten pair, or start Shinobi in Claude Code."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import exa


def environment(config, name):
    profile = config["profiles"][name]
    author = profile.get("claude", config["claude"])
    model, effort = profile["reviewer"], profile["effort"]
    solo = config["solo"]
    settings = {"SHOGUN_PLANNER": author["model"], "SHOGUN_PLANNER_EFFORT": author["effort"],
                "CLAUDE_CODE_EFFORT_LEVEL": author["effort"],
                "SHOGUN_REVIEWER": model, "SHOGUN_REVIEWER_EFFORT": effort,
                "NITEN_REVIEW_MODEL": model, "NITEN_REVIEW_EFFORT": effort,
                "SHINOBI_MODEL": config["shinobi"]["model"], "SHINOBI_EFFORT": config["shinobi"]["effort"],
                "KAGAMI_MODEL": solo["model"], "KAGAMI_EFFORT": solo["kagami"]}
    for key, value in settings.items():
        if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:/-]*", value):
            raise ValueError(f"Invalid model setting for {key}")
    return settings


def check(settings):
    proc = subprocess.run(["codex", "debug", "models"], capture_output=True, text=True, timeout=30)
    if proc.returncode:
        raise ValueError("Cannot read the Codex catalog. Check your CLI version and /model.")
    models = json.loads(proc.stdout)["models"]
    for role, effort in (("SHOGUN_REVIEWER","SHOGUN_REVIEWER_EFFORT"),
                         ("NITEN_REVIEW_MODEL","NITEN_REVIEW_EFFORT"),
                         ("KAGAMI_MODEL","KAGAMI_EFFORT")):
        model = settings[role]
        entry = next((m for m in models if m["slug"] == model), None)
        if not entry:
            raise ValueError(f"{role}: {model} absent from this Codex catalog. No fallback applied.")
        if settings[effort] not in {v["effort"] for v in entry.get("supported_reasoning_levels", [])}:
            raise ValueError(f"{role}: {model} does not list {settings[effort]}")
    return "All three requested model and effort combinations are listed."


def research(profile, offline):
    root = Path(__file__).resolve().parents[1]
    skill = root / "skills/shinobi/SKILL.md"
    helper = skill.parent / "scripts/shinobi.py"
    private = Path(os.getenv("SHINOBI_HOME",
                   Path(os.getenv("XDG_STATE_HOME", Path.home()/".local/state"))/"shinobi")).expanduser().resolve()
    if private.is_relative_to(Path.cwd().resolve()):
        raise ValueError("Set SHINOBI_HOME outside the target repository")
    private.mkdir(parents=True, exist_ok=True, mode=0o700)
    exa.require()
    model, effort = profile["model"], profile["effort"]
    if not re.fullmatch(r"claude-opus-[a-zA-Z0-9.-]+", model) or effort != "xhigh":
        raise ValueError("Shinobi requires Claude Opus with xhigh effort")
    blocked = "Agent,Task,WebSearch" + (",WebFetch,mcp__plugin_exa_exa,mcp__exa" if offline else "")
    instruction = skill.read_text(encoding="utf-8").replace("scripts/shinobi.py", str(helper))
    policy = ("Local sources only. Pass --offline to init. Never call external tools."
              if offline else "Exa is required for all public searches.")
    argv = ["claude", "--model", model, "--effort", effort, "--append-system-prompt",
            instruction + "\nSession policy: " + policy, "--add-dir", str(private),
            "--disallowedTools", blocked]
    env = {**os.environ, "SHINOBI_HOME": str(private), "SHINOBI_MODEL": model,
           "SHINOBI_EFFORT": effort, "CLAUDE_CODE_EFFORT_LEVEL": effort}
    os.execvpe("claude", argv, env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", nargs="?", default="candidate")
    parser.add_argument("--config", type=Path, default=Path(__file__).resolve().parents[1] / "models.json")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--show", action="store_true", help="print resolved settings without calling a model")
    mode.add_argument("--check", action="store_true", help="check local Codex catalog, without generating tokens")
    mode.add_argument("--shinobi", action="store_true", help="start a single Claude Code researcher here")
    parser.add_argument("--offline", action="store_true", help="turn off web search for Shinobi")
    args = parser.parse_args()
    if args.offline and not args.shinobi:
        parser.error("--offline requires --shinobi")
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        if args.shinobi:
            return research(config["shinobi"], args.offline)
        settings = environment(config, args.profile)
        if args.show:
            print(json.dumps(settings, indent=2))
        elif args.check:
            print(check(settings))
        else:
            print(f"Claude {settings['SHOGUN_PLANNER']} / Codex {settings['SHOGUN_REVIEWER']}", file=sys.stderr, flush=True)
            os.execvpe("claude", ["claude", "--model", settings["SHOGUN_PLANNER"], "--effort",
                                  settings["SHOGUN_PLANNER_EFFORT"]], {**os.environ, **settings})
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
        sys.exit(f"session: {exc}")


if __name__ == "__main__":
    main()
