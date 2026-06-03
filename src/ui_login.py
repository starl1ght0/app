import tkinter as tk
from tkinter import messagebox

from .db import get_connection
from .ui_theme import (
    MAIN_BG,
    ACCENT_BG,
    ACCENT_COLOR,
    FONT_FAMILY,
    pack_header,
    pack_accent_strip,
    configure_ttk_style,
    set_window_icon,
    load_logo_photo,
)


class LoginWindow(tk.Tk):
    def __init__(self, on_success):
        super().__init__()
        self.on_success = on_success
        self.title("Авторизация — ООО «Обувь»")
        self.geometry("480x360")
        self.resizable(False, False)

        set_window_icon(self)
        configure_ttk_style()
        self.configure(bg=MAIN_BG)

        pack_header(self, "Авторизация")
        pack_accent_strip(self, height=8, color=ACCENT_COLOR)

        top = tk.Frame(self, bg=MAIN_BG)
        top.pack(fill="x", padx=20, pady=(4, 12))

        photo = load_logo_photo(top, max_width=120)
        if photo is not None:
            self._logo_photo = photo
            tk.Label(top, image=photo, bg=MAIN_BG).pack(side="left", padx=(0, 14))

        tk.Label(
            top,
            text="Добро пожаловать в интернет-магазин обуви",
            bg=MAIN_BG,
            fg="#000000",
            font=(FONT_FAMILY, 13),
            wraplength=280,
            justify="left",
        ).pack(side="left", fill="y")

        form_outer = tk.Frame(self, bg=ACCENT_BG)
        form_outer.pack(expand=True, fill="both", padx=16, pady=(0, 16))

        frame = tk.Frame(form_outer, bg=MAIN_BG)
        frame.pack(expand=True, fill="both", padx=12, pady=12)

        tk.Label(frame, text="Логин", bg=MAIN_BG, fg="#000000", font=(FONT_FAMILY, 12)).grid(
            row=0, column=0, sticky="w", pady=4
        )
        tk.Label(frame, text="Пароль", bg=MAIN_BG, fg="#000000", font=(FONT_FAMILY, 12)).grid(
            row=1, column=0, sticky="w", pady=4
        )

        self.login_var = tk.StringVar()
        self.pw_var = tk.StringVar()

        self.login_entry = tk.Entry(
            frame,
            textvariable=self.login_var,
            font=(FONT_FAMILY, 12),
            relief="solid",
            bd=1,
        )
        self.pw_entry = tk.Entry(
            frame,
            textvariable=self.pw_var,
            show="*",
            font=(FONT_FAMILY, 12),
            relief="solid",
            bd=1,
        )

        self.login_entry.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        self.pw_entry.grid(row=1, column=1, sticky="ew", padx=(10, 0))
        frame.grid_columnconfigure(1, weight=1)

        btn_frame = tk.Frame(frame, bg=MAIN_BG)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=(20, 0), sticky="ew")

        tk.Button(
            btn_frame,
            text="Войти",
            command=self.try_login,
            bg=ACCENT_COLOR,
            activebackground=ACCENT_COLOR,
            font=(FONT_FAMILY, 12, "bold"),
            relief="raised",
            padx=16,
            pady=4,
        ).pack(side="left")
        tk.Button(
            btn_frame,
            text="Гость",
            command=self.login_guest,
            bg=ACCENT_BG,
            activebackground=ACCENT_BG,
            font=(FONT_FAMILY, 12),
            relief="raised",
            padx=16,
            pady=4,
        ).pack(side="right")

        self.bind("<Return>", lambda e: self.try_login())

    def login_guest(self):
        self.on_success({"role": "guest", "login": "guest", "user_id": None})
        try:
            self.destroy()
        except tk.TclError:
            pass

    def try_login(self):
        login = self.login_var.get().strip()
        pw = self.pw_var.get().strip()
        if not login or not pw:
            messagebox.showwarning("Ошибка", "Введите логин и пароль")
            return

        import hashlib

        pw_hash = hashlib.sha256(pw.encode("utf-8")).hexdigest().lower()

        conn = get_connection()
        cur = conn.execute(
            "SELECT id, login, role FROM users WHERE login=? AND password_hash=?",
            (login, pw_hash),
        )
        row = cur.fetchone()
        conn.close()

        if not row:
            messagebox.showerror("Ошибка", "Неверный логин или пароль")
            return

        user_id, login_db, role = row
        self.on_success({"role": role, "login": login_db, "user_id": user_id})
        try:
            self.destroy()
        except tk.TclError:
            pass
