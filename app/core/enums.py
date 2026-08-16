"""Layer 0 Domain - enumerations.

Pure Python (std enum), no external dependencies (PROJECT.md §1.2 Layer 0).
"""
from __future__ import annotations

from enum import Enum


class RunState(str, Enum):
    """Run state machine states (PROJECT.md §1.11)."""
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    WAITING_REVIEW = "WAITING_REVIEW"
    REVIEWING = "REVIEWING"
    WAITING_TRAINING = "WAITING_TRAINING"
    TRAINING = "TRAINING"
    EVALUATING = "EVALUATING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    ROLLED_BACK = "ROLLED_BACK"


class StageName(str, Enum):
    """Standard pipeline stages (PROJECT.md §1.12)."""
    INIT = "INIT"
    SAMPLE = "SAMPLE"
    TEACHER_ANNOTATE = "TEACHER_ANNOTATE"
    STUDENT_INFER = "STUDENT_INFER"
    CROSSCHECK = "CROSSCHECK"
    REVIEW = "REVIEW"
    BUILD_GT = "BUILD_GT"
    TRAIN_STUDENT = "TRAIN_STUDENT"
    EVALUATE_STUDENT = "EVALUATE_STUDENT"
    PREPARE_TEACHER_FEEDBACK = "PREPARE_TEACHER_FEEDBACK"
    TRAIN_TEACHER = "TRAIN_TEACHER"
    EVALUATE_TEACHER = "EVALUATE_TEACHER"
    PROMOTE_TEACHER = "PROMOTE_TEACHER"
    CONVERGENCE_CHECK = "CONVERGENCE_CHECK"
    EXPORT = "EXPORT"


class SourceType(str, Enum):
    """Annotation source (PROJECT.md §1.6)."""
    TEACHER = "teacher"
    STUDENT = "student"
    HUMAN = "human"
    IMPORTED = "imported"
    DERIVED = "derived"


class DecisionType(str, Enum):
    """Human review decision types (PROJECT.md §1.7)."""
    ACCEPT_TEACHER = "accept_teacher"
    ACCEPT_STUDENT = "accept_student"
    MODIFY = "modify"
    DELETE = "delete"
    ADD = "add"
    MERGE = "merge"
    SPLIT = "split"
    EMPTY_IMAGE = "empty_image"
    SKIP = "skip"


class ReasonType(str, Enum):
    """Decision reasons (PROJECT.md §1.7)."""
    CLASS_CONFUSION = "class_confusion"
    FALSE_POSITIVE = "false_positive"
    FALSE_NEGATIVE = "false_negative"
    FRAGMENTATION = "fragmentation"
    DUPLICATE = "duplicate"
    LOCALIZATION_ERROR = "localization_error"
    HUMAN_OVERRIDE = "human_override"
    OTHER = "other"


class ModelState(str, Enum):
    """Model lifecycle (PROJECT.md §1.18)."""
    TRAINING = "TRAINING"
    CANDIDATE = "CANDIDATE"
    VALIDATED = "VALIDATED"
    RELEASED = "RELEASED"
    ACTIVE = "ACTIVE"
    ARCHIVED = "ARCHIVED"
    REJECTED = "REJECTED"


class JobState(str, Enum):
    """Job scheduler states (PROJECT.md §1.14)."""
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"