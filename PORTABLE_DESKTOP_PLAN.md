# Video Summary Gor Portable Desktop Plan

## What Is Done

- Added a shared runtime path layer in `backend/core/runtime_paths.py`.
- Moved writable runtime state to a portable layout rooted at `data/`.
- Switched backend task persistence to save relative paths where possible.
- Added a migration fallback from the legacy root `tasks_v2.json`.
- Added `backend_server.py` as the future backend executable entry point.
- Switched the frontend to `HashRouter` for safer desktop navigation.
- Added frontend runtime API resolution so desktop builds can talk to `http://127.0.0.1:8100` without relying on the Vite proxy.
- Added a minimal Tauri v2 shell under `frontend/src-tauri/`.

## Portable Layout

```text
VideoSummaryGorPortable/
  VideoSummaryGor.exe
  runtime/
    backend/
      backend_server.exe
    ffmpeg/
      bin/
        ffmpeg.exe
        ffprobe.exe
  models/
    whisper/
  data/
    uploads/
    output/
    tasks_v2.json
  logs/
```

## Current Runtime Assumptions

- Bundled `ffmpeg` is expected at `runtime/ffmpeg/bin/ffmpeg.exe`.
- Whisper models are expected under `models/whisper/`.
- Jobs, uploads, generated reports, and task state live under `data/`.
- The desktop frontend expects the backend API at `http://127.0.0.1:8100` unless `VITE_API_BASE_URL` is set.

## Next Packaging Steps

1. Build a standalone backend executable from `backend_server.py`.
2. Place that executable under `runtime/backend/`.
3. Add a Tauri sidecar configuration once the backend executable exists.
4. Generate Windows icon assets for `frontend/src-tauri/icons/`.
5. Install Rust/Cargo on the build machine and run `npm run desktop:build` from `frontend/`.

## Validation Status

- Python source files compile successfully with `py_compile`.
- The React frontend builds successfully with `npm run build`.
- Tauri CLI is installed in the frontend workspace.
- Full desktop packaging is not yet runnable on this machine because Rust/Cargo is not installed.
