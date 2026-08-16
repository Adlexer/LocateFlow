"""Artifact Store tests (PROJECT.md §1.27, §3.2 immutability, §6.1)."""
import pytest

from app.storage.artifact_store import ArtifactStore
from app.storage.manifest import ClassDef, DatasetManifest


def _manifest(version: str = "v1") -> DatasetManifest:
    return DatasetManifest(
        dataset_id="elevator_tw",
        version=version,
        project_id="elevator_two_wheel",
        purpose="training",
        classes=[ClassDef(id=0, name="scooter"), ClassDef(id=1, name="bicycle")],
    )


def test_layout_created(tmp_path):
    store = ArtifactStore(tmp_path)
    for rel in [
        "data/datasets", "data/manifests", "data/annotations",
        "data/reviews", "data/ground_truth",
        "models/teachers", "models/students", "models/exports",
        "runs", "reports", "index",
    ]:
        assert (tmp_path / rel).is_dir(), rel


def test_manifest_write_read(tmp_path):
    store = ArtifactStore(tmp_path)
    store.write_manifest(_manifest())
    m = store.read_manifest("elevator_tw", "v1")
    assert m.dataset_id == "elevator_tw" and m.version == "v1"
    assert store.list_manifests() == [("elevator_tw", "v1")]


def test_immutable_version_refuses_change(tmp_path):
    store = ArtifactStore(tmp_path)
    store.write_manifest(_manifest())
    changed = _manifest()
    changed.classes = [ClassDef(id=0, name="scooter"), ClassDef(id=1, name="bicycle"), ClassDef(id=2, name="car")]
    with pytest.raises(ValueError):
        store.write_manifest(changed)


def test_same_content_is_idempotent(tmp_path):
    store = ArtifactStore(tmp_path)
    store.write_manifest(_manifest())
    store.write_manifest(_manifest())  # identical -> OK (idempotent)


def test_sha256(tmp_path):
    p = tmp_path / "a.bin"
    p.write_bytes(b"hello")
    assert ArtifactStore.sha256_file(p) == ArtifactStore.sha256_bytes(b"hello")