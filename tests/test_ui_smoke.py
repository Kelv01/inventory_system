from __future__ import annotations

import tkinter as tk
import unittest
from unittest.mock import patch

from inventory_management.tests.test_helpers import create_temp_app
from inventory_management.ui.app import InventoryApp


def _has_tk_display() -> bool:
    try:
        root = tk.Tk()
        root.destroy()
        return True
    except tk.TclError:
        return False


@unittest.skipUnless(_has_tk_display(), "No GUI display available for Tkinter smoke test.")
class TestUISmoke(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir, self.app_ctx = create_temp_app(seed=True)
        self.root = tk.Tk()
        self.root.withdraw()
        self.ui = InventoryApp(
            self.root,
            product_service=self.app_ctx.product_service,
            sales_service=self.app_ctx.sales_service,
            inventory_service=self.app_ctx.inventory_service,
        )
        self.root.update_idletasks()

    def tearDown(self) -> None:
        try:
            self.ui.on_exit()
        except tk.TclError:
            pass
        self._tmpdir.cleanup()

    def test_all_views_render_and_switch(self) -> None:
        for key in ("dashboard", "products", "new_sale", "sales_history"):
            self.ui.show_view(key)
            self.root.update_idletasks()

        dashboard = self.ui._views["dashboard"]
        self.assertEqual(dashboard._kpi_values["total_products"].cget("text"), "3")
        self.assertEqual(dashboard._kpi_values["inventory_value"].cget("text"), "$27,000")
        self.assertEqual(dashboard._kpi_values["low_stock"].cget("text"), "1")

    def test_p14_delete_cancelled_keeps_product(self) -> None:
        self.ui.show_view("products")
        products_view = self.ui._views["products"]
        first_id = products_view._tree.get_children()[0]
        products_view._tree.selection_set(first_id)
        products_view._on_row_selected(None)

        with patch("inventory_management.ui.products_view.messagebox.askyesno", return_value=False):
            products_view._on_delete()

        self.assertEqual(len(self.app_ctx.product_service.list_products()), 3)


if __name__ == "__main__":
    unittest.main()
