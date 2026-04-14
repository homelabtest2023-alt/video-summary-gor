from __future__ import annotations

import json
import re
from typing import List

from backend.core.llm import OpenAICompatibleLLMClient
from backend.core.transcript import chunk_transcript, transcript_to_text
from backend.models.schemas import KeyPoint, TranscriptDocument


class TranscriptSummarizer:
    def __init__(self, llm_model: str | None = None):
        try:
            self.llm = OpenAICompatibleLLMClient(model=llm_model)
        except Exception:
            self.llm = None

    def _build_prompt(self, document: TranscriptDocument) -> str:
        transcript_text = transcript_to_text(document)
        return (
            "You are extracting structured key points from a timestamped transcript.\n"
            "Return valid JSON only.\n"
            "Schema:\n"
            "{\n"
            '  "executive_summary": "short summary",\n'
            '  "key_points": [\n'
            "    {\n"
            '      "title": "short title",\n'
            '      "summary": "1-3 sentence summary",\n'
            '      "evidence_segment_ids": [12, 13],\n'
            '      "evidence_quotes": ["exact quote"],\n'
            '      "confidence": 0.92\n'
            "    }\n"
            "  ]\n"
            "}\n\n"
            "Rules:\n"
            "- do not invent timestamps\n"
            "- evidence_segment_ids must cite the provided segment IDs\n"
            "- evidence_quotes must be exact or near-exact snippets from the transcript\n"
            "- prefer 5 to 8 key points\n\n"
            f"Transcript:\n{transcript_text}"
        )

    def _fallback_summary(self, document: TranscriptDocument) -> tuple[str, List[KeyPoint]]:
        chunks = chunk_transcript(document, max_chars=1800)
        if not document.segments:
            return ("No transcript content was available.", [])

        executive_summary = " ".join(segment.text for segment in document.segments[:3]).strip()
        if not executive_summary:
            executive_summary = "Transcript captured successfully, but no summary could be generated."

        key_points: List[KeyPoint] = []
        for idx, chunk in enumerate(chunks[:6], start=1):
            if not chunk:
                continue
            summary = " ".join(segment.text for segment in chunk[:2]).strip()
            title = f"Key Moment {idx}"
            key_points.append(
                KeyPoint(
                    title=title,
                    summary=summary or chunk[0].text,
                    evidence_segment_ids=[segment.segment_id for segment in chunk[:3]],
                    evidence_quotes=[segment.text for segment in chunk[:2] if segment.text],
                    confidence=0.45,
                )
            )
        return executive_summary, key_points

    def _parse_json(self, raw: str) -> dict:
        text = raw.strip()
        fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
        if fenced:
            text = fenced.group(1)
        return json.loads(text)

    def _sanitize_key_points(
        self,
        document: TranscriptDocument,
        payload: dict,
    ) -> List[KeyPoint]:
        valid_segment_ids = {segment.segment_id for segment in document.segments}
        sanitized: List[KeyPoint] = []

        for idx, item in enumerate(payload.get("key_points", []), start=1):
            if not isinstance(item, dict):
                continue

            evidence_segment_ids = [
                int(segment_id)
                for segment_id in item.get("evidence_segment_ids", [])
                if isinstance(segment_id, int) and segment_id in valid_segment_ids
            ]

            evidence_quotes = [
                str(quote).strip()
                for quote in item.get("evidence_quotes", [])
                if str(quote).strip()
            ]

            title = str(item.get("title") or f"Key Point {idx}").strip()
            summary = str(item.get("summary") or "").strip()
            confidence = item.get("confidence")
            confidence = float(confidence) if isinstance(confidence, (int, float)) else None

            if not summary and not evidence_quotes:
                continue

            sanitized.append(
                KeyPoint(
                    title=title,
                    summary=summary or evidence_quotes[0],
                    evidence_segment_ids=evidence_segment_ids,
                    evidence_quotes=evidence_quotes[:3],
                    confidence=confidence,
                )
            )

        return sanitized

    def summarize(self, document: TranscriptDocument) -> tuple[str, List[KeyPoint]]:
        if self.llm is None:
            return self._fallback_summary(document)

        try:
            response = self.llm.chat(
                self._build_prompt(document),
                system_message="You convert transcripts into structured JSON without extra prose.",
            )
            payload = self._parse_json(response)
            executive_summary = str(payload.get("executive_summary", "")).strip()
            key_points = self._sanitize_key_points(document, payload)
            if executive_summary and key_points:
                return executive_summary, key_points
        except Exception:
            pass

        return self._fallback_summary(document)
