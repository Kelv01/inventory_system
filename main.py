from __future__ import annotations

import argparse
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from inventory_management.database.connection import DEFAULT_DB_PATH, DatabaseManager
from inventory_management.database.repositories.product_repository import ProductRepository
from inventory_management.database.repositories.sale_item_repository import SaleItemRepository
from inventory_management.database.repositories.sale_repository import SaleRepository
from inventory_management.models import DatabaseError
from inventory_management.seed import seed_if_empty
from inventory_management.services.inventory_service import InventoryService
from inventory_management.services.product_service import ProductService
from inventory_management.services.sales_service import SalesService
from inventory_management.ui.app import InventoryApp


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inventory Manager — standalone clothing inventory desktop application."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to the SQLite database file (default: inventory_management/inventory.db).",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Populate sample products from test.md if the database has no products yet.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    db = DatabaseManager(args.db)
    try:
        db.initialize()
    except DatabaseError as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Database Startup Error", str(exc))
        root.destroy()
        return 1

    product_repo = ProductRepository(db)
    sale_repo = SaleRepository(db)
    sale_item_repo = SaleItemRepository(db)

    product_service = ProductService(db, product_repo, sale_item_repo)
    sales_service = SalesService(db, product_repo, sale_repo, sale_item_repo)
    inventory_service = InventoryService(product_repo, sale_repo)

    if args.seed:
        seed_if_empty(product_service)

    root = tk.Tk()
    app = InventoryApp(
        root,
        product_service=product_service,
        sales_service=sales_service,
        inventory_service=inventory_service,
    )
    root.mainloop()
    del app
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
