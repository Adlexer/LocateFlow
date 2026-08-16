"""Manifest schema tests (PROJECT.md §1.5 / §6.1)."""
import pytest

from app.storage.manifest import AnnotationEntry, ClassDef, DatasetManifest, ImageEntry


def _manifest() -> DatasetManifest:
    return DatasetManifest(
        dataset_id="elevator_tw",
        version="v1",
        project_id="elevator_two_wheel",
        purpose="training",
        classes=[ClassDef(id=0, name="scooter"), ClassDef(id=1, name="bicycle")],
        images=[
            ImageEntry(
                id="sha256:abc",
                path="C:/Data/elevator/tw/0001.jpg",
                width=1920,
                height=1080,
                annotations=[
                    AnnotationEntry(
                        id="ann_000001", source="human", model_version=None,
                        class_id=0, bbox=[0.1, 0.2, 0.3, 0.4],
                    )
                ],
            )
        ],
    )


def test_manifest_roundtrip():
    m = _manifest()
    m2 = DatasetManifest.model_validate_json(m.model_dump_json())
    assert m2 == m
    assert m2.images[0].annotations[0].source == "human"


def test_bbox_must_be_len4():
    with pytest.raises(Exception):
        AnnotationEntry(id="a", source="human", class_id=0, bbox=[0.1, 0.2])


def test_bbox_normalized_range():
    with pytest.raises(Exception):
        AnnotationEntry(id="a", source="human", class_id=0, bbox=[0.1, 0.2, 0.3, 2.0])


def test_empty_image_supported():
    m = _manifest()
    m.images.append(ImageEntry(id="sha256:empty", path="C:/Data/empty.jpg", width=640, height=480))
    m2 = DatasetManifest.model_validate_json(m.model_dump_json())
    assert len(m2.images) == 2
    assert m2.images[1].annotations == []