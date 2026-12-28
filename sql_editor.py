"""SQL query execution and result display for SQLite Studio Lite."""

from dataclasses import dataclass
import re
import sqlite3
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


SQL_KEYWORDS = (
    "SELECT", "FROM", "WHERE", "INSERT", "INTO", "VALUES", "UPDATE", "SET",
    "DELETE", "CREATE", "TABLE", "DROP", "ALTER", "ADD", "COLUMN", "INDEX",
    "VIEW", "TRIGGER", "JOIN", "INNER", "LEFT", "RIGHT", "CROSS", "ON",
    "GROUP", "BY", "HAVING", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET",
    "DISTINCT", "AS", "AND", "OR", "NOT", "IN", "IS", "NULL", "LIKE", "GLOB",
    "BETWEEN", "CASE", "WHEN", "THEN", "ELSE", "END", "EXISTS", "UNION",
    "ALL", "PRIMARY", "KEY", "FOREIGN", "REFERENCES", "UNIQUE", "CHECK",
    "DEFAULT", "AUTOINCREMENT", "INTEGER", "TEXT", "REAL", "NUMERIC", "BLOB",
    "PRAGMA", "EXPLAIN", "QUERY", "PLAN", "WITH", "RECURSIVE", "RETURNING",
    "REPLACE", "BEGIN", "TRANSACTION", "COMMIT", "ROLLBACK", "SAVEPOINT",
    "RELEASE", "VACUUM", "ANALYZE", "IF", "COUNT", "SUM", "AVG", "MIN", "MAX",
)

KEYWORD_PATTERN = re.compile(
    r"\b(" + "|".join(SQL_KEYWORDS) + r")\b",
    re.IGNORECASE,
)
NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?\b")
STRING_PATTERN = re.compile(r"'(?:''|[^'])*'")
LINE_COMMENT_PATTERN = re.compile(r"--[^\n]*")
BLOCK_COMMENT_PATTERN = re.compile(r"/\*[\s\S]*?\*/")

TRANSACTION_START_KEYWORDS = {"BEGIN", "SAVEPOINT"}
TRANSACTION_END_KEYWORDS = {"COMMIT", "END", "ROLLBACK", "RELEASE"}


@dataclass
class QueryExecutionResult:
    """Result bundle returned by execute_sql_script."""

    columns: list
    rows: list
    logs: list
    elapsed_ms: float
    modified: bool
    statement_count: int


def _strip_comments_and_whitespace(sql):
    """Remove SQL comments and surrounding whitespace to inspect tokens."""
    text = BLOCK_COMMENT_PATTERN.sub(" ", sql)
    text = LINE_COMMENT_PATTERN.sub(" ", text)
    return text.strip()


def _first_keyword(statement):
    """Return the uppercase first SQL keyword of a statement, or empty string."""
    cleaned = _strip_comments_and_whitespace(statement)
    if not cleaned:
        return ""
    match = re.match(r"([A-Za-z_]+)", cleaned)
    return match.group(1).upper() if match else ""


