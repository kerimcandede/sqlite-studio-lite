"""Modern light IDE theme and typography helpers for SQLite Studio Lite."""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk


COLORS = {
    "bg": "#f1f5f9",           # App window chrome (slate-100)
    "surface": "#ffffff",      # Cards, tables, editors
    "surface_alt": "#f8fafc",  # Alternating rows, headers, consoles (slate-50)
    "surface_hover": "#e2e8f0",
    "border": "#cbd5e1",       # Input / strong borders (slate-300)
    "border_light": "#e2e8f0", # Card / divider borders (slate-200)
    "text": "#0f172a",         # Primary ink (slate-900)
    "text_secondary": "#334155",  # Secondary ink (slate-700)
    "text_muted": "#64748b",   # Muted labels (slate-500)
    "accent": "#2563eb",       # Primary royal blue (blue-600)
    "accent_hover": "#1d4ed8", # blue-700
    "accent_pressed": "#1e40af",  # blue-800
    "accent_soft": "#eff6ff",  # blue-50
    "selection": "#dbeafe",    # blue-100
    "danger": "#dc2626",       # red-600
    "danger_hover": "#b91c1c", # red-700
    "danger_soft": "#fef2f2",  # red-50
    "danger_border": "#fecaca",  # red-200
    "success": "#15803d",      # green-700
    "success_soft": "#dcfce7", # green-100
    "gutter_bg": "#f8fafc",
    "gutter_fg": "#94a3b8",
    "current_line": "#f1f5f9",
    "keyword": "#1d4ed8",
    "number": "#7c3aed",
    "string": "#15803d",
    "comment": "#64748b",
}


def pick_font(root, candidates, fallback):
    """Return the first installed font family from candidates."""
    try:
        available = set(tkfont.families(root))
    except tk.TclError:
        return fallback
    for name in candidates:
        if name in available:
            return name
    return fallback


def get_fonts(root):
    ui = pick_font(root, ("Segoe UI", "Helvetica", "Arial"), "Arial")
    mono = pick_font(
        root, ("Cascadia Mono", "Cascadia Code", "Consolas", "Courier New"), "Courier"
    )
    return {
        "ui": (ui, 9),
        "ui_bold": (ui, 9, "bold"),
        "ui_sm": (ui, 8),
        "ui_sm_bold": (ui, 8, "bold"),
        "ui_lg": (ui, 11, "bold"),
        "brand": (ui, 11, "bold"),
        "empty_title": (ui, 13, "bold"),
        "empty_sub": (ui, 9),
        "mono": (mono, 10),
        "mono_sm": (mono, 9),
        "mono_bold": (mono, 10, "bold"),
        "mono_italic": (mono, 10, "italic"),
        "gutter": (mono, 9),
    }


