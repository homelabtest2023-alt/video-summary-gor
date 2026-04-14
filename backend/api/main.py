from __future__ import annotations

import asyncio
import json
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from backend.core.app_settings import load_app_settings, mask_api_key, save_app_settings
from backend.core.asr import (
    AMD_WHISPER_BACKEND,
    DEFAULT_WHISPER_BACKEND,
    DEFAULT_WHISPER_DEVICE,
    DEFAULT_WHISPER_MODEL_SIZE,
    get_whisper_backend_catalog,
    run_amd_whisper_cpp_self_check,
)
from backend.core import settings
from backend.core.manual_report import ManualReportBuilder
from backend.core.media import MediaService
from backend.core.report import format_timestamp, sanitize_report_markdown
from backend.core.runtime_paths import configure_ffmpeg_environment, get_runtime_paths
from backend.core.transcript import transcript_preview_text
from backend.models.schemas import TranscriptDocument
from backend.services.pipeline_v2 import VideoSummaryPipelineV2


RUNTIME_PATHS = get_runtime_paths()
RUNTIME_PATHS.ensure_dirs()
APP_ROOT = RUNTIME_PATHS.app_root
UPLOAD_DIR = RUNTIME_PATHS.uploads_dir
OUTPUT_DIR = RUNTIME_PATHS.output_dir
TASKS_FILE = RUNTIME_PATHS.tasks_file
LEGACY_TASKS_FILE = APP_ROOT / "tasks_v2.json"
configure_ffmpeg_environment(RUNTIME_PATHS)

PATH_FIELDS = {
    "file_path",
    "job_dir",
    "audio_path",
    "transcript_path",
    "report_path",
    "report_json_path",
    "key_points_path",
    "key_moments_path",
    "screenshots_dir",
}


class JobStatus(BaseModel):
    task_id: str
    status: str
    progress: int
    message: str
    filename: Optional[str] = None
    created_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
    artifacts: Optional[dict] = None
    options: Optional[dict] = None


class UploadResponse(BaseModel):
    task_id: str
    message: str
    filename: str


class ManualReportRequest(BaseModel):
    analysis_text: str


class AppSettingsRequest(BaseModel):
    llm_base_url: Optional[str] = None
    llm_api_key: Optional[str] = None
    preferred_llm_model: Optional[str] = None
    whisper_backend: Optional[str] = None
    whisper_device: Optional[str] = None
    whisper_model_size: Optional[str] = None


