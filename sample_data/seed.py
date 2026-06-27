from __future__ import annotations

from database.connection import Database
from utils.security import hash_password, utc_now_text


DEFAULT_SETTINGS = {
    "school_name": "Smart Attendance Academy",
    "attendance_start_time": "08:00",
    "late_cutoff_time": "08:15",
    "camera_index": "0",
    "confidence_threshold": "0.72",
    "theme_mode": "dark",
    "frame_skip": "3",
    "ignore_unknown_faces": "1",
    "school_logo": "",
}

DEFAULT_CLASSES = [
    ("CS-101", "2025/2026"),
    ("CS-201", "2025/2026"),
    ("EE-101", "2025/2026"),
]

DEFAULT_MAJORS = ["Computer Science", "Electrical Engineering", "Business Information Systems"]

DEFAULT_USERS = [
    ("admin", "System Administrator", "Admin", "admin123"),
    ("teacher", "Homeroom Teacher", "Teacher", "teacher123"),
]


def seed_defaults(database: Database) -> None:
    timestamp = utc_now_text()

    for key, value in DEFAULT_SETTINGS.items():
        database.execute(
            """
            INSERT OR IGNORE INTO settings (key, value)
            VALUES (?, ?)
            """,
            (key, value),
        )

    for class_name, academic_year in DEFAULT_CLASSES:
        database.execute(
            """
            INSERT OR IGNORE INTO classes (name, academic_year, created_at)
            VALUES (?, ?, ?)
            """,
            (class_name, academic_year, timestamp),
        )

    for major_name in DEFAULT_MAJORS:
        database.execute(
            """
            INSERT OR IGNORE INTO majors (name, created_at)
            VALUES (?, ?)
            """,
            (major_name, timestamp),
        )

    for username, full_name, role, password in DEFAULT_USERS:
        database.execute(
            """
            INSERT OR IGNORE INTO users (
                username,
                full_name,
                role,
                password_hash,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (username, full_name, role, hash_password(password), timestamp, timestamp),
        )