def split_sql_statements(sql_text):
    """Split SQL text into executable statements, ignoring quotes and comments."""
    statements = []
    buffer = []
    length = len(sql_text)
    i = 0

    in_single = False
    in_double = False
    in_backtick = False
    in_bracket = False
    in_line_comment = False
    in_block_comment = False

    while i < length:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < length else ""

        if in_line_comment:
            buffer.append(ch)
            if ch == "\n":
                in_line_comment = False
        elif in_block_comment:
            buffer.append(ch)
            if ch == "*" and nxt == "/":
                buffer.append(nxt)
                i += 1
                in_block_comment = False
        elif in_single:
            buffer.append(ch)
            if ch == "'" and nxt == "'":
                buffer.append(nxt)
                i += 1
            elif ch == "'":
                in_single = False
        elif in_double:
            buffer.append(ch)
            if ch == '"' and nxt == '"':
                buffer.append(nxt)
                i += 1
            elif ch == '"':
                in_double = False
        elif in_backtick:
            buffer.append(ch)
            if ch == "`" and nxt == "`":
                buffer.append(nxt)
                i += 1
            elif ch == "`":
                in_backtick = False
        elif in_bracket:
            buffer.append(ch)
            if ch == "]":
                in_bracket = False
        else:
            if ch == "-" and nxt == "-":
                buffer.append("--")
                i += 1
                in_line_comment = True
            elif ch == "/" and nxt == "*":
                buffer.append("/*")
                i += 1
                in_block_comment = True
            elif ch == "'":
                buffer.append(ch)
                in_single = True
            elif ch == '"':
                buffer.append(ch)
                in_double = True
            elif ch == "`":
                buffer.append(ch)
                in_backtick = True
            elif ch == "[":
                buffer.append(ch)
                in_bracket = True
            elif ch == ";":
                candidate = "".join(buffer).strip()
                if _strip_comments_and_whitespace(candidate):
                    statements.append(candidate)
                buffer = []
            else:
                buffer.append(ch)

        i += 1

    tail = "".join(buffer).strip()
    if _strip_comments_and_whitespace(tail):
        statements.append(tail)

    return statements


def format_cell_value(value):
    """Format SQLite column values cleanly for Treeview display."""
    if value is None:
        return "NULL"
    if isinstance(value, bytes):
        return f"<BLOB {len(value)} bytes>"
    return str(value)


def execute_sql_script(connection, sql_text):
    """Execute one or more SQL statements and return results and execution logs."""
    if connection is None:
        raise ValueError("No database connection is currently open.")

    statements = split_sql_statements(sql_text)
    if not statements:
        raise ValueError("Enter at least one SQL statement to execute.")

    columns = []
    rows = []
    logs = []
    modified = False
    explicit_transaction = False
    start_time = time.perf_counter()

    try:
        cursor = connection.cursor()
        for idx, stmt in enumerate(statements, start=1):
            keyword = _first_keyword(stmt)
            if keyword in TRANSACTION_START_KEYWORDS:
                explicit_transaction = True
            elif keyword in TRANSACTION_END_KEYWORDS:
                explicit_transaction = False

            cursor.execute(stmt)

            if cursor.description is not None:
                columns = [desc[0] for desc in cursor.description]
                raw_rows = cursor.fetchall()
                rows = [tuple(format_cell_value(v) for v in row) for row in raw_rows]
                if keyword in {"INSERT", "UPDATE", "DELETE", "REPLACE"}:
                    modified = True
                logs.append(
                    f"Statement {idx} ({keyword or 'QUERY'}): "
                    f"{len(rows)} row(s) returned."
                )
            else:
                if keyword not in TRANSACTION_START_KEYWORDS and keyword not in TRANSACTION_END_KEYWORDS:
                    modified = True
                affected = cursor.rowcount
                if affected is not None and affected >= 0:
                    logs.append(
                        f"Statement {idx} ({keyword or 'SQL'}): "
                        f"{affected} row(s) affected."
                    )
                else:
                    logs.append(
                        f"Statement {idx} ({keyword or 'SQL'}): executed successfully."
                    )

        if connection.in_transaction and not explicit_transaction:
            connection.commit()
    except sqlite3.Error:
        if connection.in_transaction and not explicit_transaction:
            connection.rollback()
        raise

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    return QueryExecutionResult(
        columns=columns,
        rows=rows,
        logs=logs,
        elapsed_ms=elapsed_ms,
        modified=modified,
        statement_count=len(statements),
    )


