from __future__ import annotations

import re

from backend.core.transcript import segments_by_ids
from backend.models.schemas import KeyMoment, KeyPoint, TranscriptDocument


class GroundingService:
    @staticmethod
    def _normalize_text(text: str) -> str:
        return re.sub(r"\s+", "", (text or "").lower())

    def _segments_from_quotes(
        self,
        document: TranscriptDocument,
        quotes: list[str],
    ):
        normalized_quotes = [self._normalize_text(quote) for quote in quotes if quote]
        if not normalized_quotes:
            return []

        matched = []
        for segment in document.segments:
            segment_text = self._normalize_text(segment.text)
            if any(quote and (quote in segment_text or segment_text in quote) for quote in normalized_quotes):
                matched.append(segment)
        return matched

    def _segments_from_keywords(
        self,
        document: TranscriptDocument,
        point: KeyPoint,
    ):
        tokens = [
            token
            for token in re.findall(r"[\w\u4e00-\u9fff]+", f"{point.title} {point.summary}")
            if len(token) >= 2
        ]
        if not tokens:
            return []

        scored = []
        for segment in document.segments:
            text = segment.text.lower()
            score = sum(1 for token in tokens if token.lower() in text)
            if score:
                scored.append((score, segment))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [segment for _, segment in scored[:3]]

    def ground(self, document: TranscriptDocument, key_points: list[KeyPoint]) -> list[KeyMoment]:
        grounded: list[KeyMoment] = []

        for point in key_points:
            evidence_segments = segments_by_ids(document, point.evidence_segment_ids)
            if not evidence_segments:
                evidence_segments = self._segments_from_quotes(document, point.evidence_quotes)
            if not evidence_segments:
                evidence_segments = self._segments_from_keywords(document, point)
            if not evidence_segments:
                continue

            start = evidence_segments[0].start
            end = evidence_segments[-1].end
            duration = max(end - start, 0)
            capture_at = start + (duration / 2 if duration else 0)

            grounded.append(
                KeyMoment(
                    key_point_title=point.title,
                    start=start,
                    end=end,
                    capture_at=capture_at,
                    evidence_segment_ids=point.evidence_segment_ids,
                )
            )

        return grounded
