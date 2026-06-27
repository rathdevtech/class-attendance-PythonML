from __future__ import annotations

import customtkinter as ctk

from ui.base import PageFrame
from ui.widgets import BarChart, DataTable, MetricCard


class DashboardPage(PageFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, fg_color="transparent")
        self.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self.cards = {
            "total_students": MetricCard(self, "Total Students", "#3AB0FF"),
            "present_today": MetricCard(self, "Present Today", "#2BC48A"),
            "late_today": MetricCard(self, "Late Today", "#FFB020"),
            "absent_today": MetricCard(self, "Absent Today", "#FF6B6B"),
            "total_classes": MetricCard(self, "Total Classes", "#6C7BFF"),
        }
        for index, card in enumerate(self.cards.values()):
            card.grid(row=0, column=index, sticky="nsew", padx=8, pady=(0, 14))

        self.daily_chart = BarChart(self, "Daily Attendance Trend")
        self.class_chart = BarChart(self, "Class Comparison")
        self.major_chart = BarChart(self, "Major Comparison")
        self.monthly_chart = BarChart(self, "Monthly Summary")
        self.daily_chart.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=8, pady=8)
        self.class_chart.grid(row=1, column=3, columnspan=2, sticky="nsew", padx=8, pady=8)
        self.major_chart.grid(row=2, column=0, columnspan=3, sticky="nsew", padx=8, pady=8)
        self.monthly_chart.grid(row=2, column=3, columnspan=2, sticky="nsew", padx=8, pady=8)

        self.recent_attendance = DataTable(
            self,
            ["date", "time", "name", "student_id", "status", "subject"],
            ["Date", "Time", "Name", "Student ID", "Status", "Subject"],
            height=8,
        )
        self.recent_sessions = DataTable(
            self,
            ["date", "class", "subject", "status", "teacher"],
            ["Date", "Class", "Subject", "Status", "Teacher"],
            height=8,
        )
        recent_attendance_frame = ctk.CTkFrame(self, fg_color="#EEF4FB", corner_radius=16)
        recent_attendance_frame.grid(row=3, column=0, columnspan=3, sticky="nsew", padx=8, pady=8)
        recent_attendance_frame.grid_rowconfigure(1, weight=1)
        recent_attendance_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            recent_attendance_frame,
            text="Last Scanned Students",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#14375A",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        self.recent_attendance.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

        recent_sessions_frame = ctk.CTkFrame(self, fg_color="#EEF4FB", corner_radius=16)
        recent_sessions_frame.grid(row=3, column=3, columnspan=2, sticky="nsew", padx=8, pady=8)
        recent_sessions_frame.grid_rowconfigure(1, weight=1)
        recent_sessions_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            recent_sessions_frame,
            text="Last Attendance Sessions",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#14375A",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        self.recent_sessions.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))

    def refresh(self) -> None:
        attendance_service = self.app.services.attendance
        metrics = attendance_service.get_dashboard_metrics()
        for key, card in self.cards.items():
            card.set_value(metrics.get(key, 0))

        self.daily_chart.draw(attendance_service.get_daily_trend())
        self.class_chart.draw(attendance_service.get_class_comparison())
        self.major_chart.draw(attendance_service.get_major_comparison())
        self.monthly_chart.draw(attendance_service.get_monthly_summary())

        recent_activity_rows = [
            (
                row["attendance_date"],
                row["attendance_time"],
                row["full_name"],
                row["student_id"],
                row["status"],
                row["subject"],
            )
            for row in attendance_service.get_recent_activity()
        ]
        self.recent_attendance.replace_rows(recent_activity_rows)

        recent_session_rows = [
            (
                row["session_date"],
                row["class_name"],
                row["subject"],
                row["status"],
                row["teacher_name"],
            )
            for row in attendance_service.get_recent_sessions()
        ]
        self.recent_sessions.replace_rows(recent_session_rows)
