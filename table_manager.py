"""Create, list and drop tables in SQLite Studio Lite's active database."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from theme import COLORS, center_window


TYPES = ("INTEGER", "TEXT", "REAL", "NUMERIC", "BLOB")


def quote_name(name):
    """Quote a table or column name, including spaces and embedded quotes."""
    if not name.strip() or "\x00" in name:
        raise ValueError("Enter a valid name for the table and each column.")
    return '"' + name.replace('"', '""') + '"'


def list_tables(connection):
    rows = connection.execute("""
        SELECT name FROM main.sqlite_master
        WHERE type = 'table' AND name NOT GLOB 'sqlite_*'
        ORDER BY name COLLATE NOCASE
    """)
    return [row[0] for row in rows]


def create_table(connection, name, columns):
    """Each column contains (name, data type, primary key, not null)."""
    name = name.strip()
    if name.lower().startswith("sqlite_"):
        raise ValueError("Names starting with sqlite_ are reserved.")
    if not columns:
        raise ValueError("Add at least one column.")
    if sum(primary for _, _, primary, _ in columns) > 1:
        raise ValueError("Choose only one primary key.")

    definitions = []
    for column, datatype, primary, required in columns:
        if datatype not in TYPES:
            raise ValueError("Choose a valid column type.")
        definition = f"{quote_name(column.strip())} {datatype}"
        if primary:
            definition += " PRIMARY KEY"
        if required:
            definition += " NOT NULL"
        definitions.append(definition)

    # Do not commit or roll back another tab's pending edits.
    if connection.in_transaction:
        raise ValueError("Save or undo pending changes before creating a table.")
    sql = f"CREATE TABLE main.{quote_name(name)} ({', '.join(definitions)})"
    connection.execute(sql)


def drop_table(connection, name):
    if name not in list_tables(connection):
        raise ValueError("Select an existing user table.")
    if connection.in_transaction:
        raise ValueError("Save or undo pending changes before dropping a table.")
    connection.execute(f"DROP TABLE main.{quote_name(name)}")


class TablePanel:
    """Use the existing database connection and Database Explorer tree."""

    def __init__(self, db, tree, status):
        self.db = db
        self.tree = tree
        self.status = status
        tree.configure(selectmode="browse")

        tools = ttk.Frame(tree.master, style="Surface.TFrame")
        tools.pack(before=tree, fill="x", pady=(0, 10))
        self.new_button = ttk.Button(
            tools, text="+ New Table", style="Primary.TButton", command=self.open_dialog
        )
        self.new_button.pack(side="left", expand=True, fill="x")
        self.drop_button = ttk.Button(
            tools, text="Drop", style="Danger.TButton", command=self.confirm_drop
        )
        self.drop_button.pack(side="left", padx=(6, 0))

        scroll = ttk.Scrollbar(tree.master, orient="vertical", command=tree.yview)
        scroll.pack(before=tree, side="right", fill="y")
        tree.configure(yscrollcommand=scroll.set)
        tree.bind("<<TreeviewSelect>>", self.update_buttons, add="+")
        self.update_buttons()

    def selected_table(self):
        selected = self.tree.selection()
        if selected and self.tree.parent(selected[0]) == "database":
            return self.tree.item(selected[0], "text")
        return None

    def update_buttons(self, event=None):
        connected = self.db.connection is not None
        self.new_button.configure(state="normal" if connected else "disabled")
        can_drop = connected and self.selected_table() is not None
        self.drop_button.configure(state="normal" if can_drop else "disabled")

    def refresh(self, select=None):
        """Call after opening, changing or closing the active database."""
        self.update_buttons()
        if self.db.connection is None:
            return
        try:
            names = list_tables(self.db.connection)
        except sqlite3.Error as error:
            self.status.configure(text="Cannot read tables")
            messagebox.showerror("Database Error", str(error), parent=self.tree)
            return

        if select is None:
            select = self.selected_table()
        self.tree.delete(*self.tree.get_children("database"))
        self.tree.item("database", open=True)
        for name in names:
            item = self.tree.insert("database", "end", text=name)
            if name == select:
                self.tree.selection_set(item)
                self.tree.focus(item)
                self.tree.see(item)
        self.update_buttons()
        self.status.configure(text=f"Tables: {len(names)}  |  {self.db.database_path}")

    def open_dialog(self):
        if self.db.connection is not None:
            CreateTableDialog(self)

    def confirm_drop(self):
        name = self.selected_table()
        if name is None or self.db.connection is None:
            return
        confirmed = messagebox.askyesno(
            "Drop Table",
            f'Drop table "{name}" and delete all its rows?\n\nThis cannot be undone.',
            parent=self.tree, icon="warning", default="no"
        )
        if confirmed:
            snapshot = self.db.undo.capture(self.db.connection, self.db.database_path)
            try:
                drop_table(self.db.connection, name)
            except (ValueError, sqlite3.Error) as error:
                self.db.undo.discard(snapshot)
                messagebox.showerror("Drop Table", str(error), parent=self.tree)
            else:
                self.db.undo.commit(snapshot, f"Drop Table '{name}'")
            self.refresh()


class CreateTableDialog(tk.Toplevel):
    def __init__(self, panel):
        super().__init__(panel.tree.winfo_toplevel())
        self.panel = panel
        self.title("New Table")
        self.configure(background=COLORS["surface"])
        self.transient(self.master)
        self.resizable(False, False)
        self.rows = []

        form = ttk.Frame(self, style="Surface.TFrame", padding=20)
        form.pack(fill="both", expand=True)

        ttk.Label(form, text="Create New Table", style="CardTitle.TLabel").pack(
            anchor="w", pady=(0, 2)
        )
        ttk.Label(
            form,
            text="Define a table name and its columns below.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(0, 14))

        ttk.Label(form, text="TABLE NAME", style="Section.TLabel").pack(anchor="w")
        self.name = ttk.Entry(form)
        self.name.pack(fill="x", pady=(5, 16))

        ttk.Label(form, text="COLUMNS", style="Section.TLabel").pack(anchor="w")

        header = ttk.Frame(form, style="Surface.TFrame")
        header.pack(fill="x", pady=(6, 2))
        ttk.Label(header, text="Name", style="Muted.TLabel", width=22).pack(
            side="left", padx=(0, 8)
        )
        ttk.Label(header, text="Type", style="Muted.TLabel", width=11).pack(
            side="left", padx=(0, 8)
        )
        ttk.Label(header, text="Constraints", style="Muted.TLabel").pack(
            side="left", padx=(8, 0)
        )

        # Keep the dialog usable even when the table has many columns.
        area_border = ttk.Frame(form, style="Border.TFrame", padding=1)
        area_border.pack(fill="x", pady=(2, 12))
        area = ttk.Frame(area_border, style="Surface.TFrame", padding=6)
        area.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            area,
            height=190,
            width=1,
            highlightthickness=0,
            background=COLORS["surface"],
        )
        bar = ttk.Scrollbar(area, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.body = ttk.Frame(self.canvas, style="Surface.TFrame")
        self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.body.bind("<Configure>", self.resize_columns)

        actions = ttk.Frame(form, style="Surface.TFrame")
        actions.pack(fill="x", pady=(4, 0))
        ttk.Button(
            actions, text="+ Add Column", style="Small.TButton", command=self.add_column
        ).pack(side="left")
        ttk.Button(
            actions, text="Create Table", style="Primary.TButton", command=self.save
        ).pack(side="right")
        ttk.Button(actions, text="Cancel", command=self.destroy).pack(
            side="right", padx=(0, 8)
        )

        self.add_column("id", "INTEGER", True)
        self.bind("<Escape>", lambda event: self.destroy())
        center_window(self, self.master)
        self.grab_set()
        self.name.focus_set()

    def resize_columns(self, event):
        self.canvas.configure(width=event.width, scrollregion=self.canvas.bbox("all"))

    def add_column(self, name="", datatype="TEXT", primary=False):
        row = ttk.Frame(self.body, style="Surface.TFrame")
        row.pack(pady=4, fill="x")
        entry = ttk.Entry(row, width=22)
        entry.insert(0, name)
        entry.pack(side="left", padx=(0, 8))
        kind = ttk.Combobox(row, width=10, values=TYPES, state="readonly")
        kind.set(datatype)
        kind.pack(side="left", padx=(0, 8))
        pk = tk.BooleanVar(row, value=primary)
        required = tk.BooleanVar(row, value=False)
        ttk.Checkbutton(row, variable=pk, text="Primary key").pack(side="left", padx=6)
        ttk.Checkbutton(row, variable=required, text="Not null").pack(side="left", padx=6)
        ttk.Button(
            row,
            text="Remove",
            style="Danger.TButton",
            command=lambda: self.remove_column(row),
        ).pack(side="left", padx=(8, 0))
        self.rows.append((row, entry, kind, pk, required))
        self.update_idletasks()
        self.canvas.yview_moveto(1)
        entry.focus_set()

    def remove_column(self, row):
        if len(self.rows) == 1:
            messagebox.showinfo("Columns", "A table needs at least one column.", parent=self)
            return
        self.rows = [fields for fields in self.rows if fields[0] != row]
        row.destroy()

    def save(self):
        name = self.name.get().strip()
        columns = [(entry.get(), kind.get(), pk.get(), required.get())
                   for _, entry, kind, pk, required in self.rows]
        snapshot = self.panel.db.undo.capture(
            self.panel.db.connection, self.panel.db.database_path
        )
        try:
            create_table(self.panel.db.connection, name, columns)
        except (ValueError, sqlite3.Error) as error:
            self.panel.db.undo.discard(snapshot)
            messagebox.showerror("New Table", str(error), parent=self)
            return
        self.panel.db.undo.commit(snapshot, f"Create Table '{name}'")
        self.destroy()
        self.panel.refresh(select=name)
