from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from inventory_management.formatting import format_currency, format_sale_code
from inventory_management.models import AppError
from inventory_management.services.sales_service import SalesService
from inventory_management.ui import theme


class SalesHistoryView(tk.Frame):

    def __init__(
        self,
        parent: tk.Widget,
        *,
        fonts: dict[str, tuple[str, ...]],
        sales_service: SalesService,
    ) -> None:
        super().__init__(parent, bg=theme.WORKSPACE_BG)
        self._fonts = fonts
        self._sales = sales_service
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        sales_card = theme.make_card(self, padx=16, pady=14)
        sales_card.grid(row=0, column=0, sticky="nsew", pady=(0, 12))
        sales_card.grid_columnconfigure(0, weight=1)
        sales_card.grid_rowconfigure(1, weight=1)

        header = tk.Frame(sales_card, bg=theme.CARD_BG)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            header,
            text="Completed Sales",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(side="left")
        self._sales_status_label = tk.Label(
            header,
            text="",
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small"],
        )
        self._sales_status_label.pack(side="right")

        sales_table_wrap = tk.Frame(sales_card, bg=theme.CARD_BG)
        sales_table_wrap.grid(row=1, column=0, sticky="nsew")
        sales_table_wrap.grid_columnconfigure(0, weight=1)
        sales_table_wrap.grid_rowconfigure(0, weight=1)

        self._sales_tree = ttk.Treeview(
            sales_table_wrap,
            columns=("code", "date", "lines", "total"),
            show="headings",
            style="App.Treeview",
            selectmode="browse",
        )
        for col_id, text, width, anchor in (
            ("code", "Sale #", 110, "w"),
            ("date", "Date & Time", 200, "w"),
            ("lines", "Product Lines", 110, "center"),
            ("total", "Total ($)", 150, "e"),
        ):
            self._sales_tree.heading(col_id, text=text)
            self._sales_tree.column(col_id, width=width, anchor=anchor, minwidth=80)

        self._sales_tree.bind("<<TreeviewSelect>>", self._on_sale_selected)
        s_scroll = ttk.Scrollbar(sales_table_wrap, orient="vertical", command=self._sales_tree.yview)
        self._sales_tree.configure(yscrollcommand=s_scroll.set)
        self._sales_tree.grid(row=0, column=0, sticky="nsew")
        s_scroll.grid(row=0, column=1, sticky="ns")

        items_card = theme.make_card(self, padx=16, pady=14)
        items_card.grid(row=1, column=0, sticky="nsew")
        items_card.grid_columnconfigure(0, weight=1)
        items_card.grid_rowconfigure(1, weight=1)

        self._items_title = tk.Label(
            items_card,
            text="Sale Line Items (select a sale above)",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
            anchor="w",
        )
        self._items_title.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        items_wrap = tk.Frame(items_card, bg=theme.CARD_BG)
        items_wrap.grid(row=1, column=0, sticky="nsew")
        items_wrap.grid_columnconfigure(0, weight=1)
        items_wrap.grid_rowconfigure(0, weight=1)

        self._items_tree = ttk.Treeview(
            items_wrap,
            columns=("product", "quantity", "unit_price", "line_total"),
            show="headings",
            style="App.Treeview",
            selectmode="none",
        )
        for col_id, text, width, anchor in (
            ("product", "Product", 240, "w"),
            ("quantity", "Quantity Sold", 110, "center"),
            ("unit_price", "Unit Price at Sale", 150, "e"),
            ("line_total", "Line Total ($)", 150, "e"),
        ):
            self._items_tree.heading(col_id, text=text)
            self._items_tree.column(col_id, width=width, anchor=anchor, minwidth=80)

        i_scroll = ttk.Scrollbar(items_wrap, orient="vertical", command=self._items_tree.yview)
        self._items_tree.configure(yscrollcommand=i_scroll.set)
        self._items_tree.grid(row=0, column=0, sticky="nsew")
        i_scroll.grid(row=0, column=1, sticky="ns")

    def _on_sale_selected(self, _event: object = None) -> None:
        selection = self._sales_tree.selection()
        if not selection:
            return
        sale_id = int(selection[0])
        try:
            items = self._sales.get_sale_items(sale_id)
        except AppError as exc:
            messagebox.showerror("Load Error", str(exc))
            return

        self._items_title.configure(
            text=f"Sale Line Items — {format_sale_code(sale_id)} (historical prices)"
        )
        for row_id in self._items_tree.get_children():
            self._items_tree.delete(row_id)

        for item in items:
            self._items_tree.insert(
                "",
                "end",
                values=(
                    item.product_name,
                    item.quantity,
                    format_currency(item.unit_price_minor),
                    format_currency(item.line_total_minor),
                ),
            )

    def refresh(self) -> None:
        try:
            sales = self._sales.list_sales()
        except AppError as exc:
            messagebox.showerror("Load Error", str(exc))
            return

        for row_id in self._sales_tree.get_children():
            self._sales_tree.delete(row_id)
        for row_id in self._items_tree.get_children():
            self._items_tree.delete(row_id)

        if not sales:
            self._sales_status_label.configure(text="No sales recorded yet.")
            self._items_title.configure(text="Sale Line Items (no sales yet)")
            return

        self._sales_status_label.configure(text=f"{len(sales)} completed sale(s)")
        for sale in sales:
            self._sales_tree.insert(
                "",
                "end",
                iid=str(sale.sale_id),
                values=(
                    format_sale_code(sale.sale_id),
                    sale.sale_date,
                    sale.item_count,
                    format_currency(sale.total_minor),
                ),
            )

        first_id = str(sales[0].sale_id)
        self._sales_tree.selection_set(first_id)
        self._on_sale_selected()
