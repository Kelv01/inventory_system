from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from inventory_management.formatting import format_currency, format_sale_code
from inventory_management.models import AppError, PendingSaleItem, Product, SaleItemRequest
from inventory_management.services.product_service import ProductService
from inventory_management.services.sales_service import SalesService
from inventory_management.ui import theme


class SalesView(tk.Frame):

    def __init__(
        self,
        parent: tk.Widget,
        *,
        fonts: dict[str, tuple[str, ...]],
        product_service: ProductService,
        sales_service: SalesService,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, bg=theme.WORKSPACE_BG)
        self._fonts = fonts
        self._products = product_service
        self._sales = sales_service
        self._on_data_changed = on_data_changed

        self._available_products: list[Product] = []
        self._label_to_product: dict[str, Product] = {}
        self._pending_items: list[PendingSaleItem] = []

        self._selected_label_var = tk.StringVar()
        self._qty_var = tk.StringVar(value="1")
        self._edit_qty_var = tk.StringVar()
        self._stock_info_var = tk.StringVar(value="Available: -")
        self._price_info_var = tk.StringVar(value="Unit Price: -")
        self._total_var = tk.StringVar(value="$0")

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        picker_card = theme.make_card(self, padx=16, pady=14)
        picker_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        picker_card.grid_columnconfigure(0, weight=3)
        picker_card.grid_columnconfigure(1, weight=1)
        picker_card.grid_columnconfigure(2, weight=1)

        tk.Label(
            picker_card,
            text="Add Product to Sale",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 8))

        ttk.Label(picker_card, text="Product *", style="FieldLabel.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=(0, 3)
        )
        ttk.Label(picker_card, text="Quantity *", style="FieldLabel.TLabel").grid(
            row=1, column=1, sticky="w", padx=(0, 12), pady=(0, 3)
        )

        self._product_combo = ttk.Combobox(
            picker_card,
            textvariable=self._selected_label_var,
            state="readonly",
        )
        self._product_combo.grid(row=2, column=0, sticky="ew", padx=(0, 12))
        self._product_combo.bind("<<ComboboxSelected>>", self._on_product_selected)

        qty_entry = ttk.Entry(picker_card, textvariable=self._qty_var, width=10)
        qty_entry.grid(row=2, column=1, sticky="ew", padx=(0, 12))

        ttk.Button(
            picker_card,
            text="+ Add to Sale",
            style="Primary.TButton",
            command=self._on_add_to_sale,
        ).grid(row=2, column=2, sticky="ew")

        info_row = tk.Frame(picker_card, bg=theme.CARD_BG)
        info_row.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        tk.Label(
            info_row,
            textvariable=self._stock_info_var,
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small_bold"],
        ).pack(side="left", padx=(0, 20))
        tk.Label(
            info_row,
            textvariable=self._price_info_var,
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small_bold"],
        ).pack(side="left")
        self._feedback_label = tk.Label(
            info_row,
            text="",
            bg=theme.CARD_BG,
            fg=theme.GREEN_TEXT,
            font=self._fonts["small_bold"],
        )
        self._feedback_label.pack(side="right")

        items_card = theme.make_card(self, padx=16, pady=14)
        items_card.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        items_card.grid_columnconfigure(0, weight=1)
        items_card.grid_rowconfigure(1, weight=1)

        items_header = tk.Frame(items_card, bg=theme.CARD_BG)
        items_header.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        tk.Label(
            items_header,
            text="Pending Sale Items (Not yet recorded)",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(side="left")

        self._line_count_label = tk.Label(
            items_header,
            text="0 items",
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small"],
        )
        self._line_count_label.pack(side="right")

        table_frame = tk.Frame(items_card, bg=theme.CARD_BG)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)

        self._tree = ttk.Treeview(
            table_frame,
            columns=("product", "quantity", "unit_price", "subtotal"),
            show="headings",
            style="App.Treeview",
            selectmode="browse",
        )
        for col_id, text, width, anchor in (
            ("product", "Product", 280, "w"),
            ("quantity", "Quantity", 100, "center"),
            ("unit_price", "Unit Price ($)", 150, "e"),
            ("subtotal", "Subtotal ($)", 150, "e"),
        ):
            self._tree.heading(col_id, text=text)
            self._tree.column(col_id, width=width, anchor=anchor, minwidth=80)

        self._tree.bind("<<TreeviewSelect>>", self._on_pending_row_selected)
        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=y_scroll.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")

        line_tools = tk.Frame(items_card, bg=theme.CARD_BG)
        line_tools.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(line_tools, text="Selected Line Qty:", style="FieldLabel.TLabel").pack(
            side="left", padx=(0, 6)
        )
        ttk.Entry(line_tools, textvariable=self._edit_qty_var, width=8).pack(side="left", padx=(0, 8))
        ttk.Button(
            line_tools,
            text="Update Qty",
            style="Secondary.TButton",
            command=self._on_update_line_qty,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            line_tools,
            text="Remove Selected Item",
            style="Danger.TButton",
            command=self._on_remove_selected,
        ).pack(side="left")

        summary_card = theme.make_card(self, padx=18, pady=14)
        summary_card.grid(row=2, column=0, sticky="ew")

        left_sum = tk.Frame(summary_card, bg=theme.CARD_BG)
        left_sum.pack(side="left")
        tk.Label(
            left_sum,
            text="Sale Total:",
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["body_bold"],
        ).pack(side="left", padx=(0, 10))
        tk.Label(
            left_sum,
            textvariable=self._total_var,
            bg=theme.CARD_BG,
            fg=theme.GREEN_PRIMARY,
            font=self._fonts["total"],
        ).pack(side="left")

        right_sum = tk.Frame(summary_card, bg=theme.CARD_BG)
        right_sum.pack(side="right")
        ttk.Button(
            right_sum,
            text="Clear Sale",
            style="Secondary.TButton",
            command=self._on_clear_sale,
        ).pack(side="left", padx=(0, 10))
        ttk.Button(
            right_sum,
            text="Record Sale",
            style="Primary.TButton",
            command=self._on_record_sale,
        ).pack(side="left")

    def _set_feedback(self, message: str, *, is_error: bool = False) -> None:
        self._feedback_label.configure(
            text=message,
            fg=theme.RED_PRIMARY if is_error else theme.GREEN_TEXT,
        )

    @staticmethod
    def _format_product_label(product: Product) -> str:
        low_tag = " [LOW STOCK]" if product.is_low_stock else ""
        return (
            f"{product.name} ({product.category}) — "
            f"{format_currency(product.price_minor)} | Stock: {product.quantity}{low_tag}"
        )

    def _get_selected_product(self) -> Product | None:
        return self._label_to_product.get(self._selected_label_var.get())

    def _on_product_selected(self, _event: object = None) -> None:
        product = self._get_selected_product()
        if product is None:
            self._stock_info_var.set("Available: -")
            self._price_info_var.set("Unit Price: -")
            return
        status = " (LOW STOCK)" if product.is_low_stock else ""
        self._stock_info_var.set(f"Available: {product.quantity}{status}")
        self._price_info_var.set(f"Unit Price: {format_currency(product.price_minor)}")

    def _on_pending_row_selected(self, _event: object = None) -> None:
        selection = self._tree.selection()
        if not selection:
            return
        pid = int(selection[0])
        for item in self._pending_items:
            if item.product_id == pid:
                self._edit_qty_var.set(str(item.quantity))
                break

    def _on_add_to_sale(self) -> None:
        product = self._get_selected_product()
        if product is None:
            msg = "Please select a product to add to the sale."
            self._set_feedback(msg, is_error=True)
            messagebox.showerror("No Product Selected", msg)
            return

        try:
            self._pending_items = self._sales.add_or_merge_pending_item(
                self._pending_items,
                product.product_id,
                self._qty_var.get(),
            )
        except AppError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showerror("Cannot Add Item", str(exc))
            return

        self._qty_var.set("1")
        self._render_pending_items()
        self._set_feedback(f"Added '{product.name}' to pending sale.")

    def _on_update_line_qty(self) -> None:
        selection = self._tree.selection()
        if not selection:
            messagebox.showinfo("Select Item", "Select an item in the pending sale to update.")
            return
        pid = int(selection[0])
        try:
            self._pending_items = self._sales.set_pending_item_quantity(
                self._pending_items,
                pid,
                self._edit_qty_var.get(),
            )
        except AppError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showerror("Invalid Quantity", str(exc))
            return

        self._render_pending_items()
        self._set_feedback("Updated item quantity.")

    def _on_remove_selected(self) -> None:
        selection = self._tree.selection()
        if not selection:
            messagebox.showinfo("Select Item", "Select an item in the pending sale to remove.")
            return
        pid = int(selection[0])
        self._pending_items = [item for item in self._pending_items if item.product_id != pid]
        self._edit_qty_var.set("")
        self._render_pending_items()
        self._set_feedback("Removed item from pending sale.")

    def _on_clear_sale(self) -> None:
        self._pending_items = []
        self._edit_qty_var.set("")
        self._render_pending_items()
        self._set_feedback("Cleared pending sale.")

    def _on_record_sale(self) -> None:
        if not self._pending_items:
            msg = "A sale must contain at least one product. Add an item before recording."
            self._set_feedback(msg, is_error=True)
            messagebox.showerror("Empty Sale", msg)
            return

        requests = [
            SaleItemRequest(product_id=item.product_id, quantity=item.quantity)
            for item in self._pending_items
        ]
        try:
            record = self._sales.record_sale(requests)
        except AppError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showerror("Sale Rejected", str(exc))
            return

        self._pending_items = []
        self._edit_qty_var.set("")
        self._render_pending_items()
        self._on_data_changed()

        sale_code = format_sale_code(record.sale.sale_id)
        total_text = format_currency(record.sale.total_minor)
        msg = (
            f"Sale {sale_code} recorded successfully.\n"
            f"Items: {len(record.items)}\n"
            f"Total: {total_text}"
        )
        if record.low_stock_products:
            low_lines = "\n".join(
                f"- {p.name}: {p.quantity} left (min {p.minimum_stock_level})"
                for p in record.low_stock_products
            )
            msg += f"\n\nLOW STOCK WARNING:\n{low_lines}"
            messagebox.showwarning("Sale Recorded — Low Stock Warning", msg)
        else:
            messagebox.showinfo("Sale Recorded", msg)
        self._set_feedback(f"Recorded {sale_code} ({total_text}).")

    def _render_pending_items(self) -> None:
        for row_id in self._tree.get_children():
            self._tree.delete(row_id)

        for item in self._pending_items:
            self._tree.insert(
                "",
                "end",
                iid=str(item.product_id),
                values=(
                    item.product_name,
                    item.quantity,
                    format_currency(item.unit_price_minor),
                    format_currency(item.line_total_minor),
                ),
            )

        total_minor = self._sales.calculate_pending_total_minor(self._pending_items)
        self._total_var.set(format_currency(total_minor))
        count = len(self._pending_items)
        self._line_count_label.configure(text=f"{count} {'item' if count == 1 else 'items'}")

    def refresh(self) -> None:
        selected_pid = self._get_selected_product().product_id if self._get_selected_product() else None
        try:
            self._available_products = self._products.list_products(sort_by="name")
        except AppError as exc:
            messagebox.showerror("Load Error", str(exc))
            return

        self._label_to_product = {}
        labels: list[str] = []
        restore_label = ""
        for product in self._available_products:
            label = self._format_product_label(product)
            self._label_to_product[label] = product
            labels.append(label)
            if selected_pid is not None and product.product_id == selected_pid:
                restore_label = label

        self._product_combo.configure(values=labels)
        if restore_label:
            self._selected_label_var.set(restore_label)
        elif labels:
            self._selected_label_var.set(labels[0])
        else:
            self._selected_label_var.set("")
        self._on_product_selected()

        by_id = {p.product_id: p for p in self._available_products}
        synced: list[PendingSaleItem] = []
        for item in self._pending_items:
            current = by_id.get(item.product_id)
            if current is not None:
                synced.append(
                    PendingSaleItem(
                        product_id=current.product_id,
                        product_name=current.name,
                        quantity=item.quantity,
                        unit_price_minor=current.price_minor,
                    )
                )
        self._pending_items = synced
        self._render_pending_items()
