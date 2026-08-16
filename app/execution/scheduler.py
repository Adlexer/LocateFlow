"""Local job scheduler + GPU lock (PROJECT.md §1.14-1.15).

Single-machine queue; GPU concurrency = 1. The GPU lock is a file under the
artifact store (index/gpu.lock) so it is authoritative across the Windows <->
WSL boundary (reports/12 R4): GPU workloads always acquire it on the platform
side before dispatch, never inside the WSL/Windows child process.
"""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterator


class JobState(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


@dataclass
class Job:
    id: str
    kind: str
    state: JobState = JobState.QUEUED
    gpu: bool = True
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    result: dict = field(default_factory=dict)


class GpuBusyError(RuntimeError):
    """GPU lock could not be acquired within the timeout."""


class Scheduler:
    def __init__(self, lock_path: Path | str, poll_interval: float = 0.5) -> None:
        self.lock_path = Path(lock_path)
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        self.poll_interval = poll_interval
        self.jobs: dict[str, Job] = {}

    # ---- GPU lock (file-based, cross-boundary authoritative) ----
    def acquire_gpu(self, timeout: float = 0.0) -> dict:
        deadline = time.monotonic() + timeout if timeout > 0 else None
        while True:
            try:
                fd = os.open(self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if deadline is not None and time.monotonic() >= deadline:
                    raise GpuBusyError(
                        f"GPU busy: lock exists at {self.lock_path}"
                    ) from None
                time.sleep(self.poll_interval)
                continue
            token = {"pid": os.getpid(), "ts": time.time()}
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(token, f)
            return token

    def release_gpu(self) -> None:
        try:
            self.lock_path.unlink()
        except FileNotFoundError:
            pass

    @contextmanager
    def gpu(self, timeout: float = 0.0) -> Iterator[dict]:
        token = self.acquire_gpu(timeout)
        try:
            yield token
        finally:
            self.release_gpu()

    # ---- job queue ----
    def submit(self, job: Job) -> None:
        self.jobs[job.id] = job

    def mark(self, job_id: str, state: JobState, result: dict | None = None) -> None:
        job = self.jobs[job_id]
        job.state = state
        if result is not None:
            job.result = result

    def list_jobs(self) -> list[dict]:
        return [
            {
                "id": j.id,
                "kind": j.kind,
                "state": j.state.value,
                "gpu": j.gpu,
                "created_at": j.created_at,
            }
            for j in self.jobs.values()
        ]