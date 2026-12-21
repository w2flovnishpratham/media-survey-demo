"""Run history in SQLite."""
import json
import sqlite3
import time
from contextlib import closing

JSON_FIELDS = ("campaigns", "summary", "artifacts", "callback")


class Jobs:
    def __init__(self, path):
        self.path = str(path)
        with self._db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY, status TEXT NOT NULL, stage TEXT, created_at REAL NOT NULL,
                started_at REAL, finished_at REAL, error TEXT, agency_name TEXT, client_name TEXT,
                campaigns TEXT, summary TEXT, artifacts TEXT, callback TEXT)""")

    def _db(self):
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        return closing(db)

    @staticmethod
    def _encode(fields):
        return {k: json.dumps(v) if k in JSON_FIELDS and v is not None else v for k, v in fields.items()}

    @staticmethod
    def _decode(row):
        return {k: json.loads(row[k]) if k in JSON_FIELDS and row[k] else row[k] for k in row.keys()}

    def add(self, run_id, **fields):
        data = self._encode({"id": run_id, "status": "VALIDATED", "created_at": time.time(), **fields})
        with self._db() as db:
            db.execute(f"INSERT INTO runs ({','.join(data)}) VALUES ({','.join('?' * len(data))})", list(data.values()))

    def update(self, run_id, only_if=None, **fields):
        """Atomic update; with only_if, applies only from those states. Returns True if applied."""
        data = self._encode(fields)
        sql = f"UPDATE runs SET {','.join(k + '=?' for k in data)} WHERE id=?"
        args = [*data.values(), run_id]
        if only_if:
            sql += f" AND status IN ({','.join('?' * len(only_if))})"
            args += only_if
        with self._db() as db:
            return db.execute(sql, args).rowcount == 1

    def save_callback(self, run_id, payload):
        """First callback wins; repeats are ignored."""
        with self._db() as db:
            return db.execute("UPDATE runs SET callback=? WHERE id=? AND status='RUNNING' AND callback IS NULL",
                              (json.dumps(payload), run_id)).rowcount == 1

    def get(self, run_id):
        with self._db() as db:
            row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        return self._decode(row) if row else None

    def all(self):
        with self._db() as db:
            return [self._decode(r) for r in db.execute("SELECT * FROM runs ORDER BY created_at DESC").fetchall()]

    def fail_interrupted(self):
        ids = [r["id"] for r in self.all() if r["status"] in ("QUEUED", "RUNNING")]
        for run_id in ids:
            self.update(run_id, status="FAILED", finished_at=time.time(),
                        error="The server stopped while this run was in progress. Upload the files again.")
        return ids
