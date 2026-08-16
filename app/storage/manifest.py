"""Dataset Manifest schema (PROJECT.md §1.5).

Manifest is the single source of truth for a dataset version.
Filesystem = source of truth; SQLite is only an index (design principle #2/#7).
"""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ClassDef(BaseModel):
    id: int
    name: str


class AnnotationEntry(BaseModel):
    id: str
    source: str  # teacher | student | human | imported | derived
    model_version: Optional[str] = None
    class_id: int
    bbox: List[float] = Field(..., min_length=4, max_length=4)  # normalized [x, y, w, h]

    @field_validator("bbox")
    @classmethod
    def _bbox_normalized(cls, v: List[float]) -> List[float]:
        if any(not (0.0 <= x <= 1.0) for x in v):
            raise ValueError("bbox values must be normalized to [0, 1]")
        return v


class ImageEntry(BaseModel):
    id: str  # sha256:<hash> or unique id
    path: str
    width: int
    height: int
    annotations: List[AnnotationEntry] = Field(default_factory=list)


class ParentRef(BaseModel):
    dataset_id: str
    version: str


class DatasetManifest(BaseModel):
    schema_version: str = "1.0"
    dataset_id: str
    version: str
    project_id: str
    parent: Optional[ParentRef] = None
    purpose: str  # training | review | independent_test | gt_training | ...
    data_root: Optional[str] = None  # absolute data dir this version points to
    classes: List[ClassDef]
    images: List[ImageEntry] = Field(default_factory=list)