app = FastAPI(
    title="Video Summary Gor V2 API",
    description="Transcript-first video summarization API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:3456",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3456",
        "http://127.0.0.1:5173",
        "http://tauri.localhost",
        "https://tauri.localhost",
        "tauri://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(OUTPUT_DIR)), name="static")

processing_tasks: Dict[str, Dict] = {}
running_tasks: Dict[str, asyncio.Task] = {}


def _to_relative_path_str(value: str | Path | None) -> str | None:
    if value is None:
        return None
    path = Path(value)
    if not path.is_absolute():
        return path.as_posix()
    try:
        return path.resolve().relative_to(APP_ROOT).as_posix()
    except ValueError:
        return str(path)


def _resolve_storage_path(value: str | Path | None) -> Path | None:
    if value is None:
        return None
    path = Path(value)
    if path.is_absolute():
        return path
    return APP_ROOT / path


def _normalize_serialized_paths(value: Any, key: str | None = None) -> Any:
    if isinstance(value, dict):
        return {child_key: _normalize_serialized_paths(child_value, child_key) for child_key, child_value in value.items()}
    if isinstance(value, list):
        return [_normalize_serialized_paths(item) for item in value]
    if isinstance(value, str) and key in PATH_FIELDS:
        return _to_relative_path_str(value)
    return value


def load_tasks() -> None:
    global processing_tasks
    source_file = TASKS_FILE if TASKS_FILE.exists() else LEGACY_TASKS_FILE if LEGACY_TASKS_FILE.exists() else None
    if source_file is None:
        processing_tasks = {}
        return
    try:
        raw_tasks = json.loads(source_file.read_text(encoding="utf-8"))
    except Exception:
        processing_tasks = {}
        return

    processing_tasks = {
        task_id: _normalize_serialized_paths(task)
        for task_id, task in raw_tasks.items()
    }
    if source_file != TASKS_FILE:
        save_tasks()


def save_tasks() -> None:
    serialized = {
        task_id: _normalize_serialized_paths(task)
        for task_id, task in processing_tasks.items()
    }
    TASKS_FILE.write_text(
        json.dumps(serialized, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


load_tasks()


def _artifact_exists(task: dict) -> bool:
    report_path = _resolve_storage_path((task.get("artifacts") or {}).get("report_path"))
    return bool(report_path and report_path.exists())


def _serialize_history_item(task_id: str, task: dict) -> dict:
    status = task.get("status", "pending")
    if status == "completed" and not _artifact_exists(task):
        status = "processing"
    return {
        "task_id": task_id,
        "filename": task.get("filename"),
        "status": status,
        "progress": task.get("progress", 0),
        "created_at": task.get("created_at"),
        "error": task.get("error"),
    }


def _rewrite_report_markdown(job_dir: Path, markdown: str) -> str:
    static_prefix = f"/static/{job_dir.name}/"
    return (
        markdown
        .replace("](screenshots/", f"]({static_prefix}screenshots/")
        .replace("](screenshots_manual/", f"]({static_prefix}screenshots_manual/")
    )


async def _run_pipeline_async(task_id: str, file_path: Path):
    try:
        processing_tasks[task_id].update(
            {
                "status": "processing",
                "progress": 10,
                "message": "Starting transcript-first pipeline...",
                "started_at": datetime.now().isoformat(),
            }
        )
        save_tasks()

        loop = asyncio.get_running_loop()
        task_options = processing_tasks[task_id].get("options") or {}
        pipeline = VideoSummaryPipelineV2(
            app_root=str(APP_ROOT),
            llm_model=task_options.get("llm_model"),
            whisper_model_size=task_options.get("whisper_model_size"),
            whisper_backend=task_options.get("whisper_backend"),
            whisper_device=task_options.get("whisper_device"),
        )

        def update_progress(progress: int, message: str, artifacts: Optional[dict] = None) -> None:
            processing_tasks[task_id].update(
                {
                    "status": "processing",
                    "progress": progress,
                    "message": message,
                }
            )
            if artifacts:
                current_artifacts = processing_tasks[task_id].get("artifacts") or {}
                current_artifacts.update(_normalize_serialized_paths(artifacts))
                processing_tasks[task_id]["artifacts"] = current_artifacts
            save_tasks()

        artifacts = await loop.run_in_executor(
            None,
            lambda: pipeline.run(str(file_path), task_id, progress_callback=update_progress),
        )

        processing_tasks[task_id].update(
            {
                "status": "awaiting_manual_report",
                "progress": 100,
                "message": "Transcript ready. Paste your cloud-optimized report to continue.",
                "artifacts": _normalize_serialized_paths(artifacts),
            }
        )
        save_tasks()
    except asyncio.CancelledError:
        processing_tasks[task_id].update(
            {
                "status": "cancelled",
                "progress": 0,
                "message": "Job cancelled.",
                "error": "Cancelled by user",
            }
        )
        save_tasks()
        raise
    except Exception as exc:
        processing_tasks[task_id].update(
            {
                "status": "failed",
                "progress": 0,
                "message": "Pipeline failed.",
                "error": str(exc),
            }
        )
        save_tasks()
    finally:
        running_tasks.pop(task_id, None)


@app.get("/")
async def root():
    return {
        "message": "Video Summary Gor V2 API is running",
        "version": "0.1.0",
        "app_root": str(APP_ROOT),
        "data_root": str(RUNTIME_PATHS.data_dir),
    }


@app.get("/api/v2/health")
async def health():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/api/v2/models")
async def list_models(
    base_url: Optional[str] = None,
    api_key: Optional[str] = None,
    whisper_backend: Optional[str] = None,
):
    app_settings = load_app_settings()
    resolved_base_url = settings.normalize_openai_base_url(
        (base_url or app_settings.get("llm_base_url") or settings.OPENAI_COMPAT_BASE_URL).strip()
    )
    resolved_api_key = (api_key or app_settings.get("llm_api_key") or settings.LLM_API_KEY).strip()
    llm_models = settings.list_available_models(resolved_base_url, resolved_api_key)
    whisper_catalog = get_whisper_backend_catalog(RUNTIME_PATHS.whisper_models_dir)
    default_whisper_backend = (
        whisper_backend
        or app_settings.get("whisper_backend")
        or DEFAULT_WHISPER_BACKEND
    )
    selected_whisper_backend = default_whisper_backend if default_whisper_backend in whisper_catalog else DEFAULT_WHISPER_BACKEND
    selected_profile = whisper_catalog.get(selected_whisper_backend, whisper_catalog[DEFAULT_WHISPER_BACKEND])
    configured_whisper_device = app_settings.get("whisper_device") or DEFAULT_WHISPER_DEVICE
    configured_whisper_model_size = app_settings.get("whisper_model_size") or DEFAULT_WHISPER_MODEL_SIZE
    default_whisper_device = (
        configured_whisper_device
        if configured_whisper_device in selected_profile.get("devices", [])
        else (selected_profile.get("devices", [DEFAULT_WHISPER_DEVICE])[0])
    )
    default_whisper_model_size = (
        configured_whisper_model_size
        if configured_whisper_model_size in selected_profile.get("model_sizes", [])
        else (selected_profile.get("model_sizes", [DEFAULT_WHISPER_MODEL_SIZE])[0])
    )

    return {
        "default_llm_model": app_settings.get("preferred_llm_model") or settings.LLM_MODEL,
        "default_whisper_backend": selected_whisper_backend,
        "default_whisper_device": default_whisper_device,
        "default_whisper_model_size": default_whisper_model_size,
        "llm_models": llm_models,
        "whisper_backends": list(whisper_catalog.keys()),
        "whisper_devices": selected_profile.get("devices", []),
        "whisper_model_sizes": selected_profile.get("model_sizes", []),
        "whisper_catalog": whisper_catalog,
        "amd_npu_available": bool(whisper_catalog.get(AMD_WHISPER_BACKEND, {}).get("available")),
        "llm_base_url": resolved_base_url,
        "reachable": bool(llm_models),
        "message": "Model server reachable." if llm_models else "No models found or model server unavailable.",
    }


@app.post("/api/v2/npu-self-check")
async def run_npu_self_check(model_size: Optional[str] = None):
    app_settings = load_app_settings()
    resolved_model_size = (
        model_size
        or app_settings.get("whisper_model_size")
        or DEFAULT_WHISPER_MODEL_SIZE
    )
    if resolved_model_size not in {"base", "small", "medium"}:
        resolved_model_size = "medium"
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(
        None,
        lambda: run_amd_whisper_cpp_self_check(
            RUNTIME_PATHS.whisper_models_dir,
            model_size=resolved_model_size,
        ),
    )


@app.get("/api/v2/settings")
async def get_app_settings():
    app_settings = load_app_settings()
    return {
        "llm_base_url": app_settings.get("llm_base_url") or settings.OPENAI_COMPAT_BASE_URL,
        "llm_api_key": app_settings.get("llm_api_key") or settings.LLM_API_KEY,
        "llm_api_key_masked": mask_api_key(app_settings.get("llm_api_key")),
        "llm_api_key_present": bool(app_settings.get("llm_api_key")),
        "preferred_llm_model": app_settings.get("preferred_llm_model") or settings.LLM_MODEL,
        "whisper_backend": app_settings.get("whisper_backend") or DEFAULT_WHISPER_BACKEND,
        "whisper_device": app_settings.get("whisper_device") or DEFAULT_WHISPER_DEVICE,
        "whisper_model_size": app_settings.get("whisper_model_size") or DEFAULT_WHISPER_MODEL_SIZE,
    }


@app.put("/api/v2/settings")
async def update_app_settings(payload: AppSettingsRequest):
    current = load_app_settings()
    updated = save_app_settings(
        {
            "llm_base_url": settings.normalize_openai_base_url(
                payload.llm_base_url or current.get("llm_base_url") or settings.OPENAI_COMPAT_BASE_URL
            ),
            "llm_api_key": payload.llm_api_key if payload.llm_api_key is not None else current.get("llm_api_key"),
            "preferred_llm_model": payload.preferred_llm_model or current.get("preferred_llm_model"),
            "whisper_backend": payload.whisper_backend or current.get("whisper_backend") or DEFAULT_WHISPER_BACKEND,
            "whisper_device": payload.whisper_device or current.get("whisper_device") or DEFAULT_WHISPER_DEVICE,
            "whisper_model_size": payload.whisper_model_size or current.get("whisper_model_size") or DEFAULT_WHISPER_MODEL_SIZE,
        }
    )
    return {
        "llm_base_url": updated.get("llm_base_url"),
        "llm_api_key": updated.get("llm_api_key"),
        "llm_api_key_masked": mask_api_key(updated.get("llm_api_key")),
        "llm_api_key_present": bool(updated.get("llm_api_key")),
        "preferred_llm_model": updated.get("preferred_llm_model"),
        "whisper_backend": updated.get("whisper_backend"),
        "whisper_device": updated.get("whisper_device"),
        "whisper_model_size": updated.get("whisper_model_size"),
    }


@app.post("/api/v2/jobs/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
    llm_model: Optional[str] = Form(None),
    llm_base_url: Optional[str] = Form(None),
    llm_api_key: Optional[str] = Form(None),
    whisper_model_size: Optional[str] = Form(None),
    whisper_backend: Optional[str] = Form(None),
    whisper_device: Optional[str] = Form(None),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected")

    file_extension = Path(file.filename).suffix.lower()
    if file_extension not in {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", ".webm", ".m4v"}:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {file_extension}")

    task_id = str(uuid.uuid4())
    saved_filename = f"{task_id}{file_extension}"
    file_path = UPLOAD_DIR / saved_filename

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    file_path.write_bytes(content)

    app_settings = load_app_settings()
    processing_tasks[task_id] = {
        "task_id": task_id,
        "status": "pending",
        "progress": 0,
        "message": "Upload complete. Waiting to start processing.",
        "filename": file.filename,
        "file_path": _to_relative_path_str(file_path),
        "created_at": datetime.now().isoformat(),
        "artifacts": {},
        "options": {
            "llm_model": (llm_model or app_settings.get("preferred_llm_model") or settings.LLM_MODEL or "").strip() or None,
            "llm_base_url": settings.normalize_openai_base_url(
                llm_base_url or app_settings.get("llm_base_url") or settings.OPENAI_COMPAT_BASE_URL
            ),
            "llm_api_key": llm_api_key if llm_api_key is not None else app_settings.get("llm_api_key") or settings.LLM_API_KEY,
            "whisper_backend": (whisper_backend or app_settings.get("whisper_backend") or DEFAULT_WHISPER_BACKEND).strip(),
            "whisper_device": (whisper_device or app_settings.get("whisper_device") or DEFAULT_WHISPER_DEVICE).strip(),
            "whisper_model_size": (whisper_model_size or app_settings.get("whisper_model_size") or DEFAULT_WHISPER_MODEL_SIZE).strip(),
        },
    }
    save_tasks()

    task = asyncio.create_task(_run_pipeline_async(task_id, file_path))
    running_tasks[task_id] = task

    return UploadResponse(
        task_id=task_id,
        message="Upload successful. Processing has started.",
        filename=file.filename,
    )


@app.get("/api/v2/jobs/{task_id}", response_model=JobStatus)
async def get_job_status(task_id: str):
    task = processing_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatus(**task)


@app.get("/api/v2/history")
async def history():
    items = [
        _serialize_history_item(task_id, task)
        for task_id, task in processing_tasks.items()
    ]
    items.sort(key=lambda item: item.get("created_at") or "", reverse=True)
    return items


@app.get("/api/v2/jobs/{task_id}/report")
async def get_report(task_id: str):
    task = processing_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Job not found")

    artifacts = task.get("artifacts") or {}
    report_path = _resolve_storage_path(artifacts.get("report_path"))
    report_json_path = _resolve_storage_path(artifacts.get("report_json_path"))
    job_dir_path = _resolve_storage_path(artifacts.get("job_dir"))
    transcript_path = _resolve_storage_path(artifacts.get("transcript_path"))
    key_points_path = _resolve_storage_path(artifacts.get("key_points_path"))
    key_moments_path = _resolve_storage_path(artifacts.get("key_moments_path"))

    if not report_path or not report_path.exists():
        if task.get("status") == "failed":
            raise HTTPException(status_code=400, detail=task.get("error") or "Job failed")
        if task.get("status") == "awaiting_manual_report":
            raise HTTPException(status_code=400, detail="Transcript is ready. Paste external analysis to generate the report.")
        raise HTTPException(status_code=400, detail="Report is not ready yet")
    if job_dir_path is None:
        raise HTTPException(status_code=400, detail="Job workspace is not available")

    report_markdown = sanitize_report_markdown(report_path.read_text(encoding="utf-8"))
    screenshots = []
    screenshots_dir = _resolve_storage_path(artifacts.get("screenshots_dir")) or (job_dir_path / "screenshots")
    if screenshots_dir.exists():
        for image_path in sorted(screenshots_dir.glob("*.jpg")):
            relative_dir = image_path.parent.relative_to(job_dir_path).as_posix()
            screenshots.append(
                {
                    "name": image_path.name,
                    "url": f"/static/{job_dir_path.name}/{relative_dir}/{image_path.name}",
                }
            )

    transcript = (
        json.loads(transcript_path.read_text(encoding="utf-8"))
        if transcript_path and transcript_path.exists()
        else None
    )
    key_points = (
        json.loads(key_points_path.read_text(encoding="utf-8"))
        if key_points_path and key_points_path.exists()
        else None
    )
    key_moments = (
        json.loads(key_moments_path.read_text(encoding="utf-8"))
        if key_moments_path and key_moments_path.exists()
        else None
    )
    report_document = (
        json.loads(report_json_path.read_text(encoding="utf-8"))
        if report_json_path and report_json_path.exists()
        else None
    )

    screenshot_url_by_path = {shot["name"]: shot["url"] for shot in screenshots}
    if key_moments:
        for item in key_moments:
            screenshot_path = item.get("screenshot_path")
            if not screenshot_path:
                continue
            screenshot_name = Path(screenshot_path).name
            if screenshot_name in screenshot_url_by_path:
                item["screenshot_url"] = screenshot_url_by_path[screenshot_name]
    if report_document:
        for section in report_document.get("sections", []):
            section["evidence"] = []
            rewritten = []
            for screenshot_path in section.get("screenshots", []):
                screenshot_name = Path(screenshot_path).name
                rewritten.append(screenshot_url_by_path.get(screenshot_name, screenshot_path))
            section["screenshots"] = rewritten

    return {
        "task_id": task_id,
        "filename": task.get("filename"),
        "status": task.get("status"),
        "created_at": task.get("created_at"),
        "completed_at": task.get("completed_at"),
        "report_markdown": _rewrite_report_markdown(job_dir_path, report_markdown),
        "screenshots": screenshots,
        "transcript": transcript,
        "key_points": key_points,
        "key_moments": key_moments,
        "report_document": report_document,
        "job_dir": job_dir_path.name,
        "error": task.get("error"),
    }


@app.get("/api/v2/jobs/{task_id}/transcript")
async def get_transcript(task_id: str):
    task = processing_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Job not found")

    transcript_path = _resolve_storage_path((task.get("artifacts") or {}).get("transcript_path"))
    if not transcript_path or not transcript_path.exists():
        raise HTTPException(status_code=400, detail="Transcript is not ready yet")

    transcript = TranscriptDocument.model_validate_json(transcript_path.read_text(encoding="utf-8"))
    return {
        "task_id": task_id,
        "filename": task.get("filename"),
        "language": transcript.language,
        "segment_count": len(transcript.segments),
        "transcript": transcript.model_dump(),
        "preview_text": transcript_preview_text(transcript),
        "copy_prompt_hint": (
            "Ask your external LLM to keep the original timestamps and return sections with explicit time ranges, "
            "for example: ## Topic Name\\n00:35-01:12\\nSummary..."
        ),
    }


@app.post("/api/v2/jobs/{task_id}/manual-report")
async def create_manual_report(task_id: str, payload: ManualReportRequest):
    task = processing_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Job not found")

    artifacts = task.get("artifacts") or {}
    transcript_path = _resolve_storage_path(artifacts.get("transcript_path"))
    job_dir_path = _resolve_storage_path(artifacts.get("job_dir"))
    file_path = _resolve_storage_path(task.get("file_path"))

    if not transcript_path or not transcript_path.exists():
        raise HTTPException(status_code=400, detail="Transcript is not ready yet")
    if not job_dir_path or not job_dir_path.exists():
        raise HTTPException(status_code=400, detail="Job workspace is not ready yet")
    if not file_path or not file_path.exists():
        raise HTTPException(status_code=400, detail="Source video is missing")

    transcript = TranscriptDocument.model_validate_json(transcript_path.read_text(encoding="utf-8"))
    task_options = task.get("options") or {}
    builder = ManualReportBuilder(
        llm_model=task_options.get("llm_model"),
        llm_base_url=task_options.get("llm_base_url"),
        llm_api_key=task_options.get("llm_api_key"),
    )
    executive_summary, key_points, key_moments, report_document = builder.build_manual_report(
        transcript,
        payload.analysis_text,
    )

    screenshots_dir = job_dir_path / "screenshots_manual"
    screenshots_dir.mkdir(exist_ok=True)
    media = MediaService()

    for idx, moment in enumerate(key_moments, start=1):
        screenshot_path = screenshots_dir / f"{idx:02d}_{task_id}.jpg"
        try:
            media.capture_frame_at_timestamp(
                str(file_path),
                moment.capture_at,
                str(screenshot_path),
                width=1280,
            )
            relative_screenshot = screenshot_path.relative_to(job_dir_path).as_posix()
            moment.screenshot_path = relative_screenshot
            for section in report_document.sections:
                if section.heading == moment.key_point_title:
                    section.screenshots = [relative_screenshot]
                    break
        except Exception as exc:
            moment.capture_error = str(exc)

    report_path = job_dir_path / "report.manual.md"
    report_json_path = job_dir_path / "report.manual.json"
    key_points_path = job_dir_path / "key_points.manual.json"
    key_moments_path = job_dir_path / "key_moments.manual.json"

    report_path.write_text(builder.render_final_markdown(report_document, payload.analysis_text), encoding="utf-8")
    builder.write_supporting_json(
        key_points_path=key_points_path,
        key_moments_path=key_moments_path,
        report_json_path=report_json_path,
        executive_summary=executive_summary,
        key_points=key_points,
        key_moments=key_moments,
        report_document=report_document,
    )

    artifacts.update(
        {
            "report_path": _to_relative_path_str(report_path),
            "report_json_path": _to_relative_path_str(report_json_path),
            "key_points_path": _to_relative_path_str(key_points_path),
            "key_moments_path": _to_relative_path_str(key_moments_path),
            "screenshots_dir": _to_relative_path_str(screenshots_dir),
        }
    )
    processing_tasks[task_id]["artifacts"] = artifacts
    processing_tasks[task_id]["status"] = "completed"
    processing_tasks[task_id]["progress"] = 100
    processing_tasks[task_id]["message"] = "Manual report generated from external analysis."
    processing_tasks[task_id]["completed_at"] = datetime.now().isoformat()
    save_tasks()

    return {
        "task_id": task_id,
        "message": "Manual report generated successfully.",
        "sections": [
            {
                "heading": section.heading,
                "time_range": f"{format_timestamp(section.start or 0)} - {format_timestamp(section.end or 0)}",
            }
            for section in report_document.sections
        ],
    }


@app.delete("/api/v2/jobs/{task_id}")
async def delete_job(task_id: str):
    task = processing_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Job not found")

    running = running_tasks.get(task_id)
    if running:
        running.cancel()

    file_path = _resolve_storage_path(task.get("file_path"))
    if file_path and file_path.exists():
        file_path.unlink(missing_ok=True)

    job_dir_path = _resolve_storage_path((task.get("artifacts") or {}).get("job_dir"))
    if job_dir_path and job_dir_path.exists():
        shutil.rmtree(job_dir_path, ignore_errors=True)

    processing_tasks.pop(task_id, None)
    save_tasks()
    return {"message": "Job deleted"}
