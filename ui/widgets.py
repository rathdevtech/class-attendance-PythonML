from __future__ import annotations

import tkinter as tk
from tkinter import ttk

import customtkinter as ctk


class MetricCard(ctk.CTkFrame):
    def __init__(self, master, title: str, accent: str = "#1F6AA5") -> None:
        super().__init__(master, fg_color="#162333", corner_radius=16)
        self.grid_columnconfigure(0, weight=1)
        self.title_label = ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#9FB3C8",
        )
        self.title_label.grid(row=0, column=0, sticky="w", padx=18, pady=(14, 4))
        self.value_label = ctk.CTkLabel(
            self,
            text="0",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color="#F4F8FC",
        )
        self.value_label.grid(row=1, column=0, sticky="w", padx=18, pady=(0, 4))
        self.accent = ctk.CTkFrame(self, height=6, fg_color=accent, corner_radius=6)
        self.accent.grid(row=2, column=0, sticky="ew", padx=18, pady=(10, 16))

    def set_value(self, value: str | int) -> None:
        self.value_label.configure(text=str(value))


class DataTable(ctk.CTkFrame):
    def __init__(self, master, columns: list[str], headings: list[str], height: int = 16) -> None:
        super().__init__(master, fg_color="transparent")
        self.columns = columns
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Attendance.Treeview",
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            foreground="#102030",
            rowheight=28,
            borderwidth=0,
        )
        style.configure(
            "Attendance.Treeview.Heading",
            background="#DCE8F5",
            foreground="#14375A",
            font=("Segoe UI", 10, "bold"),
        )
        style.map("Attendance.Treeview", background=[("selected", "#9FD0FF")], foreground=[("selected", "#102030")])

        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            style="Attendance.Treeview",
            height=height,
        )
        for column, heading in zip(columns, headings, strict=True):
            self.tree.heading(column, text=heading)
            self.tree.column(column, anchor="w", stretch=True, width=120)

        scrollbar_y = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        scrollbar_x = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

    def replace_rows(self, rows: list[tuple[object, ...]]) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for row in rows:
            self.tree.insert("", "end", values=row)


class BarChart(ctk.CTkFrame):
    def __init__(self, master, title: str) -> None:
        super().__init__(master, fg_color="#EEF4FB", corner_radius=16)
        self.grid_columnconfigure(0, weight=1)
        self.title_label = ctk.CTkLabel(
            self,
            text=title,
            text_color="#14375A",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.title_label.grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))
        self.canvas = tk.Canvas(self, height=220, bg="#EEF4FB", highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 12))
        self.grid_rowconfigure(1, weight=1)

    def draw(self, data_points: list[dict[str, object]]) -> None:
        self.canvas.delete("all")
        if not data_points:
            self.canvas.create_text(180, 90, text="No data yet", fill="#516981", font=("Segoe UI", 12))
            return

        width = max(320, self.canvas.winfo_width() or 320)
        height = max(180, self.canvas.winfo_height() or 220)
        left_margin = 36
        bottom = height - 34
        top = 24
        chart_width = width - left_margin - 16
        max_value = max(int(point.get("total", 0)) for point in data_points) or 1
        bar_gap = 14
        bar_width = max(28, int((chart_width - bar_gap * (len(data_points) - 1)) / max(len(data_points), 1)))

        self.canvas.create_line(left_margin, bottom, width - 10, bottom, fill="#A9BED4", width=2)
        for index, point in enumerate(data_points):
            label = str(point.get("label") or point.get("attendance_date") or "")[-8:]
            total = int(point.get("total", 0))
            x1 = left_margin + index * (bar_width + bar_gap)
            x2 = x1 + bar_width
            bar_height = int((bottom - top) * (total / max_value))
            y1 = bottom - bar_height
            self.canvas.create_rectangle(x1, y1, x2, bottom, fill="#1F6AA5", outline="")
            self.canvas.create_text((x1 + x2) / 2, y1 - 10, text=str(total), fill="#14375A", font=("Segoe UI", 10, "bold"))
            self.canvas.create_text((x1 + x2) / 2, bottom + 14, text=label, fill="#445C74", font=("Segoe UI", 9))
