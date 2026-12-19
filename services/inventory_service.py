from __future__ import annotations

import sqlite3

from inventory_management.database.repositories.product_repository import ProductRepository
from inventory_management.database.repositories.sale_repository import SaleRepository
from inventory_management.models import DatabaseError, InventorySummary, Product


class InventoryService:

    def __init__(self, product_repo: ProductRepository, sale_repo: SaleRepository) -> None:
        self._products = product_repo
        self._sales = sale_repo

    def calculate_inventory_value_minor(self) -> int:
        try:
            products = self._products.list_all()
        except sqlite3.Error as exc:
            raise DatabaseError("Could not calculate inventory value.") from exc
        return sum(product.price_minor * product.quantity for product in products)

    def get_low_stock_products(self) -> list[Product]:
        try:
            return self._products.list_low_stock()
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load low-stock products.") from exc

    def get_summary(self) -> InventorySummary:
        try:
            products = self._products.list_all()
            total_sales = self._sales.count_sales()
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load inventory summary.") from exc

        inventory_value_minor = sum(p.price_minor * p.quantity for p in products)
        low_stock = sorted(
            (p for p in products if p.is_low_stock),
            key=lambda p: (p.quantity, p.name.lower()),
        )
        return InventorySummary(
            total_products=len(products),
            total_sales=total_sales,
            inventory_value_minor=inventory_value_minor,
            low_stock_products=low_stock,
        )
