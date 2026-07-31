from __future__ import annotations

from datetime import datetime
import tkinter as tk

import customtkinter as ctk
import cv2
from PIL import Image

from ui.base import PageFrame
from ui.dialogs import show_error, show_info, show_warning
from ui.widgets import DataTable, MetricCard



class ScannerPage(PageFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, fg_color="transparent")
        self.cap = None
        self.running = False
        self.session_id: int | None = None
        self.frame_counter = 0
        self.preview_image = None
        self.last_unknown_popup = 0.0
        self.registered_profiles: list[dict[str, object]] = []
        self.total_students = 0
        self.unknown_count = 0

        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        controls = ctk.CTkFrame(self, fg_color="#162333", corner_radius=18)
        controls.grid(row=0, column=0, columnspan=2, sticky="ew", padx=0, pady=(0, 12))
        for column in range(6):
            controls.grid_columnconfigure(column, weight=1)

        self.class_var = tk.StringVar()
        self.subject_var = tk.StringVar(value="Computer Vision")
        self.date_var = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.start_time_var = tk.StringVar(value=self.app.services.settings.get("attendance_start_time", "08:00"))
        self.cutoff_var = tk.StringVar(value=self.app.services.settings.get("late_cutoff_time", "08:15"))
        self.notes_var = tk.StringVar()
        self.ignore_unknown_var = tk.BooleanVar(
            value=self.app.services.settings.get("ignore_unknown_faces", "1") == "1"
        )

        self.class_combo = ctk.CTkComboBox(controls, variable=self.class_var, values=[""])
        self._add_control(controls, 0, "Class", self.class_combo)
        self._add_control(controls, 1, "Subject", ctk.CTkEntry(controls, textvariable=self.subject_var))
        self._add_control(controls, 2, "Date", ctk.CTkEntry(controls, textvariable=self.date_var))
        self._add_control(controls, 3, "Start Time", ctk.CTkEntry(controls, textvariable=self.start_time_var))
        self._add_control(controls, 4, "Late Cutoff", ctk.CTkEntry(controls, textvariable=self.cutoff_var))
        self._add_control(controls, 5, "Notes", ctk.CTkEntry(controls, textvariable=self.notes_var))

        button_bar = ctk.CTkFrame(controls, fg_color="transparent")
        button_bar.grid(row=2, column=0, columnspan=6, sticky="ew", padx=16, pady=(4, 16))
        ctk.CTkButton(button_bar, text="Start Session", command=self.start_session).pack(side="left", padx=6)
        ctk.CTkButton(button_bar, text="End Session", fg_color="#A83333", hover_color="#872B2B", command=self.end_session).pack(side="left", padx=6)
        ctk.CTkCheckBox(button_bar, text="Ignore Unknown Faces", variable=self.ignore_unknown_var).pack(side="left", padx=18)
        self.engine_label = ctk.CTkLabel(button_bar, text="", text_color="#9FB3C8")
        self.engine_label.pack(side="right", padx=8)

        preview_frame = ctk.CTkFrame(self, fg_color="#0F1B2A", corner_radius=18)
        preview_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=0)
        preview_frame.grid_rowconfigure(1, weight=1)
        preview_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            preview_frame,
            text="Live Attendance Scanner",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#F6FAFF",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(16, 8))
        self.preview_label = ctk.CTkLabel(preview_frame, text="Camera preview will appear here", corner_radius=12)
        self.preview_label.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))

        side_panel = ctk.CTkFrame(self, fg_color="#EEF4FB", corner_radius=18)
        side_panel.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=0)
        side_panel.grid_columnconfigure(0, weight=1)
        side_panel.grid_rowconfigure(2, weight=1)
        side_panel.grid_rowconfigure(4, weight=1)

        cards_frame = ctk.CTkFrame(side_panel, fg_color="transparent")
        cards_frame.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 4))
        cards_frame.grid_columnconfigure((0, 1), weight=1)
        self.present_card = MetricCard(cards_frame, "Present", "#2BC48A")
        self.late_card = MetricCard(cards_frame, "Late", "#FFB020")
        self.absent_card = MetricCard(cards_frame, "Absent", "#FF6B6B")
        self.unknown_card = MetricCard(cards_frame, "Unknown", "#6C7BFF")
        self.present_card.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        self.late_card.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        self.absent_card.grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        self.unknown_card.grid(row=1, column=1, sticky="ew", padx=4, pady=4)

        ctk.CTkLabel(side_panel, text="Last Scanned Students", text_color="#14375A", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=1, column=0, sticky="w", padx=16, pady=(8, 4)
        )
        self.recent_table = DataTable(
            side_panel,
            ["time", "student_id", "name", "status", "confidence"],
            ["Time", "Student ID", "Name", "Status", "Confidence"],
            height=7,
        )
        self.recent_table.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 12))

        ctk.CTkLabel(side_panel, text="Session Status", text_color="#14375A", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=3, column=0, sticky="w", padx=16, pady=(0, 4)
        )
        self.status_box = ctk.CTkTextbox(side_panel, height=180)
        self.status_box.grid(row=4, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.status_box.insert("1.0", "Scanner ready.\n")
        self.status_box.configure(state="disabled")

        self.refresh()

    def _add_control(self, parent, column: int, label: str, widget) -> None:
        ctk.CTkLabel(parent, text=label, text_color="#BDD0E3").grid(row=0, column=column, sticky="w", padx=16, pady=(14, 4))
        widget.grid(row=1, column=column, sticky="ew", padx=16, pady=(0, 8))

    def refresh(self) -> None:
        classes = self.app.services.students.get_classes() or [""]
        self.engine_label.configure(text=f"Recognition engine: {self.app.services.face.mode}")
        self.class_combo.configure(values=classes)
        if classes and not self.class_var.get():
            self.class_var.set(classes[0])

    def start_session(self) -> None:
        if self.running:
            show_info(self, "Session already running", "The attendance session is already active.")
            return
        class_name = self.class_var.get().strip()
        subject = self.subject_var.get().strip()
        if not class_name or not subject:
            show_warning(self, "Missing information", "Please choose a class and enter a subject name.")
            return

        try:
            self.session_id = self.app.services.attendance.start_session(
                class_name=class_name,
                subject=subject,
                session_date=self.date_var.get().strip(),
                start_time=self.start_time_var.get().strip(),
                late_cutoff=self.cutoff_var.get().strip(),
                created_by_user_id=self.app.current_user.id,
                notes=self.notes_var.get().strip(),
            )
        except Exception as exc:
            show_error(self, "Session error", str(exc))
            return

        camera_index = int(self.app.services.settings.get("camera_index", "0"))
        self.cap = cv2.VideoCapture(camera_index)
        if not self.cap.isOpened():
            self.cap.release()
            self.cap = None
            self.session_id = None
            show_error(self, "Camera error", "No webcam was found or the camera is busy.")
            return

        expected_dim = self.app.services.face.embedding_dimension
        self.registered_profiles = self.app.services.students.get_face_reference_profiles(
            class_name=class_name,
            expected_dim=expected_dim
        )
        self.total_students = self.app.services.students.get_class_student_count(class_name)
        self.unknown_count = 0
        self.recent_table.replace_rows([])
        self.running = True
        if not self.registered_profiles:
            self.log_status("No registered face embeddings were found for this class.")
        else:
            self.log_status(
                "Live camera faces will be matched against the uploaded face images saved for each student."
            )
        self.log_status(f"Attendance session {self.session_id} started for {class_name} - {subject}.")
        self._update_counts()
        self._schedule_frame()

    def end_session(self) -> None:
        if self.session_id is None:
            show_info(self, "No active session", "Start an attendance session first.")
            return
        self.running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None

        try:
            summary = self.app.services.attendance.end_session(self.session_id)
        except Exception as exc:
            messagebox.showerror("Session end error", str(exc))
            return

        absent_names = summary.get("absent_names", [])
        absent_text = ", ".join(absent_names[:12]) or "None"
        if len(absent_names) > 12:
            absent_text += "..."
        messagebox.showinfo(
            "Attendance Completed",
            f"Present: {summary['present']}\nLate: {summary['late']}\nAbsent: {summary['absent']}\n\nAbsent students: {absent_text}",
        )
        self.log_status("Attendance session completed.")
        self.session_id = None
        self._update_counts()
        self.refresh()

    def _schedule_frame(self) -> None:
        if self.running:
            self.after(30, self._process_frame)

    def _process_frame(self) -> None:
        if not self.running or self.cap is None:
            return
        ok, frame = self.cap.read()
        if not ok:
            self.log_status("Failed to read from webcam.")
            self._schedule_frame()
            return

        self.frame_counter += 1
        frame_skip = max(1, int(self.app.services.settings.get("frame_skip", "3")))
        detected_faces = []
        if self.frame_counter % frame_skip == 0:
            detected_faces = self.app.services.face.detect_faces(frame)

        recent_rows = []
        for face in detected_faces:
            x, y, w, h = face.bbox
            match = self.app.services.face.find_best_match(face.embedding, self.registered_profiles)
            if match.student_db_id is not None:
                color = (40, 190, 125)
                label = f"{match.student_name} {match.score:.2f}"
                marked = self.app.services.attendance.mark_attendance(
                    self.session_id,
                    match.student_db_id,
                    match.score,
                )
                if marked:
                    self.bell()
                    cutoff = datetime.strptime(self.cutoff_var.get().strip(), "%H:%M").time()
                    status = "Late" if datetime.now().time() > cutoff else "Present"
                    recent_rows.append(
                        (
                            datetime.now().strftime("%H:%M:%S"),
                            match.student_code,
                            match.student_name,
                            status,
                            f"{match.score:.2f}",
                        )
                    )
                    self.log_status(f"Attendance marked for {match.student_name} ({match.student_code})")
            else:
                color = (60, 60, 220)
                label = f"{match.student_name} ({match.score:.2f})"
                self.unknown_count += 1
                self.log_status(f"Unrecognized: {match.student_name} (Score: {match.score:.2f})")
                if not self.ignore_unknown_var.get():
                    self._maybe_warn_unknown()

            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            cv2.putText(
                frame,
                label,
                (x, max(24, y - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                color,
                2,
            )

        if recent_rows:
            current_rows = [self.recent_table.tree.item(item, "values") for item in self.recent_table.tree.get_children()]
            merged = recent_rows + current_rows
            self.recent_table.replace_rows(merged[:12])
        self._update_counts()
        self._show_preview(frame)
        self._schedule_frame()

    def _show_preview(self, frame) -> None:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb).resize((920, 520))
        self.preview_image = ctk.CTkImage(light_image=image, dark_image=image, size=(920, 520))
        self.preview_label.configure(image=self.preview_image, text="")

    def _update_counts(self) -> None:
        if self.session_id is None:
            counts = {"present": 0, "late": 0, "absent": 0}
        else:
            counts = self.app.services.attendance.get_session_counts(self.session_id)
        live_absent = max(self.total_students - counts["present"] - counts["late"], 0)
        self.present_card.set_value(counts["present"])
        self.late_card.set_value(counts["late"])
        self.absent_card.set_value(live_absent if self.running else counts["absent"])
        self.unknown_card.set_value(self.unknown_count)

    def _maybe_warn_unknown(self) -> None:
        now = datetime.now().timestamp()
        if now - self.last_unknown_popup < 8:
            return
        self.last_unknown_popup = now
        messagebox.showwarning("Unknown face detected", "An unregistered face was detected in the classroom.")

    def log_status(self, message: str) -> None:
        self.status_box.configure(state="normal")
        self.status_box.insert("1.0", f"{datetime.now().strftime('%H:%M:%S')}  {message}\n")
        self.status_box.configure(state="disabled")

    def cleanup(self) -> None:
        self.running = False
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        try:
            # Safely clear the image from the underlying tkinter Label first to prevent TclError
            self.preview_label._label.configure(image="")
        except Exception:
            pass
        try:
            self.preview_label.configure(image=None, text="Camera preview will appear here")
        except Exception:
            pass
