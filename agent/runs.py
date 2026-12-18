"""A log of every time the agent planned: when, why, with which settings, and what it decided."""

import json
from pathlib import Path

DEFAULT_PATH = Path("state/runs.jsonl")


class RunLog:
    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = Path(path)

    def add(self, run: dict) -> dict:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(json.dumps(run, default=str) + "\n")
        return run

    def all(self) -> list[dict]:
        """Newest first."""
        if not self.path.exists():
            return []
        lines = self.path.read_text().splitlines()
        return [json.loads(line) for line in reversed(lines) if line.strip()]

    def get(self, run_id: str) -> dict:
        for run in self.all():
            if run["id"] == run_id:
                return run
        raise KeyError(f"No run {run_id}")

    def latest(self) -> dict | None:
        runs = self.all()
        return runs[0] if runs else None
