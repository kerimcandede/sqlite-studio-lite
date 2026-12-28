import sqlite3
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os

from database import DatabaseManager
from table_manager import TablePanel, list_tables
from data_manager import DataPanel
from sql_editor import SQLPanel
from theme import COLORS, apply_theme


class DatabaseApp:

    def __init__(self, root):
        self.root = root
        self.db = DatabaseManager()
        self.db.undo.on_change = self.update_undo_menu

        self.fonts = apply_theme(self.root)

        self.root.title("SQLite Studio Lite")
        self.root.geometry("1200x760")
        self.root.minsize(920, 600)

        self.create_menu()
        self.create_layout()
        self.tables = TablePanel(self.db, self.database_tree, self.status_bar)
        self.data_panel = DataPanel(
            self.db,
            self.data_frame,
            self.database_tree,
            self.status_bar,
            on_show=self._hide_empty_state,
            on_clear=self._show_empty_state,
        )
        self.sql_panel = SQLPanel(
            self.db,
            self.sql_frame,
            self.status_bar,
            on_database_modified=self.on_sql_database_modified,
            fonts=self.fonts,
        )

        self.root.bind("<Control-z>", self._on_undo_shortcut)
        self.root.bind("<Control-Z>", self._on_undo_shortcut)
        self.root.protocol("WM_DELETE_WINDOW", self.exit_application)

    # MENU BAR
    def create_menu(self):
        menu_bar = tk.Menu(self.root)

        # File Menu
        file_menu = tk.Menu(menu_bar, tearoff=0)
        file_menu.add_command(label="New Database", command=self.new_database)
        file_menu.add_command(label="Open Database", command=self.open_database)
        file_menu.add_separator()
        file_menu.add_command(label="Close Database", command=self.close_database)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.exit_application)

        menu_bar.add_cascade(label="File", menu=file_menu)

        # Edit Menu
        self.edit_menu = tk.Menu(menu_bar, tearoff=0)
        self.edit_menu.add_command(
            label="Undo",
            accelerator="Ctrl+Z",
            state="disabled",
            command=self.undo_last_action,
        )

        menu_bar.add_cascade(label="Edit", menu=self.edit_menu)

        # View Menu
        view_menu = tk.Menu(menu_bar, tearoff=0)
        view_menu.add_command(label="Refresh", command=lambda: self.tables.refresh())

        menu_bar.add_cascade(label="View", menu=view_menu)

        # Tools Menu
        tools_menu = tk.Menu(menu_bar, tearoff=0)
        tools_menu.add_command(label="SQL Editor", command=self.show_sql_tab)

        menu_bar.add_cascade(label="Tools", menu=tools_menu)

        # Help Menu
        help_menu = tk.Menu(menu_bar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)

        menu_bar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menu_bar)

    # MAIN LAYOUT
    def create_layout(self):
        # Top App Header / Toolbar
        topbar = ttk.Frame(self.root, style="TopBar.TFrame", padding=(14, 9))
        topbar.pack(side="top", fill="x")

        brand = ttk.Frame(topbar, style="TopBar.TFrame")
        brand.pack(side="left")
        ttk.Label(brand, text="SQL", style="BrandIcon.TLabel").pack(
            side="left", padx=(0, 8)
        )
        ttk.Label(brand, text="SQLite Studio Lite", style="Brand.TLabel").pack(
            side="left"
        )

        # Quick action buttons
        actions = ttk.Frame(topbar, style="TopBar.TFrame")
        actions.pack(side="left", padx=(24, 0))

        ttk.Button(
            actions, text="New DB", style="Ghost.TButton", command=self.new_database
        ).pack(side="left", padx=(0, 4))
        ttk.Button(
            actions, text="Open DB", style="Ghost.TButton", command=self.open_database
        ).pack(side="left", padx=(0, 4))

        sep = tk.Frame(actions, width=1, height=18, bg=COLORS["border_light"])
        sep.pack(side="left", padx=8)

        self.undo_toolbar_btn = ttk.Button(
            actions,
            text="Undo",
            style="Ghost.TButton",
            state="disabled",
            command=self.undo_last_action,
        )
        self.undo_toolbar_btn.pack(side="left", padx=(0, 4))

        ttk.Button(
            actions,
            text="Refresh",
            style="Ghost.TButton",
            command=lambda: self.tables.refresh(),
        ).pack(side="left")

        # Connection status pill on the right
        self.conn_pill = ttk.Label(
            topbar,
            text="●  No database open",
            style="StatusOff.TLabel",
        )
        self.conn_pill.pack(side="right")

        # Subtle bottom border under top bar
        tk.Frame(self.root, height=1, bg=COLORS["border_light"]).pack(
            side="top", fill="x"
        )

        # Modern Bottom Status Bar (pack before main so it stays anchored)
        tk.Frame(self.root, height=1, bg=COLORS["border_light"]).pack(
            side="bottom", fill="x"
        )
        status_container = ttk.Frame(self.root, style="StatusBar.TFrame")
        status_container.pack(side="bottom", fill="x")

        self.status_bar = ttk.Label(
            status_container,
            text="Ready | No database opened",
            style="StatusBar.TLabel",
            anchor="w",
        )
        self.status_bar.pack(side="left", fill="x", expand=True)

        self.status_right = ttk.Label(
            status_container,
            text="SQLite",
            style="StatusRight.TLabel",
            anchor="e",
        )
        self.status_right.pack(side="right")

        # Main workspace with draggable horizontal splitter
        main_frame = ttk.Frame(self.root, padding=(12, 12, 12, 10))
        main_frame.pack(fill="both", expand=True)

        self.main_paned = ttk.PanedWindow(main_frame, orient="horizontal")
        self.main_paned.pack(fill="both", expand=True)

        # Left Sidebar Card (Database Explorer)
        left_border = ttk.Frame(self.main_paned, style="Border.TFrame", padding=1)
        left_card = ttk.Frame(left_border, style="Surface.TFrame", padding=12)
        left_card.pack(fill="both", expand=True)
        self.main_paned.add(left_border, weight=0)

        left_header = ttk.Frame(left_card, style="Surface.TFrame")
        left_header.pack(fill="x", pady=(0, 10))
        ttk.Label(
            left_header, text="DATABASE EXPLORER", style="Section.TLabel"
        ).pack(side="left")

        tree_container = ttk.Frame(left_card, style="Surface.TFrame")
        tree_container.pack(fill="both", expand=True)

        self.database_tree = ttk.Treeview(
            tree_container,
            show="tree",
            style="Sidebar.Treeview",
            height=22,
        )
        self.database_tree.column("#0", width=220, minwidth=170)
        self.database_tree.pack(fill="both", expand=True)

        self.database_tree.insert(
            "",
            "end",
            text="No database opened",
            iid="placeholder",
        )

        # Right Workspace Panel
        right_frame = ttk.Frame(self.main_paned)
        self.main_paned.add(right_frame, weight=1)

        # Notebook tabs
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill="both", expand=True)

        # Data Browser tab card
        data_outer = ttk.Frame(self.notebook, style="Border.TFrame", padding=1)
        self.data_frame = ttk.Frame(data_outer, style="Surface.TFrame", padding=14)
        self.data_frame.pack(fill="both", expand=True)
        self.notebook.add(data_outer, text="  Data Browser  ")

        # Empty state card inside Data Browser
        self.empty_state = ttk.Frame(self.data_frame, style="Surface.TFrame")
        self.empty_state.place(relx=0.5, rely=0.46, anchor="center")

        ttk.Label(
            self.empty_state, text="DB", style="EmptyIcon.TLabel"
        ).pack(pady=(0, 14))

        self.empty_title = ttk.Label(
            self.empty_state,
            text="Open a database to get started",
            style="EmptyTitle.TLabel",
        )
        self.empty_title.pack(pady=(0, 6))

        self.data_label = ttk.Label(
            self.empty_state,
            text="Create a new SQLite file or open an existing database to browse and edit tables.",
            style="EmptySub.TLabel",
            justify="center",
            wraplength=360,
        )
        self.data_label.pack(pady=(0, 18))

        self.empty_actions = ttk.Frame(self.empty_state, style="Surface.TFrame")
        self.empty_actions.pack()
        ttk.Button(
            self.empty_actions,
            text="Open Database",
            style="Primary.TButton",
            command=self.open_database,
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            self.empty_actions,
            text="New Database",
            command=self.new_database,
        ).pack(side="left")

        # SQL Editor tab card
        sql_outer = ttk.Frame(self.notebook, style="Border.TFrame", padding=1)
        self.sql_frame = ttk.Frame(sql_outer, style="Surface.TFrame", padding=14)
        self.sql_frame.pack(fill="both", expand=True)
        self.notebook.add(sql_outer, text="  SQL Editor  ")
        self.sql_outer = sql_outer

    def _hide_empty_state(self):
        self.empty_state.place_forget()

    def _show_empty_state(self):
        self.empty_state.place(relx=0.5, rely=0.46, anchor="center")

    # CREATE DATABASE
    def new_database(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[
                ("SQLite Database", "*.db"),
                ("SQLite Files", "*.sqlite"),
                ("All Files", "*.*")
            ],
            title="Create New Database"
        )

        if not path:
            return

        try:
            self.db.create_database(path)
            self.update_database_view(path)

            messagebox.showinfo(
                "Success",
                "Database created successfully."
            )

        except FileExistsError:
            messagebox.showerror(
                "Error",
                "A database file already exists at this location."
            )

        except Exception as error:
            messagebox.showerror("Database Error", str(error))

    # OPEN DATABASE
    def open_database(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("SQLite Database", "*.db *.sqlite *.sqlite3"),
                ("All Files", "*.*")
            ],
            title="Open Database"
        )

        if not path:
            return

        try:
            self.db.open_database(path)
            self.update_database_view(path)

        except Exception as error:
            messagebox.showerror("Database Error", str(error))

    # UPDATE INTERFACE
    def update_database_view(self, path):
        db_name = os.path.basename(path)
        self.database_tree.delete(*self.database_tree.get_children())

        self.database_tree.insert(
            "",
            "end",
            text=db_name,
            iid="database",
        )

        self.empty_title.config(text=f"{db_name}")
        self.data_label.config(
            text="Select a table from Database Explorer to view or edit rows, or switch to SQL Editor."
        )
        self.empty_actions.pack_forget()
        self.conn_pill.config(text=f"●  {db_name}", style="StatusOk.TLabel")
        self.status_right.config(text=path)

        self.status_bar.config(text=f"Connected | {path}")

        self.root.title(f"SQLite Studio Lite - {db_name}")

        self.data_panel.clear_view()
        self.tables.refresh()
        self.sql_panel.on_database_opened()

    # CLOSE DATABASE
    def close_database(self):
        if self.db.connection is None:
            messagebox.showinfo(
                "Information",
                "No database is currently open."
            )
            return

        self.db.close_database()

        self.database_tree.delete(*self.database_tree.get_children())

        self.database_tree.insert(
            "",
            "end",
            text="No database opened",
            iid="placeholder",
        )

        self.empty_title.config(text="Open a database to get started")
        self.data_label.config(
            text="Create a new SQLite file or open an existing database to browse and edit tables."
        )
        self.empty_actions.pack()
        self.conn_pill.config(text="●  No database open", style="StatusOff.TLabel")
        self.status_right.config(text="SQLite")

        self.status_bar.config(text="Ready | No database opened")

        self.root.title("SQLite Studio Lite")

        self.tables.refresh()
        self.data_panel.clear_view()
        self.sql_panel.clear_view()

    # UNDO DATABASE ACTION
    def update_undo_menu(self):
        if not hasattr(self, "edit_menu"):
            return
        label = self.db.undo.peek_label()
        if label:
            self.edit_menu.entryconfigure(
                0, label=f"Undo: {label}", state="normal"
            )
            if hasattr(self, "undo_toolbar_btn"):
                self.undo_toolbar_btn.configure(state="normal")
        else:
            self.edit_menu.entryconfigure(0, label="Undo", state="disabled")
            if hasattr(self, "undo_toolbar_btn"):
                self.undo_toolbar_btn.configure(state="disabled")

    def _on_undo_shortcut(self, event=None):
        focused = self.root.focus_get()
        if isinstance(focused, (tk.Text, tk.Entry, ttk.Entry)):
            return None
        if self.db.undo.can_undo():
            self.undo_last_action()
            return "break"
        return None

    def undo_last_action(self):
        if self.db.connection is None:
            return
        if not self.db.undo.can_undo():
            self.status_bar.config(text="Nothing to undo.")
            return

        try:
            label = self.db.undo.undo(self.db.connection)
        except (sqlite3.Error, OSError) as error:
            messagebox.showerror("Undo Error", str(error), parent=self.root)
            return

        self.tables.refresh()
        if self.data_panel.current_table:
            if self.data_panel.current_table in list_tables(self.db.connection):
                self.data_panel.refresh_data()
            else:
                self.data_panel.clear_view()

        self.status_bar.config(text=f"Undone: {label}")

    # SYNC AFTER SQL EXECUTION
    def on_sql_database_modified(self):
        if self.db.connection is None:
            return
        self.tables.refresh()
        if self.data_panel.current_table:
            if self.data_panel.current_table in list_tables(self.db.connection):
                self.data_panel.refresh_data()
            else:
                self.data_panel.clear_view()

    # SHOW SQL EDITOR
    def show_sql_tab(self):
        self.notebook.select(self.sql_outer)
        self.sql_panel.focus_editor()

    # SHOW STATUS
    def show_status(self):
        if self.db.connection is not None:
            self.status_bar.config(text="Database connection is active.")
        else:
            self.status_bar.config(text="No database is currently open.")

    # ABOUT WINDOW
    def show_about(self):
        messagebox.showinfo(
            "About SQLite Studio Lite",
            "SQLite Studio Lite\n\n"
            "A desktop database management application.\n"
            "Developed using Python, Tkinter and SQLite."
        )

    # EXIT APPLICATION
    def exit_application(self):
        if self.db.connection is not None:
            self.db.close_database()

        self.root.destroy()
