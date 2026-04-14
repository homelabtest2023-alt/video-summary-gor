from __future__ import annotations

import os
import shlex
import subprocess
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path

import torch
from faster_whisper import WhisperModel

from backend.models.schemas import TranscriptDocument, TranscriptSegment

DEFAULT_WHISPER_BACKEND = "faster-whisper"
DEFAULT_WHISPER_DEVICE = "auto"
DEFAULT_WHISPER_MODEL_SIZE = "medium"
AMD_WHISPER_BACKEND = "amd-whisper.cpp"

FASTER_WHISPER_MODEL_SIZES = ["small", "medium", "large-v3"]
FASTER_WHISPER_DEVICES = ["auto", "cpu", "cuda"]
AMD_WHISPER_MODEL_SIZES = ["base", "small", "medium"]
AMD_WHISPER_DEVICES = ["amd_npu"]


@dataclass(frozen=True)
class WhisperBackendDiagnostics:
    backend: str
    available: bool
    devices: list[str]
    model_sizes: list[str]
    message: str = ""
    executable_path: str | None = None

    def as_dict(self) -> dict:
        return {
            "backend": self.backend,
            "available": self.available,
            "devices": self.devices,
            "model_sizes": self.model_sizes,
            "message": self.message,
            "executable_path": self.executable_path,
        }


def _normalize_backend(value: str | None) -> str:
    normalized = (value or DEFAULT_WHISPER_BACKEND).strip().lower()
    aliases = {
        "faster_whisper": DEFAULT_WHISPER_BACKEND,
        "faster-whisper": DEFAULT_WHISPER_BACKEND,
        "amd_whisper_cpp": AMD_WHISPER_BACKEND,
        "amd-whisper.cpp": AMD_WHISPER_BACKEND,
        "amd_whisper.cpp": AMD_WHISPER_BACKEND,
        "whisper.cpp": AMD_WHISPER_BACKEND,
    }
    return aliases.get(normalized, normalized)


def _normalize_device(value: str | None) -> str:
    normalized = (value or DEFAULT_WHISPER_DEVICE).strip().lower()
    aliases = {
        "gpu": "cuda",
        "npu": "amd_npu",
        "amd-npu": "amd_npu",
        "amd_npu": "amd_npu",
    }
    return aliases.get(normalized, normalized)


def _resolve_faster_whisper_device(requested_device: str) -> str:
    if requested_device == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    if requested_device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was selected for Whisper, but no CUDA-capable GPU is available.")
    if requested_device not in {"cpu", "cuda"}:
        raise ValueError(f"Unsupported faster-whisper device: {requested_device}")
    return requested_device


def _default_compute_type(device: str) -> str:
    return "float16" if device == "cuda" else "int8"


def _app_root_from_download_root(download_root: str | Path) -> Path:
    root = Path(download_root).resolve()
    try:
        return root.parents[1]
    except IndexError:
        return root.parent


def _existing_path(value: str | Path | None) -> Path | None:
    if not value:
        return None
    candidate = Path(value)
    return candidate if candidate.exists() else None


def _amd_whisper_cpp_candidate_executables(download_root: str | Path) -> list[Path]:
    app_root = _app_root_from_download_root(download_root)
    executable_name = "whisper-cli.exe" if os.name == "nt" else "whisper-cli"
    legacy_name = "main.exe" if os.name == "nt" else "main"

    configured_executable = _existing_path(os.getenv("AMD_WHISPER_CPP_EXECUTABLE"))
    if configured_executable:
        return [configured_executable]

    configured_dirs = [
        _existing_path(os.getenv("AMD_WHISPER_CPP_DIR")),
        _existing_path(os.getenv("RYZEN_AI_WHISPER_CPP_DIR")),
        _existing_path(os.getenv("RYZEN_AI_INSTALLATION_PATH")),
        app_root / "runtime" / "backend" / "amd-whisper.cpp",
        app_root / "runtime" / "backend" / "whisper.cpp",
        app_root / "runtime" / "backend",
    ]

    candidates: list[Path] = []
    for directory in configured_dirs:
        if not directory:
            continue
        candidates.extend(
            [
                directory / executable_name,
                directory / legacy_name,
                directory / "bin" / executable_name,
                directory / "bin" / legacy_name,
                directory / "build" / "bin" / executable_name,
                directory / "build" / "bin" / legacy_name,
                directory / "build" / "bin" / "Release" / executable_name,
                directory / "build" / "bin" / "Release" / legacy_name,
                directory / "build" / "bin" / "Debug" / executable_name,
                directory / "build" / "bin" / "Debug" / legacy_name,
                directory / "whisper.cpp" / "build" / "bin" / executable_name,
                directory / "whisper.cpp" / "build" / "bin" / "Release" / executable_name,
            ]
        )
    return candidates


