from __future__ import annotations

import sqlite3
import unittest

from inventory_management.models import (
    DatabaseError,
    InsufficientStockError,
    PendingSaleItem,
    SaleItemRequest,
    ValidationError,
)
from inventory_management.tests.test_helpers import (
    build_app_container,
    create_temp_app,
    get_product_by_name,
)


class TestSales(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir, self.app = create_temp_app(seed=True)
        self.products = self.app.product_service
        self.sales = self.app.sales_service

    def tearDown(self) -> None:
        self._tmpdir.cleanup()


    def test_s01_s02_single_sale_reduces_stock_and_stores_details(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        record = self.sales.record_sale(
            [SaleItemRequest(jeans.product_id, 2)],
            sale_date="2026-12-19 10:30:00",
        )
        self.assertEqual(record.sale.sale_date, "2026-12-19 10:30:00")
        self.assertEqual(record.sale.total_minor, 400000)
        self.assertEqual(record.sale.item_count, 1)
        self.assertEqual(len(record.items), 1)
        item = record.items[0]
        self.assertEqual(item.product_name, "Jeans")
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.unit_price_minor, 200000)
        self.assertEqual(item.line_total_minor, 400000)
        self.assertEqual(self.products.get_product(jeans.product_id).quantity, 8)

    def test_s03_sale_and_reduced_stock_persist_after_reopen(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        self.sales.record_sale([SaleItemRequest(jeans.product_id, 2)])

        reopened = build_app_container(self.app.db_path)
        self.assertEqual(reopened.product_service.get_product(jeans.product_id).quantity, 8)
        saved_sales = reopened.sales_service.list_sales()
        self.assertEqual(len(saved_sales), 1)
        self.assertEqual(saved_sales[0].total_minor, 400000)


    def test_s04_sell_exact_available_stock(self) -> None:
        hoodie = get_product_by_name(self.app, "Hoodie")
        record = self.sales.record_sale([SaleItemRequest(hoodie.product_id, 2)])
        self.assertEqual(self.products.get_product(hoodie.product_id).quantity, 0)
        self.assertEqual(len(record.low_stock_products), 1)
        self.assertEqual(record.low_stock_products[0].product_id, hoodie.product_id)

    def test_s05_reject_sale_exceeding_available_stock(self) -> None:
        tshirt = get_product_by_name(self.app, "T-shirt")
        with self.assertRaises(InsufficientStockError):
            self.sales.record_sale([SaleItemRequest(tshirt.product_id, 6)])
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 5)
        self.assertEqual(self.sales.list_sales(), [])

    def test_s06_reject_zero_or_negative_sale_quantity(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        for bad_qty in (0, -2, "0", "-1"):
            with self.assertRaises(ValidationError):
                self.sales.add_or_merge_pending_item([], jeans.product_id, bad_qty)
            with self.assertRaises(ValidationError):
                self.sales.record_sale([SaleItemRequest(jeans.product_id, bad_qty)])
        self.assertEqual(self.sales.list_sales(), [])

    def test_s07_reject_non_whole_sale_quantity(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        for bad_qty in ("1.5", "2.0", "abc"):
            with self.assertRaises(ValidationError):
                self.sales.add_or_merge_pending_item([], jeans.product_id, bad_qty)
            with self.assertRaises(ValidationError):
                self.sales.record_sale([SaleItemRequest(jeans.product_id, bad_qty)])

    def test_s08_reject_empty_sale(self) -> None:
        with self.assertRaises(ValidationError):
            self.sales.record_sale([])
        self.assertEqual(self.sales.list_sales(), [])


    def test_m01_m02_m03_multi_product_sale_workflow(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        tshirt = get_product_by_name(self.app, "T-shirt")
        hoodie = get_product_by_name(self.app, "Hoodie")

        pending: list[PendingSaleItem] = []
        pending = self.sales.add_or_merge_pending_item(pending, jeans.product_id, "1")
        pending = self.sales.add_or_merge_pending_item(pending, tshirt.product_id, "2")
        pending = self.sales.add_or_merge_pending_item(pending, hoodie.product_id, "1")

        self.assertEqual(len(pending), 3)
        self.assertEqual(self.sales.calculate_pending_total_minor(pending), 510000)

        record = self.sales.record_sale(
            [SaleItemRequest(item.product_id, item.quantity) for item in pending]
        )
        self.assertEqual(len(self.sales.list_sales()), 1)
        self.assertEqual(record.sale.total_minor, 510000)
        self.assertEqual(len(record.items), 3)
        self.assertEqual(self.products.get_product(jeans.product_id).quantity, 9)
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 3)
        self.assertEqual(self.products.get_product(hoodie.product_id).quantity, 1)

    def test_m04_duplicate_product_combined_into_single_line(self) -> None:
        tshirt = get_product_by_name(self.app, "T-shirt")
        pending = self.sales.add_or_merge_pending_item([], tshirt.product_id, "2")
        pending = self.sales.add_or_merge_pending_item(pending, tshirt.product_id, "1")
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].quantity, 3)
        self.assertEqual(pending[0].line_total_minor, 240000)

        record = self.sales.record_sale(
            [SaleItemRequest(tshirt.product_id, 2), SaleItemRequest(tshirt.product_id, 1)]
        )
        self.assertEqual(len(record.items), 1)
        self.assertEqual(record.items[0].quantity, 3)
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 2)

    def test_m05_one_shortage_rejects_entire_multi_product_sale(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        tshirt = get_product_by_name(self.app, "T-shirt")
        hoodie = get_product_by_name(self.app, "Hoodie")

        with self.assertRaises(InsufficientStockError):
            self.sales.record_sale(
                [
                    SaleItemRequest(jeans.product_id, 1),
                    SaleItemRequest(tshirt.product_id, 2),
                    SaleItemRequest(hoodie.product_id, 5),
                ]
            )
        self.assertEqual(self.sales.list_sales(), [])
        self.assertEqual(self.products.get_product(jeans.product_id).quantity, 10)
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 5)
        self.assertEqual(self.products.get_product(hoodie.product_id).quantity, 2)

    def test_m06_database_error_mid_sale_rolls_back_all_changes(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        tshirt = get_product_by_name(self.app, "T-shirt")

        def fail_on_second_item(_sale_id: int, index: int) -> None:
            if index == 1:
                raise sqlite3.OperationalError("Simulated disk failure")

        with self.assertRaises(DatabaseError):
            self.sales.record_sale(
                [
                    SaleItemRequest(jeans.product_id, 2),
                    SaleItemRequest(tshirt.product_id, 1),
                ],
                after_item_insert_hook=fail_on_second_item,
            )

        self.assertEqual(self.sales.list_sales(), [])
        self.assertEqual(self.products.get_product(jeans.product_id).quantity, 10)
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 5)

    def test_m07_historical_sale_price_unchanged_after_product_price_edit(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        record = self.sales.record_sale([SaleItemRequest(jeans.product_id, 2)])
        sale_id = record.sale.sale_id

        self.products.update_product(
            jeans.product_id,
            name="Jeans",
            category="Trousers",
            price="3000",
            quantity="8",
            minimum_stock_level="3",
        )
        historical_items = self.sales.get_sale_items(sale_id)
        self.assertEqual(len(historical_items), 1)
        self.assertEqual(historical_items[0].unit_price_minor, 200000)
        self.assertEqual(historical_items[0].line_total_minor, 400000)

    def test_m08_remove_pending_item_excludes_it_from_sale(self) -> None:
        jeans = get_product_by_name(self.app, "Jeans")
        tshirt = get_product_by_name(self.app, "T-shirt")

        pending = self.sales.add_or_merge_pending_item([], jeans.product_id, "1")
        pending = self.sales.add_or_merge_pending_item(pending, tshirt.product_id, "2")
        pending = [item for item in pending if item.product_id != tshirt.product_id]

        record = self.sales.record_sale(
            [SaleItemRequest(item.product_id, item.quantity) for item in pending]
        )
        self.assertEqual(len(record.items), 1)
        self.assertEqual(record.items[0].product_id, jeans.product_id)
        self.assertEqual(self.products.get_product(jeans.product_id).quantity, 9)
        self.assertEqual(self.products.get_product(tshirt.product_id).quantity, 5)


if __name__ == "__main__":
    unittest.main()
