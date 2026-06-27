from __future__ import annotations

import customtkinter as ctk

from ui.base import PageFrame
from ui.widgets import DataTable


class SessionsPage(PageFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, fg_color="transparent")
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(self, fg_color="#162333", corner_radius=18)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(left, text="Attendance Sessions", font=ctk.CTkFont(size=22, weight="bold"), text_color="#F6FAFF").grid(
            row=0, column=0, sticky="w", padx=18, pady=(18, 8)
        )
        self.sessions_table = DataTable(
            left,
            ["id", "date", "class_name", "subject", "status", "teacher_name"],
            ["ID", "Date", "Class", "Subject", "Status", "Teacher"],
            height=18,
        )
        self.sessions_table.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.sessions_table.tree.bind("<<TreeviewSelect>>", self._on_session_selected)

        right = ctk.CTkFrame(self, fg_color="#EEF4FB", corner_radius=18)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(right, text="Session Attendance Detail", font=ctk.CTkFont(size=22, weight="bold"), text_color="#14375A").grid(
            row=0, column=0, sticky="w", padx=18, pady=(18, 8)
        )
        self.detail_table = DataTable(
            right,
            ["student_id", "full_name", "class_name", "major_name", "status", "time", "confidence"],
            ["Student ID", "Name", "Class", "Major", "Status", "Time", "Confidence"],
            height=18,
        )
        self.detail_table.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))

    def refresh(self) -> None:
        rows = self.app.services.attendance.list_sessions()
        self.sessions_table.replace_rows(
            [
                (
                    row["id"],
                    row["session_date"],
                    row["class_name"],
                    row["subject"],
                    row["status"],
                    row["teacher_name"],
                )
                for row in rows
            ]
        )

    def _on_session_selected(self, _event=None) -> None:
        selection = self.sessions_table.tree.selection()
        if not selection:
            return
        session_id = int(self.sessions_table.tree.item(selection[0], "values")[0])
        rows = self.app.services.attendance.get_session_attendance(session_id)
        self.detail_table.replace_rows(
            [
                (
                    row["student_id"],
                    row["full_name"],
                    row["class_name"],
                    row["major_name"],
                    row["status"],
                    row["attendance_time"],
                    f"{float(row['confidence'] or 0):.2f}",
                )
                for row in rows
            ]
        )
