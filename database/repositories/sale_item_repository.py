from __future__ import annotations

import sqlite3

from inventory_management.database.connection import DatabaseManager
from inventory_management.models import SaleItem


def _row_to_sale_item(row: sqlite3.Row) -> SaleItem:
    return SaleItem(
        sale_item_id=int(row["sale_item_id"]),
        sale_id=int(row["sale_id"]),
        product_id=int(row["product_id"]),
        product_name=str(row["product_name"]),
        quantity=int(row["quantity"]),
        unit_price_minor=int(row["unit_price_minor"]),
        line_total_minor=int(row["line_total_minor"]),
    )


class SaleItemRepository:

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def insert(
        self,
        conn: sqlite3.Connection,
        *,
        sale_id: int,
        product_id: int,
        quantity: int,
        unit_price_minor: int,
        line_total_minor: int,
    ) -> int:
        cursor = conn.execute(
            """
            INSERT INTO sale_items (
                sale_id, product_id, quantity, unit_price_minor, line_total_minor
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (sale_id, product_id, quantity, unit_price_minor, line_total_minor),
        )
        return int(cursor.lastrowid)

    def list_by_sale(self, sale_id: int, conn: sqlite3.Connection | None = None) -> list[SaleItem]:
        sql = """
            SELECT
                si.sale_item_id,
                si.sale_id,
                si.product_id,
                p.name AS product_name,
                si.quantity,
                si.unit_price_minor,
                si.line_total_minor
            FROM sale_items si
            INNER JOIN products p ON p.product_id = si.product_id
            WHERE si.sale_id = ?
            ORDER BY si.sale_item_id ASC
        """
        if conn is not None:
            rows = conn.execute(sql, (sale_id,)).fetchall()
            return [_row_to_sale_item(row) for row in rows]

        with self._db.connection() as managed_conn:
            rows = managed_conn.execute(sql, (sale_id,)).fetchall()
            return [_row_to_sale_item(row) for row in rows]

    def is_product_referenced(self, product_id: int, conn: sqlite3.Connection | None = None) -> bool:
        sql = "SELECT 1 FROM sale_items WHERE product_id = ? LIMIT 1"
        if conn is not None:
            return conn.execute(sql, (product_id,)).fetchone() is not None

        with self._db.connection() as managed_conn:
            return managed_conn.execute(sql, (product_id,)).fetchone() is not None
