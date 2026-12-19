from __future__ import annotations

import sqlite3

from inventory_management.database.connection import DatabaseManager
from inventory_management.database.repositories.product_repository import ProductRepository
from inventory_management.database.repositories.sale_item_repository import SaleItemRepository
from inventory_management.formatting import (
    parse_price_to_minor,
    parse_whole_number,
    require_non_empty_text,
)
from inventory_management.models import (
    DatabaseError,
    NotFoundError,
    Product,
    ProductInUseError,
    ValidationError,
)


class ProductService:

    def __init__(
        self,
        db: DatabaseManager,
        product_repo: ProductRepository,
        sale_item_repo: SaleItemRepository,
    ) -> None:
        self._db = db
        self._products = product_repo
        self._sale_items = sale_item_repo

    @staticmethod
    def _validate_fields(
        name: str,
        category: str,
        price: str | int,
        quantity: str | int,
        minimum_stock_level: str | int,
    ) -> tuple[str, str, int, int, int]:
        clean_name = require_non_empty_text(name, "Product name", field_key="name")
        clean_category = require_non_empty_text(category, "Category", field_key="category")
        price_minor = parse_price_to_minor(price, field_label="Price")
        qty = parse_whole_number(quantity, "Quantity", allow_zero=True, field_key="quantity")
        min_stock = parse_whole_number(
            minimum_stock_level,
            "Minimum stock level",
            allow_zero=True,
            field_key="minimum_stock_level",
        )
        return clean_name, clean_category, price_minor, qty, min_stock

    def add_product(
        self,
        *,
        name: str,
        category: str,
        price: str | int,
        quantity: str | int,
        minimum_stock_level: str | int,
    ) -> Product:
        clean_name, clean_category, price_minor, qty, min_stock = self._validate_fields(
            name, category, price, quantity, minimum_stock_level
        )
        try:
            return self._products.create(clean_name, clean_category, price_minor, qty, min_stock)
        except sqlite3.Error as exc:
            raise DatabaseError("Could not save the new product to the database.") from exc

    def update_product(
        self,
        product_id: int,
        *,
        name: str,
        category: str,
        price: str | int,
        quantity: str | int,
        minimum_stock_level: str | int,
    ) -> Product:
        clean_name, clean_category, price_minor, qty, min_stock = self._validate_fields(
            name, category, price, quantity, minimum_stock_level
        )
        try:
            updated = self._products.update(
                int(product_id),
                clean_name,
                clean_category,
                price_minor,
                qty,
                min_stock,
            )
        except sqlite3.Error as exc:
            raise DatabaseError("Could not update the product in the database.") from exc

        if updated is None:
            raise NotFoundError("The selected product no longer exists.")
        return updated

    def delete_product(self, product_id: int) -> None:
        pid = int(product_id)
        try:
            with self._db.transaction() as conn:
                product = self._products.get_by_id(pid, conn=conn)
                if product is None:
                    raise NotFoundError("The selected product no longer exists.")
                if self._sale_items.is_product_referenced(pid, conn=conn):
                    raise ProductInUseError(
                        f"Cannot delete '{product.name}' because it appears in past sales. "
                        "Keep it in inventory to preserve sales history."
                    )
                self._products.delete(pid, conn=conn)
        except (NotFoundError, ProductInUseError):
            raise
        except sqlite3.IntegrityError as exc:
            raise ProductInUseError(
                "Cannot delete this product because it is referenced by existing sales."
            ) from exc
        except sqlite3.Error as exc:
            raise DatabaseError("Could not delete the product from the database.") from exc

    def get_product(self, product_id: int) -> Product:
        try:
            product = self._products.get_by_id(int(product_id))
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load the selected product.") from exc
        if product is None:
            raise NotFoundError("The selected product no longer exists.")
        return product

    def list_products(
        self,
        *,
        search_text: str = "",
        search_field: str = "name",
        sort_by: str = "name",
        descending: bool = False,
    ) -> list[Product]:
        if search_field not in {"name", "category", "all"}:
            raise ValidationError("Search field must be 'name' or 'category'.")
        if sort_by not in {"product_id", "name", "category", "price", "price_minor", "quantity"}:
            raise ValidationError("Sort field must be 'price' or 'quantity'.")
        try:
            return self._products.list_products(
                search_text=search_text,
                search_field=search_field,
                sort_by=sort_by,
                descending=descending,
            )
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load products from the database.") from exc

    def list_categories(self) -> list[str]:
        try:
            return self._products.list_categories()
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load product categories.") from exc
