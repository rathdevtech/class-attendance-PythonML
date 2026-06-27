from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class UserSession:
    id: int
    username: str
    full_name: str
    role: str


@dataclass(slots=True)
class FaceMatchResult:
    student_db_id: int | None
    score: float
    student_name: str
    student_code: str
