from __future__ import annotations

import os
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk
import numpy as np

from ui.base import PageFrame
from ui.widgets import DataTable


class StudentsPage(PageFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, app, fg_color="transparent")
        self.selected_student_db_id: int | None = None
        self.variables: dict[str, tk.StringVar] = {}
        self.table_rows: list[dict[str, object]] = []

        self.grid_columnconfigure(0, weight=5)
        self.grid_columnconfigure(1, weight=3)
        self.grid_rowconfigure(0, weight=1)

        self.form_frame = ctk.CTkScrollableFrame(self, fg_color="#162333", corner_radius=18)
        self.form_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)
        self.form_frame.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(self.form_frame, fg_color="#1B2A3E", corner_radius=18)
        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 12))
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text="Student Registration",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#F6FAFF",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(
            header,
            text="Enter the student profile first, then add 5 or more face images for stronger recognition.",
            text_color="#AFC5DA",
            justify="left",
            wraplength=420,
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 16))

        self.status_label = ctk.CTkLabel(
            self.form_frame,
            text="Fill in the profile details, then save before adding face images.",
            text_color="#9FB3C8",
            justify="left",
            wraplength=520,
        )
        self.status_label.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 12))

        self.entries: dict[str, ctk.CTkEntry | ctk.CTkComboBox] = {}
        self.variables["student_id"] = tk.StringVar()
        self.variables["full_name"] = tk.StringVar()
        self.variables["gender"] = tk.StringVar()
        self.variables["date_of_birth"] = tk.StringVar()
        self.variables["class_name"] = tk.StringVar()
        self.variables["major_name"] = tk.StringVar()
        self.variables["academic_year"] = tk.StringVar()
        self.variables["phone_number"] = tk.StringVar()
        self.variables["email"] = tk.StringVar()
        self.variables["address"] = tk.StringVar()
        self.variables["profile_photo_path"] = tk.StringVar()

        identity_card = self._create_card("Identity", "Basic student profile information")
        identity_card.grid(row=2, column=0, sticky="ew", padx=18, pady=10)
        identity_card.grid_columnconfigure(0, weight=1)
        self._create_entry_field(
            identity_card,
            "student_id",
            "Student ID",
            "Auto-generate or type manually",
            row=0,
            column=0,
            action_text="Generate",
            action_command=self._generate_student_id,
        )
        self._create_entry_field(
            identity_card,
            "full_name",
            "Full Name",
            "Example: John Michael Doe",
            row=1,
            column=0,
        )
        self._create_combo_field(identity_card, "gender", "Gender", ["Male", "Female", "Other"], row=2, column=0)
        self._create_entry_field(
            identity_card,
            "date_of_birth",
            "Date of Birth",
            "YYYY-MM-DD",
            row=3,
            column=0,
        )

        academic_card = self._create_card("Academic Details", "Class placement and department assignment")
        academic_card.grid(row=3, column=0, sticky="ew", padx=18, pady=10)
        academic_card.grid_columnconfigure(0, weight=1)
        self.class_combo = self._create_combo_field(academic_card, "class_name", "Class", [""], row=0, column=0)
        self.major_combo = self._create_combo_field(academic_card, "major_name", "Major / Department", [""], row=1, column=0)
        self._create_entry_field(
            academic_card,
            "academic_year",
            "Academic Year",
            "Example: 2025/2026",
            row=2,
            column=0,
        )

        contact_card = self._create_card("Contact", "Optional contact details for follow-up")
        contact_card.grid(row=4, column=0, sticky="ew", padx=18, pady=10)
        contact_card.grid_columnconfigure(0, weight=1)
        self._create_entry_field(contact_card, "phone_number", "Phone Number", "Student or guardian phone", row=0, column=0)
        self._create_entry_field(contact_card, "email", "Email", "student@example.com", row=1, column=0)
        self._create_entry_field(contact_card, "address", "Address", "Home address", row=2, column=0)

        media_card = self._create_card("Photo & Face Data", "Save the student first, then attach a profile photo and face samples")
        media_card.grid(row=5, column=0, sticky="ew", padx=18, pady=10)
        media_card.grid_columnconfigure(0, weight=1)
        self._create_entry_field(
            media_card,
            "profile_photo_path",
            "Profile Photo",
            "Choose a profile image file",
            row=0,
            column=0,
            action_text="Browse",
            action_command=self._browse_profile_photo,
        )
        ctk.CTkLabel(
            media_card,
            text="Recommended face registration flow",
            text_color="#F6FAFF",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=3, column=0, sticky="w", padx=18, pady=(4, 2))
        ctk.CTkLabel(
            media_card,
            text="1. Save the profile  2. Upload or capture 5+ face photos  3. Check the status note below",
            text_color="#9FB3C8",
            justify="left",
            wraplength=500,
        ).grid(row=4, column=0, sticky="w", padx=18, pady=(0, 14))

        actions_card = self._create_card("Actions", "Primary actions are placed first to match the usual workflow")
        actions_card.grid(row=6, column=0, sticky="ew", padx=18, pady=(10, 18))
        actions_card.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkButton(
            actions_card,
            text="Save Student",
            height=42,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._save_student,
        ).grid(row=2, column=0, columnspan=2, padx=18, pady=(18, 10), sticky="ew")
        ctk.CTkButton(actions_card, text="New Student", height=38, command=self._clear_form).grid(
            row=3, column=0, padx=(18, 8), pady=6, sticky="ew"
        )
        ctk.CTkButton(actions_card, text="Upload Face Images", height=38, command=self._upload_face_images).grid(
            row=3, column=1, padx=(8, 18), pady=6, sticky="ew"
        )
        ctk.CTkButton(actions_card, text="Capture Face Images", height=38, command=self._capture_face_images).grid(
            row=4, column=0, padx=(18, 8), pady=6, sticky="ew"
        )
        ctk.CTkButton(
            actions_card,
            text="Delete Student",
            height=38,
            fg_color="#A83333",
            hover_color="#872B2B",
            command=self._delete_student,
        ).grid(row=4, column=1, padx=(8, 18), pady=6, sticky="ew")

        right_panel = ctk.CTkFrame(self, fg_color="#EEF4FB", corner_radius=18)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=0)
        right_panel.grid_columnconfigure(0, weight=1)
        right_panel.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            right_panel,
            text="Students Directory",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="#14375A",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(18, 8))

        search_frame = ctk.CTkFrame(right_panel, fg_color="transparent")
        search_frame.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 10))
        search_frame.grid_columnconfigure(0, weight=1)
        self.search_entry = ctk.CTkEntry(search_frame, placeholder_text="Search by name, student ID, or email")
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda _: self.refresh())
        ctk.CTkButton(search_frame, text="Refresh", width=100, command=self.refresh).grid(row=0, column=1)

        self.table = DataTable(
            right_panel,
            ["student_id", "full_name", "class_name", "major_name", "face_count", "email"],
            ["Student ID", "Full Name", "Class", "Major", "Faces", "Email"],
            height=18,
        )
        self.table.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 18))
        self.table.tree.bind("<<TreeviewSelect>>", self._on_table_select)

        self.refresh()
        self._generate_student_id()

    def _create_card(self, title: str, description: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(self.form_frame, fg_color="#1A2A3D", corner_radius=18)
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color="#F6FAFF",
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 2))
        ctk.CTkLabel(
            card,
            text=description,
            text_color="#9FB3C8",
            justify="left",
            wraplength=520,
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 10))
        return card

    def _create_entry_field(
        self,
        parent,
        field_name: str,
        label: str,
        placeholder: str,
        row: int,
        column: int,
        columnspan: int = 1,
        action_text: str | None = None,
        action_command=None,
    ) -> ctk.CTkEntry:
        field_frame = ctk.CTkFrame(parent, fg_color="transparent")
        field_frame.grid(row=row + 2, column=column, columnspan=columnspan, sticky="ew", padx=18, pady=8)
        field_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            field_frame,
            text=label,
            text_color="#D8E6F3",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))
        entry = ctk.CTkEntry(
            field_frame,
            textvariable=self.variables[field_name],
            placeholder_text=placeholder,
            height=42,
        )
        entry.grid(row=1, column=0, sticky="ew")
        if action_text and action_command:
            field_frame.grid_columnconfigure(1, weight=0)
            entry.grid_configure(padx=(0, 10))
            ctk.CTkButton(
                field_frame,
                text=action_text,
                width=104,
                height=42,
                command=action_command,
            ).grid(row=1, column=1, sticky="e")
        self.entries[field_name] = entry
        return entry

    def _create_combo_field(
        self,
        parent,
        field_name: str,
        label: str,
        values: list[str],
        row: int,
        column: int,
    ) -> ctk.CTkComboBox:
        field_frame = ctk.CTkFrame(parent, fg_color="transparent")
        field_frame.grid(row=row + 2, column=column, sticky="ew", padx=18, pady=8)
        field_frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            field_frame,
            text=label,
            text_color="#D8E6F3",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))
        combo = ctk.CTkComboBox(
            field_frame,
            variable=self.variables[field_name],
            values=values,
            height=42,
        )
        combo.grid(row=1, column=0, sticky="ew")
        self.entries[field_name] = combo
        return combo

    def refresh(self) -> None:
        classes = self.app.services.students.get_classes() or [""]
        majors = self.app.services.students.get_majors() or [""]
        self.class_combo.configure(values=classes)
        self.major_combo.configure(values=majors)

        rows = self.app.services.students.list_students(search=self.search_entry.get().strip())
        self.table.replace_rows(
            [
                (
                    row["student_id"],
                    row["full_name"],
                    row["class_name"],
                    row["major_name"],
                    row["face_count"],
                    row["email"],
                )
                for row in rows
            ]
        )
        self.table_rows = rows

    def _generate_student_id(self) -> None:
        self.variables["student_id"].set(self.app.services.students.generate_student_id())

    def _clear_form(self) -> None:
        self.selected_student_db_id = None
        for variable in self.variables.values():
            variable.set("")
        self.status_label.configure(text="Fill in the profile details, then save before adding face images.")
        self._generate_student_id()

    def _browse_profile_photo(self) -> None:
        path = filedialog.askopenfilename(
            title="Select profile photo",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp")],
        )
        if not path:
            return
        stored_path = self.app.services.students.save_profile_photo(path)
        self.variables["profile_photo_path"].set(stored_path)

    def _save_student(self) -> None:
        payload = {field: variable.get().strip() for field, variable in self.variables.items()}
        if not payload["student_id"] or not payload["full_name"]:
            messagebox.showwarning("Missing fields", "Student ID and Full Name are required.")
            return
        try:
            student_id = self.app.services.students.save_student(payload, self.selected_student_db_id)
        except Exception as exc:
            messagebox.showerror("Save failed", str(exc))
            return

        self.selected_student_db_id = student_id

        # Proactively check if there's a profile photo set, and if we can register it as a face sample!
        profile_photo = payload.get("profile_photo_path", "").strip()
        if profile_photo and os.path.exists(profile_photo):
            existing_faces = self.app.services.students.get_face_embeddings()
            is_already_registered = any(
                f["student_db_id"] == student_id and os.path.basename(f["image_path"]) == os.path.basename(profile_photo)
                for f in existing_faces
            )
            if not is_already_registered:
                other_embeddings = [
                    row for row in existing_faces if int(row["student_db_id"]) != int(student_id)
                ]
                samples, errors = self.app.services.face.prepare_face_samples([profile_photo], other_embeddings)
                if samples:
                    self.app.services.students.add_face_samples(student_id, samples)

        self.status_label.configure(
            text="Student saved successfully.\nNext step: upload or capture at least 5 face images for better recognition accuracy."
        )
        self.refresh()

    def _delete_student(self) -> None:
        if self.selected_student_db_id is None:
            messagebox.showinfo("Select a student", "Choose a student from the table first.")
            return
        if not messagebox.askyesno("Delete student", "Delete the selected student and all face images?"):
            return
        self.app.services.students.delete_student(self.selected_student_db_id)
        self._clear_form()
        self.refresh()

    def _upload_face_images(self) -> None:
        if self.selected_student_db_id is None:
            messagebox.showinfo("Save first", "Please save the student profile before adding face images.")
            return

        paths = filedialog.askopenfilenames(
            title="Choose face images",
            filetypes=[("Images", "*.png;*.jpg;*.jpeg;*.bmp")],
        )
        if not paths:
            return

        embeddings = [
            row
            for row in self.app.services.students.get_face_embeddings()
            if int(row["student_db_id"]) != int(self.selected_student_db_id)
        ]
        samples, errors = self.app.services.face.prepare_face_samples(list(paths), embeddings)
        if samples:
            added = self.app.services.students.add_face_samples(self.selected_student_db_id, samples)
            status = f"Added {added} face images successfully."
            if added < 5:
                status += " Recommended minimum: 5 images per student."
            self.status_label.configure(text=status)
        if errors:
            messagebox.showwarning("Some images were skipped", "\n".join(errors[:8]))
        self.refresh()

    def _capture_face_images(self) -> None:
        if self.selected_student_db_id is None:
            messagebox.showinfo("Save first", "Please save the student profile before capturing face images.")
            return

        messagebox.showinfo(
            "Capture instructions",
            "A webcam window will open.\nPress C to capture a detected face.\nPress Esc to cancel.",
        )
        camera_index = int(self.app.services.settings.get("camera_index", "0"))
        samples, error = self.app.services.face.capture_faces_from_camera(camera_index, target_count=5)
        if error:
            messagebox.showwarning("Capture ended", error)
            return

        other_embeddings = [
            row
            for row in self.app.services.students.get_face_embeddings()
            if int(row["student_db_id"]) != int(self.selected_student_db_id)
        ]
        accepted: list[dict[str, object]] = []
        rejected = 0
        for sample in samples:
            embedding = np.asarray(sample["embedding"], dtype=np.float32)
            if self.app.services.face.has_duplicate_face(embedding, other_embeddings):
                rejected += 1
                continue
            accepted.append(sample)
        if not accepted:
            messagebox.showwarning("Duplicate faces", "All captured faces looked like existing registrations.")
            return

        self.app.services.students.add_face_samples(self.selected_student_db_id, accepted)
        status = f"Captured {len(accepted)} face images."
        if rejected:
            status += f" {rejected} images were rejected as duplicates."
        self.status_label.configure(text=status)
        self.refresh()

    def _on_table_select(self, _event=None) -> None:
        selection = self.table.tree.selection()
        if not selection:
            return
        values = self.table.tree.item(selection[0], "values")
        student_code = values[0]
        record = next((row for row in self.table_rows if row["student_id"] == student_code), None)
        if record is None:
            return
        self.selected_student_db_id = int(record["id"])
        for field in self.variables:
            self.variables[field].set(str(record.get(field, "") or ""))
        self.variables["class_name"].set(str(record.get("class_name", "") or ""))
        self.variables["major_name"].set(str(record.get("major_name", "") or ""))
        self.status_label.configure(
            text=f"Selected {record['full_name']}.\nRegistered face images: {record['face_count']}. Update details and save when ready."
        )
