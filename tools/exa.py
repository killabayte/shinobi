"""Check the official Claude Code plugin in the active configuration."""
import json
import subprocess

PLUGIN = "exa@claude-plugins-official"


def status():
    proc = subprocess.run(["claude", "plugin", "list", "--json"], check=True,
                          capture_output=True, text=True, timeout=45)
    data = json.loads(proc.stdout)
    if isinstance(data, dict):
        data = data.get("installed", data.get("plugins"))
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError("Unexpected Claude plugin list. Check your Claude Code version.")
    matches = [p for p in data if p.get("id") == PLUGIN]
    if not matches:
        return "missing"
    if all(p.get("enabled") is True and not p.get("errors") for p in matches):
        return "enabled"
    return "disabled or unhealthy"


def require(install=False):
    state = status()
    if install and state == "missing":
        subprocess.run(["claude", "plugin", "install", PLUGIN], check=True, timeout=180)
        state = status()
    if state != "enabled":
        raise ValueError(f"{PLUGIN} is {state}. Run install.py if missing, or enable it in /plugin.")
