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

ICON_ICO = os.path.join("import", "Icon.ico")
ICON_PNG = os.path.join("import", "Icon.png")
ICON_JPG = os.path.join("import", "Icon.JPG")


def get_resource_path(rel_path: str) -> str:
    """Return absolute path to resource, working for dev + PyInstaller."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base_path, rel_path)


def get_import_path(filename: str) -> str:
    return get_resource_path(os.path.join("import", filename))


def product_card_bg(discount_percent: float) -> str:
    if discount_percent is not None and float(discount_percent) > 15:
        return DISCOUNT_DARK_BG
    return MAIN_BG


def set_window_icon(window: tk.Tk | tk.Toplevel) -> None:
    try:
        window.iconbitmap(get_resource_path(ICON_ICO))
    except Exception:
        pass


def load_logo_photo(master: tk.Widget, max_width: int = 180):
    """Load store logo without changing colors; scale only proportionally."""
    try:
        from PIL import Image, ImageTk

        for logo_name in ("Icon.png", "Icon.PNG", "Icon.JPG", "Icon.jpg"):
            path = get_import_path(logo_name)
            if os.path.isfile(path):
                img = Image.open(path)
                w, h = img.size
                if w > max_width:
                    scale = max_width / float(w)
                    w = max_width
                    h = int(h * scale)
                    img = img.resize((w, h), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(img, master=master)
                return photo
    except Exception:
        pass
    return None


def _find_import_image(image_file: str) -> str | None:
    direct = get_import_path(image_file)
    if os.path.isfile(direct):
        return direct
    folder = os.path.dirname(direct)
    target = os.path.basename(image_file).lower()
    if os.path.isdir(folder):
        for name in os.listdir(folder):
            if name.lower() == target:
                return os.path.join(folder, name)
    return None


def load_product_photo(master: tk.Widget, image_file: str | None, size: tuple[int, int] = (140, 100)):
    if not image_file:
        return None
    path = _find_import_image(image_file)
    if not path:
        return None
    try:
        from PIL import Image, ImageTk

        img = Image.open(path)
        img.thumbnail(size, Image.Resampling.LANCZOS)
        return ImageTk.PhotoImage(img, master=master)
    except Exception:
        return None


def configure_ttk_style() -> ttk.Style:
    style = ttk.Style()

    try:
        style.configure("Accent.TFrame", background=ACCENT_BG)
        style.configure("Main.TFrame", background=MAIN_BG)
    except tk.TclError:
        pass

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

    style.configure(
        "Treeview",
        font=(FONT_FAMILY, 12),
        rowheight=26,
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
    style.map(
        "Treeview",
        background=[("selected", ACCENT_COLOR)],
    )

    style.configure(
        "TNotebook",
        background=ACCENT_BG,
    )
    style.configure(
        "TNotebook.Tab",
        font=(FONT_FAMILY, 12, "bold"),
        padding=(14, 8),
        background=ACCENT_BG,
        foreground="#000000",
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", ACCENT_COLOR)],
    )

    style.configure(
        "Accent.TButton",
        font=(FONT_FAMILY, 12, "bold"),
        padding=(14, 8),
        background=ACCENT_COLOR,
    )
    style.map(
        "Accent.TButton",
        background=[("active", ACCENT_COLOR)],
        foreground=[("disabled", "#888888")],
    )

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


def pack_header(master: tk.Widget, text: str, bg: str = MAIN_BG):
    header = tk.Label(
        master,
        text=text,
        bg=bg,
        fg="#000000",
        font=(FONT_FAMILY, 20, "bold"),
    )
    header.pack(fill="x", padx=14, pady=(12, 4))
    return header


def pack_accent_strip(master: tk.Widget, height: int = 8, color: str = ACCENT_BG):
    strip = tk.Frame(master, bg=color, height=height)
    strip.pack(fill="x")
    return strip


def pack_store_banner(master: tk.Widget, title: str, subtitle: str = ""):
    """Logo + title block for the main form (guideline: logo on main screen)."""
    banner = tk.Frame(master, bg=MAIN_BG)
    banner.pack(fill="x", padx=14, pady=(0, 6))

    photo = load_logo_photo(banner, max_width=200)
    if photo is not None:
        master._logo_photo = photo  # prevent GC
        tk.Label(banner, image=photo, bg=MAIN_BG).pack(side="left", padx=(0, 16))

    text_block = tk.Frame(banner, bg=MAIN_BG)
    text_block.pack(side="left", fill="y")
    tk.Label(
        text_block,
        text=title,
        bg=MAIN_BG,
        fg="#000000",
        font=(FONT_FAMILY, 22, "bold"),
        anchor="w",
    ).pack(anchor="w")
    if subtitle:
        tk.Label(
            text_block,
            text=subtitle,
            bg=MAIN_BG,
            fg="#333333",
            font=(FONT_FAMILY, 12),
            anchor="w",
        ).pack(anchor="w", pady=(4, 0))

    return banner
