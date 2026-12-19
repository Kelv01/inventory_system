from __future__ import annotations

import sqlite3

from inventory_management.database.connection import DatabaseManager
from inventory_management.models import Sale


def _row_to_sale(row: sqlite3.Row) -> Sale:
    return Sale(
        sale_id=int(row["sale_id"]),
        sale_date=str(row["sale_date"]),
        total_minor=int(row["total_minor"]),
        item_count=int(row["item_count"]),
    )


class SaleRepository:

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def insert(self, conn: sqlite3.Connection, sale_date: str, total_minor: int) -> int:
        cursor = conn.execute(
            "INSERT INTO sales (sale_date, total_minor) VALUES (?, ?)",
            (sale_date, total_minor),
        )
        return int(cursor.lastrowid)

    def get_by_id(self, sale_id: int, conn: sqlite3.Connection | None = None) -> Sale | None:
        sql = """
            SELECT s.sale_id, s.sale_date, s.total_minor, COUNT(si.sale_item_id) AS item_count
            FROM sales s
            LEFT JOIN sale_items si ON si.sale_id = s.sale_id
            WHERE s.sale_id = ?
            GROUP BY s.sale_id
        """
        if conn is not None:
            row = conn.execute(sql, (sale_id,)).fetchone()
            return _row_to_sale(row) if row is not None else None

        with self._db.connection() as managed_conn:
            row = managed_conn.execute(sql, (sale_id,)).fetchone()
            return _row_to_sale(row) if row is not None else None

    def list_sales(self, *, limit: int | None = None) -> list[Sale]:
        sql = """
            SELECT s.sale_id, s.sale_date, s.total_minor, COUNT(si.sale_item_id) AS item_count
            FROM sales s
            LEFT JOIN sale_items si ON si.sale_id = s.sale_id
            GROUP BY s.sale_id
            ORDER BY s.sale_id DESC
        """
        params: tuple[object, ...] = ()
        if limit is not None:
            sql += " LIMIT ?"
            params = (int(limit),)

        with self._db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [_row_to_sale(row) for row in rows]

    def count_sales(self) -> int:
        with self._db.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM sales").fetchone()
            return int(row["cnt"]) if row is not None else 0
