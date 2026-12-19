from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

from inventory_management.database.connection import DatabaseManager
from inventory_management.database.repositories.product_repository import ProductRepository
from inventory_management.database.repositories.sale_item_repository import SaleItemRepository
from inventory_management.database.repositories.sale_repository import SaleRepository
from inventory_management.models import Product
from inventory_management.seed import seed_if_empty
from inventory_management.services.inventory_service import InventoryService
from inventory_management.services.product_service import ProductService
from inventory_management.services.sales_service import SalesService


@dataclass
class AppContainer:

    db_path: Path
    db: DatabaseManager
    product_repo: ProductRepository
    sale_repo: SaleRepository
    sale_item_repo: SaleItemRepository
    product_service: ProductService
    sales_service: SalesService
    inventory_service: InventoryService


def build_app_container(db_path: Path) -> AppContainer:
    db = DatabaseManager(db_path)
    db.initialize()
    product_repo = ProductRepository(db)
    sale_repo = SaleRepository(db)
    sale_item_repo = SaleItemRepository(db)
    product_service = ProductService(db, product_repo, sale_item_repo)
    sales_service = SalesService(db, product_repo, sale_repo, sale_item_repo)
    inventory_service = InventoryService(product_repo, sale_repo)
    return AppContainer(
        db_path=db_path,
        db=db,
        product_repo=product_repo,
        sale_repo=sale_repo,
        sale_item_repo=sale_item_repo,
        product_service=product_service,
        sales_service=sales_service,
        inventory_service=inventory_service,
    )


def create_temp_app(seed: bool = False) -> tuple[tempfile.TemporaryDirectory[str], AppContainer]:
    tmpdir = tempfile.TemporaryDirectory()
    db_path = Path(tmpdir.name) / "test_inventory.db"
    app = build_app_container(db_path)
    if seed:
        seed_if_empty(app.product_service)
    return tmpdir, app


def get_product_by_name(app: AppContainer, name: str) -> Product:
    matches = [p for p in app.product_service.list_products() if p.name == name]
    assert len(matches) == 1, f"Expected 1 product named {name!r}, found {len(matches)}"
    return matches[0]
