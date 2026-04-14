from __future__ import annotations

from pathlib import Path

from backend.models.schemas import KeyMoment, KeyPoint, ReportDocument, ReportSection, TranscriptDocument


def sanitize_report_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    sanitized: list[str] = []
    skip_evidence = False

    for line in lines:
        stripped = line.strip()
        if stripped == "## Transcript Appendix":
            break
        if stripped == "### Evidence":
            skip_evidence = True
            continue
        if skip_evidence and stripped.startswith("## "):
            skip_evidence = False
        if skip_evidence:
            continue
        sanitized.append(line)

    return "\n".join(sanitized).rstrip() + "\n"


def format_timestamp(seconds: float) -> str:
    total = max(int(seconds), 0)
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


class ReportAssembler:
    def build_report(
        self,
        title: str,
        executive_summary: str,
        transcript: TranscriptDocument,
        key_points: list[KeyPoint],
        key_moments: list[KeyMoment],
    ) -> ReportDocument:
        screenshots_by_title = {
            moment.key_point_title: moment.screenshot_path
            for moment in key_moments
            if moment.screenshot_path
        }
        timing_by_title = {moment.key_point_title: moment for moment in key_moments}

        sections: list[ReportSection] = []
        for point in key_points:
            moment = timing_by_title.get(point.title)
            screenshots = [screenshots_by_title[point.title]] if point.title in screenshots_by_title else []
            sections.append(
                ReportSection(
                    heading=point.title,
                    summary=point.summary,
                    evidence=point.evidence_quotes,
                    screenshots=screenshots,
                    start=moment.start if moment else None,
                    end=moment.end if moment else None,
                )
            )

        return ReportDocument(
            title=title,
            source_video=transcript.video_path,
            language=transcript.language,
            executive_summary=executive_summary,
            sections=sections,
            transcript_appendix=transcript.segments,
        )

    def render_markdown(self, report: ReportDocument) -> str:
        lines = [
            f"# {report.title}",
            "",
            f"- Source Video: {Path(report.source_video).name}",
            f"- Language: {report.language or 'unknown'}",
            "",
            "## Executive Summary",
            "",
            report.executive_summary or "No summary available.",
            "",
        ]

        for section in report.sections:
            lines.extend(
                [
                    f"## {section.heading}",
                    "",
                ]
            )
            if section.start is not None and section.end is not None:
                lines.append(
                    f"- Time Range: {format_timestamp(section.start)} - {format_timestamp(section.end)}"
                )
                lines.append("")

            lines.append(section.summary)
            lines.append("")

            for screenshot in section.screenshots:
                normalized = screenshot.replace("\\", "/")
                lines.append(f"![{section.heading}]({normalized})")
                lines.append("")
        return "\n".join(lines)
