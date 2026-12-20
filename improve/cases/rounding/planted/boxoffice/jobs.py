"""Small jobs that a cash desk runs on its own when it closes."""
import importlib
import json
from pathlib import Path

DESK_FILE = Path("/etc/boxoffice/desk.json")


def run(cents):
    """Pass the till's amount through the steps of this desk, in order."""
    for step in json.loads(DESK_FILE.read_text())["steps"]:
        module, name = step.split(":")
        cents = getattr(importlib.import_module(module), name)(cents)
    return cents
