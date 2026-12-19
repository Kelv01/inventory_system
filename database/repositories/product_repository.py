from __future__ import annotations

import sqlite3

from inventory_management.database.connection import DatabaseManager
from inventory_management.models import Product

_ALLOWED_SEARCH_COLUMNS = {
    "name": "name",
    "category": "category",
}

_ALLOWED_SORT_COLUMNS = {
    "product_id": "product_id",
    "name": "name COLLATE NOCASE",
    "category": "category COLLATE NOCASE",
    "price": "price_minor",
    "price_minor": "price_minor",
    "quantity": "quantity",
}


def _row_to_product(row: sqlite3.Row) -> Product:
    return Product(
        product_id=int(row["product_id"]),
        name=str(row["name"]),
        category=str(row["category"]),
        price_minor=int(row["price_minor"]),
        quantity=int(row["quantity"]),
        minimum_stock_level=int(row["minimum_stock_level"]),
    )


def _escape_like_pattern(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class ProductRepository:

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    def create(
        self,
        name: str,
        category: str,
        price_minor: int,
        quantity: int,
        minimum_stock_level: int,
    ) -> Product:
        with self._db.transaction() as conn:
            cursor = conn.execute(
                """
                INSERT INTO products (name, category, price_minor, quantity, minimum_stock_level)
                VALUES (?, ?, ?, ?, ?)
                """,
                (name, category, price_minor, quantity, minimum_stock_level),
            )
            product_id = int(cursor.lastrowid)
            row = conn.execute(
                "SELECT * FROM products WHERE product_id = ?",
                (product_id,),
            ).fetchone()
            return _row_to_product(row)

    def get_by_id(self, product_id: int, conn: sqlite3.Connection | None = None) -> Product | None:
        query = "SELECT * FROM products WHERE product_id = ?"
        if conn is not None:
            row = conn.execute(query, (product_id,)).fetchone()
            return _row_to_product(row) if row is not None else None

        with self._db.connection() as managed_conn:
            row = managed_conn.execute(query, (product_id,)).fetchone()
            return _row_to_product(row) if row is not None else None

    def update(
        self,
        product_id: int,
        name: str,
        category: str,
        price_minor: int,
        quantity: int,
        minimum_stock_level: int,
    ) -> Product | None:
        with self._db.transaction() as conn:
            cursor = conn.execute(
                """
                UPDATE products
                SET name = ?, category = ?, price_minor = ?, quantity = ?, minimum_stock_level = ?
                WHERE product_id = ?
                """,
                (name, category, price_minor, quantity, minimum_stock_level, product_id),
            )
            if cursor.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM products WHERE product_id = ?",
                (product_id,),
            ).fetchone()
            return _row_to_product(row) if row is not None else None

    def delete(self, product_id: int, conn: sqlite3.Connection | None = None) -> bool:
        query = "DELETE FROM products WHERE product_id = ?"
        if conn is not None:
            cursor = conn.execute(query, (product_id,))
            return cursor.rowcount > 0

        with self._db.transaction() as managed_conn:
            cursor = managed_conn.execute(query, (product_id,))
            return cursor.rowcount > 0

    def list_products(
        self,
        *,
        search_text: str = "",
        search_field: str = "name",
        sort_by: str = "name",
        descending: bool = False,
    ) -> list[Product]:
        sort_expr = _ALLOWED_SORT_COLUMNS.get(sort_by)
        if sort_expr is None:
            raise ValueError(f"Unsupported sort column: {sort_by}")

        direction = "DESC" if descending else "ASC"
        params: list[object] = []
        where_clause = ""

        cleaned_search = search_text.strip()
        if cleaned_search:
            escaped = f"%{_escape_like_pattern(cleaned_search)}%"
            if search_field == "all":
                where_clause = (
                    "WHERE (name LIKE ? ESCAPE '\\' COLLATE NOCASE "
                    "OR category LIKE ? ESCAPE '\\' COLLATE NOCASE)"
                )
                params.extend([escaped, escaped])
            else:
                column = _ALLOWED_SEARCH_COLUMNS.get(search_field)
                if column is None:
                    raise ValueError(f"Unsupported search field: {search_field}")
                where_clause = f"WHERE {column} LIKE ? ESCAPE '\\' COLLATE NOCASE"
                params.append(escaped)

        sql = (
            f"SELECT * FROM products {where_clause} "
            f"ORDER BY {sort_expr} {direction}, name COLLATE NOCASE ASC, product_id ASC"
        )
        with self._db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [_row_to_product(row) for row in rows]

    def list_all(self) -> list[Product]:
        return self.list_products(sort_by="name", descending=False)

    def list_categories(self) -> list[str]:
        with self._db.connection() as conn:
            rows = conn.execute(
                "SELECT DISTINCT category FROM products ORDER BY category COLLATE NOCASE ASC"
            ).fetchall()
            return [str(row["category"]) for row in rows]

    def list_low_stock(self) -> list[Product]:
        with self._db.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM products
                WHERE quantity <= minimum_stock_level
                ORDER BY quantity ASC, name COLLATE NOCASE ASC
                """
            ).fetchall()
            return [_row_to_product(row) for row in rows]

    def decrement_stock(
        self,
        conn: sqlite3.Connection,
        product_id: int,
        sold_quantity: int,
    ) -> bool:
        cursor = conn.execute(
            """
            UPDATE products
            SET quantity = quantity - ?
            WHERE product_id = ? AND quantity >= ?
            """,
            (sold_quantity, product_id, sold_quantity),
        )
        return cursor.rowcount == 1
