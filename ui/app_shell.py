from __future__ import annotations

import customtkinter as ctk

from ui.dashboard_view import DashboardPage
from ui.reports_view import ReportsPage
from ui.scanner_view import ScannerPage
from ui.sessions_view import SessionsPage
from ui.settings_view import SettingsPage
from ui.students_view import StudentsPage


class AppShell(ctk.CTkFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, fg_color="#0D1520")
        self.app = app
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color="#101B2A")
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_rowconfigure(8, weight=1)
        ctk.CTkLabel(
            sidebar,
            text="Attendance System",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#F6FAFF",
        ).grid(row=0, column=0, padx=18, pady=(24, 8), sticky="w")
        ctk.CTkLabel(
            sidebar,
            text=f"{self.app.current_user.full_name}\n{self.app.current_user.role}",
            justify="left",
            text_color="#9FB3C8",
        ).grid(row=1, column=0, padx=18, pady=(0, 20), sticky="w")

        self.content = ctk.CTkFrame(self, fg_color="transparent")
        self.content.grid(row=0, column=1, sticky="nsew", padx=16, pady=16)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self.pages = {
            "Dashboard": DashboardPage(self.content, app),
            "Students": StudentsPage(self.content, app),
            "Scanner": ScannerPage(self.content, app),
            "Sessions": SessionsPage(self.content, app),
            "Reports": ReportsPage(self.content, app),
            "Settings": SettingsPage(self.content, app),
        }
        for page in self.pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        buttons = ["Dashboard", "Students", "Scanner", "Sessions", "Reports", "Settings"]
        if self.app.current_user.role == "Teacher":
            buttons = ["Dashboard", "Scanner", "Sessions", "Reports"]

        self.nav_buttons = {}
        for index, name in enumerate(buttons, start=2):
            button = ctk.CTkButton(
                sidebar,
                text=name,
                anchor="w",
                fg_color="transparent",
                hover_color="#1A2A40",
                command=lambda page_name=name: self.show_page(page_name),
            )
            button.grid(row=index, column=0, padx=12, pady=6, sticky="ew")
            self.nav_buttons[name] = button

        ctk.CTkButton(
            sidebar,
            text="Logout",
            fg_color="#A83333",
            hover_color="#872B2B",
            command=self.app.logout,
        ).grid(row=9, column=0, padx=18, pady=18, sticky="ew")

        default_page = "Dashboard"
        self.show_page(default_page)

    def show_page(self, name: str) -> None:
        for page_name, page in self.pages.items():
            if page_name == name:
                page.tkraise()
                page.refresh()
            else:
                page.cleanup()
        for button_name, button in self.nav_buttons.items():
            button.configure(fg_color="#1F6AA5" if button_name == name else "transparent")

    def cleanup(self) -> None:
        for page in self.pages.values():
            page.cleanup()
