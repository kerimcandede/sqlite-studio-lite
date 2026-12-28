import tkinter as tk
from tkinter import ttk, messagebox

from table_manager import quote_name
from theme import COLORS, center_window


class DataPanel:
    def __init__(
        self,
        db_manager,
        parent_frame,
        tree,
        status_bar,
        on_show=None,
        on_clear=None,
    ):
        self.db = db_manager
        self.parent_frame = parent_frame
        self.tree = tree
        self.status_bar = status_bar
        self.on_show = on_show
        self.on_clear = on_clear
        self.current_table = None
        self.columns = []

        self.container = ttk.Frame(self.parent_frame, style="Surface.TFrame")

        # Toolbar (Butonlar)
        toolbar = ttk.Frame(self.container, style="Surface.TFrame")
        toolbar.pack(fill="x", pady=(0, 12))

        title_group = ttk.Frame(toolbar, style="Surface.TFrame")
        title_group.pack(side="left")

        self.table_title = ttk.Label(
            title_group, text="No table selected", style="CardTitle.TLabel"
        )
        self.table_title.pack(side="left", padx=(0, 10))

        self.row_badge = ttk.Label(
            title_group, text="0 rows", style="Badge.TLabel"
        )
        self.row_badge.pack(side="left")

        ttk.Button(
            toolbar, text="Refresh", style="Ghost.TButton", command=self.refresh_data
        ).pack(side="right", padx=(4, 0))
        ttk.Button(
            toolbar, text="Delete Row", style="Danger.TButton", command=self.delete_row
        ).pack(side="right", padx=4)
        ttk.Button(toolbar, text="Edit Row", command=self.edit_row).pack(
            side="right", padx=4
        )
        ttk.Button(
            toolbar, text="+ Add Row", style="Primary.TButton", command=self.add_row
        ).pack(side="right", padx=4)

        # Veri Tablosu ve Kaydırma Çubukları
        table_border = ttk.Frame(self.container, style="Border.TFrame", padding=1)
        table_border.pack(fill="both", expand=True)

        table_frame = ttk.Frame(table_border, style="Surface.TFrame")
        table_frame.pack(fill="both", expand=True)

        self.data_tree = ttk.Treeview(table_frame, show="headings")
        self.data_tree.tag_configure("oddrow", background=COLORS["surface_alt"])
        self.data_tree.tag_configure("evenrow", background=COLORS["surface"])

        vsb = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.data_tree.yview
        )
        hsb = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.data_tree.xview
        )
        self.data_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.data_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        # Sol ağaçtan tablo seçildiğinde tetikle
        self.tree.bind("<<TreeviewSelect>>", self.on_table_select, add="+")

    def show_panel(self):
        if self.on_show is not None:
            self.on_show()
        self.container.pack(fill="both", expand=True)

    def clear_view(self):
        self.current_table = None
        self.columns = []
        self.table_title.config(text="No table selected")
        self.row_badge.config(text="0 rows")
        self.data_tree.delete(*self.data_tree.get_children())
        self.data_tree["columns"] = ()
        self.container.pack_forget()
        if self.on_clear is not None:
            self.on_clear()

    def on_table_select(self, event=None):
        if self.db.connection is None:
            return
        selected = self.tree.selection()
        if not selected:
            return
        item_id = selected[0]
        if self.tree.parent(item_id) != "database":
            return

        table_name = self.tree.item(item_id, "text")
        if table_name:
            self.load_table(table_name)

    def load_table(self, table_name):
        if self.db.connection is None:
            return
        try:
            quoted_table = quote_name(table_name)
            cursor = self.db.connection.cursor()
            cursor.execute(f"PRAGMA table_info({quoted_table})")
            cols_info = cursor.fetchall()
            if not cols_info:
                return

            self.current_table = table_name
            self.columns = [col[1] for col in cols_info]
            self.table_title.config(text=table_name)

            self.data_tree.delete(*self.data_tree.get_children())
            self.data_tree["columns"] = self.columns

            for col in self.columns:
                self.data_tree.heading(col, text=col)
                self.data_tree.column(col, width=140, anchor="w")

            cursor.execute(f"SELECT rowid, * FROM {quoted_table}")
            rows = cursor.fetchall()
            for idx, row in enumerate(rows):
                rowid = row[0]
                values = tuple(row[1:])
                tag = "oddrow" if idx % 2 else "evenrow"
                self.data_tree.insert(
                    "", "end", iid=str(rowid), values=values, tags=(tag,)
                )

            count_label = "1 row" if len(rows) == 1 else f"{len(rows)} rows"
            self.row_badge.config(text=count_label)
            self.show_panel()
            self.status_bar.config(
                text=f"Loaded {count_label} from '{table_name}'"
            )
        except Exception as error:
            messagebox.showerror("Data Error", f"Failed to load table:\n{error}")

    def refresh_data(self):
        if self.current_table:
            self.load_table(self.current_table)

    def _open_row_dialog(self, title, initial_values=None, on_submit=None):
        dialog = tk.Toplevel(self.parent_frame)
        dialog.title(title)
        dialog.configure(background=COLORS["surface"])
        dialog.transient(self.parent_frame.winfo_toplevel())
        dialog.grab_set()
        dialog.resizable(False, False)

        form_frame = ttk.Frame(dialog, style="Surface.TFrame", padding=20)
        form_frame.pack(fill="both", expand=True)

        ttk.Label(form_frame, text=title, style="CardTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 14)
        )

        entries = {}
        for idx, col in enumerate(self.columns, start=1):
            ttk.Label(
                form_frame, text=col, style="Surface.TLabel"
            ).grid(row=idx, column=0, sticky="w", pady=5, padx=(0, 14))
            entry = ttk.Entry(form_frame, width=38)
            entry.grid(row=idx, column=1, pady=5, sticky="ew")
            if initial_values is not None and (idx - 1) < len(initial_values):
                val = initial_values[idx - 1]
                entry.insert(0, "" if val is None else str(val))
            entries[col] = entry

        btn_frame = ttk.Frame(form_frame, style="Surface.TFrame")
        btn_frame.grid(
            row=len(self.columns) + 1,
            column=0,
            columnspan=2,
            sticky="e",
            pady=(16, 0),
        )

        def handle_save(event=None):
            values = [entries[col].get() for col in self.columns]
            if on_submit(values):
                dialog.destroy()

        ttk.Button(btn_frame, text="Cancel", command=dialog.destroy).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            btn_frame, text="Save", style="Primary.TButton", command=handle_save
        ).pack(side="left")

        dialog.bind("<Escape>", lambda e: dialog.destroy())
        center_window(dialog, self.parent_frame.winfo_toplevel())
        if self.columns:
            entries[self.columns[0]].focus_set()

    def add_row(self):
        if self.db.connection is None or not self.current_table:
            messagebox.showwarning("Warning", "Please select a table first.")
            return

        def save_new(values):
            snapshot = self.db.undo.capture(
                self.db.connection, self.db.database_path
            )
            try:
                quoted_table = quote_name(self.current_table)
                cols_sql = ", ".join(quote_name(c) for c in self.columns)
                placeholders = ", ".join("?" for _ in self.columns)
                sql = f"INSERT INTO {quoted_table} ({cols_sql}) VALUES ({placeholders})"
                cursor = self.db.connection.cursor()
                cursor.execute(sql, values)
                self.db.connection.commit()
                self.db.undo.commit(
                    snapshot, f"Add Row to '{self.current_table}'"
                )
                self.refresh_data()
                self.status_bar.config(
                    text=f"Row added to '{self.current_table}'."
                )
                return True
            except Exception as error:
                self.db.undo.discard(snapshot)
                messagebox.showerror("Insert Error", str(error))
                return False

        self._open_row_dialog(
            f"Add Row - {self.current_table}", on_submit=save_new
        )

    def edit_row(self):
        if self.db.connection is None or not self.current_table:
            messagebox.showwarning("Warning", "Please select a table first.")
            return

        selected = self.data_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a row to edit.")
            return

        rowid = selected[0]
        current_values = self.data_tree.item(rowid, "values")

        def save_edit(values):
            snapshot = self.db.undo.capture(
                self.db.connection, self.db.database_path
            )
            try:
                quoted_table = quote_name(self.current_table)
                set_clause = ", ".join(f"{quote_name(c)} = ?" for c in self.columns)
                sql = f"UPDATE {quoted_table} SET {set_clause} WHERE rowid = ?"
                cursor = self.db.connection.cursor()
                cursor.execute(sql, values + [rowid])
                self.db.connection.commit()
                self.db.undo.commit(
                    snapshot, f"Edit Row in '{self.current_table}'"
                )
                self.refresh_data()
                self.status_bar.config(
                    text=f"Row updated in '{self.current_table}'."
                )
                return True
            except Exception as error:
                self.db.undo.discard(snapshot)
                messagebox.showerror("Update Error", str(error))
                return False

        self._open_row_dialog(
            f"Edit Row - {self.current_table}",
            initial_values=current_values,
            on_submit=save_edit,
        )

    def delete_row(self):
        if self.db.connection is None or not self.current_table:
            messagebox.showwarning("Warning", "Please select a table first.")
            return

        selected = self.data_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a row to delete.")
            return

        confirm = messagebox.askyesno(
            "Confirm Delete",
            "Are you sure you want to delete the selected row?",
        )
        if not confirm:
            return

        snapshot = self.db.undo.capture(
            self.db.connection, self.db.database_path
        )
        try:
            rowid = selected[0]
            quoted_table = quote_name(self.current_table)
            sql = f"DELETE FROM {quoted_table} WHERE rowid = ?"
            cursor = self.db.connection.cursor()
            cursor.execute(sql, (rowid,))
            self.db.connection.commit()
            self.db.undo.commit(
                snapshot, f"Delete Row from '{self.current_table}'"
            )
            self.refresh_data()
            self.status_bar.config(
                text=f"Row deleted from '{self.current_table}'."
            )
        except Exception as error:
            self.db.undo.discard(snapshot)
            messagebox.showerror("Delete Error", str(error))
