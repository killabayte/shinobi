#!/usr/bin/env python3
"""Install Shinobi and its required Exa plugin in Claude Code."""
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
    old = Path(os.getenv("SHINOBI_AGENT_DIR", "~/.agents")).expanduser() / "skills/shinobi"
    if (link.is_symlink() or link.exists()) and not (link.is_symlink() and link.resolve() == target):
        parser.error(f"{link} belongs to another installation. Left untouched.")
    if args.uninstall:
        if link.is_symlink():
            link.unlink()
        print("Shinobi unlinked. Shared Exa plugin left installed.")
        return
    try:
        exa.require(install=True)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(f"Claude Code with Exa is required. {exc}")
    if not link.is_symlink():
        link.parent.mkdir(parents=True, exist_ok=True)
        link.symlink_to(target, target_is_directory=True)
    if old.parent.resolve() != link.parent.resolve() and old.is_symlink() and old.resolve() == target:
        old.unlink()
    print(f"{link} -> {target}. Complete Exa authentication in Claude Code if prompted.")


if __name__ == "__main__":
    main()