def detect_amd_whisper_cpp_runtime(download_root: str | Path) -> WhisperBackendDiagnostics:
    if os.name != "nt":
        return WhisperBackendDiagnostics(
            backend=AMD_WHISPER_BACKEND,
            available=False,
            devices=AMD_WHISPER_DEVICES,
            model_sizes=AMD_WHISPER_MODEL_SIZES,
            message="AMD Ryzen AI Whisper NPU currently requires Windows.",
        )

    for candidate in _amd_whisper_cpp_candidate_executables(download_root):
        if candidate.exists():
            return WhisperBackendDiagnostics(
                backend=AMD_WHISPER_BACKEND,
                available=True,
                devices=AMD_WHISPER_DEVICES,
                model_sizes=AMD_WHISPER_MODEL_SIZES,
                message="AMD whisper.cpp runtime detected.",
                executable_path=str(candidate.resolve()),
            )

    return WhisperBackendDiagnostics(
        backend=AMD_WHISPER_BACKEND,
        available=False,
        devices=AMD_WHISPER_DEVICES,
        model_sizes=AMD_WHISPER_MODEL_SIZES,
        message=(
            "AMD whisper.cpp runtime was not found. Set AMD_WHISPER_CPP_EXECUTABLE or "
            "AMD_WHISPER_CPP_DIR after installing the Ryzen AI whisper.cpp runtime."
        ),
    )


def get_whisper_backend_catalog(download_root: str | Path) -> dict[str, dict]:
    amd_runtime = detect_amd_whisper_cpp_runtime(download_root)
    faster_message = (
        "CUDA is available for faster-whisper."
        if torch.cuda.is_available()
        else "CUDA is not available. faster-whisper will use CPU unless you install a CUDA-capable runtime."
    )
    return {
        DEFAULT_WHISPER_BACKEND: WhisperBackendDiagnostics(
            backend=DEFAULT_WHISPER_BACKEND,
            available=True,
            devices=FASTER_WHISPER_DEVICES,
            model_sizes=FASTER_WHISPER_MODEL_SIZES,
            message=faster_message,
        ).as_dict(),
        AMD_WHISPER_BACKEND: amd_runtime.as_dict(),
    }


def run_amd_whisper_cpp_self_check(
    download_root: str | Path,
    model_size: str | None = None,
) -> dict:
    diagnostics = detect_amd_whisper_cpp_runtime(download_root)
    resolved_model_size = (model_size or os.getenv("AMD_WHISPER_MODEL_SIZE", "medium")).strip()
    result = {
        "backend": AMD_WHISPER_BACKEND,
        "device": "amd_npu",
        "available": diagnostics.available,
        "ok": False,
        "model_size": resolved_model_size,
        "summary": diagnostics.message,
        "runtime_path": diagnostics.executable_path,
        "model_path": None,
        "audio_path": None,
        "transcript_generated": False,
        "vitisai_loaded": False,
        "vitisai_encode_completed": False,
        "returncode": None,
        "log_tail": [],
    }

    if not diagnostics.available or not diagnostics.executable_path:
        return result

    try:
        service = AmdWhisperCppService(download_root, model_size=resolved_model_size, device="amd_npu")
    except Exception as exc:
        result["summary"] = str(exc)
        return result

    result["runtime_path"] = str(service.executable)
    result["model_path"] = str(service.model_path)

    bundled_sample = service.executable.parent / "samples" / "jfk.wav"

    with tempfile.TemporaryDirectory(prefix="amd-whisper-self-check-") as temp_dir:
        temp_path = Path(temp_dir)
        audio_path = bundled_sample if bundled_sample.exists() else temp_path / "silence.wav"
        if not bundled_sample.exists():
            _write_silence_wav(audio_path)
        output_prefix = str(temp_path / "npu_self_check")
        language = service.language if service.language != "auto" else "en"
        command = [
            str(service.executable),
            "-m",
            str(service.model_path),
            "-f",
            str(audio_path),
            "-l",
            language,
            "-bs",
            "1",
            "-bo",
            "1",
            "-otxt",
            "-of",
            output_prefix,
        ]
        command.extend(service.extra_args)

        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            check=False,
        )
        combined_output = "\n".join(
            part for part in [completed.stdout or "", completed.stderr or ""] if part
        )
        txt_output = Path(f"{output_prefix}.txt")

        result["audio_path"] = str(audio_path)
        result["returncode"] = completed.returncode
        result["transcript_generated"] = txt_output.exists()
        result["vitisai_loaded"] = "Vitis AI model loaded" in combined_output
        result["vitisai_encode_completed"] = "whisper_vitisai_encode:" in combined_output
        result["log_tail"] = _tail_lines(combined_output)

        if (
            completed.returncode == 0
            and result["vitisai_loaded"]
            and result["vitisai_encode_completed"]
        ):
            result["ok"] = True
            result["summary"] = "AMD NPU self-check passed. Whisper encoder loaded through Vitis AI."
        elif completed.returncode == 0:
            result["summary"] = (
                "whisper-cli completed, but the output did not clearly confirm Vitis AI encoder usage."
            )
        else:
            result["summary"] = "AMD NPU self-check failed while running whisper-cli."

    return result


