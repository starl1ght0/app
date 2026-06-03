import tkinter as tk
from tkinter import messagebox

from .db import get_connection
from .ui_theme import (
    MAIN_BG,
    ACCENT_BG,
    ACCENT_COLOR,
    FONT_FAMILY,
    pack_header,
    configure_ttk_style,
)



class LoginWindow(tk.Tk):
    def __init__(self, on_success):
        super().__init__()
        self.on_success = on_success
        # Title (window)
        self.title("Авторизация")
        self.geometry("420x270")
        self.resizable(False, False)

        # App icon (optional, if present)
        try:
            import os
            from .ui_theme import get_resource_path
            self.iconbitmap(get_resource_path(os.path.join("import", "Icon.ico")))
        except Exception:
            pass

        # Ttk style for consistent fonts/colors
        configure_ttk_style()

        # Screen background
        self.configure(bg=MAIN_BG)

        # Internal header (screen title required by spec)
        pack_header(self, "Авторизация")

        header_strip = tk.Frame(self, bg=ACCENT_COLOR, height=6)
        header_strip.pack(fill="x", padx=0)

        frame = tk.Frame(self, bg=MAIN_BG)

        frame.pack(expand=True, fill="both", padx=16, pady=(6, 16))

        tk.Label(frame, text="Логин", bg=MAIN_BG, fg="#000000", font=(FONT_FAMILY, 12)).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(frame, text="Пароль", bg=MAIN_BG, fg="#000000", font=(FONT_FAMILY, 12)).grid(
            row=1, column=0, sticky="w"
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

        btn_frame = tk.Frame(frame, bg=ACCENT_BG)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=(18, 0), sticky="ew")


        tk.Button(
            btn_frame,
            text="Войти",
            command=self.try_login,
            bg=ACCENT_COLOR,
            activebackground=ACCENT_COLOR,
            font=(FONT_FAMILY, 12),
            relief="raised",
        ).pack(side="left", ipadx=12)
        tk.Button(
            btn_frame,
            text="Гость",
            command=self.login_guest,
            bg="#E6E6E6",
            activebackground="#E6E6E6",
            font=(FONT_FAMILY, 12),
            relief="raised",
        ).pack(side="right", ipadx=12)


        self.bind("<Return>", lambda e: self.try_login())

    def login_guest(self):
        # For guest just login; next window will be created by app
        self.on_success({"role": "guest", "login": "guest", "user_id": None})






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
        # Close only if window still exists
        try:
            self.destroy()
        except tk.TclError:
            pass
        


