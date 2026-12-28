import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os

from database import DatabaseManager
from table_manager import TablePanel, list_tables
from data_manager import DataPanel
from sql_editor import SQLPanel


class DatabaseApp:

    def __init__(self, root):
        self.root = root
        self.db = DatabaseManager()

        self.root.title("SQLite Studio Lite")
        self.root.geometry("1100x700")
        self.root.minsize(850, 550)

        self.create_menu()
        self.create_layout()
        self.tables = TablePanel(self.db, self.database_tree, self.status_bar)
        self.data_panel = DataPanel(
            self.db, self.data_frame, self.database_tree, self.status_bar
        )
        self.sql_panel = SQLPanel(
            self.db,
            self.sql_frame,
            self.status_bar,
            on_database_modified=self.on_sql_database_modified,
        )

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
        edit_menu = tk.Menu(menu_bar, tearoff=0)
        edit_menu.add_command(label="Undo", state="disabled")
        edit_menu.add_command(label="Redo", state="disabled")

        menu_bar.add_cascade(label="Edit", menu=edit_menu)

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

        # Main container
        main_frame = ttk.Frame(self.root, padding=10)
        main_frame.pack(fill="both", expand=True)

        # Left panel
        left_frame = ttk.LabelFrame(
            main_frame,
            text="Database Explorer",
            padding=10
        )
        left_frame.pack(side="left", fill="y", padx=(0, 10))

        self.database_tree = ttk.Treeview(
            left_frame,
            show="tree",
            height=25
        )
        self.database_tree.pack(fill="both", expand=True)

        self.database_tree.insert(
            "",
            "end",
            text="No database opened",
            iid="placeholder"
        )

        # Right panel
        right_frame = ttk.Frame(main_frame)
        right_frame.pack(side="left", fill="both", expand=True)

        # Notebook tabs
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill="both", expand=True)

        # Data Browser tab
        self.data_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.data_frame, text="Data Browser")

        self.data_label = ttk.Label(
            self.data_frame,
            text="Open a database to start working.",
            font=("Arial", 12)
        )
        self.data_label.pack(pady=30)

        # SQL Editor tab
        self.sql_frame = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.sql_frame, text="SQL Editor")

        # Status bar
        self.status_bar = ttk.Label(
            self.root,
            text="Ready | No database opened",
            relief="sunken",
            anchor="w",
            padding=5
        )
        self.status_bar.pack(side="bottom", fill="x")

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
        self.database_tree.delete(*self.database_tree.get_children())

        self.database_tree.insert(
            "",
            "end",
            text=os.path.basename(path),
            iid="database"
        )

        self.data_label.config(
            text=f"Database opened:\n{os.path.basename(path)}"
        )

        self.status_bar.config(
            text=f"Connected | {path}"
        )

        self.root.title(
            f"SQLite Studio Lite - {os.path.basename(path)}"
        )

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
            iid="placeholder"
        )

        self.data_label.config(
            text="Open a database to start working."
        )

        self.status_bar.config(
            text="Ready | No database opened"
        )

        self.root.title("SQLite Studio Lite")

        self.tables.refresh()
        self.data_panel.clear_view()
        self.sql_panel.clear_view()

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
        self.notebook.select(self.sql_frame)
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
