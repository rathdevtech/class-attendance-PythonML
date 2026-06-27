from __future__ import annotations

import customtkinter as ctk


class PageFrame(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs) -> None:
        super().__init__(master, **kwargs)
        self.app = app

    def refresh(self) -> None:
        return

    def cleanup(self) -> None:
        return
