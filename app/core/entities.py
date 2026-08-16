"""Layer 0 Domain - core entities.

Pure Python (dataclasses). Layer 0 must NOT depend on FastAPI / shell /
Agent / Ultralytics / LocateAnything (PROJECT.md §1.2).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from app.core.enums import (
    DecisionType,
    ModelState,
    ReasonType,
    RunState,
    SourceType,
    StageName,
)


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Project:
    """Highest-level business entity (PROJECT.md §1.3). Does NOT contain images."""
    id: str
    name: str
    classes: list[dict] = field(default_factory=list)  # [{"id":0,"name":"scooter"}, ...]
    description: str = ""
    created_at: datetime = field(default_factory=_now)


@dataclass
class Annotation:
    """A single box proposal, always traceable: Annotation -> Source -> Run -> Model -> Dataset."""
    id: str
    image_id: str
    source: SourceType
    class_id: int
    bbox: list[float]  # normalized [x, y, w, h]
    model_id: Optional[str] = None
    run_id: Optional[str] = None
    review_status: str = "pending"
    confidence: Optional[float] = None


@dataclass
class Decision:
    """Human review decision; never mutates the original annotation."""
    id: str
    review_id: str
    annotation_id: str
    decision: DecisionType
    reason: Optional[ReasonType] = None
    user: str = "human"
    note: str = ""
    created_at: datetime = field(default_factory=_now)


@dataclass
class GroundTruth:
    """Ground truth is separated from teacher/student labels (PROJECT.md §1.9)."""
    version: str
    dataset_id: str
    decisions_ref: list[str] = field(default_factory=list)
    sha256: Optional[str] = None
    immutable: bool = True


@dataclass
class Run:
    """Run = reproducibility boundary (PROJECT.md §1.10)."""
    id: str
    project_id: str
    state: RunState = RunState.CREATED
    dataset_version: Optional[str] = None
    teacher_version: Optional[str] = None
    student_version: Optional[str] = None
    config: dict = field(default_factory=dict)
    stages: list[StageName] = field(default_factory=list)
    created_at: datetime = field(default_factory=_now)


@dataclass
class TrainingRecipe:
    """Training recipe persisted independently (PROJECT.md §1.19)."""
    id: str
    model: str
    dataset: str
    params: dict = field(default_factory=dict)
    environment: dict = field(default_factory=dict)
    sha256: Optional[str] = None


@dataclass
class Model:
    """Registered model (teacher or student) with lifecycle state (PROJECT.md §1.18)."""
    id: str
    kind: str  # "teacher" | "student"
    state: ModelState = ModelState.TRAINING
    recipe_id: Optional[str] = None
    run_id: Optional[str] = None
    metrics: dict = field(default_factory=dict)
    sha256: Optional[str] = None


@dataclass
class Evaluation:
    """Evaluation result; must distinguish pseudo-label agreement vs true GT accuracy (§1.20)."""
    id: str
    run_id: str
    kind: str  # "pseudo_agreement" | "gt_accuracy"
    metrics: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=_now)


@dataclass
class Artifact:
    """Experiment artifact, part of the immutable history."""
    path: str
    kind: str
    sha256: Optional[str] = None
    meta: dict = field(default_factory=dict)