def _parse_timestamp_to_seconds(value: str) -> float:
    hours, minutes, seconds_ms = value.strip().split(":")
    seconds, milliseconds = seconds_ms.split(",")
    return (
        (int(hours) * 3600)
        + (int(minutes) * 60)
        + int(seconds)
        + (int(milliseconds) / 1000.0)
    )


def _parse_srt(path: Path, language: str | None, source_video_path: str, audio_path: str) -> TranscriptDocument:
    blocks = [block.strip() for block in path.read_text(encoding="utf-8", errors="ignore").split("\n\n") if block.strip()]
    segments: list[TranscriptSegment] = []

    for block in blocks:
        lines = [line.strip("\ufeff") for line in block.splitlines() if line.strip()]
        if len(lines) < 2:
            continue

        timecode_line_index = 1 if lines[0].isdigit() and len(lines) > 1 else 0
        if "-->" not in lines[timecode_line_index]:
            continue

        start_raw, end_raw = [part.strip() for part in lines[timecode_line_index].split("-->", maxsplit=1)]
        text_lines = lines[timecode_line_index + 1 :]
        text = " ".join(part.strip() for part in text_lines if part.strip()).strip()
        if not text:
            continue

        segments.append(
            TranscriptSegment(
                segment_id=len(segments) + 1,
                start=_parse_timestamp_to_seconds(start_raw),
                end=_parse_timestamp_to_seconds(end_raw),
                text=text,
                language=language,
            )
        )

    return TranscriptDocument(
        video_path=source_video_path,
        audio_path=audio_path,
        language=language,
        language_probability=None,
        segments=segments,
    )


def _write_silence_wav(path: Path, duration_seconds: float = 1.0, sample_rate: int = 16000) -> None:
    frame_count = max(int(duration_seconds * sample_rate), 1)
    silence = b"\x00\x00" * frame_count
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(silence)


def _tail_lines(text: str, max_lines: int = 20) -> list[str]:
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if len(lines) <= max_lines:
        return lines
    return lines[-max_lines:]


