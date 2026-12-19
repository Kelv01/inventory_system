from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from inventory_management.models import DatabaseError

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "inventory.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class DatabaseManager:

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)

    def connect(self) -> sqlite3.Connection:
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(
                str(self.db_path),
                isolation_level=None,
            )
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            return conn
        except sqlite3.Error as exc:
            raise DatabaseError("Unable to open the local inventory database.") from exc

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self, existing_conn: sqlite3.Connection | None = None) -> Iterator[sqlite3.Connection]:
        if existing_conn is not None:
            conn = existing_conn
            owns_conn = False
        else:
            conn = self.connect()
            owns_conn = True

        try:
            conn.execute("BEGIN IMMEDIATE;")
            yield conn
            conn.execute("COMMIT;")
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK;")
            raise
        finally:
            if owns_conn:
                conn.close()

    def initialize(self) -> None:
        try:
            schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
            with self.connection() as conn:
                conn.execute("PRAGMA foreign_keys = ON;")
                conn.executescript(schema_sql)
                conn.execute("PRAGMA foreign_keys = ON;")
        except (OSError, sqlite3.Error) as exc:
            raise DatabaseError("Failed to initialize the local database schema.") from exc
