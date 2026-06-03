import os
import sys
import tkinter as tk
from tkinter import ttk


# --- Theme constants (RGB hex from the guideline) ---
MAIN_BG = "#FFFFFF"
ACCENT_BG = "#7FFF00"  # дополнительный фон
ACCENT_COLOR = "#00FA9A"  # акцентирование
DISCOUNT_DARK_BG = "#2E8B57"  # если скидка > 15%

FONT_FAMILY = "Times New Roman"


def get_resource_path(rel_path: str) -> str:
    """Return absolute path to resource, working for dev + PyInstaller."""
    # PyInstaller sets sys._MEIPASS at runtime
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, rel_path)


def apply_font_to_tk_widget(widget: tk.Widget, size: int = 12, weight: str = "normal"):
    try:
        widget.configure(font=(FONT_FAMILY, size, weight))
    except tk.TclError:
        # Some ttk widgets don't accept font via this way
        pass


def configure_ttk_style() -> ttk.Style:
    """Configure ttk Theme/Style."""
    style = ttk.Style()

    # Custom frame style for accent background
    try:
        style.configure("Accent.TFrame", background=ACCENT_BG)
    except tk.TclError:
        pass


    # Prefer a theme that supports mapping.
    # On some systems only 'clam' supports better colors.
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(
        ".",
        font=(FONT_FAMILY, 12),
        background=MAIN_BG,
        foreground="#000000",
    )

    # Treeview
    style.configure(
        "Treeview",
        font=(FONT_FAMILY, 12),
        rowheight=24,
        background=MAIN_BG,
        fieldbackground=MAIN_BG,
        foreground="#000000",
    )
    style.configure(
        "Treeview.Heading",
        font=(FONT_FAMILY, 12, "bold"),
        background=ACCENT_BG,
        foreground="#000000",
    )

    # Notebook tabs (best-effort)
    style.configure(
        "TNotebook.Tab",
        font=(FONT_FAMILY, 12, "bold"),
        padding=(12, 6),
        background=ACCENT_BG,
        foreground="#000000",
    )

    # Buttons
    style.configure(
        "TButton",
        font=(FONT_FAMILY, 12),
        padding=(12, 6),
        background=ACCENT_COLOR,
    )
    style.map(
        "TButton",
        background=[("active", ACCENT_COLOR)],
        foreground=[("disabled", "#888888")],
    )

    return style


def pack_header(master: tk.Widget, text: str):
    header = tk.Label(
        master,
        text=text,
        bg=MAIN_BG,
        fg="#000000",
        font=(FONT_FAMILY, 18, "bold"),
    )
    header.pack(fill="x", padx=12, pady=(12, 6))
    return header

