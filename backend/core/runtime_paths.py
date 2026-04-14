from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


@dataclass(frozen=True)
class RuntimePaths:
    app_root: Path
    runtime_dir: Path
    backend_runtime_dir: Path
    ffmpeg_dir: Path
    ffmpeg_bin: Path
    models_dir: Path
    whisper_models_dir: Path
    data_dir: Path
    uploads_dir: Path
    output_dir: Path
    tasks_file: Path
    logs_dir: Path

    def ensure_dirs(self) -> None:
        for path in (
            self.runtime_dir,
            self.backend_runtime_dir,
            self.models_dir,
            self.whisper_models_dir,
            self.data_dir,
            self.uploads_dir,
            self.output_dir,
            self.logs_dir,
        ):
            path.mkdir(parents=True, exist_ok=True)


def _detect_app_root(explicit_root: str | Path | None = None) -> Path:
    if explicit_root:
        return Path(explicit_root).resolve()

    configured = os.getenv("VIDEO_SUMMARY_GOR_APP_ROOT") or os.getenv("APP_ROOT")
    if configured:
        return Path(configured).resolve()

    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        if exe_dir.name.lower() == "backend" and exe_dir.parent.name.lower() == "runtime":
            return exe_dir.parent.parent
        return exe_dir

    return Path(__file__).resolve().parents[2]


def build_runtime_paths(explicit_root: str | Path | None = None) -> RuntimePaths:
    app_root = _detect_app_root(explicit_root)
    runtime_dir = app_root / "runtime"
    ffmpeg_dir = runtime_dir / "ffmpeg"
    ffmpeg_bin = ffmpeg_dir / "bin" / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    return RuntimePaths(
        app_root=app_root,
        runtime_dir=runtime_dir,
        backend_runtime_dir=runtime_dir / "backend",
        ffmpeg_dir=ffmpeg_dir,
        ffmpeg_bin=ffmpeg_bin,
        models_dir=app_root / "models",
        whisper_models_dir=app_root / "models" / "whisper",
        data_dir=app_root / "data",
        uploads_dir=app_root / "data" / "uploads",
        output_dir=app_root / "data" / "output",
        tasks_file=app_root / "data" / "tasks_v2.json",
        logs_dir=app_root / "logs",
    )


@lru_cache(maxsize=4)
def get_runtime_paths(explicit_root: str | None = None) -> RuntimePaths:
    return build_runtime_paths(explicit_root)


def configure_ffmpeg_environment(paths: RuntimePaths | None = None) -> str | None:
    resolved_paths = paths or get_runtime_paths()
    candidates: list[Path | str] = []

    ffmpeg_binary = os.getenv("FFMPEG_BINARY")
    ffmpeg_bin = os.getenv("FFMPEG_BIN")
    ffmpeg_home = os.getenv("FFMPEG_HOME")

    if ffmpeg_binary:
        candidates.append(Path(ffmpeg_binary))
    if ffmpeg_bin:
        candidates.append(Path(ffmpeg_bin) / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg"))
    if ffmpeg_home:
        candidates.append(Path(ffmpeg_home) / "bin" / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg"))

    candidates.append(resolved_paths.ffmpeg_bin)
    candidates.append("ffmpeg")

    for candidate in candidates:
        if isinstance(candidate, str):
            discovered = shutil.which(candidate)
            if not discovered:
                continue
            return discovered

        if not candidate.exists():
            continue

        bin_dir = str(candidate.parent)
        current_path = os.environ.get("PATH", "")
        if bin_dir.lower() not in current_path.lower():
            os.environ["PATH"] = f"{bin_dir}{os.pathsep}{current_path}"

        os.environ["FFMPEG_BINARY"] = str(candidate)
        os.environ["FFMPEG_BIN"] = bin_dir
        os.environ["FFMPEG_HOME"] = str(candidate.parent.parent)
        os.environ["IMAGEIO_FFMPEG_EXE"] = str(candidate)
        return str(candidate)

    return None
