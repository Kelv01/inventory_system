from __future__ import annotations

from inventory_management.services.product_service import ProductService

SAMPLE_PRODUCTS = (
    {
        "name": "Jeans",
        "category": "Trousers",
        "price": "2000",
        "quantity": 10,
        "minimum_stock_level": 3,
    },
    {
        "name": "T-shirt",
        "category": "Tops",
        "price": "800",
        "quantity": 5,
        "minimum_stock_level": 2,
    },
    {
        "name": "Hoodie",
        "category": "Tops",
        "price": "1500",
        "quantity": 2,
        "minimum_stock_level": 2,
    },
)


def seed_if_empty(product_service: ProductService) -> bool:
    if product_service.list_products():
        return False
    for item in SAMPLE_PRODUCTS:
        product_service.add_product(**item)
    return True
