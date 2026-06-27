from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np

from database.connection import Database
from utils.paths import FACE_IMAGES_DIR, PROFILE_PHOTOS_DIR, ensure_directories
from utils.security import utc_now_text


class StudentService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def generate_student_id(self) -> str:
        row = self.database.fetch_one("SELECT COUNT(*) AS count FROM students")
        count = int(row["count"]) + 1 if row else 1
        return f"STU{count:04d}"

    def _ensure_class(self, class_name: str, academic_year: str) -> int | None:
        class_name = class_name.strip()
        if not class_name:
            return None
        row = self.database.fetch_one("SELECT id FROM classes WHERE name = ?", (class_name,))
        if row:
            return int(row["id"])
        return self.database.execute(
            "INSERT INTO classes (name, academic_year, created_at) VALUES (?, ?, ?)",
            (class_name, academic_year or "Unknown", utc_now_text()),
        )

    def _ensure_major(self, major_name: str) -> int | None:
        major_name = major_name.strip()
        if not major_name:
            return None
        row = self.database.fetch_one("SELECT id FROM majors WHERE name = ?", (major_name,))
        if row:
            return int(row["id"])
        return self.database.execute(
            "INSERT INTO majors (name, created_at) VALUES (?, ?)",
            (major_name, utc_now_text()),
        )

    def list_students(self, search: str = "", class_name: str = "") -> list[dict[str, object]]:
        params: list[object] = []
        filters = []
        if search.strip():
            like = f"%{search.strip()}%"
            filters.append("(s.student_id LIKE ? OR s.full_name LIKE ? OR s.email LIKE ?)")
            params.extend([like, like, like])
        if class_name.strip():
            filters.append("c.name = ?")
            params.append(class_name.strip())

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""
        query = f"""
            SELECT
                s.id,
                s.student_id,
                s.full_name,
                s.gender,
                s.date_of_birth,
                c.name AS class_name,
                COALESCE(m.name, '') AS major_name,
                s.academic_year,
                s.phone_number,
                s.email,
                s.address,
                s.profile_photo_path,
                s.is_active,
                COUNT(sf.id) AS face_count
            FROM students s
            LEFT JOIN classes c ON c.id = s.class_id
            LEFT JOIN majors m ON m.id = s.major_id
            LEFT JOIN student_faces sf ON sf.student_id = s.id
            {where_clause}
            GROUP BY s.id
            ORDER BY s.full_name
        """
        return [dict(row) for row in self.database.fetch_all(query, tuple(params))]

    def get_student(self, student_db_id: int) -> dict[str, object] | None:
        rows = self.list_students()
        return next((row for row in rows if int(row["id"]) == int(student_db_id)), None)

    def get_classes(self) -> list[str]:
        rows = self.database.fetch_all("SELECT name FROM classes ORDER BY name")
        return [row["name"] for row in rows]

    def get_majors(self) -> list[str]:
        rows = self.database.fetch_all("SELECT name FROM majors ORDER BY name")
        return [row["name"] for row in rows]

    def save_student(self, payload: dict[str, str], student_db_id: int | None = None) -> int:
        timestamp = utc_now_text()
        class_id = self._ensure_class(payload.get("class_name", ""), payload.get("academic_year", ""))
        major_id = self._ensure_major(payload.get("major_name", ""))

        values = (
            payload["student_id"].strip(),
            payload["full_name"].strip(),
            payload.get("gender", "").strip(),
            payload.get("date_of_birth", "").strip(),
            class_id,
            major_id,
            payload.get("academic_year", "").strip(),
            payload.get("phone_number", "").strip(),
            payload.get("email", "").strip(),
            payload.get("address", "").strip(),
            payload.get("profile_photo_path", "").strip(),
        )

        if student_db_id:
            self.database.execute(
                """
                UPDATE students
                SET student_id = ?, full_name = ?, gender = ?, date_of_birth = ?,
                    class_id = ?, major_id = ?, academic_year = ?, phone_number = ?,
                    email = ?, address = ?, profile_photo_path = ?, updated_at = ?
                WHERE id = ?
                """,
                values + (timestamp, student_db_id),
            )
            return student_db_id

        return self.database.execute(
            """
            INSERT INTO students (
                student_id, full_name, gender, date_of_birth, class_id, major_id,
                academic_year, phone_number, email, address, profile_photo_path,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            values + (timestamp, timestamp),
        )

    def delete_student(self, student_db_id: int) -> None:
        self.database.execute("DELETE FROM students WHERE id = ?", (student_db_id,))

    def save_profile_photo(self, source_path: str) -> str:
        ensure_directories()
        source = Path(source_path)
        target = PROFILE_PHOTOS_DIR / source.name
        shutil.copy2(source, target)
        return str(target)

    def add_face_samples(self, student_db_id: int, samples: list[dict[str, object]]) -> int:
        timestamp = utc_now_text()
        added = 0
        for sample in samples:
            image_path = str(sample["image_path"])
            embedding_json = json.dumps(sample["embedding"])
            quality = float(sample["quality_score"])
            self.database.execute(
                """
                INSERT INTO student_faces (student_id, image_path, embedding_json, quality_score, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (student_db_id, image_path, embedding_json, quality, timestamp),
            )
            added += 1
        return added

    def replace_face_samples(self, student_db_id: int, samples: list[dict[str, object]]) -> int:
        self.database.execute("DELETE FROM student_faces WHERE student_id = ?", (student_db_id,))
        return self.add_face_samples(student_db_id, samples)

    def get_face_embeddings(self, class_name: str = "") -> list[dict[str, object]]:
        params: list[object] = []
        class_filter = ""
        if class_name.strip():
            class_filter = "AND c.name = ?"
            params.append(class_name.strip())

        rows = self.database.fetch_all(
            f"""
            SELECT
                sf.student_id,
                sf.image_path,
                sf.embedding_json,
                sf.quality_score,
                s.student_id AS student_code,
                s.full_name,
                c.name AS class_name,
                COALESCE(m.name, '') AS major_name
            FROM student_faces sf
            INNER JOIN students s ON s.id = sf.student_id
            LEFT JOIN classes c ON c.id = s.class_id
            LEFT JOIN majors m ON m.id = s.major_id
            WHERE s.is_active = 1 {class_filter}
            ORDER BY s.full_name
            """,
            tuple(params),
        )
        embeddings: list[dict[str, object]] = []
        for row in rows:
            embeddings.append(
                {
                    "student_db_id": int(row["student_id"]),
                    "student_code": row["student_code"],
                    "student_name": row["full_name"],
                    "class_name": row["class_name"] or "",
                    "major_name": row["major_name"] or "",
                    "quality_score": float(row["quality_score"]),
                    "image_path": row["image_path"],
                    "embedding": json.loads(row["embedding_json"]),
                }
            )
        return embeddings

    def get_face_reference_profiles(self, class_name: str = "", expected_dim: int | None = None) -> list[dict[str, object]]:
        grouped_profiles: dict[int, dict[str, object]] = {}
        for record in self.get_face_embeddings(class_name=class_name):
            if expected_dim is not None and len(record["embedding"]) != expected_dim:
                continue
            student_db_id = int(record["student_db_id"])
            profile = grouped_profiles.setdefault(
                student_db_id,
                {
                    "student_db_id": student_db_id,
                    "student_code": record["student_code"],
                    "student_name": record["student_name"],
                    "class_name": record["class_name"],
                    "major_name": record["major_name"],
                    "sample_embeddings": [],
                    "sample_qualities": [],
                },
            )
            profile["sample_embeddings"].append(record["embedding"])
            profile["sample_qualities"].append(float(record["quality_score"]))

        profiles: list[dict[str, object]] = []
        for profile in grouped_profiles.values():
            if not profile["sample_embeddings"]:
                continue
            first_dim = len(profile["sample_embeddings"][0])
            valid_samples = []
            valid_qualities = []
            for emb, qual in zip(profile["sample_embeddings"], profile["sample_qualities"]):
                if len(emb) == first_dim:
                    valid_samples.append(np.asarray(emb, dtype=np.float32))
                    valid_qualities.append(qual)
            
            sample_vectors = valid_samples
            weights = np.asarray(
                [max(0.25, float(value)) for value in valid_qualities],
                dtype=np.float32,
            )
            weighted_average = np.average(np.stack(sample_vectors), axis=0, weights=weights)
            norm = float(np.linalg.norm(weighted_average))
            prototype_embedding = weighted_average / norm if norm else weighted_average
            profiles.append(
                {
                    **profile,
                    "prototype_embedding": prototype_embedding.tolist(),
                    "sample_count": len(sample_vectors),
                    "best_quality": max(profile["sample_qualities"], default=0.0),
                }
            )
        return profiles

    def get_class_student_count(self, class_name: str) -> int:
        row = self.database.fetch_one(
            """
            SELECT COUNT(*) AS count
            FROM students s
            LEFT JOIN classes c ON c.id = s.class_id
            WHERE c.name = ? AND s.is_active = 1
            """,
            (class_name,),
        )
        return int(row["count"]) if row else 0