class FasterWhisperService:
    backend = DEFAULT_WHISPER_BACKEND

    def __init__(
        self,
        download_root: str | Path,
        model_size: str | None = None,
        device: str | None = None,
        compute_type: str | None = None,
    ):
        requested_device = _normalize_device(device or os.getenv("WHISPER_DEVICE"))
        self.device = _resolve_faster_whisper_device(requested_device)
        self.requested_device = requested_device
        self.model_size = (model_size or os.getenv("WHISPER_MODEL_SIZE", DEFAULT_WHISPER_MODEL_SIZE)).strip()
        self.language = (os.getenv("WHISPER_LANGUAGE") or "").strip() or None
        self.compute_type = (
            compute_type
            or os.getenv("WHISPER_COMPUTE_TYPE")
            or _default_compute_type(self.device)
        )
        self.model = WhisperModel(
            self.model_size,
            device=self.device,
            compute_type=self.compute_type,
            download_root=str(Path(download_root).resolve()),
        )

    @property
    def runtime_label(self) -> str:
        return f"{self.backend} ({self.device})"

    def transcribe(
        self,
        audio_path: str,
        source_video_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> TranscriptDocument:
        segments_iter, info = self.model.transcribe(
            audio_path,
            language=self.language,
            beam_size=int(os.getenv("WHISPER_BEAM_SIZE", "3")),
            best_of=int(os.getenv("WHISPER_BEST_OF", "3")),
            vad_filter=True,
            condition_on_previous_text=True,
            temperature=0,
            word_timestamps=False,
        )
        segments = []
        total_duration = getattr(info, "duration", 0.0)
        for idx, segment in enumerate(segments_iter, start=1):
            text = (segment.text or "").strip()
            if not text:
                continue
            end_time = float(segment.end or segment.start or 0.0)
            segments.append(
                TranscriptSegment(
                    segment_id=idx,
                    start=float(segment.start or 0.0),
                    end=end_time,
                    text=text,
                    language=getattr(info, "language", None),
                )
            )
            if progress_callback and total_duration > 0:
                percent = min(99, int((end_time / total_duration) * 100))
                progress_callback(percent, f"Transcribing... {percent}%")
        return TranscriptDocument(
            video_path=source_video_path,
            audio_path=audio_path,
            language=getattr(info, "language", None),
            language_probability=getattr(info, "language_probability", None),
            segments=segments,
        )


class AmdWhisperCppService:
    backend = AMD_WHISPER_BACKEND

    def __init__(
        self,
        download_root: str | Path,
        model_size: str | None = None,
        device: str | None = None,
    ):
        requested_device = _normalize_device(device or "amd_npu")
        if requested_device != "amd_npu":
            raise ValueError("amd-whisper.cpp only supports the amd_npu device.")

        diagnostics = detect_amd_whisper_cpp_runtime(download_root)
        if not diagnostics.available or not diagnostics.executable_path:
            raise ValueError(diagnostics.message)

        self.device = "amd_npu"
        self.requested_device = requested_device
        self.model_size = (model_size or os.getenv("AMD_WHISPER_MODEL_SIZE", "small")).strip()
        self.language = (os.getenv("WHISPER_LANGUAGE") or "auto").strip() or "auto"
        self.executable = Path(diagnostics.executable_path)
        self.model_path = self._resolve_model_path(download_root, self.model_size)
        self.beam_size = int(os.getenv("WHISPER_BEAM_SIZE", "3"))
        self.best_of = int(os.getenv("WHISPER_BEST_OF", "3"))
        self.extra_args = shlex.split(os.getenv("AMD_WHISPER_CPP_ARGS", ""), posix=False)

    @property
    def runtime_label(self) -> str:
        return f"{self.backend} ({self.device})"

    def _resolve_model_path(self, download_root: str | Path, model_size: str) -> Path:
        explicit = _existing_path(os.getenv("AMD_WHISPER_MODEL_PATH"))
        if explicit:
            return explicit

        root = Path(download_root).resolve()
        candidates = [
            root / f"ggml-{model_size}.bin",
            root / f"ggml-{model_size}.en.bin",
            root / AMD_WHISPER_BACKEND / f"ggml-{model_size}.bin",
            root / AMD_WHISPER_BACKEND / f"ggml-{model_size}.en.bin",
        ]
        for candidate in candidates:
            if candidate.exists():
                return candidate

        raise ValueError(
            "AMD whisper.cpp model file was not found. Expected one of: "
            + ", ".join(str(candidate) for candidate in candidates)
            + ". You can also set AMD_WHISPER_MODEL_PATH explicitly."
        )

    def transcribe(
        self,
        audio_path: str,
        source_video_path: str,
        progress_callback: Optional[Callable[[int, str], None]] = None,
    ) -> TranscriptDocument:
        output_prefix = str(Path(audio_path).with_suffix(".amd_whisper"))
        if progress_callback:
            progress_callback(5, "Preparing AMD NPU transcription...")
        command = [
            str(self.executable),
            "-m",
            str(self.model_path),
            "-f",
            audio_path,
            "-osrt",
            "-of",
            output_prefix,
            "-l",
            self.language,
            "-bs",
            str(self.beam_size),
            "-bo",
            str(self.best_of),
            "-np",
        ]
        command.extend(self.extra_args)

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            check=False,
        )
        if result.returncode != 0:
            error_output = (result.stderr or result.stdout or "").strip()
            raise RuntimeError(
                "AMD whisper.cpp transcription failed"
                + (f": {error_output}" if error_output else ".")
            )
        if progress_callback:
            progress_callback(95, "AMD NPU transcription completed.")

        srt_path = Path(f"{output_prefix}.srt")
        if not srt_path.exists():
            raise RuntimeError(
                "AMD whisper.cpp completed, but no SRT output was produced. "
                "Verify the runtime installation and AMD_WHISPER_CPP_ARGS."
            )

        try:
            parsed_language = None if self.language == "auto" else self.language
            return _parse_srt(srt_path, parsed_language, source_video_path, audio_path)
        finally:
            srt_path.unlink(missing_ok=True)


def build_asr_service(
    download_root: str | Path,
    model_size: str | None = None,
    backend: str | None = None,
    device: str | None = None,
):
    resolved_backend = _normalize_backend(backend or os.getenv("WHISPER_BACKEND"))
    if resolved_backend == AMD_WHISPER_BACKEND:
        return AmdWhisperCppService(download_root, model_size=model_size, device=device)
    if resolved_backend == DEFAULT_WHISPER_BACKEND:
        return FasterWhisperService(download_root, model_size=model_size, device=device)
    raise ValueError(f"Unsupported Whisper backend: {resolved_backend}")
