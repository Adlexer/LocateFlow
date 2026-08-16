"""Scheduler + GPU lock tests (PROJECT.md §1.14-1.15)."""
import pytest

from app.execution.scheduler import GpuBusyError, Job, JobState, Scheduler


def test_gpu_acquire_release(tmp_path):
    s = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    token = s.acquire_gpu()
    assert token["pid"] == __import__("os").getpid()
    assert (tmp_path / "gpu.lock").exists()
    s.release_gpu()
    assert not (tmp_path / "gpu.lock").exists()


def test_gpu_busy_raises(tmp_path):
    s = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    s.acquire_gpu()
    with pytest.raises(GpuBusyError):
        s.acquire_gpu(timeout=0.05)


def test_gpu_context_manager_releases(tmp_path):
    s = Scheduler(tmp_path / "gpu.lock", poll_interval=0.01)
    with s.gpu():
        assert (tmp_path / "gpu.lock").exists()
    assert not (tmp_path / "gpu.lock").exists()


def test_job_queue(tmp_path):
    s = Scheduler(tmp_path / "gpu.lock")
    s.submit(Job(id="j1", kind="yolo_train"))
    s.mark("j1", JobState.RUNNING)
    jobs = s.list_jobs()
    assert jobs[0]["id"] == "j1" and jobs[0]["state"] == "RUNNING"