import sqlite3
import os


class DatabaseManager:

    def __init__(self):
        self.connection = None
        self.database_path = None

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

        return self.connection

    def close_database(self):
        if self.connection is not None:
            self.connection.close()
            self.connection = None
            self.database_path = None
