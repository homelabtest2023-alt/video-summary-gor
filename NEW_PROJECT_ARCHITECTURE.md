# Video Summary Gor V2

## Goal

Replace the brittle heading-matching pipeline with a transcript-first workflow:

1. Extract audio from video with `ffmpeg`
2. Transcribe audio with `faster-whisper`
3. Ask the LLM for structured key points
4. Ground key points back to transcript timestamps
5. Capture screenshots from grounded timestamps
6. Assemble a final markdown/html report

## Backend layout

- `backend/core/media.py`
  - audio extraction
  - single-frame capture
  - optional preview clip capture
- `backend/core/asr.py`
  - faster-whisper wrapper
- `backend/core/transcript.py`
  - transcript schema helpers
  - chunking and flattening
- `backend/core/summarize.py`
  - LLM prompts and JSON parsing
- `backend/core/grounding.py`
  - quote/segment based timestamp grounding
- `backend/core/report.py`
  - markdown report assembly
- `backend/models/schemas.py`
  - typed contracts for transcript, key points, report sections
- `backend/services/pipeline_v2.py`
  - orchestration for the new linear pipeline

## Frontend layout

- `frontend/src/pages/UploadPage.jsx`
- `frontend/src/pages/JobStatusPage.jsx`
- `frontend/src/pages/ReportPage.jsx`
- `frontend/src/pages/HistoryPage.jsx`
- `frontend/src/pages/WorkspaceShell.jsx`

The visual shell is reused from the current UI, but page orchestration is route-driven instead of relying on `MainApp`.

## Grounding principle

The LLM should never invent timestamps.

Preferred grounding sources:

- transcript `segment_id`
- direct quoted evidence from transcript text
- deterministic fallback windows around matched segments

## V1 scope

- no VLM scoring
- no heading-to-video semantic matching
- no speaker diarization
- one screenshot per grounded key point
- markdown report with screenshots and transcript appendix

## Immediate build order

1. Backend contracts and core modules
2. New pipeline service skeleton
3. New route-driven frontend pages
4. API wiring
5. End-to-end smoke test
