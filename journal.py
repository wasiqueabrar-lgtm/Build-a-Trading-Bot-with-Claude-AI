"""journal.py - write down everything the bot does."""
import json
import time
from pathlib import Path


class Journal:
    def __init__(self, path="journal.jsonl"):
        self.path = Path(path)

    def log(self, event, **fields):
        row = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"),
               "event": event, **fields}
        with self.path.open("a") as f:
            f.write(json.dumps(row, default=str) + "\n")

    def rows(self):
        if not self.path.exists():
            return []
        with self.path.open() as f:
            return [json.loads(x) for x in f if x.strip()]

    def paper_days(self):
        """How many different days ran in paper mode?"""
        days = {r["ts"][:10] for r in self.rows()
                if r["event"] == "cycle"
                and r.get("mode") == "paper"}
        return len(days)
