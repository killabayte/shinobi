import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

from runlog.cli import retro_command


class Retro(unittest.TestCase):
    def test_retro_prints_steps_in_order(self):
        with tempfile.TemporaryDirectory() as home:
            Path(home, "7.json").write_text(json.dumps({"steps": [
                {"name": "test", "seconds": 4, "needs": ["build"]}, {"name": "build", "seconds": 9}]}))
            out = io.StringIO()
            with redirect_stdout(out):
                retro_command(SimpleNamespace(home=home, id="7"))
        self.assertEqual(out.getvalue(), "build: 9 s\ntest: 4 s\n")
