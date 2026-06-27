from __future__ import annotations

from database.connection import Database
from models.entities import UserSession
from utils.security import hash_password, utc_now_text, verify_password


class AuthService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def login(self, username: str, password: str) -> UserSession | None:
        row = self.database.fetch_one(
            """
            SELECT id, username, full_name, role, password_hash
            FROM users
            WHERE username = ?
            """,
            (username.strip(),),
        )
        if not row or not verify_password(password, row["password_hash"]):
            return None

        return UserSession(
            id=int(row["id"]),
            username=row["username"],
            full_name=row["full_name"],
            role=row["role"],
        )

    def list_users(self) -> list[dict[str, str]]:
        rows = self.database.fetch_all(
            "SELECT id, username, full_name, role FROM users ORDER BY role, username"
        )
        return [dict(row) for row in rows]

    def upsert_user(self, username: str, full_name: str, role: str, password: str | None) -> None:
        existing = self.database.fetch_one("SELECT id FROM users WHERE username = ?", (username,))
        timestamp = utc_now_text()
        if existing:
            if password:
                self.database.execute(
                    """
                    UPDATE users
                    SET full_name = ?, role = ?, password_hash = ?, updated_at = ?
                    WHERE username = ?
                    """,
                    (full_name, role, hash_password(password), timestamp, username),
                )
            else:
                self.database.execute(
                    """
                    UPDATE users
                    SET full_name = ?, role = ?, updated_at = ?
                    WHERE username = ?
                    """,
                    (full_name, role, timestamp, username),
                )
            return

        if not password:
            raise ValueError("A password is required when creating a user.")

        self.database.execute(
            """
            INSERT INTO users (username, full_name, role, password_hash, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (username, full_name, role, hash_password(password), timestamp, timestamp),
        )
