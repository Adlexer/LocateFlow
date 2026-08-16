"""SQLite index (design principle #7: SQLite is an index, NOT the source of truth).

Delete-safe: the full index can be rebuilt from the filesystem via reindex().
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    classes TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS datasets (
    dataset_id TEXT NOT NULL,
    version TEXT NOT NULL,
    project_id TEXT,
    purpose TEXT,
    sha256 TEXT,
    manifest_path TEXT,
    PRIMARY KEY (dataset_id, version)
);
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    state TEXT NOT NULL,
    created_at TEXT NOT NULL,
    meta TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS models (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    state TEXT NOT NULL,
    sha256 TEXT
);
CREATE TABLE IF NOT EXISTS artifacts (
    path TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    sha256 TEXT
);
"""


class SqliteIndex:
    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    # --- projects ---
    def upsert_project(self, project_id: str, name: str, classes: list[dict]) -> None:
        self._conn.execute(
            "INSERT INTO projects(id,name,classes,created_at) VALUES(?,?,?,datetime('now')) "
            "ON CONFLICT(id) DO UPDATE SET name=excluded.name, classes=excluded.classes",
            (project_id, name, json.dumps(classes, ensure_ascii=False)),
        )
        self._conn.commit()

    def list_projects(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT id,name,classes,created_at FROM projects ORDER BY created_at"
        ).fetchall()
        return [
            {"id": r[0], "name": r[1], "classes": json.loads(r[2]), "created_at": r[3]}
            for r in rows
        ]

    def get_project(self, project_id: str) -> dict | None:
        row = self._conn.execute(
            "SELECT id,name,classes,created_at FROM projects WHERE id=?", (project_id,)
        ).fetchone()
        if row is None:
            return None
        return {"id": row[0], "name": row[1], "classes": json.loads(row[2]), "created_at": row[3]}

    # --- datasets ---
    def upsert_dataset(
        self,
        dataset_id: str,
        version: str,
        project_id: str | None,
        purpose: str,
        sha256: str | None,
        manifest_path: str,
    ) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO datasets(dataset_id,version,project_id,purpose,sha256,manifest_path) "
            "VALUES(?,?,?,?,?,?)",
            (dataset_id, version, project_id, purpose, sha256, manifest_path),
        )
        self._conn.commit()

    def list_datasets(self) -> list[dict]:
        rows = self._conn.execute(
            "SELECT dataset_id,version,project_id,purpose,sha256,manifest_path "
            "FROM datasets ORDER BY dataset_id,version"
        ).fetchall()
        return [
            {
                "dataset_id": r[0],
                "version": r[1],
                "project_id": r[2],
                "purpose": r[3],
                "sha256": r[4],
                "manifest_path": r[5],
            }
            for r in rows
        ]

    # --- reindex from filesystem (SQLite is disposable) ---
    def reindex(self, store) -> None:
        self._conn.execute("DELETE FROM datasets")
        self._conn.execute("DELETE FROM projects")
        for dataset_id, version in store.list_manifests():
            m = store.read_manifest(dataset_id, version)
            path = store.manifest_path(dataset_id, version)
            self.upsert_dataset(
                dataset_id,
                version,
                m.project_id,
                m.purpose,
                store.sha256_file(path),
                str(path),
            )
        self._conn.commit()