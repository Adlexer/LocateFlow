"""Runtime dispatch tests (reports/12: WSL first, Windows fallback)."""
import shutil

from app.execution.runtime import Runtime, RuntimeConfig, detect_wsl


def test_detect_wsl_false_when_no_exe(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    assert detect_wsl() is False


def test_auto_prefers_wsl():
    r = Runtime(wsl_available=True)
    assert r.backend == "wsl"


def test_auto_falls_back_to_windows():
    r = Runtime(wsl_available=False)
    assert r.backend == "windows"


def test_force_windows():
    r = Runtime(cfg=RuntimeConfig(mode="windows"), wsl_available=True)
    assert r.backend == "windows"


def test_windows_python_cmd():
    r = Runtime(wsl_available=False)
    cmd = r.python_cmd("student", "-m", "ultralytics", "predict", "img.jpg")
    assert cmd[0].endswith("python.exe")
    assert cmd[1:] == ["-m", "ultralytics", "predict", "img.jpg"]


def test_wsl_python_cmd_targets_role_env():
    r = Runtime(wsl_available=True)
    cmd = r.python_cmd("teacher", "scripts/annotation/annotate_yolo.py", "--data", "C:/x")
    assert cmd[0] == "wsl.exe"
    joined = " ".join(cmd)
    assert "locate_anything_sft" in joined
    assert "annotate_yolo.py" in joined
    assert "C:/x" in joined