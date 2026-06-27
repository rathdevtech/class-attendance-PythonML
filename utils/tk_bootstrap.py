from __future__ import annotations

import os
from pathlib import Path
import sys


def prepare_tk_runtime() -> None:
    """Work around broken Tcl/Tk environment discovery on this machine."""
    interpreter_root = Path(sys.executable).resolve().parent
    candidates = [
        interpreter_root / "tcl",
        interpreter_root.parent / "tcl",
        Path(r"C:\Users\Rady.Y.PNC\AppData\Local\anaconda3\Library\lib"),
        Path(r"C:\Users\Rady.Y.PNC\AppData\Local\Programs\Python\Python313\tcl"),
        Path(r"C:\Users\Rady.Y.PNC\AppData\Local\Programs\Python\Python310\tcl"),
    ]

    for base in candidates:
        tcl_dir = base / "tcl8.6"
        tk_dir = base / "tk8.6"
        init_tcl = tcl_dir / "init.tcl"
        pkg_index = tk_dir / "pkgIndex.tcl"
        if not init_tcl.exists() or not pkg_index.exists():
            continue

        original_tcl = os.environ.get("TCL_LIBRARY")
        original_tk = os.environ.get("TK_LIBRARY")
        try:
            import _tkinter
            import tkinter

            os.environ["TCL_LIBRARY"] = str(tcl_dir)
            os.environ["TK_LIBRARY"] = str(tk_dir)

            interp = tkinter.Tcl()
            interp.eval(f"source {{{init_tcl.as_posix()}}}")
            interp.eval(f"set dir {{{tk_dir.as_posix()}}}")
            interp.eval(f"source {{{pkg_index.as_posix()}}}")
            interp.eval("package require Tk")

            original_create = _tkinter.create

            def patched_create(
                screenName,
                baseName,
                className,
                interactive,
                wantobjects,
                useTk,
                sync,
                use,
            ):
                if not useTk:
                    return original_create(
                        screenName,
                        baseName,
                        className,
                        interactive,
                        wantobjects,
                        useTk,
                        sync,
                        use,
                    )

                helper = tkinter.Tcl()
                helper.eval(f"source {{{init_tcl.as_posix()}}}")
                helper.eval(f"set dir {{{tk_dir.as_posix()}}}")
                helper.eval(f"source {{{pkg_index.as_posix()}}}")
                helper.eval("package require Tk")
                return original_create(
                    screenName,
                    baseName,
                    className,
                    interactive,
                    wantobjects,
                    useTk,
                    sync,
                    use,
                )

            _tkinter.create = patched_create
            return
        except Exception:
            if original_tcl is None:
                os.environ.pop("TCL_LIBRARY", None)
            else:
                os.environ["TCL_LIBRARY"] = original_tcl
            if original_tk is None:
                os.environ.pop("TK_LIBRARY", None)
            else:
                os.environ["TK_LIBRARY"] = original_tk
            continue
