# Video Summary Gor V2

This is the new clean-slate workspace for the transcript-first rewrite.

The legacy project remains untouched at:

- `D:\App_Projects\video-devour`

This workspace is where the new implementation will continue:

- `D:\App_Projects\video-summary-gor-v2`

## Product direction

1. Extract audio from uploaded videos with `ffmpeg`
2. Transcribe with `faster-whisper` or `amd-whisper.cpp`
3. Ask the LLM for structured key points
4. Ground key points back to transcript timestamps
5. Capture screenshots at grounded timestamps
6. Assemble a screenshot-backed report

## Current state

- reusable frontend shell adapted for the new `/workspace/*` flow
- new transcript-first backend pipeline is wired into `/api/v2`
- report API returns markdown, screenshots, grounded moments, and structured report JSON
- LLM summarization now uses an OpenAI-compatible client with heuristic fallback
- Whisper runtime selection supports `faster-whisper` (`auto/cpu/cuda`) and AMD Ryzen AI `whisper.cpp` (`amd_npu`) when the runtime is installed
- legacy pipeline is not the default path for the new workspace

## AMD Whisper NPU notes

- `amd-whisper.cpp` is treated as an optional external runtime
- set `AMD_WHISPER_CPP_EXECUTABLE` or `AMD_WHISPER_CPP_DIR` after installing the AMD-maintained `whisper.cpp` runtime
- place AMD-compatible Whisper model files such as `ggml-small.bin` or `ggml-medium.bin` under `models/whisper/`, or set `AMD_WHISPER_MODEL_PATH`
- current integration expects Windows and an installed Ryzen AI runtime

## Current endpoints

- `GET /api/v2/health`
- `POST /api/v2/jobs/upload`
- `GET /api/v2/jobs/{task_id}`
- `GET /api/v2/jobs/{task_id}/report`
- `GET /api/v2/history`
- `DELETE /api/v2/jobs/{task_id}`

## Local startup

- backend: `python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8100`
- frontend: `cd frontend && npm run dev`

## Next step

Run a full upload smoke test against the new pipeline, then tighten the report editing/export path on top of the structured report contract.
