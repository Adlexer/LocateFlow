"""Runtime dispatch abstraction (Layer 2 + reports/12).

Policy (2026-08-16): WSL first, Windows conda fallback (auto-detect).
  - Control Plane stays on Windows (browser/UI/launcher).
  - GPU workloads (teacher / student) are dispatched through this module so the
    GPU Lock remains single-sourced on the platform side (PROJECT.md §1.15).
  - mode: auto -> use WSL if available, else Windows conda;
          wsl / windows -> force a backend.

WSL envs are reused from the research stack (validated versions):
  teacher -> locate_anything_sft (transformers 4.57.1 / deepspeed 0.15.4)
  student -> yolo               (ultralytics 8.4.118 / torch 2.9.0+cu130)
Windows conda fallback env: locateflow (requirements.txt).
"""
from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field


def _sh_quote(s: str) -> str:
    return "'" + s.replace("'", "'\\''") + "'"


def to_wsl_path(p: str) -> str:
    """Translate a Windows path (C:\\...) to a WSL /mnt/c/... path."""
    s = p.replace("\\", "/")
    if len(s) > 2 and s[1] == ":":
        return "/mnt/" + s[0].lower() + s[2:]
    return s


@dataclass
class RuntimeConfig:
    mode: str = "auto"  # auto | wsl | windows
    wsl_exe: str = "wsl.exe"
    wsl_distro: str = "Ubuntu-24.04"
    wsl_conda_sh: str = "/home/xu/miniconda3/etc/profile.d/conda.sh"
    wsl_envs: dict = field(
        default_factory=lambda: {
            "teacher": "locate_anything_sft",
            "student": "yolo",
            "platform": "locateflow",
        }
    )
    windows_python: str = r"C:\Conda\Envs\locateflow\python.exe"
    windows_envs: dict = field(
        default_factory=lambda: {
            "teacher": "locateflow",
            "student": "locateflow",
            "platform": "locateflow",
        }
    )


def detect_wsl(wsl_exe: str = "wsl.exe") -> bool:
    """True if wsl.exe exists and exposes at least one usable distro."""
    exe = shutil.which(wsl_exe)
    if not exe:
        return False
    try:
        r = subprocess.run(
            [exe, "-l", "-q"], capture_output=True, text=True, timeout=30
        )
    except Exception:
        return False
    lines = [ln.strip() for ln in r.stdout.splitlines() if ln.strip()]
    distros = [
        ln
        for ln in lines
        if not ln.lower().startswith(("windows", "legal", "unknown", "适用于"))
    ]
    return len(distros) > 0


class Runtime:
    """Resolve a role's python invocation on the active backend."""

    def __init__(
        self,
        cfg: RuntimeConfig | None = None,
        wsl_available: bool | None = None,
    ) -> None:
        self.cfg = cfg or RuntimeConfig()
        self.wsl_available = detect_wsl(self.cfg.wsl_exe) if wsl_available is None else wsl_available

    @property
    def backend(self) -> str:
        if self.cfg.mode == "wsl":
            return "wsl"
        if self.cfg.mode == "windows":
            return "windows"
        return "wsl" if self.wsl_available else "windows"

    def python_cmd(self, role: str, *args: str) -> list[str]:
        """Return argv to run `python <args...>` for `role` on the active backend.

        Example: python_cmd("student", "-m", "ultralytics", "predict", "img.jpg")
        """
        if self.backend == "wsl":
            env = self.cfg.wsl_envs.get(role, "locateflow")
            inner = (
                f"source {self.cfg.wsl_conda_sh} && "
                f"conda run -n {env} python " + " ".join(_sh_quote(a) for a in args)
            )
            return [
                self.cfg.wsl_exe,
                "-d",
                self.cfg.wsl_distro,
                "--",
                "bash",
                "-lc",
                inner,
            ]
        return [self.cfg.windows_python, *args]

    def path(self, p: str) -> str:
        """Return `p` in the active backend's filesystem semantics."""
        if self.backend == "wsl":
            return to_wsl_path(p)
        return p

    def bash_cmd(self, env: dict | None, *args: str) -> list[str]:
        """Run an arbitrary bash command in the WSL backend (env inline).

        Used for bash launchers (e.g. train_lora.sh) that are WSL-only
        (deepspeed). Raises if the active backend is not WSL.
        """
        if self.backend != "wsl":
            raise RuntimeError(
                "bash launchers require the WSL backend "
                "(teacher LoRA training needs deepspeed, reports/12)"
            )
        prefix = " ".join(f"{k}={_sh_quote(v)}" for k, v in (env or {}).items())
        body = " ".join(_sh_quote(a) for a in args)
        inner = f"{prefix} {body}" if prefix else body
        return [
            self.cfg.wsl_exe,
            "-d",
            self.cfg.wsl_distro,
            "--",
            "bash",
            "-lc",
            inner,
        ]