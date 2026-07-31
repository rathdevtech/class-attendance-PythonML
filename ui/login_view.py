from __future__ import annotations

import customtkinter as ctk

from ui.dialogs import show_error, show_warning


class LoginFrame(ctk.CTkFrame):
    def __init__(self, master, app) -> None:
        super().__init__(master, fg_color="#0D1520")
        self.app = app
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        card = ctk.CTkFrame(self, width=420, height=440, corner_radius=24, fg_color="#162333")
        card.grid(row=0, column=0, padx=40, pady=40)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Attendance Manager",
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color="#F5FAFF",
        ).grid(row=0, column=0, padx=30, pady=(36, 8), sticky="w")
        ctk.CTkLabel(
            card,
            text="Smart classroom attendance with face recognition",
            font=ctk.CTkFont(size=14),
            text_color="#9FB3C8",
        ).grid(row=1, column=0, padx=30, pady=(0, 24), sticky="w")

        self.username_entry = ctk.CTkEntry(card, placeholder_text="Username", height=42)
        self.username_entry.grid(row=2, column=0, padx=30, pady=10, sticky="ew")
        self.password_entry = ctk.CTkEntry(card, placeholder_text="Password", show="*", height=42)
        self.password_entry.grid(row=3, column=0, padx=30, pady=10, sticky="ew")
        self.password_entry.bind("<Return>", lambda _: self._login())

        login_button = ctk.CTkButton(card, text="Sign In", height=42, command=self._login)
        login_button.grid(row=4, column=0, padx=30, pady=(18, 12), sticky="ew")

        defaults = (
            "Default credentials\n"
            "Admin: admin / admin123\n"
            "Teacher: teacher / teacher123"
        )
        ctk.CTkLabel(card, text=defaults, justify="left", text_color="#9FB3C8").grid(
            row=5, column=0, padx=30, pady=(14, 24), sticky="w"
        )

        self.username_entry.insert(0, "admin")
        self.password_entry.insert(0, "admin123")

    def _login(self) -> None:
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username or not password:
            show_warning(self, "Missing fields", "Please enter both username and password.")
            return

        user = self.app.services.auth.login(username, password)
        if user is None:
            show_error(self, "Login failed", "Invalid username or password.")
            return

        self.app.on_login_success(user)

