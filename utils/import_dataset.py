from __future__ import annotations

import argparse
import json
import logging
import sqlite3
import zipfile
from pathlib import Path

import cv2
import numpy as np

from database.connection import Database
from database.init_db import initialize_database
from services.face_service import FaceRecognitionService
from services.student_service import StudentService
from utils.paths import FACE_IMAGES_DIR, PROFILE_PHOTOS_DIR, ensure_directories
from utils.security import utc_now_text

LOGGER = logging.getLogger(__name__)

# Standard student roster mapping dataset labels to profile details
STUDENT_ROSTER = {
    "Chhanghong": {
        "student_id": "STU0001",
        "full_name": "Chhanghong",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Kouch": {
        "student_id": "STU0002",
        "full_name": "Kouch",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Panha": {
        "student_id": "STU0003",
        "full_name": "Panha",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Rady": {
        "student_id": "STU0004",
        "full_name": "Rady",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Ramekh": {
        "student_id": "STU0005",
        "full_name": "Ramekh",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Rimseng": {
        "student_id": "STU0006",
        "full_name": "Rimseng",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Rithy": {
        "student_id": "STU0007",
        "full_name": "Rithy",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Samnang": {
        "student_id": "STU0008",
        "full_name": "Samnang",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
    "Sarath": {
        "student_id": "STU0009",
        "full_name": "Sarath",
        "gender": "Male",
        "class_name": "CS-101",
        "major_name": "Computer Science",
        "academic_year": "2025/2026",
    },
}


def import_tm_dataset(tm_file_path: Path, max_samples_per_student: int = 15) -> None:
    if not tm_file_path.exists():
        raise FileNotFoundError(f"Teachable Machine dataset file not found: {tm_file_path}")

    ensure_directories()
    database = Database()
    initialize_database(database)
    student_service = StudentService(database)
    face_service = FaceRecognitionService()

    print(f"Loading dataset from {tm_file_path.name}...")

    # Group images in the archive by student label
    label_files: dict[str, list[str]] = {}
    with zipfile.ZipFile(tm_file_path, "r") as archive:
        for filename in archive.namelist():
            if filename.lower().endswith((".jpg", ".jpeg", ".png")) and "-!-" in filename:
                label = filename.split("-!-")[0].strip()
                label_files.setdefault(label, []).append(filename)

    print(f"Found {len(label_files)} distinct student classes: {sorted(list(label_files.keys()))}")

    # Reset attendance records and face profiles for clean dataset import
    with database.connect() as conn:
        conn.execute("DELETE FROM attendance")
        conn.execute("DELETE FROM student_faces")
        conn.execute("DELETE FROM students")

    total_imported_faces = 0
    total_imported_students = 0

    with zipfile.ZipFile(tm_file_path, "r") as archive:
        for label, files in label_files.items():
            profile_info = STUDENT_ROSTER.get(
                label,
                {
                    "student_id": f"STU{total_imported_students + 1:04d}",
                    "full_name": label,
                    "gender": "Other",
                    "class_name": "CS-101",
                    "major_name": "Computer Science",
                    "academic_year": "2025/2026",
                },
            )

            # Select evenly spaced samples across the dataset for optimal feature coverage
            selected_files = files
            if len(files) > max_samples_per_student:
                indices = np.linspace(0, len(files) - 1, max_samples_per_student, dtype=int)
                selected_files = [files[i] for i in indices]

            student_db_id = student_service.save_student(profile_info)

            student_samples: list[dict[str, object]] = []
            profile_photo_saved = False

            for filename in selected_files:
                image_data = archive.read(filename)
                np_arr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
                if frame is None:
                    continue

                valid, msg, face = face_service.validate_registration_image(frame)
                if not valid or face is None or face.embedding is None:
                    # Fallback to direct frame embedding if face detector threshold is strict
                    bbox = (0, 0, frame.shape[1], frame.shape[0])
                    embedding = face_service._fallback_embedding(frame)
                    quality = face_service._image_quality_score(frame)
                    crop = frame
                else:
                    bbox = face.bbox
                    embedding = face.embedding
                    quality = face.quality_score
                    crop = face.crop

                saved_face_path = face_service.save_face_crop(filename, crop)

                if not profile_photo_saved:
                    profile_photo_path = PROFILE_PHOTOS_DIR / f"student_{student_db_id}.jpg"
                    cv2.imwrite(str(profile_photo_path), crop)
                    database.execute(
                        "UPDATE students SET profile_photo_path = ? WHERE id = ?",
                        (str(profile_photo_path), student_db_id),
                    )
                    profile_photo_saved = True

                student_samples.append(
                    {
                        "image_path": saved_face_path,
                        "embedding": embedding.tolist(),
                        "quality_score": quality,
                    }
                )

            if student_samples:
                student_service.add_face_samples(student_db_id, student_samples)
                total_imported_students += 1
                total_imported_faces += len(student_samples)
                print(f"  - Successfully imported '{label}' ({profile_info['student_id']}): {len(student_samples)} face embeddings")

    print("\nDataset switch complete!")
    print(f"Imported {total_imported_students} students and {total_imported_faces} face samples into database.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Switch dataset to Teachable Machine (.tm) file")
    parser.add_argument(
        "--tm-path",
        type=str,
        default=r"c:\Users\USer\OneDrive\Desktop\class-attendance-PythonML\face-model-v2.tm",
        help="Path to .tm dataset file",
    )
    parser.add_argument(
        "--max-samples",
        type=int,
        default=15,
        help="Max face samples per student to register",
    )
    args = parser.parse_args()
    import_tm_dataset(Path(args.tm_path), args.max_samples)
