from __future__ import annotations

import tkinter as tk
import customtkinter as ctk


class NotificationToast(ctk.CTkFrame):
    """Modern floating banner notification for inline UI feedback."""

    COLORS = {
        "success": {"bg": "#123826", "border": "#218854", "icon": "✓", "text": "#E8F8F0"},
        "warning": {"bg": "#3D2B0F", "border": "#B8860B", "icon": "⚠", "text": "#FFF5E6"},
        "error": {"bg": "#3D1418", "border": "#B22222", "icon": "✕", "text": "#FFE6E8"},
        "info": {"bg": "#14283E", "border": "#1F6AA5", "icon": "ℹ", "text": "#E6F2FF"},
    }

    def __init__(self, master, message: str, level: str = "info", duration_ms: int = 3500) -> None:
        style = self.COLORS.get(level, self.COLORS["info"])
        super().__init__(
            master,
            fg_color=style["bg"],
            border_color=style["border"],
            border_width=1,
            corner_radius=12,
        )
        self.grid_columnconfigure(1, weight=1)

        icon_label = ctk.CTkLabel(
            self,
            text=style["icon"],
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=style["border"],
            width=28,
        )
        icon_label.grid(row=0, column=0, padx=(12, 4), pady=10)

        msg_label = ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color=style["text"],
            justify="left",
            wraplength=450,
        )
        msg_label.grid(row=0, column=1, padx=(4, 12), pady=10, sticky="w")

        close_btn = ctk.CTkButton(
            self,
            text="×",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color=style["border"],
            text_color=style["text"],
            font=ctk.CTkFont(size=16, weight="bold"),
            command=self.dismiss,
        )
        close_btn.grid(row=0, column=2, padx=(0, 8), pady=10)

        if duration_ms > 0:
            self.after(duration_ms, self.dismiss)

    def dismiss(self) -> None:
        try:
            self.destroy()
        except Exception:
            pass


class CustomDialog(ctk.CTkToplevel):
    """Beautiful CustomTkinter modal dialog replacing default OS messageboxes."""

    def __init__(
        self,
        parent,
        title: str,
        message: str,
        dialog_type: str = "info",  # 'info', 'success', 'warning', 'error', 'confirm'
        confirm_label: str = "OK",
        cancel_label: str = "Cancel",
    ) -> None:
        super().__init__(parent)
        self.result: bool | None = None
        self.title(title)
        self.geometry("440x240")
        self.resizable(False, False)
        self.configure(fg_color="#0D1520")

        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)

        # Center on parent window
        self.update_idletasks()
        try:
            px = parent.winfo_rootx() + (parent.winfo_width() // 2) - 220
            py = parent.winfo_rooty() + (parent.winfo_height() // 2) - 120
            self.geometry(f"+{px}+{py}")
        except Exception:
            pass

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Header banner styling
        colors = {
            "info": "#1F6AA5",
            "success": "#218854",
            "warning": "#B8860B",
            "error": "#B22222",
            "confirm": "#1F6AA5",
        }
        accent = colors.get(dialog_type, "#1F6AA5")

        header = ctk.CTkFrame(self, fg_color="#162333", height=50, corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=title,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#F5FAFF",
        ).grid(row=0, column=0, padx=20, pady=12, sticky="w")

        accent_bar = ctk.CTkFrame(self, fg_color=accent, height=3, corner_radius=0)
        accent_bar.grid(row=1, column=0, sticky="ew")

        # Content message body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=2, column=0, sticky="nsew", padx=24, pady=20)
        body.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            body,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color="#C5D7E8",
            justify="left",
            wraplength=380,
        ).grid(row=0, column=0, sticky="nw")

        # Buttons footer
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 20))
        footer.grid_columnconfigure(0, weight=1)

        btn_box = ctk.CTkFrame(footer, fg_color="transparent")
        btn_box.grid(row=0, column=1, sticky="e")

        if dialog_type == "confirm":
            cancel_btn = ctk.CTkButton(
                btn_box,
                text=cancel_label,
                fg_color="#2A3B50",
                hover_color="#3A4D66",
                text_color="#F5FAFF",
                width=95,
                height=36,
                command=self._on_cancel,
            )
            cancel_btn.grid(row=0, column=0, padx=(0, 10))

            confirm_btn = ctk.CTkButton(
                btn_box,
                text=confirm_label,
                fg_color=accent,
                hover_color="#185280",
                text_color="#FFFFFF",
                width=95,
                height=36,
                command=self._on_confirm,
            )
            confirm_btn.grid(row=0, column=1)
        else:
            ok_btn = ctk.CTkButton(
                btn_box,
                text=confirm_label,
                fg_color=accent,
                hover_color="#185280",
                text_color="#FFFFFF",
                width=100,
                height=36,
                command=self._on_confirm,
            )
            ok_btn.grid(row=0, column=0)

    def _on_confirm(self) -> None:
        self.result = True
        self.grab_release()
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = False
        self.grab_release()
        self.destroy()

    def show(self) -> bool | None:
        self.wait_window()
        return self.result


# Quick helper functions matching standard message signatures
def show_info(parent, title: str, message: str) -> None:
    CustomDialog(parent, title, message, dialog_type="info").show()


def show_success(parent, title: str, message: str) -> None:
    CustomDialog(parent, title, message, dialog_type="success").show()


def show_warning(parent, title: str, message: str) -> None:
    CustomDialog(parent, title, message, dialog_type="warning").show()


def show_error(parent, title: str, message: str) -> None:
    CustomDialog(parent, title, message, dialog_type="error").show()


def ask_confirm(parent, title: str, message: str, confirm_label: str = "Yes", cancel_label: str = "No") -> bool:
    res = CustomDialog(
        parent,
        title,
        message,
        dialog_type="confirm",
        confirm_label=confirm_label,
        cancel_label=cancel_label,
    ).show()
    return bool(res)
