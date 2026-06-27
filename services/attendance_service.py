from __future__ import annotations

from datetime import datetime

from database.connection import Database
from utils.security import utc_now_text


class AttendanceService:
    def __init__(self, database: Database) -> None:
        self.database = database

    def start_session(
        self,
        class_name: str,
        subject: str,
        session_date: str,
        start_time: str,
        late_cutoff: str,
        created_by_user_id: int,
        notes: str = "",
    ) -> int:
        class_row = self.database.fetch_one("SELECT id FROM classes WHERE name = ?", (class_name,))
        if not class_row:
            raise ValueError(f"Class '{class_name}' does not exist.")

        return self.database.execute(
            """
            INSERT INTO sessions (
                class_id, subject, session_date, start_time, late_cutoff,
                created_by, notes, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(class_row["id"]),
                subject.strip(),
                session_date.strip(),
                start_time.strip(),
                late_cutoff.strip(),
                created_by_user_id,
                notes.strip(),
                utc_now_text(),
            ),
        )

    def end_session(self, session_id: int) -> dict[str, object]:
        session = self.get_session(session_id)
        if session is None:
            raise ValueError("Attendance session not found.")

        class_students = self.database.fetch_all(
            """
            SELECT s.id, s.full_name
            FROM students s
            INNER JOIN classes c ON c.id = s.class_id
            WHERE c.name = ? AND s.is_active = 1
            ORDER BY s.full_name
            """,
            (session["class_name"],),
        )
        absent_names: list[str] = []
        for row in class_students:
            existing = self.database.fetch_one(
                "SELECT id FROM attendance WHERE session_id = ? AND student_id = ?",
                (session_id, int(row["id"])),
            )
            if existing:
                continue

            absent_names.append(row["full_name"])
            self.database.execute(
                """
                INSERT INTO attendance (
                    session_id, student_id, attendance_date, attendance_time,
                    status, confidence, source, notes, created_at
                )
                VALUES (?, ?, ?, ?, 'Absent', ?, ?, ?, ?)
                """,
                (
                    session_id,
                    int(row["id"]),
                    session["session_date"],
                    session["late_cutoff"],
                    0.0,
                    "system",
                    "Marked absent at session close.",
                    utc_now_text(),
                ),
            )

        self.database.execute(
            """
            UPDATE sessions
            SET status = 'Completed', end_time = ?, ended_at = ?
            WHERE id = ?
            """,
            (datetime.now().strftime("%H:%M"), utc_now_text(), session_id),
        )
        summary = self.get_session_counts(session_id)
        summary["absent_names"] = absent_names
        return summary

    def mark_attendance(
        self,
        session_id: int,
        student_db_id: int,
        confidence: float,
        timestamp: datetime | None = None,
        source: str = "camera",
    ) -> bool:
        existing = self.database.fetch_one(
            "SELECT id FROM attendance WHERE session_id = ? AND student_id = ?",
            (session_id, student_db_id),
        )
        if existing:
            return False

        session = self.get_session(session_id)
        if session is None:
            raise ValueError("Attendance session not found.")

        event_time = timestamp or datetime.now()
        event_date = event_time.strftime("%Y-%m-%d")
        time_text = event_time.strftime("%H:%M:%S")
        cutoff = datetime.strptime(session["late_cutoff"], "%H:%M").time()
        status = "Late" if event_time.time() > cutoff else "Present"

        self.database.execute(
            """
            INSERT INTO attendance (
                session_id, student_id, attendance_date, attendance_time,
                status, confidence, source, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                student_db_id,
                event_date,
                time_text,
                status,
                confidence,
                source,
                utc_now_text(),
            ),
        )
        return True

    def get_session(self, session_id: int) -> dict[str, object] | None:
        row = self.database.fetch_one(
            """
            SELECT
                sess.id,
                sess.subject,
                sess.session_date,
                sess.start_time,
                sess.end_time,
                sess.late_cutoff,
                sess.status,
                sess.notes,
                c.name AS class_name,
                u.full_name AS teacher_name
            FROM sessions sess
            INNER JOIN classes c ON c.id = sess.class_id
            INNER JOIN users u ON u.id = sess.created_by
            WHERE sess.id = ?
            """,
            (session_id,),
        )
        return dict(row) if row else None

    def get_session_counts(self, session_id: int) -> dict[str, object]:
        rows = self.database.fetch_all(
            """
            SELECT status, COUNT(*) AS count
            FROM attendance
            WHERE session_id = ?
            GROUP BY status
            """,
            (session_id,),
        )
        counts = {"Present": 0, "Late": 0, "Absent": 0}
        for row in rows:
            counts[row["status"]] = int(row["count"])
        return {
            "present": counts["Present"],
            "late": counts["Late"],
            "absent": counts["Absent"],
        }

    def list_sessions(self, limit: int = 100) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT
                sess.id,
                sess.session_date,
                sess.start_time,
                COALESCE(sess.end_time, '') AS end_time,
                sess.subject,
                sess.late_cutoff,
                sess.status,
                c.name AS class_name,
                u.full_name AS teacher_name
            FROM sessions sess
            INNER JOIN classes c ON c.id = sess.class_id
            INNER JOIN users u ON u.id = sess.created_by
            ORDER BY sess.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def get_session_attendance(self, session_id: int) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT
                a.attendance_date,
                a.attendance_time,
                a.status,
                a.confidence,
                s.student_id,
                s.full_name,
                c.name AS class_name,
                COALESCE(m.name, '') AS major_name
            FROM attendance a
            INNER JOIN students s ON s.id = a.student_id
            LEFT JOIN classes c ON c.id = s.class_id
            LEFT JOIN majors m ON m.id = s.major_id
            WHERE a.session_id = ?
            ORDER BY s.full_name
            """,
            (session_id,),
        )
        return [dict(row) for row in rows]

    def get_dashboard_metrics(self) -> dict[str, int]:
        today = datetime.now().strftime("%Y-%m-%d")
        total_students = self.database.fetch_one("SELECT COUNT(*) AS count FROM students WHERE is_active = 1")
        present_today = self.database.fetch_one(
            "SELECT COUNT(*) AS count FROM attendance WHERE attendance_date = ? AND status = 'Present'",
            (today,),
        )
        late_today = self.database.fetch_one(
            "SELECT COUNT(*) AS count FROM attendance WHERE attendance_date = ? AND status = 'Late'",
            (today,),
        )
        absent_today = self.database.fetch_one(
            "SELECT COUNT(*) AS count FROM attendance WHERE attendance_date = ? AND status = 'Absent'",
            (today,),
        )
        total_classes = self.database.fetch_one("SELECT COUNT(*) AS count FROM classes")
        return {
            "total_students": int(total_students["count"]) if total_students else 0,
            "present_today": int(present_today["count"]) if present_today else 0,
            "late_today": int(late_today["count"]) if late_today else 0,
            "absent_today": int(absent_today["count"]) if absent_today else 0,
            "total_classes": int(total_classes["count"]) if total_classes else 0,
        }

    def get_daily_trend(self, days: int = 7) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT attendance_date, COUNT(*) AS total
            FROM attendance
            GROUP BY attendance_date
            ORDER BY attendance_date DESC
            LIMIT ?
            """,
            (days,),
        )
        return [dict(row) for row in reversed(rows)]

    def get_class_comparison(self) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT c.name AS label, COUNT(a.id) AS total
            FROM attendance a
            INNER JOIN students s ON s.id = a.student_id
            INNER JOIN classes c ON c.id = s.class_id
            GROUP BY c.name
            ORDER BY total DESC
            LIMIT 6
            """
        )
        return [dict(row) for row in rows]

    def get_major_comparison(self) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT COALESCE(m.name, 'Unassigned') AS label, COUNT(a.id) AS total
            FROM attendance a
            INNER JOIN students s ON s.id = a.student_id
            LEFT JOIN majors m ON m.id = s.major_id
            GROUP BY COALESCE(m.name, 'Unassigned')
            ORDER BY total DESC
            LIMIT 6
            """
        )
        return [dict(row) for row in rows]

    def get_monthly_summary(self) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT SUBSTR(attendance_date, 1, 7) AS label, COUNT(*) AS total
            FROM attendance
            GROUP BY SUBSTR(attendance_date, 1, 7)
            ORDER BY label DESC
            LIMIT 6
            """
        )
        return [dict(row) for row in reversed(rows)]

    def get_recent_activity(self, limit: int = 10) -> list[dict[str, object]]:
        rows = self.database.fetch_all(
            """
            SELECT
                a.attendance_date,
                a.attendance_time,
                a.status,
                s.student_id,
                s.full_name,
                sess.subject
            FROM attendance a
            INNER JOIN students s ON s.id = a.student_id
            INNER JOIN sessions sess ON sess.id = a.session_id
            ORDER BY a.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return [dict(row) for row in rows]

    def get_recent_sessions(self, limit: int = 10) -> list[dict[str, object]]:
        return self.list_sessions(limit=limit)

    def fetch_attendance_report(self, filters: dict[str, str]) -> list[dict[str, object]]:
        params: list[object] = []
        conditions: list[str] = []
        if filters.get("date"):
            conditions.append("a.attendance_date = ?")
            params.append(filters["date"])
        if filters.get("date_from"):
            conditions.append("a.attendance_date >= ?")
            params.append(filters["date_from"])
        if filters.get("date_to"):
            conditions.append("a.attendance_date <= ?")
            params.append(filters["date_to"])
        if filters.get("class_name"):
            conditions.append("c.name = ?")
            params.append(filters["class_name"])
        if filters.get("major_name"):
            conditions.append("m.name = ?")
            params.append(filters["major_name"])
        if filters.get("student_name"):
            conditions.append("s.full_name LIKE ?")
            params.append(f"%{filters['student_name']}%")
        if filters.get("subject"):
            conditions.append("sess.subject LIKE ?")
            params.append(f"%{filters['subject']}%")

        where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        rows = self.database.fetch_all(
            f"""
            SELECT
                a.attendance_date,
                a.attendance_time,
                a.status,
                ROUND(COALESCE(a.confidence, 0), 3) AS confidence,
                s.student_id,
                s.full_name,
                c.name AS class_name,
                COALESCE(m.name, '') AS major_name,
                sess.subject
            FROM attendance a
            INNER JOIN students s ON s.id = a.student_id
            LEFT JOIN classes c ON c.id = s.class_id
            LEFT JOIN majors m ON m.id = s.major_id
            INNER JOIN sessions sess ON sess.id = a.session_id
            {where_clause}
            ORDER BY a.attendance_date DESC, a.attendance_time DESC, s.full_name
            """,
            tuple(params),
        )
        return [dict(row) for row in rows]
