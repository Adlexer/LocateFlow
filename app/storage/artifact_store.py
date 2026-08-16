"""Artifact Store (PROJECT.md §1.27).

Layout (repo root = locateflow root):
  data/{datasets,manifests,annotations,reviews,ground_truth}
  models/{teachers,students,exports}
  runs/<run_id>/
  reports/
  index/locateflow.sqlite   <- index only, rebuildable via reindex()

Immutability: a dataset version, once written with different content, is refused.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from app.storage.manifest import DatasetManifest

_LAYOUT: dict[str, list[str]] = {
    "data": ["datasets", "manifests", "annotations", "reviews", "ground_truth"],
    "models": ["teachers", "students", "exports"],
    "runs": [],
    "reports": [],
    "index": [],
}


class ArtifactStore:
    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()
        self.ensure_layout()

    def ensure_layout(self) -> None:
        for top, subs in _LAYOUT.items():
            if subs:
                for sub in subs:
                    (self.root / top / sub).mkdir(parents=True, exist_ok=True)
            else:
                (self.root / top).mkdir(parents=True, exist_ok=True)

    # --- path resolvers ---
    def manifest_path(self, dataset_id: str, version: str) -> Path:
        return self.root / "data" / "manifests" / dataset_id / f"{version}.json"

    def run_dir(self, run_id: str) -> Path:
        return self.root / "runs" / run_id

    # --- manifest I/O ---
    def write_manifest(self, manifest: DatasetManifest) -> Path:
        path = self.manifest_path(manifest.dataset_id, manifest.version)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = manifest.model_dump_json(indent=2)
        if path.exists() and path.read_text(encoding="utf-8").strip() != payload.strip():
            raise ValueError(
                f"Dataset version already exists with different content (immutable): {path}"
            )
        path.write_text(payload, encoding="utf-8")
        return path

    def read_manifest(self, dataset_id: str, version: str) -> DatasetManifest:
        return DatasetManifest.model_validate_json(
            self.manifest_path(dataset_id, version).read_text(encoding="utf-8")
        )

    def list_manifests(self) -> list[tuple[str, str]]:
        """Return [(dataset_id, version)] sorted."""
        base = self.root / "data" / "manifests"
        out: list[tuple[str, str]] = []
        if base.is_dir():
            for d in sorted(base.iterdir()):
                if d.is_dir():
                    for v in sorted(d.glob("*.json")):
                        out.append((d.name, v.stem))
        return out

    # --- checksums (PROJECT.md §3.3) ---
    @staticmethod
    def sha256_file(path: Path) -> str:
        h = hashlib.sha256()
        with Path(path).open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def sha256_bytes(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()