from __future__ import annotations

import unittest

from inventory_management.formatting import format_currency, parse_price_to_minor
from inventory_management.models import ProductInUseError, SaleItemRequest, ValidationError
from inventory_management.tests.test_helpers import create_temp_app, get_product_by_name


class TestProducts(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir, self.app = create_temp_app(seed=False)
        self.products = self.app.product_service

    def tearDown(self) -> None:
        self._tmpdir.cleanup()


    def test_p01_add_valid_product(self) -> None:
        created = self.products.add_product(
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="10",
            minimum_stock_level="3",
        )
        self.assertEqual(created.name, "Jeans")
        self.assertEqual(created.category, "Trousers")
        self.assertEqual(created.price_minor, 200000)
        self.assertEqual(created.quantity, 10)
        self.assertEqual(created.minimum_stock_level, 3)
        self.assertEqual(len(self.products.list_products()), 1)

    def test_p01_decimal_price_stored_as_minor_units(self) -> None:
        created = self.products.add_product(
            name="Scarf",
            category="Accessories",
            price="250.50",
            quantity="4",
            minimum_stock_level="1",
        )
        self.assertEqual(created.price_minor, 25050)
        self.assertEqual(format_currency(created.price_minor), "$250.50")

    def test_p02_empty_name_rejected(self) -> None:
        for bad_name in ("", "   ", "\t\n"):
            with self.assertRaises(ValidationError):
                self.products.add_product(
                    name=bad_name,
                    category="Tops",
                    price="800",
                    quantity="5",
                    minimum_stock_level="2",
                )
        self.assertEqual(self.products.list_products(), [])

    def test_p03_empty_category_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.products.add_product(
                name="T-shirt",
                category="   ",
                price="800",
                quantity="5",
                minimum_stock_level="2",
            )
        self.assertEqual(self.products.list_products(), [])

    def test_p04_non_numeric_price_rejected(self) -> None:
        for bad_price in ("abc", "NaN", "Infinity", "12.345", ""):
            with self.assertRaises(ValidationError):
                self.products.add_product(
                    name="T-shirt",
                    category="Tops",
                    price=bad_price,
                    quantity="5",
                    minimum_stock_level="2",
                )
        self.assertEqual(self.products.list_products(), [])

    def test_p05_negative_price_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            self.products.add_product(
                name="T-shirt",
                category="Tops",
                price="-100",
                quantity="5",
                minimum_stock_level="2",
            )
        self.assertEqual(self.products.list_products(), [])

    def test_p06_negative_or_non_whole_quantity_rejected(self) -> None:
        for bad_qty in ("-1", "1.5", "2.0", "ten", ""):
            with self.assertRaises(ValidationError):
                self.products.add_product(
                    name="T-shirt",
                    category="Tops",
                    price="800",
                    quantity=bad_qty,
                    minimum_stock_level="2",
                )
        self.assertEqual(self.products.list_products(), [])

    def test_p07_negative_or_non_whole_minimum_stock_rejected(self) -> None:
        for bad_min in ("-3", "0.5", "2.0", "two", ""):
            with self.assertRaises(ValidationError):
                self.products.add_product(
                    name="T-shirt",
                    category="Tops",
                    price="800",
                    quantity="5",
                    minimum_stock_level=bad_min,
                )
        self.assertEqual(self.products.list_products(), [])

    def test_p08_zero_quantity_and_minimum_stock_allowed(self) -> None:
        created = self.products.add_product(
            name="Cap",
            category="Accessories",
            price="0",
            quantity="0",
            minimum_stock_level="0",
        )
        self.assertEqual(created.price_minor, 0)
        self.assertEqual(created.quantity, 0)
        self.assertEqual(created.minimum_stock_level, 0)
        self.assertTrue(created.is_low_stock)


    def test_p09_edit_price_updates_existing_without_duplicate(self) -> None:
        created = self.products.add_product(
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="10",
            minimum_stock_level="3",
        )
        updated = self.products.update_product(
            created.product_id,
            name="Jeans",
            category="Trousers",
            price="2200",
            quantity="10",
            minimum_stock_level="3",
        )
        self.assertEqual(updated.product_id, created.product_id)
        self.assertEqual(updated.price_minor, parse_price_to_minor("2200"))
        self.assertEqual(len(self.products.list_products()), 1)

    def test_p10_edit_quantity_persists(self) -> None:
        created = self.products.add_product(
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="10",
            minimum_stock_level="3",
        )
        self.products.update_product(
            created.product_id,
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="15",
            minimum_stock_level="3",
        )
        reloaded = self.products.get_product(created.product_id)
        self.assertEqual(reloaded.quantity, 15)

    def test_p11_edit_with_empty_required_field_rejected(self) -> None:
        created = self.products.add_product(
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="10",
            minimum_stock_level="3",
        )
        with self.assertRaises(ValidationError):
            self.products.update_product(
                created.product_id,
                name="",
                category="Trousers",
                price="2000",
                quantity="10",
                minimum_stock_level="3",
            )
        self.assertEqual(self.products.get_product(created.product_id).name, "Jeans")

    def test_p12_edit_with_invalid_numeric_leaves_record_unchanged(self) -> None:
        created = self.products.add_product(
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="10",
            minimum_stock_level="3",
        )
        with self.assertRaises(ValidationError):
            self.products.update_product(
                created.product_id,
                name="Jeans",
                category="Trousers",
                price="-50",
                quantity="10",
                minimum_stock_level="3",
            )
        reloaded = self.products.get_product(created.product_id)
        self.assertEqual(reloaded.price_minor, 200000)
        self.assertEqual(reloaded.quantity, 10)


    def test_p13_delete_unsold_product(self) -> None:
        created = self.products.add_product(
            name="Belt",
            category="Accessories",
            price="500",
            quantity="7",
            minimum_stock_level="2",
        )
        self.products.delete_product(created.product_id)
        self.assertEqual(self.products.list_products(), [])

    def test_p15_prevent_deleting_product_referenced_by_sale(self) -> None:
        jeans = self.products.add_product(
            name="Jeans",
            category="Trousers",
            price="2000",
            quantity="10",
            minimum_stock_level="3",
        )
        self.app.sales_service.record_sale([SaleItemRequest(jeans.product_id, 2)])
        with self.assertRaises(ProductInUseError):
            self.products.delete_product(jeans.product_id)
        self.assertEqual(self.products.get_product(jeans.product_id).quantity, 8)
        self.assertEqual(len(self.app.sales_service.list_sales()), 1)


    def _seed_sample(self) -> None:
        self.products.add_product(
            name="Jeans", category="Trousers", price="2000", quantity="10", minimum_stock_level="3"
        )
        self.products.add_product(
            name="T-shirt", category="Tops", price="800", quantity="5", minimum_stock_level="2"
        )
        self.products.add_product(
            name="Hoodie", category="Tops", price="1500", quantity="2", minimum_stock_level="2"
        )

    def test_p16_search_full_name(self) -> None:
        self._seed_sample()
        results = self.products.list_products(search_text="Jeans", search_field="name")
        self.assertEqual([p.name for p in results], ["Jeans"])

    def test_p17_search_partial_name(self) -> None:
        self._seed_sample()
        results = self.products.list_products(search_text="oo", search_field="name")
        self.assertEqual([p.name for p in results], ["Hoodie"])

    def test_p18_search_by_category(self) -> None:
        self._seed_sample()
        results = self.products.list_products(search_text="Tops", search_field="category")
        self.assertEqual(sorted(p.name for p in results), ["Hoodie", "T-shirt"])

    def test_p19_search_case_insensitive(self) -> None:
        self._seed_sample()
        by_name = self.products.list_products(search_text="jEaNs", search_field="name")
        by_cat = self.products.list_products(search_text="tOpS", search_field="category")
        self.assertEqual([p.name for p in by_name], ["Jeans"])
        self.assertEqual(len(by_cat), 2)

    def test_p20_search_no_match(self) -> None:
        self._seed_sample()
        results = self.products.list_products(search_text="Boots", search_field="name")
        self.assertEqual(results, [])


    def test_p21_sort_price_ascending(self) -> None:
        self._seed_sample()
        results = self.products.list_products(sort_by="price_minor", descending=False)
        self.assertEqual([p.name for p in results], ["T-shirt", "Hoodie", "Jeans"])

    def test_p22_sort_price_descending(self) -> None:
        self._seed_sample()
        results = self.products.list_products(sort_by="price_minor", descending=True)
        self.assertEqual([p.name for p in results], ["Jeans", "Hoodie", "T-shirt"])

    def test_p23_sort_quantity_ascending(self) -> None:
        self._seed_sample()
        results = self.products.list_products(sort_by="quantity", descending=False)
        self.assertEqual([p.name for p in results], ["Hoodie", "T-shirt", "Jeans"])

    def test_p24_sort_quantity_descending(self) -> None:
        self._seed_sample()
        results = self.products.list_products(sort_by="quantity", descending=True)
        self.assertEqual([p.name for p in results], ["Jeans", "T-shirt", "Hoodie"])

    def test_foreign_keys_pragma_enabled(self) -> None:
        self._seed_sample()
        hoodie = get_product_by_name(self.app, "Hoodie")
        with self.app.db.connection() as conn:
            row = conn.execute("PRAGMA foreign_keys;").fetchone()
            self.assertEqual(row[0], 1)
        self.assertTrue(hoodie.is_low_stock)


if __name__ == "__main__":
    unittest.main()
