from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from pathlib import Path

# Add project root to sys.path so running 'python app/main.py' directly works
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

import customtkinter as ctk

from database.connection import Database
from database.init_db import initialize_database
from models.entities import UserSession
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from services.face_service import FaceRecognitionService
from services.report_service import ReportService
from services.settings_service import SettingsService
from services.student_service import StudentService
from ui.app_shell import AppShell
from ui.login_view import LoginFrame
from utils.logging_config import configure_logging

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class ServiceContainer:
    database: Database
    settings: SettingsService
    auth: AuthService
    students: StudentService
    attendance: AttendanceService
    face: FaceRecognitionService
    reports: ReportService


class AttendanceDesktopApp(ctk.CTk):
    def __init__(self) -> None:
        configure_logging()
        super().__init__()
        self.title("Student Face Recognition Attendance Management System")
        self.geometry("1480x920")
        self.minsize(1320, 820)
        self.configure(fg_color="#0D1520")

        self.services = self._build_services()
        self.current_user: UserSession | None = None
        self.active_view = None

        theme_mode = self.services.settings.get("theme_mode", "dark").lower()
        ctk.set_appearance_mode("dark" if theme_mode == "dark" else "light")
        ctk.set_default_color_theme("blue")

        self.show_login()

    def _build_services(self) -> ServiceContainer:
        database = Database()
        initialize_database(database)
        settings = SettingsService(database)
        attendance = AttendanceService(database)
        face = FaceRecognitionService(
            confidence_threshold=float(settings.get("confidence_threshold", "0.72"))
        )
        return ServiceContainer(
            database=database,
            settings=settings,
            auth=AuthService(database),
            students=StudentService(database),
            attendance=attendance,
            face=face,
            reports=ReportService(attendance),
        )

    def show_login(self) -> None:
        self._swap_view(LoginFrame(self, self))

    def on_login_success(self, user: UserSession) -> None:
        self.current_user = user
        LOGGER.info("User %s logged in with role %s", user.username, user.role)
        self._swap_view(AppShell(self, self))

    def logout(self) -> None:
        LOGGER.info("User logged out")
        self.current_user = None
        self.show_login()

    def apply_theme(self, theme_mode: str) -> None:
        ctk.set_appearance_mode("dark" if theme_mode.lower() == "dark" else "light")

    def _swap_view(self, frame) -> None:
        if self.active_view is not None:
            try:
                self.active_view.cleanup()
            except Exception:
                LOGGER.exception("Error during view cleanup")
            self.active_view.destroy()
        self.active_view = frame
        self.active_view.pack(fill="both", expand=True)


def run() -> None:
    app = AttendanceDesktopApp()
    app.mainloop()


if __name__ == "__main__":
    run()
