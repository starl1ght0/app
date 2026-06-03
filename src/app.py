import os
import tkinter as tk

from src.db import db_conn
from src.importer import import_all, sync_product_discounts, sync_product_images
from src.ui_login import LoginWindow
from src.ui_main import MainWindow



def main():
    # Ensure data imported before UI
    with db_conn() as conn:
        try:
            did_import, messages = import_all(conn)
            messages.extend(sync_product_discounts(conn))
            messages.extend(sync_product_images(conn))
            if messages:
                for m in messages:
                    print(m)
        except Exception as e:
            print("[ОШИБКА импорта]", e)
            # Still allow app to start (may have empty DB)

    def on_success(user):
        # open main window
        app = MainWindow(user)
        app.mainloop()

    root = LoginWindow(on_success=on_success)
    try:
        root.mainloop()
    except Exception:
        # Prevent startup-time UI callback crashes from breaking app launch
        pass



if __name__ == "__main__":
    main()