class SQLPanel:
    """SQL Editor tab for writing, running, and inspecting SQL queries."""

    MAX_HISTORY = 25

    def __init__(self, db_manager, parent_frame, status_bar, on_database_modified=None):
        self.db = db_manager
        self.parent_frame = parent_frame
        self.status_bar = status_bar
        self.on_database_modified = on_database_modified

        self.history = []
        self._highlight_job = None

        self._build_ui()
        self._configure_tags()
        self.update_controls()

    def _build_ui(self):
        toolbar = ttk.Frame(self.parent_frame)
        toolbar.pack(fill="x", pady=(0, 8))

        self.run_button = ttk.Button(
            toolbar, text="Run SQL (F5)", command=self.execute_query
        )
        self.run_button.pack(side="left", padx=(0, 4))

        self.clear_button = ttk.Button(
            toolbar, text="Clear", command=self.clear_editor
        )
        self.clear_button.pack(side="left", padx=4)

        self.open_sql_button = ttk.Button(
            toolbar, text="Open .sql", command=self.load_sql_file
        )
        self.open_sql_button.pack(side="left", padx=4)

        self.save_sql_button = ttk.Button(
            toolbar, text="Save .sql", command=self.save_sql_file
        )
        self.save_sql_button.pack(side="left", padx=4)

        self.history_var = tk.StringVar()
        self.history_combo = ttk.Combobox(
            toolbar,
            textvariable=self.history_var,
            state="readonly",
            width=30,
        )
        self.history_combo.pack(side="right")
        self.history_combo.bind("<<ComboboxSelected>>", self._on_history_selected)

        ttk.Label(toolbar, text="History:").pack(side="right", padx=(8, 4))

        # Vertical split: Editor (top) -> Results (middle) -> Execution Log (bottom)
        self.paned = ttk.PanedWindow(self.parent_frame, orient="vertical")
        self.paned.pack(fill="both", expand=True)

        # 1. SQL Input Editor
        editor_box = ttk.LabelFrame(
            self.paned,
            text="SQL Query  (F5 or Ctrl+Enter to run, runs selection if highlighted)",
            padding=6,
        )
        self.paned.add(editor_box, weight=2)

        editor_container = ttk.Frame(editor_box)
        editor_container.pack(fill="both", expand=True)

        self.editor = tk.Text(
            editor_container,
            wrap="none",
            undo=True,
            font=("Consolas", 11),
            height=9,
            padx=6,
            pady=6,
        )
        editor_vsb = ttk.Scrollbar(
            editor_container, orient="vertical", command=self.editor.yview
        )
        editor_hsb = ttk.Scrollbar(
            editor_container, orient="horizontal", command=self.editor.xview
        )
        self.editor.configure(
            yscrollcommand=editor_vsb.set, xscrollcommand=editor_hsb.set
        )

        self.editor.grid(row=0, column=0, sticky="nsew")
        editor_vsb.grid(row=0, column=1, sticky="ns")
        editor_hsb.grid(row=1, column=0, sticky="ew")
        editor_container.grid_rowconfigure(0, weight=1)
        editor_container.grid_columnconfigure(0, weight=1)

        self.editor.bind("<KeyRelease>", self._schedule_highlight)
        self.editor.bind("<F5>", self._on_run_shortcut)
        self.editor.bind("<Control-Return>", self._on_run_shortcut)

        # 2. Query Results Table
        self.results_box = ttk.LabelFrame(
            self.paned, text="Query Results", padding=6
        )
        self.paned.add(self.results_box, weight=3)

        results_container = ttk.Frame(self.results_box)
        results_container.pack(fill="both", expand=True)

        self.results_tree = ttk.Treeview(results_container, show="headings")
        res_vsb = ttk.Scrollbar(
            results_container, orient="vertical", command=self.results_tree.yview
        )
        res_hsb = ttk.Scrollbar(
            results_container, orient="horizontal", command=self.results_tree.xview
        )
        self.results_tree.configure(
            yscrollcommand=res_vsb.set, xscrollcommand=res_hsb.set
        )

        self.results_tree.grid(row=0, column=0, sticky="nsew")
        res_vsb.grid(row=0, column=1, sticky="ns")
        res_hsb.grid(row=1, column=0, sticky="ew")
        results_container.grid_rowconfigure(0, weight=1)
        results_container.grid_columnconfigure(0, weight=1)

        # 3. Execution Log / Messages
        log_box = ttk.LabelFrame(self.paned, text="Messages", padding=6)
        self.paned.add(log_box, weight=1)

        log_container = ttk.Frame(log_box)
        log_container.pack(fill="both", expand=True)

        self.log_text = tk.Text(
            log_container,
            height=4,
            wrap="word",
            font=("Consolas", 9),
            state="disabled",
            padx=4,
            pady=4,
        )
        log_vsb = ttk.Scrollbar(
            log_container, orient="vertical", command=self.log_text.yview
        )
        self.log_text.configure(yscrollcommand=log_vsb.set)

        self.log_text.grid(row=0, column=0, sticky="nsew")
        log_vsb.grid(row=0, column=1, sticky="ns")
        log_container.grid_rowconfigure(0, weight=1)
        log_container.grid_columnconfigure(0, weight=1)

    def _configure_tags(self):
        self.editor.tag_configure("keyword", foreground="#005cc5", font=("Consolas", 11, "bold"))
        self.editor.tag_configure("number", foreground="#6f42c1")
        self.editor.tag_configure("string", foreground="#22863a")
        self.editor.tag_configure("comment", foreground="#6a737d", font=("Consolas", 11, "italic"))

        self.results_tree.tag_configure("oddrow", background="#f6f8fa")
        self.results_tree.tag_configure("evenrow", background="#ffffff")

        self.log_text.tag_configure("success", foreground="#1b7f3b")
        self.log_text.tag_configure("error", foreground="#c62828")
        self.log_text.tag_configure("info", foreground="#444444")

    def focus_editor(self):
        self.editor.focus_set()

    def update_controls(self):
        connected = self.db.connection is not None
        self.run_button.configure(state="normal" if connected else "disabled")

    def on_database_opened(self):
        self.update_controls()
        self._clear_results_table()
        self._write_log(
            f"Connected to database. Write SQL queries and press F5 to execute.",
            tag="info",
        )

    def clear_view(self):
        self.update_controls()
        self._clear_results_table()
        self._write_log("No database is currently open.", tag="info")

    def clear_editor(self):
        self.editor.delete("1.0", "end")
        self._clear_results_table()
        self._write_log("Editor cleared.", tag="info")
        self.editor.focus_set()

    def _clear_results_table(self):
        self.results_tree.delete(*self.results_tree.get_children())
        self.results_tree["columns"] = ()
        self.results_box.configure(text="Query Results")

    def _write_log(self, message, tag="info"):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.insert("1.0", message, tag)
        self.log_text.configure(state="disabled")

    def _on_run_shortcut(self, event=None):
        self.execute_query()
        return "break"

    def _get_target_sql(self):
        try:
            selected = self.editor.get("sel.first", "sel.last")
            if selected.strip():
                return selected
        except tk.TclError:
            pass
        return self.editor.get("1.0", "end-1c")

    def execute_query(self):
        if self.db.connection is None:
            messagebox.showwarning(
                "No Database",
                "Open or create a database before executing SQL queries.",
                parent=self.parent_frame,
            )
            return

        sql_text = self._get_target_sql()
        try:
            result = execute_sql_script(self.db.connection, sql_text)
        except ValueError as err:
            self._write_log(str(err), tag="error")
            self.status_bar.configure(text=f"SQL Error | {err}")
            return
        except sqlite3.Error as err:
            self._write_log(f"SQLite Error: {err}", tag="error")
            self.status_bar.configure(text=f"SQLite Error | {err}")
            return

        self._record_history(sql_text.strip())
        self._display_results(result)

        if result.modified and self.on_database_modified is not None:
            self.on_database_modified()

        summary = self._build_status_summary(result)
        log_lines = result.logs + [f"Finished in {result.elapsed_ms:.2f} ms."]
        self._write_log("\n".join(log_lines), tag="success")
        self.status_bar.configure(text=summary)

    def _build_status_summary(self, result):
        if result.columns:
            return (
                f"Query executed successfully: {len(result.rows)} row(s) returned "
                f"({result.elapsed_ms:.2f} ms)"
            )
        return (
            f"SQL executed successfully: {result.statement_count} statement(s) "
            f"({result.elapsed_ms:.2f} ms)"
        )

    def _display_results(self, result):
        self._clear_results_table()
        if not result.columns:
            return

        # Keep column IDs unique internally in case a query returns duplicate names.
        col_ids = [f"col_{idx}" for idx in range(len(result.columns))]
        self.results_tree["columns"] = col_ids

        for col_id, col_name in zip(col_ids, result.columns):
            self.results_tree.heading(col_id, text=col_name)
            width = max(100, min(280, len(col_name) * 11 + 30))
            self.results_tree.column(col_id, width=width, anchor="w")

        for idx, row in enumerate(result.rows):
            tag = "oddrow" if idx % 2 else "evenrow"
            self.results_tree.insert("", "end", values=row, tags=(tag,))

        self.results_box.configure(text=f"Query Results ({len(result.rows)} rows)")

    def _record_history(self, sql_text):
        if not sql_text:
            return
        if sql_text in self.history:
            self.history.remove(sql_text)
        self.history.insert(0, sql_text)
        self.history = self.history[: self.MAX_HISTORY]

        previews = [self._format_history_label(item) for item in self.history]
        self.history_combo["values"] = previews

    @staticmethod
    def _format_history_label(sql_text):
        single_line = " ".join(sql_text.split())
        if len(single_line) > 55:
            return single_line[:52] + "..."
        return single_line

    def _on_history_selected(self, event=None):
        index = self.history_combo.current()
        if 0 <= index < len(self.history):
            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", self.history[index])
            self._highlight_sql()
            self.editor.focus_set()

    def load_sql_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("SQL Files", "*.sql"), ("All Files", "*.*")],
            title="Open SQL File",
            parent=self.parent_frame,
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as handle:
                content = handle.read()
        except OSError as err:
            messagebox.showerror("Open Error", str(err), parent=self.parent_frame)
            return

        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", content)
        self._highlight_sql()
        self.status_bar.configure(text=f"Loaded SQL file | {path}")

    def save_sql_file(self):
        content = self.editor.get("1.0", "end-1c")
        if not content.strip():
            messagebox.showinfo(
                "Empty Editor",
                "There is no SQL text to save.",
                parent=self.parent_frame,
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".sql",
            filetypes=[("SQL Files", "*.sql"), ("All Files", "*.*")],
            title="Save SQL File",
            parent=self.parent_frame,
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(content)
        except OSError as err:
            messagebox.showerror("Save Error", str(err), parent=self.parent_frame)
            return

        self.status_bar.configure(text=f"Saved SQL file | {path}")

    def _schedule_highlight(self, event=None):
        if self._highlight_job is not None:
            self.editor.after_cancel(self._highlight_job)
        self._highlight_job = self.editor.after(120, self._highlight_sql)

    def _highlight_sql(self):
        self._highlight_job = None
        content = self.editor.get("1.0", "end-1c")

        for tag in ("keyword", "number", "string", "comment"):
            self.editor.tag_remove(tag, "1.0", "end")

        if not content:
            return

        self._apply_pattern_tag(KEYWORD_PATTERN, "keyword", content)
        self._apply_pattern_tag(NUMBER_PATTERN, "number", content)
        self._apply_pattern_tag(STRING_PATTERN, "string", content)
        self._apply_pattern_tag(LINE_COMMENT_PATTERN, "comment", content)
        self._apply_pattern_tag(BLOCK_COMMENT_PATTERN, "comment", content)

    def _apply_pattern_tag(self, pattern, tag, content):
        for match in pattern.finditer(content):
            start = f"1.0+{match.start()}c"
            end = f"1.0+{match.end()}c"
            self.editor.tag_add(tag, start, end)
