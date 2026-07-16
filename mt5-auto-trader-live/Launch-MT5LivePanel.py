import runpy
import sys
import traceback
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
ERROR_FILE = BASE_DIR / "panel_error.log"


try:
    runpy.run_path(str(BASE_DIR / "MT5LivePanel.py"), run_name="__main__")
except Exception:
    ERROR_FILE.write_text(traceback.format_exc(), encoding="utf-8")
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("MT5 控制面板无法加载", f"错误已写入:\n{ERROR_FILE}")
    except Exception:
        pass
    sys.exit(1)
