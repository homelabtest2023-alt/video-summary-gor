from __future__ import annotations

from typing import Iterable, List

from backend.models.schemas import TranscriptDocument, TranscriptSegment
from backend.core.report import format_timestamp


def transcript_to_text(document: TranscriptDocument) -> str:
    return "\n".join(
        f"[{segment.segment_id}] {segment.start:.2f}-{segment.end:.2f} {segment.text}"
        for segment in document.segments
    )


def chunk_transcript(
    document: TranscriptDocument,
    max_chars: int = 6000,
) -> List[List[TranscriptSegment]]:
    chunks: List[List[TranscriptSegment]] = []
    current: List[TranscriptSegment] = []
    current_size = 0

    for segment in document.segments:
        line = f"[{segment.segment_id}] {segment.text}"
        if current and current_size + len(line) > max_chars:
            chunks.append(current)
            current = []
            current_size = 0

        current.append(segment)
        current_size += len(line)

    if current:
        chunks.append(current)
    return chunks


def merge_segment_window(segments: Iterable[TranscriptSegment]) -> tuple[float, float]:
    items = list(segments)
    if not items:
        return (0.0, 0.0)
    return (items[0].start, items[-1].end)


def segments_by_ids(document: TranscriptDocument, segment_ids: list[int]) -> list[TranscriptSegment]:
    wanted = set(segment_ids)
    return [segment for segment in document.segments if segment.segment_id in wanted]


def segments_in_range(
    document: TranscriptDocument,
    start: float,
    end: float,
) -> list[TranscriptSegment]:
    return [
        segment
        for segment in document.segments
        if segment.end >= start and segment.start <= end
    ]


def transcript_preview_text(document: TranscriptDocument) -> str:
    return "\n".join(
        f"[{format_timestamp(segment.start)} - {format_timestamp(segment.end)}] {segment.text}"
        for segment in document.segments
    )
