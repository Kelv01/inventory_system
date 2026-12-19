from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, ttk

from inventory_management.formatting import format_currency, format_price_for_input
from inventory_management.models import AppError, Product, ProductInUseError
from inventory_management.services.product_service import ProductService
from inventory_management.ui import theme


class ProductsView(tk.Frame):

    def __init__(
        self,
        parent: tk.Widget,
        *,
        fonts: dict[str, tuple[str, ...]],
        product_service: ProductService,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, bg=theme.WORKSPACE_BG)
        self._fonts = fonts
        self._products = product_service
        self._on_data_changed = on_data_changed

        self._selected_product_id: int | None = None
        self._loaded_products: dict[int, Product] = {}

        self._name_var = tk.StringVar()
        self._category_var = tk.StringVar()
        self._price_var = tk.StringVar()
        self._qty_var = tk.StringVar()
        self._min_stock_var = tk.StringVar()

        self._search_var = tk.StringVar()
        self._search_field_var = tk.StringVar(value="Name")
        self._sort_field_var = tk.StringVar(value="Name")
        self._sort_order_var = tk.StringVar(value="Ascending")

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        form_card = theme.make_card(self, padx=16, pady=12)
        form_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        for col in range(5):
            form_card.grid_columnconfigure(col, weight=1)

        header = tk.Frame(form_card, bg=theme.CARD_BG)
        header.grid(row=0, column=0, columnspan=5, sticky="ew", pady=(0, 8))
        tk.Label(
            header,
            text="Product Details",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(side="left")
        self._mode_label = tk.Label(
            header,
            text="Adding a new product",
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small"],
        )
        self._mode_label.pack(side="right")

        fields = [
            (0, "Product Name *", self._name_var, "entry"),
            (1, "Category *", self._category_var, "combo"),
            (2, "Price ($) *", self._price_var, "entry"),
            (3, "Quantity *", self._qty_var, "entry"),
            (4, "Minimum Stock Level *", self._min_stock_var, "entry"),
        ]
        self._category_combo: ttk.Combobox | None = None
        for col, label_text, var, widget_type in fields:
            pad_r = 10 if col < 4 else 0
            ttk.Label(form_card, text=label_text, style="FieldLabel.TLabel").grid(
                row=1, column=col, sticky="w", padx=(0, pad_r), pady=(0, 3)
            )
            if widget_type == "combo":
                widget = ttk.Combobox(form_card, textvariable=var)
                self._category_combo = widget
            else:
                widget = ttk.Entry(form_card, textvariable=var)
            widget.grid(row=2, column=col, sticky="ew", padx=(0, pad_r), pady=(0, 10))

        action_bar = tk.Frame(form_card, bg=theme.CARD_BG)
        action_bar.grid(row=3, column=0, columnspan=5, sticky="ew")

        ttk.Button(
            action_bar,
            text="Add Product",
            style="Primary.TButton",
            command=self._on_add,
        ).pack(side="left", padx=(0, 8))
        self._update_btn = ttk.Button(
            action_bar,
            text="Update Selected",
            style="SoftBlue.TButton",
            command=self._on_update,
            state="disabled",
        )
        self._update_btn.pack(side="left", padx=(0, 8))
        self._delete_btn = ttk.Button(
            action_bar,
            text="Delete Selected",
            style="Danger.TButton",
            command=self._on_delete,
            state="disabled",
        )
        self._delete_btn.pack(side="left", padx=(0, 8))
        ttk.Button(
            action_bar,
            text="Clear Form",
            style="Secondary.TButton",
            command=self._clear_form,
        ).pack(side="left")

        self._feedback_label = tk.Label(
            action_bar,
            text="",
            bg=theme.CARD_BG,
            fg=theme.GREEN_TEXT,
            font=self._fonts["small_bold"],
            anchor="e",
        )
        self._feedback_label.pack(side="right", fill="x", expand=True, padx=(12, 0))

        list_card = theme.make_card(self, padx=16, pady=12)
        list_card.grid(row=1, column=0, sticky="nsew")
        list_card.grid_columnconfigure(0, weight=1)
        list_card.grid_rowconfigure(2, weight=1)

        controls = tk.Frame(list_card, bg=theme.CARD_BG)
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))

        tk.Label(
            controls,
            text="Products",
            bg=theme.CARD_BG,
            fg=theme.TEXT_PRIMARY,
            font=self._fonts["section"],
        ).pack(side="left", padx=(0, 14))

        ttk.Label(controls, text="Search:", style="FieldLabel.TLabel").pack(side="left", padx=(0, 4))
        search_entry = ttk.Entry(controls, textvariable=self._search_var, width=22)
        search_entry.pack(side="left", padx=(0, 6))
        search_entry.bind("<KeyRelease>", lambda _e: self._load_table())

        ttk.Label(controls, text="By:", style="FieldLabel.TLabel").pack(side="left", padx=(0, 4))
        search_field_combo = ttk.Combobox(
            controls,
            textvariable=self._search_field_var,
            values=("Name", "Category"),
            state="readonly",
            width=10,
        )
        search_field_combo.pack(side="left", padx=(0, 6))
        search_field_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_table())

        ttk.Button(
            controls,
            text="Clear",
            style="Secondary.TButton",
            command=self._clear_search,
        ).pack(side="left", padx=(0, 14))

        sort_order_combo = ttk.Combobox(
            controls,
            textvariable=self._sort_order_var,
            values=("Ascending", "Descending"),
            state="readonly",
            width=11,
        )
        sort_order_combo.pack(side="right")
        sort_order_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_table())

        sort_field_combo = ttk.Combobox(
            controls,
            textvariable=self._sort_field_var,
            values=("Name", "Price", "Quantity"),
            state="readonly",
            width=10,
        )
        sort_field_combo.pack(side="right", padx=(4, 6))
        sort_field_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_table())

        ttk.Label(controls, text="Sort by:", style="FieldLabel.TLabel").pack(side="right")

        self._table_status_label = tk.Label(
            list_card,
            text="",
            bg=theme.CARD_BG,
            fg=theme.TEXT_SECONDARY,
            font=self._fonts["small"],
            anchor="w",
        )
        self._table_status_label.grid(row=1, column=0, sticky="ew", pady=(0, 6))

        table_container = tk.Frame(list_card, bg=theme.CARD_BG)
        table_container.grid(row=2, column=0, sticky="nsew")
        table_container.grid_columnconfigure(0, weight=1)
        table_container.grid_rowconfigure(0, weight=1)

        cols = ("name", "category", "price", "quantity", "min_stock", "status")
        self._tree = ttk.Treeview(
            table_container,
            columns=cols,
            show="headings",
            style="App.Treeview",
            selectmode="browse",
        )
        for col_id, text, width, anchor in (
            ("name", "Product Name", 230, "w"),
            ("category", "Category", 150, "w"),
            ("price", "Price ($)", 120, "e"),
            ("quantity", "Quantity", 90, "center"),
            ("min_stock", "Min Stock", 95, "center"),
            ("status", "Status", 110, "center"),
        ):
            self._tree.heading(col_id, text=text)
            self._tree.column(col_id, width=width, anchor=anchor, minwidth=70)

        self._tree.tag_configure("low", background=theme.AMBER_BG, foreground=theme.AMBER_TEXT)
        self._tree.tag_configure("ok_even", background=theme.WHITE, foreground=theme.TEXT_PRIMARY)
        self._tree.tag_configure("ok_odd", background=theme.TABLE_ALT_ROW, foreground=theme.TEXT_PRIMARY)
        self._tree.bind("<<TreeviewSelect>>", self._on_row_selected)

        y_scroll = ttk.Scrollbar(table_container, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=y_scroll.set)
        self._tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")

    def _set_feedback(self, message: str, *, is_error: bool = False) -> None:
        self._feedback_label.configure(
            text=message,
            fg=theme.RED_PRIMARY if is_error else theme.GREEN_TEXT,
        )

    def _clear_search(self) -> None:
        self._search_var.set("")
        self._search_field_var.set("Name")
        self._load_table()

    def _clear_form(self) -> None:
        self._selected_product_id = None
        self._name_var.set("")
        self._category_var.set("")
        self._price_var.set("")
        self._qty_var.set("")
        self._min_stock_var.set("")
        self._mode_label.configure(text="Adding a new product")
        self._update_btn.configure(state="disabled")
        self._delete_btn.configure(state="disabled")
        self._tree.selection_remove(self._tree.selection())
        self._set_feedback("")

    def _on_row_selected(self, _event: object) -> None:
        selection = self._tree.selection()
        if not selection:
            return
        product_id = int(selection[0])
        product = self._loaded_products.get(product_id)
        if product is None:
            return

        self._selected_product_id = product.product_id
        self._name_var.set(product.name)
        self._category_var.set(product.category)
        self._price_var.set(format_price_for_input(product.price_minor))
        self._qty_var.set(str(product.quantity))
        self._min_stock_var.set(str(product.minimum_stock_level))
        self._mode_label.configure(text=f"Editing '{product.name}' (ID {product.product_id})")
        self._update_btn.configure(state="normal")
        self._delete_btn.configure(state="normal")
        self._set_feedback("")

    def _on_add(self) -> None:
        try:
            product = self._products.add_product(
                name=self._name_var.get(),
                category=self._category_var.get(),
                price=self._price_var.get(),
                quantity=self._qty_var.get(),
                minimum_stock_level=self._min_stock_var.get(),
            )
        except AppError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showerror("Invalid Product Data", str(exc))
            return

        self._clear_form()
        self._on_data_changed()
        self._set_feedback(f"Added '{product.name}'.")
        if product.is_low_stock:
            messagebox.showwarning(
                "Low Stock Notice",
                f"Product '{product.name}' was added with quantity {product.quantity} "
                f"(at or below minimum stock {product.minimum_stock_level}).",
            )

    def _on_update(self) -> None:
        if self._selected_product_id is None:
            messagebox.showinfo("Select Product", "Select a product from the table to update.")
            return

        try:
            product = self._products.update_product(
                self._selected_product_id,
                name=self._name_var.get(),
                category=self._category_var.get(),
                price=self._price_var.get(),
                quantity=self._qty_var.get(),
                minimum_stock_level=self._min_stock_var.get(),
            )
        except AppError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showerror("Update Failed", str(exc))
            return

        self._on_data_changed()
        iid = str(product.product_id)
        if self._tree.exists(iid):
            self._tree.selection_set(iid)
            self._tree.see(iid)
        self._set_feedback(f"Updated '{product.name}'.")
        messagebox.showinfo("Product Updated", f"'{product.name}' has been updated.")

    def _on_delete(self) -> None:
        if self._selected_product_id is None:
            messagebox.showinfo("Select Product", "Select a product from the table to delete.")
            return

        product = self._loaded_products.get(self._selected_product_id)
        product_name = product.name if product else f"ID {self._selected_product_id}"
        confirmed = messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to delete '{product_name}'?\n\nThis action cannot be undone.",
        )
        if not confirmed:
            self._set_feedback("Deletion cancelled.")
            return

        try:
            self._products.delete_product(self._selected_product_id)
        except ProductInUseError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showwarning("Cannot Delete Product", str(exc))
            return
        except AppError as exc:
            self._set_feedback(str(exc), is_error=True)
            messagebox.showerror("Delete Failed", str(exc))
            return

        self._clear_form()
        self._on_data_changed()
        self._set_feedback(f"Deleted '{product_name}'.")
        messagebox.showinfo("Product Deleted", f"'{product_name}' was removed from inventory.")

    def _load_table(self) -> None:
        search_field_map = {"Name": "name", "Category": "category"}
        sort_field_map = {"Name": "name", "Price": "price_minor", "Quantity": "quantity"}

        search_text = self._search_var.get()
        search_field = search_field_map.get(self._search_field_var.get(), "name")
        sort_by = sort_field_map.get(self._sort_field_var.get(), "name")
        descending = self._sort_order_var.get() == "Descending"

        try:
            items = self._products.list_products(
                search_text=search_text,
                search_field=search_field,
                sort_by=sort_by,
                descending=descending,
            )
            if self._category_combo is not None:
                self._category_combo.configure(values=self._products.list_categories())
        except AppError as exc:
            messagebox.showerror("Load Error", str(exc))
            return

        self._loaded_products = {p.product_id: p for p in items}
        for row_id in self._tree.get_children():
            self._tree.delete(row_id)

        for idx, product in enumerate(items):
            if product.is_low_stock:
                tag = "low"
            else:
                tag = "ok_even" if idx % 2 == 0 else "ok_odd"
            self._tree.insert(
                "",
                "end",
                iid=str(product.product_id),
                values=(
                    product.name,
                    product.category,
                    format_currency(product.price_minor),
                    product.quantity,
                    product.minimum_stock_level,
                    product.stock_status_label,
                ),
                tags=(tag,),
            )

        if not items:
            if search_text.strip():
                self._table_status_label.configure(
                    text=f"No products found matching '{search_text.strip()}'."
                )
            else:
                self._table_status_label.configure(
                    text="No products in inventory yet. Use the form above to add one."
                )
        else:
            order_word = "descending" if descending else "ascending"
            low_count = sum(1 for p in items if p.is_low_stock)
            suffix = f" · {low_count} LOW STOCK" if low_count else ""
            self._table_status_label.configure(
                text=f"Showing {len(items)} product(s), sorted by {self._sort_field_var.get().lower()} ({order_word}){suffix}."
            )

    def refresh(self) -> None:
        self._load_table()
