from __future__ import annotations

import sqlite3
from collections.abc import Callable, Sequence
from datetime import datetime

from inventory_management.database.connection import DatabaseManager
from inventory_management.database.repositories.product_repository import ProductRepository
from inventory_management.database.repositories.sale_item_repository import SaleItemRepository
from inventory_management.database.repositories.sale_repository import SaleRepository
from inventory_management.formatting import parse_whole_number
from inventory_management.models import (
    DatabaseError,
    InsufficientStockError,
    NotFoundError,
    PendingSaleItem,
    Product,
    Sale,
    SaleItem,
    SaleItemRequest,
    SaleRecord,
    ValidationError,
)


def _default_now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class SalesService:

    def __init__(
        self,
        db: DatabaseManager,
        product_repo: ProductRepository,
        sale_repo: SaleRepository,
        sale_item_repo: SaleItemRepository,
    ) -> None:
        self._db = db
        self._products = product_repo
        self._sales = sale_repo
        self._sale_items = sale_item_repo

    def add_or_merge_pending_item(
        self,
        pending_items: Sequence[PendingSaleItem],
        product_id: int,
        raw_quantity: str | int,
    ) -> list[PendingSaleItem]:
        qty = parse_whole_number(
            raw_quantity,
            "Sale quantity",
            allow_zero=False,
            field_key="quantity",
        )
        try:
            product = self._products.get_by_id(int(product_id))
        except sqlite3.Error as exc:
            raise DatabaseError("Could not read product stock from the database.") from exc

        if product is None:
            raise NotFoundError("The selected product no longer exists.")

        updated_items: list[PendingSaleItem] = []
        merged = False
        for item in pending_items:
            if item.product_id == product.product_id:
                new_qty = item.quantity + qty
                if new_qty > product.quantity:
                    raise InsufficientStockError(
                        f"Insufficient stock for '{product.name}'. "
                        f"Requested total: {new_qty}, available: {product.quantity}."
                    )
                updated_items.append(
                    PendingSaleItem(
                        product_id=product.product_id,
                        product_name=product.name,
                        quantity=new_qty,
                        unit_price_minor=product.price_minor,
                    )
                )
                merged = True
            else:
                updated_items.append(item)

        if not merged:
            if qty > product.quantity:
                raise InsufficientStockError(
                    f"Insufficient stock for '{product.name}'. "
                    f"Requested: {qty}, available: {product.quantity}."
                )
            updated_items.append(
                PendingSaleItem(
                    product_id=product.product_id,
                    product_name=product.name,
                    quantity=qty,
                    unit_price_minor=product.price_minor,
                )
            )

        return updated_items

    def set_pending_item_quantity(
        self,
        pending_items: Sequence[PendingSaleItem],
        product_id: int,
        raw_quantity: str | int,
    ) -> list[PendingSaleItem]:
        qty = parse_whole_number(
            raw_quantity,
            "Sale quantity",
            allow_zero=False,
            field_key="quantity",
        )
        try:
            product = self._products.get_by_id(int(product_id))
        except sqlite3.Error as exc:
            raise DatabaseError("Could not read product stock from the database.") from exc

        if product is None:
            raise NotFoundError("The selected product no longer exists.")

        if qty > product.quantity:
            raise InsufficientStockError(
                f"Insufficient stock for '{product.name}'. "
                f"Requested: {qty}, available: {product.quantity}."
            )

        updated: list[PendingSaleItem] = []
        found = False
        for item in pending_items:
            if item.product_id == product.product_id:
                updated.append(
                    PendingSaleItem(
                        product_id=product.product_id,
                        product_name=product.name,
                        quantity=qty,
                        unit_price_minor=product.price_minor,
                    )
                )
                found = True
            else:
                updated.append(item)

        if not found:
            raise NotFoundError("The selected item is not in the pending sale.")
        return updated

    @staticmethod
    def calculate_pending_total_minor(pending_items: Sequence[PendingSaleItem]) -> int:
        return sum(item.line_total_minor for item in pending_items)

    def record_sale(
        self,
        requests: Sequence[SaleItemRequest],
        *,
        sale_date: str | None = None,
        after_item_insert_hook: Callable[[int, int], None] | None = None,
    ) -> SaleRecord:
        if not requests:
            raise ValidationError("A sale must contain at least one product.")

        merged_quantities: dict[int, int] = {}
        for req in requests:
            qty = parse_whole_number(
                req.quantity,
                "Sale quantity",
                allow_zero=False,
                field_key="quantity",
            )
            pid = int(req.product_id)
            merged_quantities[pid] = merged_quantities.get(pid, 0) + qty

        timestamp = sale_date or _default_now_iso()

        try:
            with self._db.transaction() as conn:
                resolved_lines: list[tuple[Product, int, int]] = []
                shortages: list[str] = []

                for pid, qty in merged_quantities.items():
                    product = self._products.get_by_id(pid, conn=conn)
                    if product is None:
                        raise NotFoundError(f"Product ID {pid} was not found in inventory.")
                    if qty > product.quantity:
                        shortages.append(
                            f"'{product.name}' (requested {qty}, available {product.quantity})"
                        )
                    else:
                        line_total_minor = product.price_minor * qty
                        resolved_lines.append((product, qty, line_total_minor))

                if shortages:
                    joined = "; ".join(shortages)
                    raise InsufficientStockError(
                        f"Sale rejected due to insufficient stock: {joined}. "
                        "No stock quantities were changed."
                    )

                total_minor = sum(line_total for _, _, line_total in resolved_lines)
                sale_id = self._sales.insert(conn, timestamp, total_minor)

                for index, (product, qty, line_total_minor) in enumerate(resolved_lines):
                    self._sale_items.insert(
                        conn,
                        sale_id=sale_id,
                        product_id=product.product_id,
                        quantity=qty,
                        unit_price_minor=product.price_minor,
                        line_total_minor=line_total_minor,
                    )
                    if after_item_insert_hook is not None:
                        after_item_insert_hook(sale_id, index)

                    reduced = self._products.decrement_stock(conn, product.product_id, qty)
                    if not reduced:
                        raise InsufficientStockError(
                            f"Insufficient stock for '{product.name}'. No changes were saved."
                        )

                saved_sale = self._sales.get_by_id(sale_id, conn=conn)
                saved_items = self._sale_items.list_by_sale(sale_id, conn=conn)

                low_stock_after: list[Product] = []
                for product, _, _ in resolved_lines:
                    refreshed = self._products.get_by_id(product.product_id, conn=conn)
                    if refreshed is not None and refreshed.is_low_stock:
                        low_stock_after.append(refreshed)

                assert saved_sale is not None
                return SaleRecord(
                    sale=saved_sale,
                    items=saved_items,
                    low_stock_products=low_stock_after,
                )
        except (ValidationError, NotFoundError, InsufficientStockError):
            raise
        except sqlite3.Error as exc:
            raise DatabaseError(
                "A database error occurred while recording the sale. "
                "All changes were rolled back."
            ) from exc

    def list_sales(self, *, limit: int | None = None) -> list[Sale]:
        try:
            return self._sales.list_sales(limit=limit)
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load sales history.") from exc

    def get_sale_items(self, sale_id: int) -> list[SaleItem]:
        try:
            return self._sale_items.list_by_sale(int(sale_id))
        except sqlite3.Error as exc:
            raise DatabaseError("Could not load sale line items.") from exc
