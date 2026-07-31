from __future__ import annotations

from datetime import datetime
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from ui.base import PageFrame
from ui.dialogs import show_error, show_info
from ui.widgets import DataTable



class ReportsPage(PageFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(self, fg_color="#162333", corner_radius=18)
        top.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for column in range(7):
            top.grid_columnconfigure(column, weight=1)

        self.date_var = tk.StringVar()
        self.date_from_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-01"))
        self.date_to_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.class_var = tk.StringVar()
        self.major_var = tk.StringVar()
        self.student_var = tk.StringVar()
        self.subject_var = tk.StringVar()

        self.class_combo = ctk.CTkComboBox(top, variable=self.class_var, values=[""])
        self.major_combo = ctk.CTkComboBox(top, variable=self.major_var, values=[""])
        controls = [
            ("Date", ctk.CTkEntry(top, textvariable=self.date_var)),
            ("Date From", ctk.CTkEntry(top, textvariable=self.date_from_var)),
            ("Date To", ctk.CTkEntry(top, textvariable=self.date_to_var)),
            ("Class", self.class_combo),
            ("Major", self.major_combo),
            ("Student", ctk.CTkEntry(top, textvariable=self.student_var)),
            ("Subject", ctk.CTkEntry(top, textvariable=self.subject_var)),
        ]
        for index, (label, widget) in enumerate(controls):
            ctk.CTkLabel(top, text=label, text_color="#BDD0E3").grid(row=0, column=index, sticky="w", padx=12, pady=(14, 4))
            widget.grid(row=1, column=index, sticky="ew", padx=12, pady=(0, 8))

        button_bar = ctk.CTkFrame(top, fg_color="transparent")
        button_bar.grid(row=2, column=0, columnspan=7, sticky="ew", padx=12, pady=(6, 16))
        ctk.CTkButton(button_bar, text="Preview", command=self.refresh).pack(side="left", padx=6)
        ctk.CTkButton(button_bar, text="Export CSV", command=lambda: self._export("csv")).pack(side="left", padx=6)
        ctk.CTkButton(button_bar, text="Export Excel", command=lambda: self._export("xlsx")).pack(side="left", padx=6)
        ctk.CTkButton(button_bar, text="Export PDF", command=lambda: self._export("pdf")).pack(side="left", padx=6)

        body = ctk.CTkFrame(self, fg_color="#EEF4FB", corner_radius=18)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(body, text="Attendance Report Preview", font=ctk.CTkFont(size=22, weight="bold"), text_color="#14375A").grid(
            row=0, column=0, sticky="w", padx=18, pady=(18, 8)
        )
        self.table = DataTable(
            body,
            ["date", "time", "student_id", "name", "class", "major", "subject", "status", "confidence"],
            ["Date", "Time", "Student ID", "Name", "Class", "Major", "Subject", "Status", "Confidence"],
            height=20,
        )
        self.table.grid(row=1, column=0, sticky="nsew", padx=18, pady=(0, 18))

        self.refresh_filters()
        self.refresh()

    def refresh_filters(self) -> None:
        classes = [""] + self.app.services.students.get_classes()
        majors = [""] + self.app.services.students.get_majors()
        self.class_combo.configure(values=classes)
        self.major_combo.configure(values=majors)

    def _build_filters(self) -> dict[str, str]:
        return {
            "date": self.date_var.get().strip(),
            "date_from": self.date_from_var.get().strip(),
            "date_to": self.date_to_var.get().strip(),
            "class_name": self.class_var.get().strip(),
            "major_name": self.major_var.get().strip(),
            "student_name": self.student_var.get().strip(),
            "subject": self.subject_var.get().strip(),
        }

    def refresh(self) -> None:
        self.refresh_filters()
        rows = self.app.services.attendance.fetch_attendance_report(self._build_filters())
        self.table.replace_rows(
            [
                (
                    row["attendance_date"],
                    row["attendance_time"],
                    row["student_id"],
                    row["full_name"],
                    row["class_name"],
                    row["major_name"],
                    row["subject"],
                    row["status"],
                    f"{float(row['confidence'] or 0):.2f}",
                )
                for row in rows
            ]
        )

    def _export(self, file_type: str) -> None:
        filetypes = {
            "csv": [("CSV files", "*.csv")],
            "xlsx": [("Excel files", "*.xlsx")],
            "pdf": [("PDF files", "*.pdf")],
        }
        destination = filedialog.asksaveasfilename(
            title=f"Export {file_type.upper()} report",
            defaultextension=f".{file_type}",
            filetypes=filetypes[file_type],
        )
        if not destination:
            return

        filters = self._build_filters()
        try:
            if file_type == "csv":
                count = self.app.services.reports.export_csv(destination, filters)
            elif file_type == "xlsx":
                count = self.app.services.reports.export_excel(destination, filters)
            else:
                settings = self.app.services.settings.get_all()
                count = self.app.services.reports.export_pdf(
                    destination,
                    filters,
                    school_name=settings.get("school_name", "Attendance Report"),
                    logo_path=settings.get("school_logo", ""),
                )
        except Exception as exc:
            show_error(self, "Export failed", str(exc))
            return

        show_info(self, "Export complete", f"Exported {count} attendance records.")

