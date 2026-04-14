from __future__ import annotations

import json
import re
from pathlib import Path

from backend.core.llm import OpenAICompatibleLLMClient
from backend.core.report import ReportAssembler
from backend.core.transcript import segments_in_range
from backend.models.schemas import KeyMoment, KeyPoint, ReportDocument, ReportSection, TranscriptDocument


TIMESTAMP_RANGE_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{1,2}:\d{2})\s*(?:-|–|—|~|to|TO|至)\s*(?P<end>(?:\d{1,2}:)?\d{1,2}:\d{2})"
)


def parse_timestamp(value: str) -> float:
    parts = [int(part) for part in value.strip().split(":")]
    if len(parts) == 2:
        minutes, seconds = parts
        return (minutes * 60) + seconds
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return (hours * 3600) + (minutes * 60) + seconds
    raise ValueError(f"Unsupported timestamp format: {value}")


def _clean_heading(text: str) -> str:
    return re.sub(r"^[#*\-\d\.\)\s]+", "", text).strip()


class ManualReportBuilder:
    def __init__(
        self,
        llm_model: str | None = None,
        llm_base_url: str | None = None,
        llm_api_key: str | None = None,
    ):
        self.report = ReportAssembler()
        try:
            self.llm = OpenAICompatibleLLMClient(
                model=llm_model,
                base_url=llm_base_url,
                api_key=llm_api_key,
            )
        except Exception:
            self.llm = None

    def parse_analysis(self, analysis_text: str) -> list[dict]:
        blocks = [block.strip() for block in re.split(r"\n\s*\n+", analysis_text.strip()) if block.strip()]
        sections: list[dict] = []

        for idx, block in enumerate(blocks, start=1):
            match = TIMESTAMP_RANGE_RE.search(block)
            if not match:
                continue

            lines = [line.strip() for line in block.splitlines() if line.strip()]
            title = ""
            summary_lines: list[str] = []

            for line in lines:
                if TIMESTAMP_RANGE_RE.search(line):
                    continue
                if not title:
                    title = _clean_heading(line)
                    continue
                summary_lines.append(line)

            if not title:
                title = f"Manual Highlight {idx}"

            cleaned_summary = "\n".join(summary_lines).strip()
            cleaned_summary = cleaned_summary or _clean_heading(TIMESTAMP_RANGE_RE.sub("", block))

            sections.append(
                {
                    "title": title,
                    "start": parse_timestamp(match.group("start")),
                    "end": parse_timestamp(match.group("end")),
                    "summary": cleaned_summary,
                }
            )

        return sections

    def build_manual_report(
        self,
        transcript: TranscriptDocument,
        analysis_text: str,
    ) -> tuple[str, list[KeyPoint], list[KeyMoment], ReportDocument]:
        parsed_sections = self.parse_analysis(analysis_text)
        if not parsed_sections:
            raise ValueError(
                "No valid time ranges were found. Include ranges like 00:35-01:12 or 01:02:10 to 01:03:00."
            )

        key_points: list[KeyPoint] = []
        key_moments: list[KeyMoment] = []
        report_sections: list[ReportSection] = []

        for section in parsed_sections:
            overlapping = segments_in_range(transcript, section["start"], section["end"])
            evidence_quotes = [segment.text for segment in overlapping[:3] if segment.text]
            evidence_segment_ids = [segment.segment_id for segment in overlapping]
            capture_at = section["start"] + max(section["end"] - section["start"], 0) / 2

            key_points.append(
                KeyPoint(
                    title=section["title"],
                    summary=section["summary"],
                    evidence_segment_ids=evidence_segment_ids,
                    evidence_quotes=evidence_quotes,
                    confidence=1.0,
                )
            )
            key_moments.append(
                KeyMoment(
                    key_point_title=section["title"],
                    start=section["start"],
                    end=section["end"],
                    capture_at=capture_at,
                    evidence_segment_ids=evidence_segment_ids,
                )
            )
            report_sections.append(
                ReportSection(
                    heading=section["title"],
                    summary=section["summary"],
                    evidence=evidence_quotes,
                    screenshots=[],
                    start=section["start"],
                    end=section["end"],
                )
            )

        executive_summary = "External analysis imported and grounded to the transcript timeline."
        report_document = ReportDocument(
            title=Path(transcript.video_path).stem,
            source_video=transcript.video_path,
            language=transcript.language,
            executive_summary=executive_summary,
            sections=report_sections,
            transcript_appendix=transcript.segments,
        )
        return executive_summary, key_points, key_moments, report_document

    def render_final_markdown(
        self,
        report_document: ReportDocument,
        source_analysis: str,
    ) -> str:
        if self.llm is None:
            return self.report.render_markdown(report_document)

        sections_payload = [
            {
                "heading": section.heading,
                "summary": section.summary,
                "start": section.start,
                "end": section.end,
                "evidence": section.evidence,
                "screenshots": section.screenshots,
            }
            for section in report_document.sections
        ]
        prompt = (
            "Convert the source analysis and structured timeline data into a final Markdown report.\n"
            "Rules:\n"
            "- keep all provided headings and time ranges\n"
            "- keep screenshot links exactly as they appear in the structured data\n"
            "- do not invent timestamps, screenshots, or new sections\n"
            "- write naturally and clearly, following the language of the source analysis when possible\n\n"
            f"Source analysis:\n{source_analysis}\n\n"
            f"Structured data:\n{json.dumps({'title': report_document.title, 'executive_summary': report_document.executive_summary, 'sections': sections_payload}, ensure_ascii=False, indent=2)}"
        )
        try:
            return self.llm.chat(
                prompt,
                system_message="You format grounded video reports into Markdown without changing the facts.",
            )
        except Exception:
            return self.report.render_markdown(report_document)

    @staticmethod
    def write_supporting_json(
        key_points_path: Path,
        key_moments_path: Path,
        report_json_path: Path,
        executive_summary: str,
        key_points: list[KeyPoint],
        key_moments: list[KeyMoment],
        report_document: ReportDocument,
    ) -> None:
        key_points_path.write_text(
            json.dumps(
                {
                    "executive_summary": executive_summary,
                    "key_points": [item.model_dump() for item in key_points],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        key_moments_path.write_text(
            json.dumps([item.model_dump() for item in key_moments], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        report_json_path.write_text(report_document.model_dump_json(indent=2), encoding="utf-8")
