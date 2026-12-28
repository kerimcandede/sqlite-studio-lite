import sqlite3
import os
import tempfile


class UndoManager:
    """Stores pre-operation SQLite snapshots to support multi-step undo."""

    MAX_STEPS = 20
    MAX_SNAPSHOT_BYTES = 50 * 1024 * 1024  # 50 MB

    def __init__(self, on_change=None):
        self._stack = []
        self._temp_dir = None
        self._counter = 0
        self.on_change = on_change

    def can_undo(self):
        return bool(self._stack)

    def peek_label(self):
        return self._stack[-1][1] if self._stack else None

    def _notify(self):
        if self.on_change is not None:
            self.on_change()

    def _ensure_temp_dir(self):
        if self._temp_dir is None:
            self._temp_dir = tempfile.TemporaryDirectory(
                prefix="sqlite_studio_undo_"
            )
        return self._temp_dir.name

    @staticmethod
    def _remove_file(path):
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

    def _is_within_size_limit(self, database_path):
        if not database_path or database_path == ":memory:":
            return True
        total_size = 0
        for candidate in (database_path, f"{database_path}-wal"):
            if os.path.exists(candidate):
                try:
                    total_size += os.path.getsize(candidate)
                except OSError:
                    return False
        return total_size <= self.MAX_SNAPSHOT_BYTES

    def capture(self, connection, database_path):
        """Capture a snapshot of the committed database state before a write."""
        if connection is None:
            return None
        if not self._is_within_size_limit(database_path):
            return None

        temp_dir = self._ensure_temp_dir()
        self._counter += 1
        snapshot_path = os.path.join(temp_dir, f"step_{self._counter}.db")

        snap_conn = None
        try:
            snap_conn = sqlite3.connect(snapshot_path)
            connection.backup(snap_conn)
            return snapshot_path
        except (sqlite3.Error, OSError):
            if snap_conn is not None:
                snap_conn.close()
                snap_conn = None
            self._remove_file(snapshot_path)
            return None
        finally:
            if snap_conn is not None:
                snap_conn.close()

    def commit(self, snapshot_path, label):
        """Keep a captured snapshot on the undo stack after a successful change."""
        if not snapshot_path:
            return
        self._stack.append((snapshot_path, label))
        while len(self._stack) > self.MAX_STEPS:
            old_path, _ = self._stack.pop(0)
            self._remove_file(old_path)
        self._notify()

    def discard(self, snapshot_path):
        """Remove an unused snapshot when an operation fails or changes nothing."""
        self._remove_file(snapshot_path)

    def undo(self, connection):
        """Restore the most recent snapshot onto the active connection."""
        if connection is None or not self._stack:
            return None

        snapshot_path, label = self._stack[-1]
        if not os.path.exists(snapshot_path):
            self._stack.pop()
            self._notify()
            raise OSError("Undo snapshot file is missing.")

        if connection.in_transaction:
            connection.rollback()

        snap_conn = sqlite3.connect(snapshot_path)
        try:
            snap_conn.backup(connection)
        finally:
            snap_conn.close()

        self._stack.pop()
        self._remove_file(snapshot_path)
        self._notify()
        return label

    def clear(self):
        """Discard all undo history and delete temporary snapshot files."""
        self._stack.clear()
        self._counter = 0
        if self._temp_dir is not None:
            self._temp_dir.cleanup()
            self._temp_dir = None
        self._notify()


class DatabaseManager:

    def __init__(self):
        self.connection = None
        self.database_path = None
        self.undo = UndoManager()

    def create_database(self, path):
        if os.path.exists(path):
            raise FileExistsError("Database file already exists.")

        return self.connect_database(path)

    def open_database(self, path):
        if not os.path.exists(path):
            raise FileNotFoundError("Database file not found.")

        return self.connect_database(path)

    def connect_database(self, path):
        new_connection = sqlite3.connect(path)

        try:
            new_connection.execute("PRAGMA schema_version")
        except sqlite3.Error:
            new_connection.close()
            raise

        new_connection.row_factory = sqlite3.Row

        if self.connection is not None:
            self.connection.close()

        self.connection = new_connection
        self.database_path = path
        self.undo.clear()

        return self.connection

    def close_database(self):
        self.undo.clear()
        if self.connection is not None:
            self.connection.close()
            self.connection = None
            self.database_path = None
