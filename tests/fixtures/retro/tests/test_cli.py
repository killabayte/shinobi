import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CommandLine(unittest.TestCase):
    def test_retro_from_the_command_line(self):
        with tempfile.TemporaryDirectory() as home:
            Path(home, "7.json").write_text(json.dumps({"steps": [{"name": "build", "seconds": 9}]}))
            done = subprocess.run([sys.executable, "-m", "runlog.cli", "--home", home, "retro", "7"],
                                  capture_output=True, text=True, check=True)
        self.assertEqual(done.stdout, "build: 9 s\n")
