#!/usr/bin/env python3
import json
from pathlib import Path
import sys

plugin = "exa@claude-plugins-official"
state = Path(__file__).with_name("plugin-state")
assert sys.argv[1:] == ["plugin", "list", "--json"], sys.argv
print(json.dumps([dict(id=plugin, enabled=state.read_text() == "enabled")] if state.exists() else []))
