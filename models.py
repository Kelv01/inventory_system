from __future__ import annotations

from dataclasses import dataclass


class AppError(Exception):
    pass


class ValidationError(AppError):

    def __init__(self, message: str, field: str | None = None) -> None:
        super().__init__(message)
        self.field = field


class NotFoundError(AppError):
    pass


class InsufficientStockError(AppError):
    pass


class ProductInUseError(AppError):
    pass


class DatabaseError(AppError):
    pass


@dataclass(frozen=True, slots=True)
class Product:

    product_id: int
    name: str
    category: str
    price_minor: int
    quantity: int
    minimum_stock_level: int

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.minimum_stock_level

    @property
    def stock_status_label(self) -> str:
        return "LOW STOCK" if self.is_low_stock else "In Stock"

    @property
    def value_minor(self) -> int:
        return self.price_minor * self.quantity


@dataclass(frozen=True, slots=True)
class SaleItemRequest:

    product_id: int
    quantity: int


@dataclass(frozen=True, slots=True)
class PendingSaleItem:

    product_id: int
    product_name: str
    quantity: int
    unit_price_minor: int

    @property
    def line_total_minor(self) -> int:
        return self.unit_price_minor * self.quantity


@dataclass(frozen=True, slots=True)
class Sale:

    sale_id: int
    sale_date: str
    total_minor: int
    item_count: int = 0


@dataclass(frozen=True, slots=True)
class SaleItem:

    sale_item_id: int
    sale_id: int
    product_id: int
    product_name: str
    quantity: int
    unit_price_minor: int
    line_total_minor: int


@dataclass(frozen=True, slots=True)
class SaleRecord:

    sale: Sale
    items: list[SaleItem]
    low_stock_products: list[Product]


@dataclass(frozen=True, slots=True)
class InventorySummary:

    total_products: int
    total_sales: int
    inventory_value_minor: int
    low_stock_products: list[Product]
