from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from backend.core.asr import build_asr_service
from backend.core.media import MediaService
from backend.core.runtime_paths import get_runtime_paths


class VideoSummaryPipelineV2:
    def __init__(
        self,
        app_root: str | None = None,
        llm_model: str | None = None,
        whisper_model_size: str | None = None,
        whisper_backend: str | None = None,
        whisper_device: str | None = None,
    ):
        self.paths = get_runtime_paths(app_root)
        self.paths.ensure_dirs()
        self.media = MediaService()
        self.asr = build_asr_service(
            self.paths.whisper_models_dir,
            model_size=whisper_model_size,
            backend=whisper_backend,
            device=whisper_device,
        )
        self.llm_model = llm_model

    @staticmethod
    def _update_progress(
        callback: Optional[Callable[[int, str, Optional[dict]], None]],
        progress: int,
        message: str,
        artifacts: Optional[dict] = None,
    ) -> None:
        if callback:
            callback(progress, message, artifacts)

    def _relative_to_app(self, path: str | Path) -> str:
        candidate = Path(path)
        try:
            return candidate.resolve().relative_to(self.paths.app_root).as_posix()
        except ValueError:
            return str(candidate)

    def _job_dir(self, task_id: str) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        job_dir = self.paths.output_dir / f"job_{task_id}_{timestamp}"
        job_dir.mkdir(parents=True, exist_ok=True)
        return job_dir

    def run(
        self,
        video_path: str,
        task_id: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> dict:
        job_dir = self._job_dir(task_id)
        screenshots_dir = job_dir / "screenshots"
        screenshots_dir.mkdir(exist_ok=True)

        audio_path = job_dir / "audio.wav"
        transcript_path = job_dir / "transcript.json"

        self._update_progress(
            progress_callback,
            10,
            "Extracting audio with ffmpeg...",
            {"job_dir": self._relative_to_app(job_dir)},
        )
        self.media.extract_audio(video_path, str(audio_path))
        self._update_progress(
            progress_callback,
            30,
            f"Transcribing audio with {self.asr.runtime_label}...",
        )

        def asr_progress(percent: int, message: str) -> None:
            # Map ASR progress (0-100) to overall progress (30-90)
            overall = 30 + int(percent * 0.6)
            self._update_progress(progress_callback, overall, message)

        transcript = self.asr.transcribe(
            str(audio_path),
            self._relative_to_app(video_path),
            progress_callback=asr_progress
        )
        transcript.audio_path = self._relative_to_app(audio_path)
        transcript_path.write_text(
            transcript.model_dump_json(indent=2),
            encoding="utf-8",
        )

        artifacts = {
            "job_dir": self._relative_to_app(job_dir),
            "audio_path": self._relative_to_app(audio_path),
            "transcript_path": self._relative_to_app(transcript_path),
            "screenshots_dir": self._relative_to_app(screenshots_dir),
        }
        self._update_progress(
            progress_callback,
            100,
            "Transcript ready. Paste your cloud-optimized report to continue.",
            artifacts,
        )

        return artifacts
