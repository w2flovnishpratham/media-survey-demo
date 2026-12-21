"""Run files on local disk. A future S3 version replaces this class."""
import json
import os
import shutil
import uuid
from pathlib import Path

INPUT_NAMES = {"agency_file": "Agency_Comments.xlsx", "client_file": "Client_Comments.xlsx"}


class LocalStorage:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def run_dir(self, run_id):
        return self.root / str(uuid.UUID(str(run_id)))  # only real UUIDs become paths

    def create(self, run_id, files):
        base = self.run_dir(run_id)
        for name in ("input", "working", "output", "logs"):
            (base / name).mkdir(parents=True)
        for role, data in files.items():
            (base / "input" / INPUT_NAMES[role]).write_bytes(data)

    def clear_results(self, run_id):
        for name in ("working", "output"):
            shutil.rmtree(self.run_dir(run_id) / name, ignore_errors=True)
            (self.run_dir(run_id) / name).mkdir()

    def resolve(self, run_id, relative):
        """Path of an output file, or None if it escapes output/ or does not exist."""
        output = (self.run_dir(run_id) / "output").resolve()
        path = (self.run_dir(run_id) / str(relative)).resolve()
        return path if path.is_relative_to(output) and path.is_file() else None

    def write_manifest(self, run_id, data):
        target = self.run_dir(run_id) / "manifest.json"
        temp = target.with_suffix(".tmp")
        temp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        os.replace(temp, target)
