from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from inventory_management.formatting import format_currency, format_sale_code
from inventory_management.models import AppError
from inventory_management.services.inventory_service import InventoryService
from inventory_management.services.sales_service import SalesService
from inventory_management.ui import theme


class DashboardView(tk.Frame):

    def __init__(
        self,
        parent: tk.Widget,
        *,
        fonts: dict[str, tuple[str, ...]],
        inventory_service: InventoryService,
        sales_service: SalesService,
        on_navigate: Callable[[str], None],
    ) -> None:
        super().__init__(parent, bg=theme.WORKSPACE_BG)
        self._fonts = fonts
        self._inventory = inventory_service
        self._sales = sales_service
        self._on_navigate = on_navigate

        self._kpi_values: dict[str, tk.Label] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        kpi_row = tk.Frame(self, bg=theme.WORKSPACE_BG)
        kpi_row.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi")

        kpi_specs = [
            ("total_products", "Total Products", "0", theme.GREEN_SOFT, theme.GREEN_TEXT, "P"),
            ("total_sales", "Total Sales", "0", theme.BLUE_SOFT, theme.BLUE_TEXT, "S"),
            ("inventory_value", "Inventory Value", "$0", theme.PURPLE_SOFT, theme.PURPLE_TEXT, "$"),
            ("low_stock", "Low Stock Alerts", "0", theme.AMBER_BG, theme.AMBER_TEXT, "!"),
        ]
        for col, (key, title, initial, badge_bg, badge_fg, glyph) in enumerate(kpi_specs):
            pad = (0, 8) if col < 3 else (0, 0)
            card = theme.make_card(kpi_row, padx=14, pady=12)
            card.grid(row=0, column=col, sticky="ew", padx=pad)

            inner = tk.Frame(card, bg=theme.CARD_BG)
            inner.pack(fill="x")

            badge = tk.Label(
                inner,
                text=glyph,
                bg=badge_bg,
                fg=badge_fg,
                font=self._fonts["section"],
                width=3,
                pady=8,
            )
            badge.pack(side="left", padx=(0, 12))

            text_col = tk.Frame(inner, bg=theme.CARD_BG)
            text_col.pack(side="left", fill="x", expand=True)
            tk.Label(
                text_col,
                text=title,
                bg=theme.CARD_BG,
                fg=theme.TEXT_SECONDARY,
                font=self._fonts["kpi_label"],
            ).pack(anchor="w")
            val_label = tk.Label(
                text_col,
                text=initial,
                bg=theme.CARD_BG,
                fg=theme.TEXT_PRIMARY,
                font=self._fonts["kpi_value"],
            )
            val_label.pack(anchor="w")
            self._kpi_values[key] = val_label

        body = tk.Frame(self, bg=theme.WORKSPACE_BG)
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        low_card = theme.make_card(body, padx=16, pady=14)
        low_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        low_card.grid_columnconfigure(0, weight=1)
        low_card.grid_rowconfigure(2, weight=1)

        top_bar = tk.Frame(low_card, bg=theme.CARD_BG)
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            top_bar,
            text="Low Stock Products",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(side="left")
        ttk.Button(
            top_bar,
            text="Manage Products",
            style="Secondary.TButton",
            command=lambda: self._on_navigate("products"),
        ).pack(side="right")

        self._low_status_label = tk.Label(
            low_card,
            text="",
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small"],
            anchor="w",
        )
        self._low_status_label.grid(row=1, column=0, sticky="ew", pady=(0, 8))

        table_frame = tk.Frame(low_card, bg=theme.CARD_BG)
        table_frame.grid(row=2, column=0, sticky="nsew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        cols = ("name", "category", "price", "quantity", "min_stock", "status")
        self._low_tree = ttk.Treeview(
            table_frame,
            columns=cols,
            show="headings",
            style="App.Treeview",
            selectmode="browse",
        )
        headings = {
            "name": ("Product Name", 170, "w"),
            "category": ("Category", 110, "w"),
            "price": ("Price", 95, "e"),
            "quantity": ("Qty", 60, "center"),
            "min_stock": ("Min Stock", 75, "center"),
            "status": ("Status", 95, "center"),
        }
        for col_id, (text, width, anchor) in headings.items():
            self._low_tree.heading(col_id, text=text)
            self._low_tree.column(col_id, width=width, anchor=anchor, minwidth=55)

        self._low_tree.tag_configure("low", background=theme.AMBER_BG, foreground=theme.AMBER_TEXT)
        low_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self._low_tree.yview)
        self._low_tree.configure(yscrollcommand=low_scroll.set)
        self._low_tree.grid(row=0, column=0, sticky="nsew")
        low_scroll.grid(row=0, column=1, sticky="ns")

        right_col = tk.Frame(body, bg=theme.WORKSPACE_BG)
        right_col.grid(row=0, column=1, sticky="nsew")
        right_col.grid_columnconfigure(0, weight=1)
        right_col.grid_rowconfigure(1, weight=1)

        actions_card = theme.make_card(right_col, padx=16, pady=14)
        actions_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        tk.Label(
            actions_card,
            text="Quick Actions",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(anchor="w", pady=(0, 10))
        ttk.Button(
            actions_card,
            text="Record a Sale (Multiple Products)",
            style="Primary.TButton",
            command=lambda: self._on_navigate("new_sale"),
        ).pack(fill="x", pady=(0, 8))
        ttk.Button(
            actions_card,
            text="Add / Edit Products",
            style="SoftBlue.TButton",
            command=lambda: self._on_navigate("products"),
        ).pack(fill="x", pady=(0, 8))
        ttk.Button(
            actions_card,
            text="View Sales History",
            style="SoftPurple.TButton",
            command=lambda: self._on_navigate("sales_history"),
        ).pack(fill="x")

        recent_card = theme.make_card(right_col, padx=16, pady=14)
        recent_card.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        recent_card.grid_columnconfigure(0, weight=1)
        recent_card.grid_rowconfigure(1, weight=1)

        recent_header = tk.Frame(recent_card, bg=theme.CARD_BG)
        recent_header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            recent_header,
            text="Recent Sales",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(side="left")

        self._recent_tree = ttk.Treeview(
            recent_card,
            columns=("code", "date", "items", "total"),
            show="headings",
            style="App.Treeview",
            height=5,
            selectmode="browse",
        )
        for col_id, text, width, anchor in (
            ("code", "Sale #", 78, "w"),
            ("date", "Date & Time", 140, "w"),
            ("items", "Lines", 52, "center"),
            ("total", "Total", 95, "e"),
        ):
            self._recent_tree.heading(col_id, text=text)
            self._recent_tree.column(col_id, width=width, anchor=anchor, minwidth=45)
        self._recent_tree.grid(row=1, column=0, sticky="nsew")

        self._alert_banner = tk.Frame(
            right_col,
            bg=theme.AMBER_BG,
            highlightthickness=1,
            highlightbackground=theme.AMBER_BORDER,
            padx=14,
            pady=10,
        )
        self._alert_banner.grid(row=2, column=0, sticky="ew")
        self._alert_title = tk.Label(
            self._alert_banner,
            text="Stock Status",
            bg=theme.AMBER_BG,
            fg=theme.AMBER_TEXT,
            font=self._fonts["body_bold"],
            anchor="w",
        )
        self._alert_title.pack(fill="x")
        self._alert_body = tk.Label(
            self._alert_banner,
            text="",
            bg=theme.AMBER_BG,
            fg=theme.AMBER_TEXT,
            font=self._fonts["small"],
            anchor="w",
            justify="left",
            wraplength=320,
        )
        self._alert_body.pack(fill="x", pady=(2, 0))

    def refresh(self) -> None:
        try:
            summary = self._inventory.get_summary()
            recent_sales = self._sales.list_sales(limit=6)
        except AppError as exc:
            messagebox.showerror("Dashboard Error", str(exc))
            return

        self._kpi_values["total_products"].configure(text=str(summary.total_products))
        self._kpi_values["total_sales"].configure(text=str(summary.total_sales))
        self._kpi_values["inventory_value"].configure(
            text=format_currency(summary.inventory_value_minor)
        )
        self._kpi_values["low_stock"].configure(text=str(len(summary.low_stock_products)))

        for row_id in self._low_tree.get_children():
            self._low_tree.delete(row_id)

        if summary.total_products == 0:
            self._low_status_label.configure(
                text="No products yet. Open Products to add your first clothing item."
            )
        elif not summary.low_stock_products:
            self._low_status_label.configure(
                text="All products are currently above their minimum stock levels."
            )
        else:
            count = len(summary.low_stock_products)
            noun = "product needs" if count == 1 else "products need"
            self._low_status_label.configure(
                text=f"{count} {noun} attention (quantity <= minimum stock level)."
            )
            for product in summary.low_stock_products:
                self._low_tree.insert(
                    "",
                    "end",
                    values=(
                        product.name,
                        product.category,
                        format_currency(product.price_minor),
                        product.quantity,
                        product.minimum_stock_level,
                        product.stock_status_label,
                    ),
                    tags=("low",),
                )

        for row_id in self._recent_tree.get_children():
            self._recent_tree.delete(row_id)
        for sale in recent_sales:
            self._recent_tree.insert(
                "",
                "end",
                values=(
                    format_sale_code(sale.sale_id),
                    sale.sale_date,
                    sale.item_count,
                    format_currency(sale.total_minor),
                ),
            )

        if summary.low_stock_products:
            names = ", ".join(
                f"{p.name} ({p.quantity}/{p.minimum_stock_level})"
                for p in summary.low_stock_products[:4]
            )
            extra = len(summary.low_stock_products) - 4
            if extra > 0:
                names += f" +{extra} more"
            self._alert_banner.configure(
                bg=theme.AMBER_BG,
                highlightbackground=theme.AMBER_BORDER,
            )
            self._alert_title.configure(
                text="LOW STOCK ALERT!",
                bg=theme.AMBER_BG,
                fg=theme.AMBER_TEXT,
            )
            self._alert_body.configure(
                text=f"At or below minimum level: {names}.",
                bg=theme.AMBER_BG,
                fg=theme.AMBER_TEXT,
            )
        else:
            self._alert_banner.configure(
                bg=theme.GREEN_SOFT,
                highlightbackground=theme.GREEN_PRIMARY,
            )
            self._alert_title.configure(
                text="All Stock Levels Healthy",
                bg=theme.GREEN_SOFT,
                fg=theme.GREEN_TEXT,
            )
            msg = (
                "No products have been added yet."
                if summary.total_products == 0
                else "Every product is above its minimum stock threshold."
            )
            self._alert_body.configure(
                text=msg,
                bg=theme.GREEN_SOFT,
                fg=theme.GREEN_TEXT,
            )
