from __future__ import annotations

import sqlite3
import unittest
from unittest.mock import patch

from inventory_management.formatting import format_currency
from inventory_management.models import DatabaseError, SaleItemRequest, ValidationError
from inventory_management.tests.test_helpers import (
    build_app_container,
    create_temp_app,
    get_product_by_name,
)


class TestInventoryAndPersistence(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir, self.app = create_temp_app(seed=True)
        self.products = self.app.product_service
        self.sales = self.app.sales_service
        self.inventory = self.app.inventory_service

    def tearDown(self) -> None:
        self._tmpdir.cleanup()


    def test_i01_i02_i03_low_stock_threshold_boundaries(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        hoodie = get_product_by_name(self.app, "Hoodie")
        self.assertFalse(jeans.is_low_stock)
        self.assertTrue(hoodie.is_low_stock)

        self.products.update_product(
            jeans.product_id,
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="2",
            minimum_stock_level="3",
        )
        low_names = {p.name for p in self.inventory.get_low_stock_products()}
        self.assertEqual(low_names, {"Hoodie", "Jeans"})

    def test_i04_sale_reduces_stock_to_minimum_triggers_low_stock(self) -> None:
        tshirt = get_product_by_name(self.app, "T-shirt")
        record = self.sales.record_sale([SaleItemRequest(tshirt.product_id, 3)])
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 2)
        self.assertEqual([p.name for p in record.low_stock_products], ["T-shirt"])

    def test_i05_sale_reduces_stock_below_minimum_triggers_low_stock(self) -> None:
        tshirt = get_product_by_name(self.app, "T-shirt")
        record = self.sales.record_sale([SaleItemRequest(tshirt.product_id, 4)])
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 1)
        self.assertEqual([p.name for p in record.low_stock_products], ["T-shirt"])


    def test_i06_sample_data_inventory_value(self) -> None:
        value_minor = self.inventory.calculate_inventory_value_minor()
        self.assertEqual(value_minor, 2700000)
        self.assertEqual(format_currency(value_minor), "$27,000")

    def test_i07_sale_reduces_inventory_value_correctly(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        self.sales.record_sale([SaleItemRequest(jeans.product_id, 2)])
        self.assertEqual(self.inventory.calculate_inventory_value_minor(), 2300000)

    def test_i08_price_update_recalculates_inventory_value(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        self.products.update_product(
            jeans.product_id,
            name="Jeans",
            category="Trousers",
            price="2500",
            quantity="10",
            minimum_stock_level="3",
        )
        self.assertEqual(self.inventory.calculate_inventory_value_minor(), 3200000)

    def test_i09_zero_quantities_yield_zero_inventory_value(self) -> None:
        for p in self.products.list_products():
            self.products.update_product(
                p.product_id,
                name=p.name,
                category=p.category,
                price=str(p.price_minor // 100),
                quantity="0",
                minimum_stock_level=str(p.minimum_stock_level),
            )
        self.assertEqual(self.inventory.calculate_inventory_value_minor(), 0)


    def test_v01_v02_clear_error_messages(self) -> None:
        with self.assertRaisesRegex(ValidationError, "Product name"):
            self.products.add_product(
                name="", category="Tops", price="100", quantity="1", minimum_stock_level="1"
            )
        with self.assertRaisesRegex(ValidationError, "Price"):
            self.products.add_product(
                name="Cap", category="Accessories", price="abc", quantity="1", minimum_stock_level="1"
            )

    def test_v03_database_error_wrapped_cleanly(self) -> None:
        with patch.object(
            self.app.product_repo, "create", side_effect=sqlite3.OperationalError("locked")
        ):
            with self.assertRaises(DatabaseError) as ctx:
                self.products.add_product(
                    name="Cap",
                    category="Accessories",
                    price="500",
                    quantity="5",
                    minimum_stock_level="2",
                )
        self.assertNotIn("sqlite", str(ctx.exception).lower())


    def test_d01_d02_d03_d04_persistence_across_multiple_restarts(self) -> None:
        cap = self.products.add_product(
            name="Cap", category="Accessories", price="700", quantity="12", minimum_stock_level="4"
        )
        app1 = build_app_container(self.app.db_path)
        reloaded_cap = app1.product_service.get_product(cap.product_id)
        self.assertEqual(reloaded_cap.name, "Cap")

        app1.product_service.update_product(
            cap.product_id,
            name="Cap",
            category="Accessories",
            price="750",
            quantity="12",
            minimum_stock_level="4",
        )
        app1.sales_service.record_sale([SaleItemRequest(cap.product_id, 2)])

        app2 = build_app_container(self.app.db_path)
        cap_after = app2.product_service.get_product(cap.product_id)
        self.assertEqual(cap_after.price_minor, 75000)
        self.assertEqual(cap_after.quantity, 10)
        self.assertEqual(len(app2.sales_service.list_sales()), 1)

        app3 = build_app_container(self.app.db_path)
        self.assertEqual(len(app3.product_service.list_products()), 4)
        self.assertEqual(len(app3.sales_service.list_sales()), 1)


if __name__ == "__main__":
    unittest.main()
