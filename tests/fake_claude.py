#!/usr/bin/env python3
import json
import os
from pathlib import Path
import sys

plugin = "exa@claude-plugins-official"
state = Path(__file__).with_name("plugin-state")
args = sys.argv[1:]
if args == ["plugin","list","--json"]:
    print(json.dumps([dict(id=plugin,enabled=state.read_text()=="enabled")] if state.exists() else []))
elif args == ["plugin","install",plugin]:
    assert not state.exists()
    state.write_text("enabled")
else:
    assert os.environ["CLAUDE_CODE_EFFORT_LEVEL"] == "xhigh"
    print(json.dumps(args))
