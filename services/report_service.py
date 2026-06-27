from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from services.attendance_service import AttendanceService


class ReportService:
    def __init__(self, attendance_service: AttendanceService) -> None:
        self.attendance_service = attendance_service

    def _build_dataframe(self, filters: dict[str, str]) -> pd.DataFrame:
        rows = self.attendance_service.fetch_attendance_report(filters)
        return pd.DataFrame(rows)

    def export_csv(self, destination: str, filters: dict[str, str]) -> int:
        dataframe = self._build_dataframe(filters)
        dataframe.to_csv(destination, index=False)
        return len(dataframe.index)

    def export_excel(self, destination: str, filters: dict[str, str]) -> int:
        dataframe = self._build_dataframe(filters)
        with pd.ExcelWriter(destination, engine="openpyxl") as writer:
            dataframe.to_excel(writer, index=False, sheet_name="Attendance")
        return len(dataframe.index)

    def export_pdf(
        self,
        destination: str,
        filters: dict[str, str],
        school_name: str,
        logo_path: str = "",
    ) -> int:
        dataframe = self._build_dataframe(filters)
        rows = dataframe.fillna("").to_dict(orient="records")
        doc = SimpleDocTemplate(destination, pagesize=A4, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            textColor=colors.HexColor("#14375A"),
            fontSize=18,
            spaceAfter=8,
        )
        subtitle_style = ParagraphStyle(
            "SubTitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            textColor=colors.HexColor("#4B657D"),
            fontSize=10,
            spaceAfter=12,
        )

        story = []
        if logo_path and Path(logo_path).exists():
            story.append(Image(logo_path, width=64, height=64))
            story.append(Spacer(1, 8))
        story.append(Paragraph(school_name or "Attendance Report", title_style))
        story.append(Paragraph("Student Face Recognition Attendance Summary", styles["Heading2"]))
        story.append(
            Paragraph(
                f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M')} | Total records: {len(rows)}",
                subtitle_style,
            )
        )

        summary = self._summary_rows(rows)
        story.append(Paragraph("Summary", styles["Heading3"]))
        story.append(
            Table(
                [["Present", summary["Present"]], ["Late", summary["Late"]], ["Absent", summary["Absent"]]],
                colWidths=[160, 120],
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F2F6FA")),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C8D4E3")),
                        ("PADDING", (0, 0), (-1, -1), 8),
                    ]
                ),
            )
        )
        story.append(Spacer(1, 14))

        table_data = [["Date", "Time", "Student ID", "Name", "Class", "Major", "Subject", "Status", "Confidence"]]
        for row in rows:
            table_data.append(
                [
                    row.get("attendance_date", ""),
                    row.get("attendance_time", ""),
                    row.get("student_id", ""),
                    row.get("full_name", ""),
                    row.get("class_name", ""),
                    row.get("major_name", ""),
                    row.get("subject", ""),
                    row.get("status", ""),
                    f"{float(row.get('confidence', 0)):.2f}",
                ]
            )

        attendance_table = Table(table_data, repeatRows=1)
        attendance_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14375A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C8D4E3")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7FAFC")]),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(attendance_table)
        story.append(Spacer(1, 20))
        story.append(Paragraph("Signatures", styles["Heading3"]))
        story.append(Paragraph("Prepared by: ____________________", styles["Normal"]))
        story.append(Paragraph("Approved by: ____________________", styles["Normal"]))

        doc.build(story)
        return len(rows)

    def _summary_rows(self, rows: list[dict[str, object]]) -> dict[str, int]:
        summary = {"Present": 0, "Late": 0, "Absent": 0}
        for row in rows:
            status = str(row.get("status", ""))
            if status in summary:
                summary[status] += 1
        return summary