def apply_theme(root):
    """Apply the SQLite Studio Lite modern light theme and return font dict."""
    fonts = get_fonts(root)
    c = COLORS

    root.configure(background=c["bg"])

    # Clean popdown menus / Combobox dropdown list styling
    root.option_add("*TCombobox*Listbox.background", c["surface"])
    root.option_add("*TCombobox*Listbox.foreground", c["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", c["selection"])
    root.option_add("*TCombobox*Listbox.selectForeground", c["text"])
    root.option_add("*TCombobox*Listbox.font", fonts["ui"])
    root.option_add("*Menu.background", c["surface"])
    root.option_add("*Menu.foreground", c["text"])
    root.option_add("*Menu.activeBackground", c["selection"])
    root.option_add("*Menu.activeForeground", c["text"])

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    # Base defaults
    style.configure(
        ".",
        background=c["bg"],
        foreground=c["text"],
        font=fonts["ui"],
        borderwidth=0,
        focuscolor=c["accent"],
    )

    # Frames & cards
    style.configure("TFrame", background=c["bg"])
    style.configure("Surface.TFrame", background=c["surface"])
    style.configure("SurfaceAlt.TFrame", background=c["surface_alt"])
    style.configure("Border.TFrame", background=c["border_light"])
    style.configure("Divider.TFrame", background=c["border_light"])
    style.configure("TopBar.TFrame", background=c["surface"])
    style.configure("StatusBar.TFrame", background=c["surface"])

    # Labels
    style.configure("TLabel", background=c["bg"], foreground=c["text"], font=fonts["ui"])
    style.configure(
        "Surface.TLabel",
        background=c["surface"],
        foreground=c["text"],
        font=fonts["ui"],
    )
    style.configure(
        "SurfaceAlt.TLabel",
        background=c["surface_alt"],
        foreground=c["text_secondary"],
        font=fonts["ui"],
    )
    style.configure(
        "Muted.TLabel",
        background=c["surface"],
        foreground=c["text_muted"],
        font=fonts["ui_sm"],
    )
    style.configure(
        "Brand.TLabel",
        background=c["surface"],
        foreground=c["text"],
        font=fonts["brand"],
    )
    style.configure(
        "BrandIcon.TLabel",
        background=c["accent"],
        foreground="#ffffff",
        font=fonts["ui_sm_bold"],
        padding=(6, 3),
    )
    style.configure(
        "Section.TLabel",
        background=c["surface"],
        foreground=c["text_muted"],
        font=fonts["ui_sm_bold"],
    )
    style.configure(
        "CardTitle.TLabel",
        background=c["surface"],
        foreground=c["text"],
        font=fonts["ui_lg"],
    )
    style.configure(
        "Badge.TLabel",
        background=c["accent_soft"],
        foreground=c["accent"],
        font=fonts["ui_sm_bold"],
        padding=(8, 2),
    )
    style.configure(
        "BadgeMuted.TLabel",
        background=c["surface_alt"],
        foreground=c["text_muted"],
        font=fonts["ui_sm_bold"],
        padding=(8, 2),
    )
    style.configure(
        "StatusOk.TLabel",
        background=c["success_soft"],
        foreground=c["success"],
        font=fonts["ui_sm_bold"],
        padding=(10, 3),
    )
    style.configure(
        "StatusOff.TLabel",
        background=c["bg"],
        foreground=c["text_muted"],
        font=fonts["ui_sm_bold"],
        padding=(10, 3),
    )
    style.configure(
        "StatusBar.TLabel",
        background=c["surface"],
        foreground=c["text_secondary"],
        font=fonts["ui_sm"],
        padding=(10, 5),
    )
    style.configure(
        "StatusRight.TLabel",
        background=c["surface"],
        foreground=c["text_muted"],
        font=fonts["ui_sm"],
        padding=(10, 5),
    )
    style.configure(
        "EmptyTitle.TLabel",
        background=c["surface"],
        foreground=c["text"],
        font=fonts["empty_title"],
    )
    style.configure(
        "EmptySub.TLabel",
        background=c["surface"],
        foreground=c["text_muted"],
        font=fonts["empty_sub"],
    )
    style.configure(
        "EmptyIcon.TLabel",
        background=c["accent_soft"],
        foreground=c["accent"],
        font=(fonts["ui"][0], 20, "bold"),
        padding=(16, 10),
    )

    # Secondary button (default)
    style.configure(
        "TButton",
        background=c["surface"],
        foreground=c["text_secondary"],
        font=fonts["ui_bold"],
        padding=(12, 6),
        borderwidth=1,
        relief="solid",
        bordercolor=c["border"],
        lightcolor=c["surface"],
        darkcolor=c["surface"],
    )
    style.map(
        "TButton",
        background=[
            ("disabled", c["surface_alt"]),
            ("pressed", c["surface_hover"]),
            ("active", c["surface_alt"]),
        ],
        foreground=[
            ("disabled", "#94a3b8"),
            ("active", c["text"]),
        ],
        bordercolor=[
            ("disabled", c["border_light"]),
            ("active", "#94a3b8"),
        ],
    )

    # Primary accent button
    style.configure(
        "Primary.TButton",
        background=c["accent"],
        foreground="#ffffff",
        font=fonts["ui_bold"],
        padding=(14, 6),
        borderwidth=1,
        relief="solid",
        bordercolor=c["accent"],
        lightcolor=c["accent"],
        darkcolor=c["accent"],
    )
    style.map(
        "Primary.TButton",
        background=[
            ("disabled", "#93c5fd"),
            ("pressed", c["accent_pressed"]),
            ("active", c["accent_hover"]),
        ],
        foreground=[
            ("disabled", "#eff6ff"),
            ("active", "#ffffff"),
        ],
        bordercolor=[
            ("disabled", "#93c5fd"),
            ("pressed", c["accent_pressed"]),
            ("active", c["accent_hover"]),
        ],
    )

    # Danger button (subtle red tint)
    style.configure(
        "Danger.TButton",
        background=c["danger_soft"],
        foreground=c["danger"],
        font=fonts["ui_bold"],
        padding=(12, 6),
        borderwidth=1,
        relief="solid",
        bordercolor=c["danger_border"],
        lightcolor=c["danger_soft"],
        darkcolor=c["danger_soft"],
    )
    style.map(
        "Danger.TButton",
        background=[
            ("disabled", c["surface_alt"]),
            ("pressed", "#fee2e2"),
            ("active", c["danger"]),
        ],
        foreground=[
            ("disabled", "#94a3b8"),
            ("active", "#ffffff"),
        ],
        bordercolor=[
            ("disabled", c["border_light"]),
            ("active", c["danger"]),
        ],
    )

    # Ghost / toolbar button
    style.configure(
        "Ghost.TButton",
        background=c["surface"],
        foreground=c["text_secondary"],
        font=fonts["ui_bold"],
        padding=(10, 5),
        borderwidth=1,
        relief="solid",
        bordercolor=c["surface"],
        lightcolor=c["surface"],
        darkcolor=c["surface"],
    )
    style.map(
        "Ghost.TButton",
        background=[
            ("disabled", c["surface"]),
            ("pressed", c["surface_hover"]),
            ("active", c["bg"]),
        ],
        foreground=[
            ("disabled", "#cbd5e1"),
            ("active", c["text"]),
        ],
        bordercolor=[
            ("disabled", c["surface"]),
            ("active", c["border_light"]),
        ],
    )

    # Compact dialog/row button
    style.configure(
        "Small.TButton",
        background=c["surface"],
        foreground=c["text_secondary"],
        font=fonts["ui_sm_bold"],
        padding=(8, 4),
        borderwidth=1,
        relief="solid",
        bordercolor=c["border"],
        lightcolor=c["surface"],
        darkcolor=c["surface"],
    )
    style.map(
        "Small.TButton",
        background=[("active", c["surface_alt"]), ("pressed", c["surface_hover"])],
        foreground=[("active", c["text"])],
    )

    # Notebook & tabs
    style.configure(
        "TNotebook",
        background=c["bg"],
        borderwidth=0,
        tabmargins=(0, 0, 0, 0),
    )
    style.configure(
        "TNotebook.Tab",
        background=c["bg"],
        foreground=c["text_muted"],
        font=fonts["ui_bold"],
        padding=(16, 8),
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[
            ("selected", c["surface"]),
            ("active", c["surface_alt"]),
        ],
        foreground=[
            ("selected", c["accent"]),
            ("active", c["text"]),
        ],
        padding=[("selected", (16, 8))],
    )
    # Remove ugly dotted focus border on tabs
    style.layout(
        "TNotebook.Tab",
        [
            (
                "Notebook.tab",
                {
                    "sticky": "nswe",
                    "children": [
                        (
                            "Notebook.padding",
                            {
                                "side": "top",
                                "sticky": "nswe",
                                "children": [
                                    (
                                        "Notebook.label",
                                        {"side": "top", "sticky": ""},
                                    )
                                ],
                            },
                        )
                    ],
                },
            )
        ],
    )

    # Treeview (Data Browser & Query Results)
    style.configure(
        "Treeview",
        background=c["surface"],
        fieldbackground=c["surface"],
        foreground=c["text"],
        font=fonts["ui"],
        rowheight=28,
        borderwidth=0,
        relief="flat",
    )
    style.map(
        "Treeview",
        background=[("selected", c["selection"])],
        foreground=[("selected", c["text"])],
    )
    style.configure(
        "Treeview.Heading",
        background=c["surface_alt"],
        foreground=c["text_secondary"],
        font=fonts["ui_sm_bold"],
        padding=(10, 7),
        borderwidth=1,
        relief="flat",
        bordercolor=c["border_light"],
        lightcolor=c["surface_alt"],
        darkcolor=c["surface_alt"],
    )
    style.map(
        "Treeview.Heading",
        background=[("active", c["bg"])],
        foreground=[("active", c["text"])],
    )

    # Sidebar Explorer Treeview
    style.configure(
        "Sidebar.Treeview",
        background=c["surface"],
        fieldbackground=c["surface"],
        foreground=c["text"],
        font=fonts["ui"],
        rowheight=30,
        borderwidth=0,
        relief="flat",
        indent=18,
    )
    style.map(
        "Sidebar.Treeview",
        background=[("selected", c["accent_soft"])],
        foreground=[("selected", c["accent"])],
    )

    # Slim modern scrollbars
    style.configure(
        "Vertical.TScrollbar",
        background=c["border"],
        troughcolor=c["surface_alt"],
        bordercolor=c["surface_alt"],
        lightcolor=c["border"],
        darkcolor=c["border"],
        arrowsize=0,
        width=10,
        relief="flat",
    )
    style.map(
        "Vertical.TScrollbar",
        background=[("active", "#94a3b8"), ("pressed", "#64748b")],
    )
    style.configure(
        "Horizontal.TScrollbar",
        background=c["border"],
        troughcolor=c["surface_alt"],
        bordercolor=c["surface_alt"],
        lightcolor=c["border"],
        darkcolor=c["border"],
        arrowsize=0,
        width=10,
        relief="flat",
    )
    style.map(
        "Horizontal.TScrollbar",
        background=[("active", "#94a3b8"), ("pressed", "#64748b")],
    )

    # Remove clunky scrollbar arrow buttons cleanly
    style.layout(
        "Vertical.TScrollbar",
        [
            (
                "Vertical.Scrollbar.trough",
                {
                    "sticky": "ns",
                    "children": [
                        (
                            "Vertical.Scrollbar.thumb",
                            {"expand": "1", "sticky": "nswe"},
                        )
                    ],
                },
            )
        ],
    )
    style.layout(
        "Horizontal.TScrollbar",
        [
            (
                "Horizontal.Scrollbar.trough",
                {
                    "sticky": "ew",
                    "children": [
                        (
                            "Horizontal.Scrollbar.thumb",
                            {"expand": "1", "sticky": "nswe"},
                        )
                    ],
                },
            )
        ],
    )

    # Entry & Combobox
    style.configure(
        "TEntry",
        fieldbackground=c["surface"],
        foreground=c["text"],
        bordercolor=c["border"],
        lightcolor=c["border"],
        darkcolor=c["border"],
        insertcolor=c["accent"],
        padding=(8, 6),
        relief="solid",
        borderwidth=1,
    )
    style.map(
        "TEntry",
        bordercolor=[("focus", c["accent"]), ("active", "#94a3b8")],
    )

    style.configure(
        "TCombobox",
        fieldbackground=c["surface"],
        background=c["surface_alt"],
        foreground=c["text"],
        arrowcolor=c["text_secondary"],
        bordercolor=c["border"],
        lightcolor=c["border"],
        darkcolor=c["border"],
        padding=(8, 5),
        relief="solid",
        borderwidth=1,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", c["surface"])],
        selectbackground=[("readonly", c["surface"])],
        selectforeground=[("readonly", c["text"])],
        bordercolor=[("focus", c["accent"]), ("active", "#94a3b8")],
    )

    # Checkbutton
    style.configure(
        "TCheckbutton",
        background=c["surface"],
        foreground=c["text_secondary"],
        font=fonts["ui"],
        indicatorcolor=c["surface"],
        indicatorbackground=c["surface"],
    )
    style.map(
        "TCheckbutton",
        background=[("active", c["surface"])],
        indicatorcolor=[("selected", c["accent"])],
    )

    # LabelFrame & PanedWindow
    style.configure(
        "TLabelframe",
        background=c["surface"],
        bordercolor=c["border_light"],
        lightcolor=c["border_light"],
        darkcolor=c["border_light"],
        borderwidth=1,
        relief="solid",
    )
    style.configure(
        "TLabelframe.Label",
        background=c["surface"],
        foreground=c["text_muted"],
        font=fonts["ui_sm_bold"],
    )
    style.configure(
        "TPanedwindow",
        background=c["bg"],
    )
    style.configure(
        "Sash",
        sashthickness=6,
        gripcount=0,
        background=c["bg"],
    )

    return fonts


def center_window(window, parent):
    """Center a Toplevel dialog neatly over its parent window."""
    window.update_idletasks()
    w = window.winfo_width()
    h = window.winfo_height()
    px = parent.winfo_rootx()
    py = parent.winfo_rooty()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    x = max(0, px + (pw - w) // 2)
    y = max(0, py + (ph - h) // 2)
    window.geometry(f"+{x}+{y}")
