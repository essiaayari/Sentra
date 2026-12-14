import os
import sqlite3
from pathlib import Path
from .schemas import EvaluationRun

class RunStore:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.getenv("SENTRA_DB","sentra.sqlite3"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as con:
            con.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL)")
    def connect(self):
        return sqlite3.connect(self.path, timeout=10)
    def save(self, run: EvaluationRun):
        with self.connect() as con:
            con.execute("INSERT INTO runs VALUES (?, ?, ?)", (run.id,run.created_at,run.model_dump_json()))
    def get(self, run_id: str) -> EvaluationRun | None:
        with self.connect() as con:
            row = con.execute("SELECT payload FROM runs WHERE id=?", (run_id,)).fetchone()
        return EvaluationRun.model_validate_json(row[0]) if row else None
    def list(self, limit: int = 50):
        with self.connect() as con:
            rows = con.execute("SELECT payload FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [EvaluationRun.model_validate_json(row[0]) for row in rows]
