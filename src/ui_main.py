import tkinter as tk
from tkinter import ttk, messagebox

from .db import get_connection
from .ui_theme import (
    MAIN_BG,
    ACCENT_BG,
    ACCENT_COLOR,
    DISCOUNT_DARK_BG,
    FONT_FAMILY,
    pack_header,
    pack_accent_strip,
    pack_store_banner,
    configure_ttk_style,
    set_window_icon,
    load_product_photo,
    product_card_bg,
)


class MainWindow(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("ООО «Обувь» — интернет-магазин")
        self.geometry("1100x720")
        self.minsize(900, 600)

        configure_ttk_style()
        self.configure(bg=MAIN_BG)
        set_window_icon(self)

        pack_header(self, "ООО «Обувь» — каталог обуви")
        pack_accent_strip(self, height=10, color=ACCENT_BG)
        pack_store_banner(
            self,
            "ООО «Обувь»",
            "Интернет-магазин обуви — актуальные коллекции и скидки",
        )

        outer = tk.Frame(self, bg=ACCENT_BG)
        outer.pack(expand=True, fill="both", padx=12, pady=(4, 8))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(expand=True, fill="both", padx=10, pady=10)

        self._catalog_photos = []
        self._products_tab()
        self._orders_tab()
        self._pickup_tab()

        status_frame = tk.Frame(self, bg=ACCENT_BG)
        status_frame.pack(side="bottom", fill="x")
        self.status_var = tk.StringVar(
            value=f"Пользователь: {self.user.get('login', '—')}  |  Роль: {self.user.get('role')}"
        )
        tk.Label(
            status_frame,
            textvariable=self.status_var,
            anchor="w",
            bg=ACCENT_BG,
            fg="#000000",
            font=(FONT_FAMILY, 11),
            padx=12,
            pady=6,
        ).pack(fill="x")

        self._load_products()
        self._load_orders()
        self._load_pickups()

    def _products_tab(self):
        frame = ttk.Frame(self.notebook, style="Accent.TFrame")
        self.notebook.add(frame, text="Каталог")

        ctrl = tk.Frame(frame, bg=ACCENT_BG)
        ctrl.pack(fill="x", padx=10, pady=8)

        tk.Label(ctrl, text="Поиск:", bg=ACCENT_BG, font=(FONT_FAMILY, 12)).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(ctrl, textvariable=self.search_var, width=26)
        self.search_entry.pack(side="left", padx=(6, 12))

        tk.Label(ctrl, text="Сортировка:", bg=ACCENT_BG, font=(FONT_FAMILY, 12)).pack(side="left")
        self.sort_var = tk.StringVar(value="name")
        self.sort_cb = ttk.Combobox(
            ctrl,
            textvariable=self.sort_var,
            width=14,
            values=["name", "price", "quantity", "discount"],
            state="readonly",
        )
        self.sort_cb.pack(side="left", padx=(6, 12))

        ttk.Button(ctrl, text="Обновить каталог", style="Accent.TButton", command=self._load_products).pack(
            side="left", padx=4
        )

        role = self.user.get("role")
        if role == "client":
            self.search_entry.configure(state="disabled")
            self.sort_cb.configure(state="disabled")

        catalog_wrap = tk.Frame(frame, bg=MAIN_BG)
        catalog_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        self.catalog_canvas = tk.Canvas(catalog_wrap, bg=MAIN_BG, highlightthickness=0)
        catalog_scroll = ttk.Scrollbar(catalog_wrap, orient="vertical", command=self.catalog_canvas.yview)
        self.catalog_inner = tk.Frame(self.catalog_canvas, bg=MAIN_BG)
        self.catalog_inner.bind(
            "<Configure>",
            lambda e: self.catalog_canvas.configure(scrollregion=self.catalog_canvas.bbox("all")),
        )
        self._catalog_window = self.catalog_canvas.create_window((0, 0), window=self.catalog_inner, anchor="nw")
        self.catalog_canvas.configure(yscrollcommand=catalog_scroll.set)
        self.catalog_canvas.pack(side="left", fill="both", expand=True)
        catalog_scroll.pack(side="right", fill="y")
        self.catalog_canvas.bind(
            "<Configure>",
            lambda e: self.catalog_canvas.itemconfig(self._catalog_window, width=e.width),
        )

        tk.Label(
            frame,
            text="Таблица товаров",
            bg=ACCENT_BG,
            fg="#000000",
            font=(FONT_FAMILY, 12, "bold"),
        ).pack(anchor="w", padx=12)

        cols = ("id", "name", "price", "discount", "quantity", "sku")
        headings = {
            "id": "ID",
            "name": "Наименование",
            "price": "Цена",
            "discount": "Скидка %",
            "quantity": "На складе",
            "sku": "Артикул",
        }
        self.products_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        for c in cols:
            self.products_tree.heading(c, text=headings[c])
            self.products_tree.column(c, width=110)
        self.products_tree.column("name", width=300)
        self.products_tree.pack(fill="x", padx=10, pady=(4, 10))

        if self.user.get("role") == "admin":
            crud = ttk.Frame(frame)
            crud.pack(fill="x", padx=10, pady=(0, 6))
            ttk.Button(crud, text="Добавить", style="Accent.TButton", command=self._product_add).pack(side="left")
            ttk.Button(crud, text="Изменить", style="Accent.TButton", command=self._product_edit_selected).pack(
                side="left", padx=8
            )
            ttk.Button(crud, text="Удалить", command=self._product_delete_selected).pack(side="left")

            form = ttk.Frame(frame)
            form.pack(fill="x", padx=10, pady=(0, 10))
            self.p_name = tk.StringVar()
            self.p_sku = tk.StringVar()
            self.p_price = tk.StringVar()
            self.p_qty = tk.StringVar()
            self.p_discount = tk.StringVar()

            ttk.Label(form, text="Название").grid(row=0, column=0, sticky="w")
            ttk.Entry(form, textvariable=self.p_name, width=24).grid(row=0, column=1, sticky="w", padx=6)
            ttk.Label(form, text="Артикул").grid(row=0, column=2, sticky="w")
            ttk.Entry(form, textvariable=self.p_sku, width=14).grid(row=0, column=3, sticky="w", padx=6)
            ttk.Label(form, text="Цена").grid(row=0, column=4, sticky="w")
            ttk.Entry(form, textvariable=self.p_price, width=10).grid(row=0, column=5, sticky="w", padx=6)
            ttk.Label(form, text="Скидка %").grid(row=0, column=6, sticky="w")
            ttk.Entry(form, textvariable=self.p_discount, width=8).grid(row=0, column=7, sticky="w", padx=6)
            ttk.Label(form, text="Кол-во").grid(row=0, column=8, sticky="w")
            ttk.Entry(form, textvariable=self.p_qty, width=8).grid(row=0, column=9, sticky="w", padx=6)

    def _products_query(self):
        role = self.user.get("role")
        search = self.search_var.get().strip() if role in ("manager", "admin") else ""
        sort = self.sort_var.get()

        sql = "SELECT id, name, price, quantity, sku, image_file, discount_percent FROM products"
        params = []
        if search:
            sql += " WHERE name LIKE ? OR sku LIKE ?"
            params = [f"%{search}%", f"%{search}%"]

        order_map = {
            "name": " ORDER BY name COLLATE NOCASE",
            "price": " ORDER BY price",
            "quantity": " ORDER BY quantity",
            "discount": " ORDER BY discount_percent DESC",
        }
        if role in ("manager", "admin"):
            sql += order_map.get(sort, " ORDER BY name COLLATE NOCASE")
        else:
            sql += " ORDER BY id"

        return sql, params

    def _load_products(self):
        for w in self.catalog_inner.winfo_children():
            w.destroy()
        self._catalog_photos.clear()

        for i in self.products_tree.get_children():
            self.products_tree.delete(i)

        sql, params = self._products_query()
        conn = get_connection()
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
        conn.close()

        cols_in_row = 3
        for idx, r in enumerate(rows):
            pid, name, price, qty, sku, image_file, discount = r
            self.products_tree.insert(
                "",
                "end",
                values=(pid, name, f"{price:.0f}", f"{discount:.0f}", qty, sku or ""),
                tags=(f"disc_{pid}",),
            )
            row_i, col_i = divmod(idx, cols_in_row)
            self._add_product_card(row_i, col_i, r)

    def _add_product_card(self, row_i: int, col_i: int, product_row):
        pid, name, price, qty, sku, image_file, discount = product_row
        discount = float(discount or 0)
        card_bg = product_card_bg(discount)
        fg = "#FFFFFF" if card_bg == DISCOUNT_DARK_BG else "#000000"

        card = tk.Frame(
            self.catalog_inner,
            bg=card_bg,
            highlightbackground=ACCENT_BG,
            highlightthickness=2,
            padx=8,
            pady=8,
        )
        card.grid(row=row_i, column=col_i, padx=10, pady=10, sticky="n")

        photo = load_product_photo(card, image_file, size=(150, 110))
        if photo is not None:
            self._catalog_photos.append(photo)
            tk.Label(card, image=photo, bg=card_bg).pack()
        else:
            tk.Label(
                card,
                text="Нет фото",
                bg=card_bg,
                fg=fg,
                font=(FONT_FAMILY, 10),
                width=18,
                height=6,
            ).pack()

        tk.Label(
            card,
            text=name[:48] + ("…" if len(name) > 48 else ""),
            bg=card_bg,
            fg=fg,
            font=(FONT_FAMILY, 11, "bold"),
            wraplength=170,
            justify="left",
        ).pack(anchor="w", pady=(6, 2))

        price_text = f"{price:,.0f} ₽".replace(",", " ")
        tk.Label(card, text=price_text, bg=card_bg, fg=fg, font=(FONT_FAMILY, 13, "bold")).pack(anchor="w")

        if discount > 0:
            disc_label = f"Скидка {discount:.0f}%"
            if discount > 15:
                disc_label += " — выгодное предложение!"
            tk.Label(card, text=disc_label, bg=card_bg, fg=fg, font=(FONT_FAMILY, 11)).pack(anchor="w")

        tk.Label(
            card,
            text=f"На складе: {qty}  |  {sku or '—'}",
            bg=card_bg,
            fg=fg,
            font=(FONT_FAMILY, 10),
        ).pack(anchor="w", pady=(4, 0))

        if self.user.get("role") in ("client", "manager", "admin", "guest"):
            tk.Button(
                card,
                text="Подробнее",
                bg=ACCENT_COLOR,
                activebackground=ACCENT_COLOR,
                fg="#000000",
                font=(FONT_FAMILY, 10, "bold"),
                relief="raised",
                command=lambda n=name, p=price, d=discount: messagebox.showinfo(
                    "Товар",
                    f"{n}\n\nЦена: {p:,.0f} ₽\nСкидка: {d:.0f}%\nАртикул: {sku or '—'}",
                ),
            ).pack(anchor="w", pady=(8, 0))

    def _selected_product_id(self):
        sel = self.products_tree.selection()
        if not sel:
            return None
        item = self.products_tree.item(sel[0])
        return item["values"][0]

    def _product_add(self):
        if self.user.get("role") != "admin":
            return
        name = self.p_name.get().strip()
        sku = self.p_sku.get().strip() or None
        try:
            price = float(str(self.p_price.get()).replace(",", "."))
            qty = int(float(self.p_qty.get()))
            discount = float(str(self.p_discount.get() or "0").replace(",", "."))
        except Exception:
            messagebox.showerror("Ошибка", "Цена, количество и скидка должны быть числами")
            return

        if not name:
            messagebox.showwarning("Ошибка", "Введите название")
            return

        conn = get_connection()
        conn.execute(
            """
            INSERT INTO products(sku, name, description, price, quantity, image_file, discount_percent)
            VALUES (?,?,?,?,?,NULL,?)
            """,
            (sku, name, None, price, qty, discount),
        )
        conn.commit()
        conn.close()
        self._load_products()

    def _product_edit_selected(self):
        pid = self._selected_product_id()
        if not pid:
            messagebox.showwarning("Ошибка", "Выберите товар в таблице")
            return
        name = self.p_name.get().strip()
        sku = self.p_sku.get().strip() or None
        try:
            price = float(str(self.p_price.get()).replace(",", "."))
            qty = int(float(self.p_qty.get()))
            discount = float(str(self.p_discount.get() or "0").replace(",", "."))
        except Exception:
            messagebox.showerror("Ошибка", "Цена, количество и скидка должны быть числами")
            return

        conn = get_connection()
        conn.execute(
            "UPDATE products SET sku=?, name=?, price=?, quantity=?, discount_percent=? WHERE id=?",
            (sku, name, price, qty, discount, pid),
        )
        conn.commit()
        conn.close()
        self._load_products()

    def _product_delete_selected(self):
        pid = self._selected_product_id()
        if not pid:
            messagebox.showwarning("Ошибка", "Выберите товар")
            return
        if not messagebox.askyesno("Подтверждение", "Удалить товар?"):
            return

        conn = get_connection()
        conn.execute("DELETE FROM products WHERE id=?", (pid,))
        conn.commit()
        conn.close()
        self._load_products()

    def _orders_tab(self):
        frame = ttk.Frame(self.notebook, style="Accent.TFrame")
        self.notebook.add(frame, text="Заказы")

        pack_header(frame, "Заказы", bg=ACCENT_BG)

        cols = ("id", "user", "status", "pickup")
        headings = {"id": "№", "user": "Клиент", "status": "Статус", "pickup": "Пункт выдачи"}
        self.orders_tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)
        for c in cols:
            self.orders_tree.heading(c, text=headings[c])
            self.orders_tree.column(c, width=180)
        self.orders_tree.column("id", width=60)
        self.orders_tree.pack(fill="both", expand=True, padx=10, pady=10)

        if self.user.get("role") in ("manager", "admin"):
            btns = ttk.Frame(frame)
            btns.pack(fill="x", padx=10, pady=(0, 10))
            ttk.Button(
                btns, text="Удалить выбранный заказ", style="Accent.TButton", command=self._order_delete_selected
            ).pack(side="left")

    def _orders_query(self):
        role = self.user.get("role")
        sql = """
        SELECT o.id,
               u.login as user_login,
               o.status,
               COALESCE(pp.name,'') as pickup
        FROM orders o
        JOIN users u ON u.id=o.user_id
        LEFT JOIN pickup_points pp ON pp.id=o.pickup_point_id
        """
        if role in ("manager", "admin"):
            sql += " ORDER BY o.id DESC"
        else:
            sql = "SELECT o.id,'','guest','' FROM orders o WHERE 0"
        return sql

    def _load_orders(self):
        for i in self.orders_tree.get_children():
            self.orders_tree.delete(i)

        conn = get_connection()
        cur = conn.execute(self._orders_query())
        rows = cur.fetchall()
        conn.close()

        for r in rows:
            self.orders_tree.insert("", "end", values=r)

    def _order_delete_selected(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showwarning("Ошибка", "Выберите заказ")
            return
        oid = self.orders_tree.item(sel[0])["values"][0]
        if not messagebox.askyesno("Подтверждение", "Удалить заказ?"):
            return
        conn = get_connection()
        conn.execute("DELETE FROM orders WHERE id=?", (oid,))
        conn.commit()
        conn.close()
        self._load_orders()

    def _pickup_tab(self):
        frame = ttk.Frame(self.notebook, style="Accent.TFrame")
        self.notebook.add(frame, text="Пункты выдачи")

        pack_header(frame, "Пункты выдачи", bg=ACCENT_BG)

        cols = ("id", "name", "address")
        headings = {"id": "ID", "name": "Название", "address": "Адрес"}
        self.pickup_tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)
        for c in cols:
            self.pickup_tree.heading(c, text=headings[c])
            self.pickup_tree.column(c, width=220)
        self.pickup_tree.column("address", width=440)
        self.pickup_tree.pack(fill="both", expand=True, padx=10, pady=10)

    def _load_pickups(self):
        for i in self.pickup_tree.get_children():
            self.pickup_tree.delete(i)
        conn = get_connection()
        cur = conn.execute("SELECT id, name, address FROM pickup_points ORDER BY id")
        rows = cur.fetchall()
        conn.close()
        for r in rows:
            self.pickup_tree.insert("", "end", values=r)
