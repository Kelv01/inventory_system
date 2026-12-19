from __future__ import annotations

import tkinter as tk
from datetime import datetime
from tkinter import messagebox

from inventory_management.services.inventory_service import InventoryService
from inventory_management.services.product_service import ProductService
from inventory_management.services.sales_service import SalesService
from inventory_management.ui import theme
from inventory_management.ui.dashboard_view import DashboardView
from inventory_management.ui.products_view import ProductsView
from inventory_management.ui.sales_history_view import SalesHistoryView
from inventory_management.ui.sales_view import SalesView


class InventoryApp:

    def __init__(
        self,
        root: tk.Tk,
        *,
        product_service: ProductService,
        sales_service: SalesService,
        inventory_service: InventoryService,
    ) -> None:
        self.root = root
        self.product_service = product_service
        self.sales_service = sales_service
        self.inventory_service = inventory_service

        self.root.title("Inventory Manager")
        self.root.geometry("1220x760")
        self.root.minsize(980, 640)
        self.root.configure(bg=theme.WORKSPACE_BG)

        self.fonts = theme.apply_theme(self.root)
        self._nav_buttons: dict[str, tk.Button] = {}
        self._views: dict[str, tk.Frame] = {}
        self._active_view_key = ""
        self._clock_after_id: str | None = None

        self._build_layout()
        self._update_clock()
        self.show_view("dashboard")
        self.root.protocol("WM_DELETE_WINDOW", self.on_exit)

    def _build_layout(self) -> None:
        self.root.grid_columnconfigure(1, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        sidebar = tk.Frame(self.root, bg=theme.SIDEBAR_BG, width=215)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        brand_frame = tk.Frame(sidebar, bg=theme.SIDEBAR_BG)
        brand_frame.pack(fill="x", pady=(22, 18), padx=14)

        logo = tk.Canvas(
            brand_frame,
            width=56,
            height=42,
            bg=theme.SIDEBAR_BG,
            highlightthickness=0,
        )
        logo.pack(anchor="center")
        theme.draw_hanger_logo(logo)

        tk.Label(
            brand_frame,
            text="Inventory Manager",
            bg=theme.SIDEBAR_BG,
            fg=theme.WHITE,
            font=self.fonts["brand"],
            wraplength=180,
            justify="center",
        ).pack(anchor="center", pady=(6, 0))

        nav_items = [
            ("dashboard", "Dashboard"),
            ("products", "Products"),
            ("new_sale", "Record Sale"),
            ("sales_history", "Sales History"),
        ]
        for key, label in nav_items:
            btn = tk.Button(
                sidebar,
                text=f"  {label}",
                anchor="w",
                bg=theme.SIDEBAR_BG,
                fg=theme.WHITE,
                activebackground=theme.SIDEBAR_HOVER,
                activeforeground=theme.WHITE,
                relief="flat",
                borderwidth=0,
                font=self.fonts["nav"],
                padx=16,
                pady=11,
                cursor="hand2",
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=12, pady=3)
            self._nav_buttons[key] = btn

        tk.Frame(sidebar, bg=theme.SIDEBAR_BG).pack(fill="both", expand=True)

        exit_btn = tk.Button(
            sidebar,
            text="  Exit",
            anchor="w",
            bg=theme.SIDEBAR_BG,
            fg=theme.SIDEBAR_MUTED,
            activebackground=theme.SIDEBAR_HOVER,
            activeforeground=theme.WHITE,
            relief="flat",
            borderwidth=0,
            font=self.fonts["nav"],
            padx=16,
            pady=10,
            cursor="hand2",
            command=self.on_exit,
        )
        exit_btn.pack(fill="x", padx=12, pady=(0, 12))

        footer_card = tk.Frame(
            sidebar,
            bg=theme.SIDEBAR_CARD_BG,
            highlightthickness=1,
            highlightbackground="#1B5E28",
            padx=10,
            pady=12,
        )
        footer_card.pack(fill="x", padx=14, pady=(0, 18))
        tk.Label(
            footer_card,
            text="Smart Stock.\nHappy Customers.",
            bg=theme.SIDEBAR_CARD_BG,
            fg=theme.WHITE,
            font=self.fonts["small_bold"],
            justify="center",
        ).pack(anchor="center")

        main_area = tk.Frame(self.root, bg=theme.WORKSPACE_BG)
        main_area.grid(row=0, column=1, sticky="nsew", padx=18, pady=14)
        main_area.grid_columnconfigure(0, weight=1)
        main_area.grid_rowconfigure(1, weight=1)

        header = tk.Frame(
            main_area,
            bg=theme.HEADER_BG,
            highlightthickness=1,
            highlightbackground=theme.CARD_BORDER,
            padx=20,
            pady=12,
        )
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.grid_columnconfigure(0, weight=1)

        title_col = tk.Frame(header, bg=theme.HEADER_BG)
        title_col.grid(row=0, column=0, sticky="w")
        tk.Label(
            title_col,
            text="Welcome, Business Owner!",
            bg=theme.HEADER_BG,
            fg=theme.TEXT_PRIMARY,
            font=self.fonts["hero_title"],
        ).pack(anchor="w")
        self._subtitle_label = tk.Label(
            title_col,
            text="Manage your clothing inventory with ease",
            bg=theme.HEADER_BG,
            fg=theme.TEXT_SECONDARY,
            font=self.fonts["hero_sub"],
        )
        self._subtitle_label.pack(anchor="w", pady=(2, 0))

        clock_col = tk.Frame(header, bg=theme.HEADER_BG)
        clock_col.grid(row=0, column=1, sticky="e")
        self._date_label = tk.Label(
            clock_col,
            text="",
            bg=theme.HEADER_BG,
            fg=theme.TEXT_SECONDARY,
            font=self.fonts["small"],
        )
        self._date_label.pack(anchor="e")
        self._time_label = tk.Label(
            clock_col,
            text="",
            bg=theme.HEADER_BG,
            fg=theme.TEXT_PRIMARY,
            font=self.fonts["body_bold"],
        )
        self._time_label.pack(anchor="e")

        self._content_frame = tk.Frame(main_area, bg=theme.WORKSPACE_BG)
        self._content_frame.grid(row=1, column=0, sticky="nsew")
        self._content_frame.grid_columnconfigure(0, weight=1)
        self._content_frame.grid_rowconfigure(0, weight=1)

        self._views["dashboard"] = DashboardView(
            self._content_frame,
            fonts=self.fonts,
            inventory_service=self.inventory_service,
            sales_service=self.sales_service,
            on_navigate=self.show_view,
        )
        self._views["products"] = ProductsView(
            self._content_frame,
            fonts=self.fonts,
            product_service=self.product_service,
            on_data_changed=self.refresh_all,
        )
        self._views["new_sale"] = SalesView(
            self._content_frame,
            fonts=self.fonts,
            product_service=self.product_service,
            sales_service=self.sales_service,
            on_data_changed=self.refresh_all,
        )
        self._views["sales_history"] = SalesHistoryView(
            self._content_frame,
            fonts=self.fonts,
            sales_service=self.sales_service,
        )

        for view in self._views.values():
            view.grid(row=0, column=0, sticky="nsew")

    def _update_clock(self) -> None:
        now = datetime.now()
        self._date_label.configure(text=now.strftime("%a, %b %d, %Y"))
        self._time_label.configure(text=now.strftime("%I:%M %p"))
        self._clock_after_id = self.root.after(15000, self._update_clock)

    def show_view(self, view_key: str) -> None:
        if view_key not in self._views:
            return
        self._active_view_key = view_key
        subtitles = {
            "dashboard": "Inventory value, low-stock alerts, and recent activity",
            "products": "Add, edit, delete, search, and sort clothing products",
            "new_sale": "Build a sale with one or more products and commit atomically",
            "sales_history": "Review recorded sales and preserved historical prices",
        }
        self._subtitle_label.configure(text=subtitles.get(view_key, ""))

        for key, btn in self._nav_buttons.items():
            if key == view_key:
                btn.configure(bg=theme.SIDEBAR_ACTIVE, fg=theme.WHITE)
            else:
                btn.configure(bg=theme.SIDEBAR_BG, fg=theme.WHITE)

        view = self._views[view_key]
        view.tkraise()
        if hasattr(view, "refresh"):
            view.refresh()

    def refresh_all(self) -> None:
        for view in self._views.values():
            if hasattr(view, "refresh"):
                view.refresh()

    def on_exit(self) -> None:
        if self._clock_after_id is not None:
            try:
                self.root.after_cancel(self._clock_after_id)
            except tk.TclError:
                pass
            self._clock_after_id = None
        self.root.destroy()

    @staticmethod
    def show_error(title: str, message: str) -> None:
        messagebox.showerror(title, message)
