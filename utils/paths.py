from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = ROOT_DIR / "database"
DATABASE_PATH = DATABASE_DIR / "attendance.db"
ASSETS_DIR = ROOT_DIR / "assets"
REPORTS_DIR = ROOT_DIR / "reports"
LOGS_DIR = ROOT_DIR / "logs"
PROFILE_PHOTOS_DIR = ASSETS_DIR / "profile_photos"
FACE_IMAGES_DIR = ASSETS_DIR / "face_images"
SCHOOL_LOGOS_DIR = ASSETS_DIR / "logos"


def ensure_directories() -> None:
    for directory in (
        DATABASE_DIR,
        ASSETS_DIR,
        REPORTS_DIR,
        LOGS_DIR,
        PROFILE_PHOTOS_DIR,
        FACE_IMAGES_DIR,
        SCHOOL_LOGOS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
