#!/usr/bin/env python3
"""Link the Shinobi skill into Claude Code. Public research also needs the official Exa plugin."""
import argparse
import os
from pathlib import Path
import subprocess
from tools import exa


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    target = Path(__file__).resolve().parent / "skills/shinobi"
    link = Path(os.getenv("CLAUDE_CONFIG_DIR", "~/.claude")).expanduser() / "skills/shinobi"
    if (link.is_symlink() or link.exists()) and not (link.is_symlink() and link.resolve() == target):
        parser.error(f"{link} belongs to another installation. Left untouched.")
    if args.uninstall:
        if link.is_symlink():
            link.unlink()
        print("Shinobi unlinked.")
        return
    if not link.is_symlink():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target, target_is_directory=True)
    print(f"Shinobi available at {link}.")
    try:
        state = exa.status()
    except (OSError, ValueError, subprocess.SubprocessError):
        state = "unknown, because the claude command did not answer"
    if state == "enabled":
        print("Exa plugin enabled. Sign in to it in Claude Code with /mcp if it asks.")
    else:
        print(f"Exa plugin {state}. Public research needs it: run `claude plugin install {exa.PLUGIN}`, "
              "or enable it in /plugin. Local-only research works without it.")


if __name__ == "__main__":
    main()
