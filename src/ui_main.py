import os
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
    configure_ttk_style,
    get_resource_path,
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMPORT_DIR = os.path.join(BASE_DIR, "import")


def _role_allows_products(role: str) -> bool:
    return role in ("client", "manager", "admin")


class MainWindow(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.title("ООО «Обувь»")
        self.geometry("980x640")

        configure_ttk_style()
        self.configure(bg=MAIN_BG)

        # App icon
        try:
            self.iconbitmap(get_resource_path(os.path.join("import", "Icon.ico")))
        except Exception:
            pass


        # Internal screen header
        pack_header(self, "ООО «Обувь»")

        # Main decorative background strip to make the style visible
        header_strip = tk.Frame(self, bg=ACCENT_BG, height=10)
        header_strip.pack(fill="x", padx=0)

        # Logo on main form (no distortion)
        logo_path = get_resource_path(os.path.join("import", "Icon.png"))

        try:
            from PIL import Image, ImageTk  # pillow may not exist; handle gracefully

            img = Image.open(logo_path)
            # Keep aspect ratio; scale to a reasonable width
            target_w = 160
            scale = target_w / float(img.size[0])
            target_h = int(img.size[1] * scale)
            img2 = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
            self._logo_tk = ImageTk.PhotoImage(img2)

            logo_frame = tk.Frame(self, bg=MAIN_BG)
            logo_frame.pack(fill="x", padx=12, pady=(0, 8))
            tk.Label(logo_frame, image=self._logo_tk, bg=MAIN_BG).pack(side="left")
        except Exception:
            # fallback: just show placeholder text
            pass

        # Surround notebook with an outer background (tk widgets honor bg reliably)
        outer = tk.Frame(self, bg=ACCENT_BG)
        outer.pack(expand=True, fill="both", padx=10, pady=(0, 8))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(expand=True, fill="both", padx=8, pady=8)



        self._products_tab()
        self._orders_tab()
        self._pickup_tab()

        self.status_var = tk.StringVar(value=f"Роль: {self.user.get('role')}")
        tk.Label(self, textvariable=self.status_var, anchor="w").pack(side="bottom", fill="x")

        self._load_products()
        self._load_orders()
        self._load_pickups()

    def _products_tab(self):
        frame = ttk.Frame(self.notebook)
        # Additional background for blocks (guideline)
        frame.configure(style="Accent.TFrame")
        self.notebook.add(frame, text="Товары")


        # controls
        ctrl = ttk.Frame(frame)
        ctrl.pack(fill="x", padx=10, pady=10)

        tk.Label(ctrl, text="Поиск:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(ctrl, textvariable=self.search_var, width=28)
        self.search_entry.pack(side="left", padx=(6, 12))

        tk.Label(ctrl, text="Сортировка:").pack(side="left")
        self.sort_var = tk.StringVar(value="name")
        sort_cb = ttk.Combobox(
            ctrl,
            textvariable=self.sort_var,
            width=16,
            values=["name", "price", "quantity"],
            state="readonly",
        )
        sort_cb.pack(side="left", padx=(6, 12))

        tk.Button(ctrl, text="Обновить", command=self._load_products).pack(side="left")

        # tree
        cols = ("id", "name", "price", "quantity", "sku")
        self.products_tree = ttk.Treeview(frame, columns=cols, show="headings", height=18)
        for c in cols:
            self.products_tree.heading(c, text=c)
            self.products_tree.column(c, width=120)
        self.products_tree.column("name", width=340)
        self.products_tree.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        # CRUD for admin
        if self.user.get("role") == "admin":
            crud = ttk.Frame(frame)
            crud.pack(fill="x", padx=10, pady=(0, 10))
            ttk.Button(crud, text="Добавить", command=self._product_add).pack(side="left")
            ttk.Button(crud, text="Изменить", command=self._product_edit_selected).pack(side="left", padx=10)
            ttk.Button(crud, text="Удалить", command=self._product_delete_selected).pack(side="left")

            # inputs
            form = ttk.Frame(frame)
            form.pack(fill="x", padx=10)
            self.p_name = tk.StringVar()
            self.p_sku = tk.StringVar()
            self.p_price = tk.StringVar()
            self.p_qty = tk.StringVar()

            ttk.Label(form, text="Название").grid(row=0, column=0, sticky="w")
            ttk.Entry(form, textvariable=self.p_name, width=28).grid(row=0, column=1, sticky="w", padx=6)
            ttk.Label(form, text="Артикул(sku)").grid(row=0, column=2, sticky="w")
            ttk.Entry(form, textvariable=self.p_sku, width=18).grid(row=0, column=3, sticky="w", padx=6)
            ttk.Label(form, text="Цена").grid(row=0, column=4, sticky="w")
            ttk.Entry(form, textvariable=self.p_price, width=12).grid(row=0, column=5, sticky="w", padx=6)
            ttk.Label(form, text="Количество").grid(row=0, column=6, sticky="w")
            ttk.Entry(form, textvariable=self.p_qty, width=10).grid(row=0, column=7, sticky="w", padx=6)

        else:
            # disable search/sort for client (no filters/sort/search)
            role = self.user.get("role")
            if role == "client":
                self.search_entry.configure(state="disabled")
                sort_cb_state = "disabled"
                sort_cb.configure(state=sort_cb_state)

    def _products_query(self):
        role = self.user.get("role")
        search = self.search_var.get().strip() if role == "manager" else ""
        sort = self.sort_var.get()

        sql = "SELECT id, name, price, quantity, sku FROM products"
        params = []
        if search:
            sql += " WHERE name LIKE ? OR sku LIKE ?"
            params = [f"%{search}%", f"%{search}%"]

        if role == "manager":
            if sort == "name":
                sql += " ORDER BY name COLLATE NOCASE"
            elif sort == "price":
                sql += " ORDER BY price"
            elif sort == "quantity":
                sql += " ORDER BY quantity"
            else:
                sql += " ORDER BY name"
        elif role == "admin":
            if search:
                pass
            if sort == "name":
                sql += " ORDER BY name COLLATE NOCASE"
            elif sort == "price":
                sql += " ORDER BY price"
            elif sort == "quantity":
                sql += " ORDER BY quantity"
            else:
                sql += " ORDER BY name"
        else:
            sql += " ORDER BY id"

        return sql, params

    def _load_products(self):
        for i in self.products_tree.get_children():
            self.products_tree.delete(i)

        sql, params = self._products_query()
        conn = get_connection()
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
        conn.close()

        for r in rows:
            self.products_tree.insert("", "end", values=r)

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
        except Exception:
            messagebox.showerror("Ошибка", "Цена/количество должны быть числами")
            return

        if not name:
            messagebox.showwarning("Ошибка", "Введите название")
            return

        conn = get_connection()
        conn.execute(
            "INSERT INTO products(sku, name, description, price, quantity, image_file) VALUES (?,?,?,?,?,NULL)",
            (sku, name, None, price, qty),
        )
        conn.commit()
        conn.close()
        self._load_products()

    def _product_edit_selected(self):
        pid = self._selected_product_id()
        if not pid:
            messagebox.showwarning("Ошибка", "Выберите товар")
            return
        name = self.p_name.get().strip()
        sku = self.p_sku.get().strip() or None
        try:
            price = float(str(self.p_price.get()).replace(",", "."))
            qty = int(float(self.p_qty.get()))
        except Exception:
            messagebox.showerror("Ошибка", "Цена/количество должны быть числами")
            return

        conn = get_connection()
        conn.execute(
            "UPDATE products SET sku=?, name=?, price=?, quantity=? WHERE id=?",
            (sku, name, price, qty, pid),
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

    # --- orders ---
    def _orders_tab(self):
        frame = ttk.Frame(self.notebook)
        frame.configure(style="Accent.TFrame")
        self.notebook.add(frame, text="Заказы")


        cols = ("id", "user", "status", "pickup")
        self.orders_tree = ttk.Treeview(frame, columns=cols, show="headings", height=22)
        for c in cols:
            self.orders_tree.heading(c, text=c)
            self.orders_tree.column(c, width=180)
        self.orders_tree.column("id", width=60)
        self.orders_tree.pack(fill="both", expand=True, padx=10, pady=10)

        if self.user.get("role") in ("manager", "admin"):
            btns = ttk.Frame(frame)
            btns.pack(fill="x", padx=10, pady=(0, 10))
            ttk.Button(btns, text="Удалить выбранный заказ", command=self._order_delete_selected).pack(side="left")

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

    # --- pickup tab ---
    def _pickup_tab(self):
        frame = ttk.Frame(self.notebook)
        frame.configure(style="Accent.TFrame")
        self.notebook.add(frame, text="Пункты выдачи")


        cols = ("id", "name", "address")
        self.pickup_tree = ttk.Treeview(frame, columns=cols, show="headings", height=22)
        for c in cols:
            self.pickup_tree.heading(c, text=c)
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

