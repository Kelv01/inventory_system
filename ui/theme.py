from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

SIDEBAR_BG = "#063612"
SIDEBAR_HOVER = "#0F4D1E"
SIDEBAR_ACTIVE = "#16802C"
SIDEBAR_MUTED = "#B8D8BE"
SIDEBAR_CARD_BG = "#0A4217"

WORKSPACE_BG = "#F3F6F4"
CARD_BG = "#FFFFFF"
CARD_BORDER = "#D9E3DB"
HEADER_BG = "#E6F4E8"

TEXT_PRIMARY = "#112416"
TEXT_SECONDARY = "#4E6353"
TEXT_MUTED = "#6B7E70"
WHITE = "#FFFFFF"

GREEN_PRIMARY = "#16802C"
GREEN_HOVER = "#116622"
GREEN_SOFT = "#DCFCE7"
GREEN_TEXT = "#166534"

BLUE_SOFT = "#DBEAFE"
BLUE_TEXT = "#1D4ED8"

PURPLE_SOFT = "#EDE9FE"
PURPLE_TEXT = "#6D28D9"

AMBER_BG = "#FEF3C7"
AMBER_BORDER = "#F59E0B"
AMBER_TEXT = "#92400E"

RED_PRIMARY = "#DC2626"
RED_HOVER = "#B91C1C"
RED_SOFT = "#FEE2E2"

TABLE_HEADER_BG = "#EAF5EC"
TABLE_ALT_ROW = "#F9FCFA"
TABLE_SELECT_BG = "#CDEBD3"


def pick_font_family(root: tk.Misc) -> str:
    available = set(tkfont.families(root))
    for candidate in ("Segoe UI", "Inter", "Ubuntu", "Noto Sans", "DejaVu Sans", "Liberation Sans"):
        if candidate in available:
            return candidate
    return "TkDefaultFont"


def apply_theme(root: tk.Tk) -> dict[str, tuple[str, ...]]:
    family = pick_font_family(root)
    fonts: dict[str, tuple[str, ...]] = {
        "brand": (family, 16, "bold"),
        "brand_sub": (family, 9),
        "nav": (family, 10, "bold"),
        "hero_title": (family, 18, "bold"),
        "hero_sub": (family, 10),
        "kpi_label": (family, 9),
        "kpi_value": (family, 17, "bold"),
        "section": (family, 12, "bold"),
        "body": (family, 10),
        "body_bold": (family, 10, "bold"),
        "small": (family, 9),
        "small_bold": (family, 9, "bold"),
        "total": (family, 15, "bold"),
    }

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    style.configure(".", background=WORKSPACE_BG, foreground=TEXT_PRIMARY, font=fonts["body"])
    style.configure("Workspace.TFrame", background=WORKSPACE_BG)
    style.configure("Card.TFrame", background=CARD_BG)
    style.configure("Header.TFrame", background=HEADER_BG)

    style.configure("Section.TLabel", background=CARD_BG, foreground=TEXT_PRIMARY, font=fonts["section"])
    style.configure("CardBody.TLabel", background=CARD_BG, foreground=TEXT_PRIMARY, font=fonts["body"])
    style.configure("CardMuted.TLabel", background=CARD_BG, foreground=TEXT_SECONDARY, font=fonts["small"])
    style.configure("FieldLabel.TLabel", background=CARD_BG, foreground=TEXT_SECONDARY, font=fonts["small_bold"])

    style.configure(
        "Primary.TButton",
        background=GREEN_PRIMARY,
        foreground=WHITE,
        font=fonts["body_bold"],
        padding=(12, 7),
        borderwidth=0,
        focuscolor=GREEN_PRIMARY,
    )
    style.map(
        "Primary.TButton",
        background=[("active", GREEN_HOVER), ("disabled", "#9CC2A4")],
        foreground=[("disabled", "#F0F5F1")],
    )

    style.configure(
        "Secondary.TButton",
        background="#EDF3EE",
        foreground=TEXT_PRIMARY,
        font=fonts["body_bold"],
        padding=(12, 7),
        borderwidth=1,
        bordercolor=CARD_BORDER,
    )
    style.map("Secondary.TButton", background=[("active", "#DDE8DF")])

    style.configure(
        "SoftBlue.TButton",
        background=BLUE_SOFT,
        foreground=BLUE_TEXT,
        font=fonts["body_bold"],
        padding=(12, 10),
        borderwidth=0,
    )
    style.map("SoftBlue.TButton", background=[("active", "#BFDBFE")])

    style.configure(
        "SoftPurple.TButton",
        background=PURPLE_SOFT,
        foreground=PURPLE_TEXT,
        font=fonts["body_bold"],
        padding=(12, 10),
        borderwidth=0,
    )
    style.map("SoftPurple.TButton", background=[("active", "#DDD6FE")])

    style.configure(
        "Danger.TButton",
        background=RED_PRIMARY,
        foreground=WHITE,
        font=fonts["body_bold"],
        padding=(12, 7),
        borderwidth=0,
    )
    style.map(
        "Danger.TButton",
        background=[("active", RED_HOVER), ("disabled", "#E5B4B4")],
    )

    style.configure("TEntry", fieldbackground=WHITE, foreground=TEXT_PRIMARY, padding=5, bordercolor=CARD_BORDER)
    style.configure("TCombobox", fieldbackground=WHITE, foreground=TEXT_PRIMARY, padding=5, bordercolor=CARD_BORDER)

    style.configure(
        "App.Treeview",
        background=WHITE,
        fieldbackground=WHITE,
        foreground=TEXT_PRIMARY,
        rowheight=30,
        borderwidth=1,
        bordercolor=CARD_BORDER,
        font=fonts["body"],
    )
    style.configure(
        "App.Treeview.Heading",
        background=TABLE_HEADER_BG,
        foreground=TEXT_PRIMARY,
        font=fonts["small_bold"],
        padding=(8, 7),
        borderwidth=0,
        relief="flat",
    )
    style.map(
        "App.Treeview.Heading",
        background=[("active", "#D7ECDB")],
    )
    style.map(
        "App.Treeview",
        background=[("selected", TABLE_SELECT_BG)],
        foreground=[("selected", TEXT_PRIMARY)],
    )

    return fonts


def make_card(parent: tk.Widget, *, padx: int = 16, pady: int = 14, bg: str = CARD_BG) -> tk.Frame:
    outer = tk.Frame(
        parent,
        bg=bg,
        highlightthickness=1,
        highlightbackground=CARD_BORDER,
        highlightcolor=CARD_BORDER,
        padx=padx,
        pady=pady,
    )
    return outer


def draw_hanger_logo(canvas: tk.Canvas, color: str = "#E2C044") -> None:
    canvas.delete("all")
    canvas.create_arc(22, 4, 34, 16, start=310, extent=230, style="arc", outline=color, width=2.5)
    canvas.create_line(28, 16, 28, 21, fill=color, width=2.5)
    canvas.create_line(28, 21, 7, 36, fill=color, width=2.5, capstyle="round")
    canvas.create_line(28, 21, 49, 36, fill=color, width=2.5, capstyle="round")
    canvas.create_line(7, 36, 49, 36, fill=color, width=2.5, capstyle="round")
