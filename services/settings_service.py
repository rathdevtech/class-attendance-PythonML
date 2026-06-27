from __future__ import annotations

import shutil
from pathlib import Path

from database.connection import Database
from utils.paths import DATABASE_PATH, SCHOOL_LOGOS_DIR, ensure_directories


class SettingsService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def get_all(self) -> dict[str, str]:
        rows = self.database.fetch_all("SELECT key, value FROM settings ORDER BY key")
        return {row["key"]: row["value"] for row in rows}

    def get(self, key: str, default: str = "") -> str:
        row = self.database.fetch_one("SELECT value FROM settings WHERE key = ?", (key,))
        return row["value"] if row else default

    def save_many(self, values: dict[str, str]) -> None:
        for key, value in values.items():
            self.database.execute(
                """
                INSERT INTO settings (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (key, value),
            )

    def set_logo(self, source_path: str) -> str:
        ensure_directories()
        source = Path(source_path)
        target = SCHOOL_LOGOS_DIR / source.name
        shutil.copy2(source, target)
        self.save_many({"school_logo": str(target)})
        return str(target)

    def backup_database(self, destination_path: str) -> None:
        ensure_directories()
        shutil.copy2(DATABASE_PATH, destination_path)

    def restore_database(self, source_path: str) -> None:
        ensure_directories()
        shutil.copy2(source_path, DATABASE_PATH)
