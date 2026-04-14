from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from backend.core.runtime_paths import configure_ffmpeg_environment, get_runtime_paths


def _resolve_ffmpeg_bin() -> str:
    return configure_ffmpeg_environment(get_runtime_paths()) or "ffmpeg"


class MediaService:
    def __init__(self):
        self.ffmpeg = _resolve_ffmpeg_bin()

    def extract_audio(self, video_path: str, audio_path: str, sample_rate: int = 16000) -> str:
        Path(audio_path).parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            self.ffmpeg,
            "-y",
            "-i",
            video_path,
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-c:a",
            "pcm_s16le",
            audio_path,
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return audio_path

    def capture_frame_at_timestamp(
        self,
        video_path: str,
        timestamp: float,
        output_path: str,
        width: Optional[int] = None,
    ) -> str:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        vf = [f"scale={width}:-1"] if width else []
        cmd = [
            self.ffmpeg,
            "-y",
            "-ss",
            f"{max(timestamp, 0):.3f}",
            "-i",
            video_path,
            "-frames:v",
            "1",
        ]
        if vf:
            cmd.extend(["-vf", ",".join(vf)])
        cmd.append(output_path)
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return output_path
