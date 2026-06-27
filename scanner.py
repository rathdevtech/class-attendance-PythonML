from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from utils.tk_bootstrap import prepare_tk_runtime


def _can_start_tk() -> bool:
    try:
        prepare_tk_runtime()
        import tkinter as tk

        root = tk.Tk()
        root.destroy()
        return True
    except Exception:
        return False


def _handoff_to_working_python() -> None:
    if os.environ.get("ATTENDANCE_PY_HANDOFF") == "1":
        return

    fallback_candidates = [
        Path(r"C:\Users\Rady.Y.PNC\AppData\Local\anaconda3\python.exe"),
        Path(r"C:\Users\Rady.Y.PNC\AppData\Local\Programs\Python\Python310\python.exe"),
    ]
    script_path = Path(__file__).resolve()
    current_python = Path(sys.executable).resolve()

    for candidate in fallback_candidates:
        if not candidate.exists() or candidate.resolve() == current_python:
            continue
        env = os.environ.copy()
        env["ATTENDANCE_PY_HANDOFF"] = "1"
        env.pop("TCL_LIBRARY", None)
        env.pop("TK_LIBRARY", None)
        subprocess.Popen([str(candidate), str(script_path)], env=env)
        raise SystemExit(0)


if not _can_start_tk():
    _handoff_to_working_python()

prepare_tk_runtime()

from app.main import run


if __name__ == "__main__":
    run()
