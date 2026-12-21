"""Where the run records live."""
import json
from pathlib import Path


def load_run(home, run_id):
    """Read one run record from the run folder."""
    with open(Path(home) / f"{run_id}.json", encoding="utf-8") as handle:
        return json.load(handle)
