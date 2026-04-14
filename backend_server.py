from __future__ import annotations

import os

import uvicorn

from backend.api.main import app


if __name__ == "__main__":
    uvicorn.run(
        app,
        host=os.getenv("VIDEO_SUMMARY_GOR_HOST", "127.0.0.1"),
        port=int(os.getenv("VIDEO_SUMMARY_GOR_PORT", "8100")),
    )
