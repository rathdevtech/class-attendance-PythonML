from __future__ import annotations

import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk

from ui.base import PageFrame
from ui.dialogs import ask_confirm, show_error, show_info


class SettingsPage(PageFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)

        self.form = ctk.CTkScrollableFrame(self, fg_color="#162333", corner_radius=18)
        self.form.grid(row=0, column=0, sticky="nsew")
        self.form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self.form,
            text="System Settings",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#F6FAFF",
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(18, 12))

        self.variables = {
            "school_name": tk.StringVar(),
            "school_logo": tk.StringVar(),
            "attendance_start_time": tk.StringVar(),
            "late_cutoff_time": tk.StringVar(),
            "camera_index": tk.StringVar(),
            "confidence_threshold": tk.StringVar(),
            "frame_skip": tk.StringVar(),
            "theme_mode": tk.StringVar(),
        }
        fields = [
            ("school_name", "School Name"),
            ("school_logo", "School Logo"),
            ("attendance_start_time", "Attendance Start Time"),
            ("late_cutoff_time", "Late Cutoff Time"),
            ("camera_index", "Camera Selection"),
            ("confidence_threshold", "Recognition Threshold"),
            ("frame_skip", "Frame Skip"),
            ("theme_mode", "Theme Mode"),
        ]
        self.widgets = {}
        for index, (key, label) in enumerate(fields, start=1):
            ctk.CTkLabel(self.form, text=label, text_color="#BDD0E3").grid(row=index, column=0, sticky="w", padx=18, pady=8)
            if key == "theme_mode":
                widget = ctk.CTkComboBox(self.form, variable=self.variables[key], values=["dark", "light"])
            else:
                widget = ctk.CTkEntry(self.form, textvariable=self.variables[key])
            widget.grid(row=index, column=1, sticky="ew", padx=12, pady=8)
            self.widgets[key] = widget
            if key == "school_logo":
                ctk.CTkButton(self.form, text="Browse", width=90, command=self._browse_logo).grid(row=index, column=2, padx=(0, 18), pady=8)

        button_bar = ctk.CTkFrame(self.form, fg_color="transparent")
        button_bar.grid(row=len(fields) + 1, column=0, columnspan=3, sticky="ew", padx=18, pady=(20, 10))

        ctk.CTkButton(button_bar, text="Save Settings", command=self._save).pack(side="left", padx=6)
        ctk.CTkButton(button_bar, text="Backup Database", command=self._backup).pack(side="left", padx=6)
        ctk.CTkButton(button_bar, text="Restore Database", command=self._restore).pack(side="left", padx=6)

        self.status_label = ctk.CTkLabel(self.form, text="", text_color="#9FB3C8", justify="left")
        self.status_label.grid(row=len(fields) + 2, column=0, columnspan=3, sticky="w", padx=18, pady=(0, 18))

        self.refresh()

    def refresh(self) -> None:
        settings = self.app.services.settings.get_all()
        for key, variable in self.variables.items():
            variable.set(settings.get(key, ""))

    def _browse_logo(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose school logo",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp")],
        )
        if not path:
            return
        stored = self.app.services.settings.set_logo(path)
        self.variables["school_logo"].set(stored)

    def _save(self) -> None:
        values = {key: variable.get().strip() for key, variable in self.variables.items()}
        try:
            self.app.services.settings.save_many(values)
            self.app.services.face.update_threshold(float(values.get("confidence_threshold", "0.72") or "0.72"))
            self.app.apply_theme(values.get("theme_mode", "dark"))
        except Exception as exc:
            show_error(self, "Save failed", str(exc))
            return
        self.status_label.configure(text="Settings saved successfully.")

    def _backup(self) -> None:
        destination = filedialog.asksaveasfilename(
            title="Backup database",
            defaultextension=".db",
            filetypes=[("SQLite database", "*.db"), ("All files", "*.*")],
        )
        if not destination:
            return
        self.app.services.settings.backup_database(destination)
        show_info(self, "Backup complete", "Database backup created successfully.")

    def _restore(self) -> None:
        source = filedialog.askopenfilename(
            title="Restore database",
            filetypes=[("SQLite database", "*.db"), ("All files", "*.*")],
        )
        if not source:
            return
        if not ask_confirm(self, "Restore database", "This will replace the current database. Continue?"):
            return
        self.app.services.settings.restore_database(source)
        show_info(self, "Restore complete", "Database restored. Restart the app to refresh all pages.")

