import os
import re
import hashlib
import sqlite3
from typing import Dict, Optional, Tuple, List

import pandas as pd

from .db import DB_PATH, DATA_DIR


import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# В режиме PyInstaller ресурсы из datas попадают во временную папку MEIPASS.
if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    IMPORT_DIR = os.path.join(sys._MEIPASS, "import")
else:
    IMPORT_DIR = os.path.join(BASE_DIR, "import")



def _norm(s: str) -> str:
    s = str(s).strip().lower()
    s = re.sub(r"[^a-zа-я0-9]+", "_", s, flags=re.IGNORECASE)
    s = re.sub(r"_+", "_", s)
    return s.strip("_")


def _hash_password(pw: str) -> str:
    # универсально: sha256(utf-8)
    return hashlib.sha256(str(pw).encode("utf-8")).hexdigest()


def _guess_col(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    # candidates: already normalized
    norm_map: Dict[str, str] = {_norm(c): c for c in df.columns}
    for cand in candidates:
        for nc, orig in norm_map.items():
            if cand == nc or cand in nc or nc in cand:
                return orig
    return None


def _read_xlsx(path: str) -> pd.DataFrame:
    return pd.read_excel(path)


def _maybe_already_imported(conn: sqlite3.Connection) -> bool:
    cur = conn.execute("SELECT COUNT(*) FROM products")
    products_count = cur.fetchone()[0]
    cur = conn.execute("SELECT COUNT(*) FROM users")
    users_count = cur.fetchone()[0]
    return products_count > 0 or users_count > 0


def import_all(conn: sqlite3.Connection) -> Tuple[bool, List[str]]:
    # returns (did_import, messages)
    messages: List[str] = []
    if _maybe_already_imported(conn):
        messages.append("Импорт пропущен: таблицы уже заполнены.")
        return False, messages

    # --- users ---
    users_path = os.path.join(IMPORT_DIR, "user_import.xlsx")
    users = _read_xlsx(users_path)

    login_col = _guess_col(users, ["login", "логин", "username", "email"])
    password_col = _guess_col(users, ["password", "пароль", "pass", "pwd"])
    role_col = _guess_col(users, ["role", "роль", "group", "тип"])

    if not login_col or not password_col:
        raise ValueError(
            "Не удалось распознать колонки users: нужна колонка логина и пароля. "
            f"Колонки в файле user_import.xlsx: {list(users.columns)}"
        )

    if not role_col:
        # fallback: по умолчанию client
        messages.append("Колонка роли не найдена в user_import.xlsx — роль будет='client' для всех.")
        role_col = None

    role_map = {
        "guest": "guest",
        "клиент": "client",
        "client": "client",
        "менеджер": "manager",
        "manager": "manager",
        "админ": "admin",
        "admin": "admin",
        "administrator": "admin",
    }

    inserted_users = 0
    for _, row in users.iterrows():
        login = str(row.get(login_col, "")).strip()
        if not login or login.lower() == "nan":
            continue

        pw_raw = row.get(password_col, "")
        if pw_raw is None or (isinstance(pw_raw, float) and pd.isna(pw_raw)):
            continue

        pw = str(pw_raw)
        # если уже похоже на хеш sha256 (64 hex) — используем как есть
        if re.fullmatch(r"[0-9a-fA-F]{64}", pw):
            pw_hash = pw.lower()
        else:
            pw_hash = _hash_password(pw)

        if role_col:
            r = str(row.get(role_col, "")).strip().lower()
            role = role_map.get(r, "client")
        else:
            role = "client"

        conn.execute(
            "INSERT OR IGNORE INTO users(login, password_hash, role) VALUES (?,?,?)",
            (login, pw_hash, role),
        )
        inserted_users += 1

    messages.append(f"Импортированы пользователи: {inserted_users}")

    # --- pickup_points ---
    pickup_path = os.path.join(IMPORT_DIR, "Пункты выдачи_import.xlsx")
    pickup_points_df = _read_xlsx(pickup_path)

    pickup_name_col = _guess_col(pickup_points_df, ["name", "название", "пункт", "точка"])
    pickup_addr_col = _guess_col(pickup_points_df, ["address", "адрес", "location", "локация"])

    if not pickup_name_col:
        # нет смысла падать — можно без пунктов
        messages.append(
            "Колонка названия пунктов выдачи не распознана — пункты выдачи не импортированы. "
            f"Колонки: {list(pickup_points_df.columns)}"
        )
    else:
        inserted_pp = 0
        for _, row in pickup_points_df.iterrows():
            name = str(row.get(pickup_name_col, "")).strip()
            if not name or name.lower() == "nan":
                continue
            address = ""
            if pickup_addr_col:
                v = row.get(pickup_addr_col, "")
                address = "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v)

            conn.execute(
                "INSERT OR IGNORE INTO pickup_points(name, address) VALUES (?,?)",
                (name, address),
            )
            inserted_pp += 1
        messages.append(f"Импортированы пункты выдачи: {inserted_pp}")

    # --- products ---
    products_path = os.path.join(IMPORT_DIR, "Tovar.xlsx")
    products_df = _read_xlsx(products_path)

    name_col = _guess_col(products_df, ["name", "название", "товар"])
    price_col = _guess_col(products_df, ["price", "цена", "стоимость"])
    qty_col = _guess_col(products_df, ["quantity", "количество", "qty", "остаток", "stock"])
    sku_col = _guess_col(products_df, ["sku", "артикул", "id", "код"])
    desc_col = _guess_col(products_df, ["description", "описание", "comment"])
    discount_col = _guess_col(
        products_df,
        ["discount", "скидка", "действующая_скидка", "действующая"],
    )
    photo_col = _guess_col(
        products_df,
        ["photo", "фото", "image", "картинка", "picture", "изображение"],
    )

    if not name_col or not price_col:
        raise ValueError(
            "Не удалось распознать колонки товаров: нужна колонка названия и цены. "
            f"Колонки в Tovar.xlsx: {list(products_df.columns)}"
        )

    def _to_float(v, default=0.0):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return default
        s = str(v).replace(",", ".")
        try:
            return float(s)
        except Exception:
            return default

    def _to_int(v, default=0):
        if v is None or (isinstance(v, float) and pd.isna(v)):
            return default
        try:
            return int(float(v))
        except Exception:
            return default

    image_dir_files = [
        f
        for f in os.listdir(IMPORT_DIR)
        if re.fullmatch(r"\d+\.(jpg|jpeg|png|JPG|JPEG|PNG)", f, flags=re.IGNORECASE)
    ]
    image_by_num = {}
    for f in image_dir_files:
        image_by_num[int(re.findall(r"(\d+)", f)[0])] = f

    inserted_products = 0
    for _, row in products_df.iterrows():
        nm = row.get(name_col, "")
        nm = "" if nm is None or (isinstance(nm, float) and pd.isna(nm)) else str(nm).strip()
        if not nm:
            continue

        pr = _to_float(row.get(price_col, 0.0), 0.0)
        if pr <= 0:
            # оставим как есть, но можно пропустить
            pass

        qty = _to_int(row.get(qty_col, 0) if qty_col else 0, 0)

        sku = None
        if sku_col:
            sv = row.get(sku_col, None)
            if sv is not None and not (isinstance(sv, float) and pd.isna(sv)):
                sku_str = str(sv).strip()
                if sku_str and sku_str.lower() != "nan":
                    sku = sku_str

        description = None
        if desc_col:
            dv = row.get(desc_col, None)
            if dv is not None and not (isinstance(dv, float) and pd.isna(dv)):
                description = str(dv)

        discount = 0.0
        if discount_col:
            discount = _to_float(row.get(discount_col, 0.0), 0.0)

        image_file = _resolve_product_image(
            row.get(photo_col) if photo_col else None,
            image_by_num,
            sku,
            nm,
        )

        conn.execute(
            """
            INSERT INTO products(sku, name, description, price, quantity, image_file, discount_percent)
            VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(sku) DO UPDATE SET
                name=excluded.name,
                description=excluded.description,
                price=excluded.price,
                quantity=excluded.quantity,
                image_file=excluded.image_file,
                discount_percent=excluded.discount_percent
            """,
            (sku, nm, description, pr, qty, image_file, discount),
        )
        inserted_products += 1

    messages.append(f"Импортированы товары: {inserted_products}")

    # --- orders ---
    orders_path = os.path.join(IMPORT_DIR, "Заказ_import.xlsx")
    orders_df = _read_xlsx(orders_path)

    # We need either order_id+product_id OR order_lines; we'll try a generic mapping.
    order_id_col = _guess_col(orders_df, ["order_id", "заказ", "номер_заказа", "id"])
    user_login_col = _guess_col(orders_df, ["user_login", "login", "логин", "user"])
    pickup_name_col = _guess_col(orders_df, ["pickup", "пункт", "pickup_point", "точка"])
    status_col = _guess_col(orders_df, ["status", "статус"])

    product_name_col = _guess_col(orders_df, ["product", "товар", "product_name", "название_товара"])
    product_id_col = _guess_col(orders_df, ["product_id", "товар_id", "id_товара", "idтовара"])
    order_qty_col = _guess_col(orders_df, ["quantity", "количество", "qty", "шт"])
    unit_price_col = _guess_col(orders_df, ["price", "цена", "unit_price", "стоимость"])

    if not order_id_col or (not product_id_col and not product_name_col):
        messages.append(
            "Внимание: структура Заказ_import.xlsx нестандартная — заказы будут импортированы только частично. "
            f"Колонки: {list(orders_df.columns)}"
        )

    # Preload lookup maps
    cur = conn.execute("SELECT id, login FROM users")
    user_map = {login: uid for uid, login in cur.fetchall()}
    cur = conn.execute("SELECT id, name FROM pickup_points")
    pickup_map = {name: pid for pid, name in cur.fetchall()}
    cur = conn.execute("SELECT id, name FROM products")
    prod_name_map = {name: pr_id for pr_id, name in cur.fetchall()}
    cur = conn.execute("SELECT id, sku FROM products")
    prod_id_map = {str(sku): pr_id for pr_id, sku in cur.fetchall() if sku is not None}

    inserted_orders = 0
    for _, row in orders_df.iterrows():
        oid = row.get(order_id_col) if order_id_col else None
        if oid is None or (isinstance(oid, float) and pd.isna(oid)):
            continue
        oid = int(float(oid))

        user_id = None
        if user_login_col:
            ul = row.get(user_login_col, None)
            if ul is not None and not (isinstance(ul, float) and pd.isna(ul)):
                user_id = user_map.get(str(ul), None)
        if user_id is None:
            # fallback: guest/client first found
            cur2 = conn.execute("SELECT id FROM users LIMIT 1")
            user_id = cur2.fetchone()[0]

        pickup_id = None
        if pickup_name_col:
            pn = row.get(pickup_name_col, None)
            if pn is not None and not (isinstance(pn, float) and pd.isna(pn)):
                pickup_id = pickup_map.get(str(pn), None)

        status = "new"
        if status_col:
            sv = row.get(status_col, None)
            if sv is not None and not (isinstance(sv, float) and pd.isna(sv)):
                status = str(sv)

        # Upsert order
        conn.execute(
            "INSERT INTO orders(id, user_id, pickup_point_id, status) VALUES (?,?,?,?)",
            (oid, user_id, pickup_id, status),
        )

        # product line
        product_id = None
        qty = 1
        unit_price = 0.0

        if product_id_col:
            pv = row.get(product_id_col, None)
            if pv is not None and not (isinstance(pv, float) and pd.isna(pv)):
                # may be numeric id
                product_id = int(float(pv)) if re.fullmatch(r"[-+]?\d+(\.\d+)?", str(pv).strip()) else prod_id_map.get(str(pv), None)

        if product_id is None and product_name_col:
            nm = row.get(product_name_col, None)
            if nm is not None and not (isinstance(nm, float) and pd.isna(nm)):
                product_id = prod_name_map.get(str(nm).strip(), None)

        if order_qty_col:
            qv = row.get(order_qty_col, None)
            if qv is not None and not (isinstance(qv, float) and pd.isna(qv)):
                qty = int(float(qv))

        if unit_price_col:
            uv = row.get(unit_price_col, None)
            if uv is not None and not (isinstance(uv, float) and pd.isna(uv)):
                unit_price = float(str(uv).replace(",", "."))

        if product_id:
            conn.execute(
                "INSERT OR REPLACE INTO order_items(order_id, product_id, quantity, unit_price) VALUES (?,?,?,?)",
                (oid, product_id, qty, unit_price),
            )

        inserted_orders += 1

    conn.commit()
    messages.append(f"Импортированы строки заказов: {inserted_orders}")

    return True, messages


def _resolve_product_image(
    photo_value,
    image_by_num: Dict[int, str],
    sku: Optional[str],
    name: str,
) -> Optional[str]:
    """Получить имя файла фото из колонки Excel или по номеру в папке import."""
    if photo_value is not None and not (isinstance(photo_value, float) and pd.isna(photo_value)):
        raw = str(photo_value).strip()
        if raw and raw.lower() != "nan":
            if not re.search(r"\.(jpg|jpeg|png)$", raw, re.IGNORECASE):
                if re.fullmatch(r"\d+", raw):
                    raw = f"{raw}.jpg"
            for candidate in (raw, raw.lower(), raw.upper()):
                path = os.path.join(IMPORT_DIR, candidate)
                if os.path.isfile(path):
                    return os.path.basename(path)
            m = re.search(r"(\d+)", raw)
            if m:
                found = image_by_num.get(int(m.group(1)))
                if found:
                    return found

    for text in (sku, name):
        if not text:
            continue
        m = re.search(r"(\d+)", str(text))
        if m:
            found = image_by_num.get(int(m.group(1)))
            if found:
                return found
    return None


def sync_product_images(conn: sqlite3.Connection) -> List[str]:
    """Обновить пути к фото из Tovar.xlsx (для уже существующей БД)."""
    messages: List[str] = []
    products_path = os.path.join(IMPORT_DIR, "Tovar.xlsx")
    if not os.path.isfile(products_path):
        return messages

    products_df = _read_xlsx(products_path)
    sku_col = _guess_col(products_df, ["sku", "артикул", "id", "код"])
    photo_col = _guess_col(
        products_df,
        ["photo", "фото", "image", "картинка", "picture", "изображение"],
    )
    if not sku_col or not photo_col:
        return messages

    image_dir_files = [
        f
        for f in os.listdir(IMPORT_DIR)
        if re.fullmatch(r"\d+\.(jpg|jpeg|png|JPG|JPEG|PNG)", f, flags=re.IGNORECASE)
    ]
    image_by_num = {}
    for f in image_dir_files:
        image_by_num[int(re.findall(r"(\d+)", f)[0])] = f

    updated = 0
    for _, row in products_df.iterrows():
        sku = None
        sv = row.get(sku_col, None)
        if sv is not None and not (isinstance(sv, float) and pd.isna(sv)):
            sku_str = str(sv).strip()
            if sku_str and sku_str.lower() != "nan":
                sku = sku_str

        if not sku:
            continue

        image_file = _resolve_product_image(
            row.get(photo_col),
            image_by_num,
            sku,
            "",
        )
        if image_file:
            cur = conn.execute(
                "UPDATE products SET image_file=? WHERE sku=?",
                (image_file, sku),
            )
            if cur.rowcount:
                updated += 1

    conn.commit()
    if updated:
        messages.append(f"Обновлены фото товаров: {updated}")
    return messages


def sync_product_discounts(conn: sqlite3.Connection) -> List[str]:
    """Обновить скидки из Tovar.xlsx (для уже существующей БД)."""
    messages: List[str] = []
    products_path = os.path.join(IMPORT_DIR, "Tovar.xlsx")
    if not os.path.isfile(products_path):
        return messages

    products_df = _read_xlsx(products_path)
    sku_col = _guess_col(products_df, ["sku", "артикул", "id", "код"])
    discount_col = _guess_col(
        products_df,
        ["discount", "скидка", "действующая_скидка", "действующая"],
    )
    if not discount_col:
        return messages

    updated = 0
    for _, row in products_df.iterrows():
        discount = 0.0
        dv = row.get(discount_col, 0.0)
        if dv is not None and not (isinstance(dv, float) and pd.isna(dv)):
            try:
                discount = float(str(dv).replace(",", "."))
            except Exception:
                discount = 0.0

        sku = None
        if sku_col:
            sv = row.get(sku_col, None)
            if sv is not None and not (isinstance(sv, float) and pd.isna(sv)):
                sku_str = str(sv).strip()
                if sku_str and sku_str.lower() != "nan":
                    sku = sku_str

        if sku:
            cur = conn.execute(
                "UPDATE products SET discount_percent=? WHERE sku=?",
                (discount, sku),
            )
            if cur.rowcount:
                updated += 1

    conn.commit()
    if updated:
        messages.append(f"Обновлены скидки товаров: {updated}")
    return messages

