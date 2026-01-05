import sqlite3
import json
from datetime import datetime, timedelta

class Cache:
    def __init__(self, db_path: str):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS cache (
                key TEXT PRIMARY KEY,
                value TEXT,
                timestamp DATETIME
            )
        """)
        self.conn.commit()

    def get(self, key: str):
        cursor = self.conn.execute(
            "SELECT value FROM cache WHERE key = ? AND timestamp > ?",
            (key, datetime.now() - timedelta(hours=24))
        )
        row = cursor.fetchone()
        return json.loads(row[0]) if row else None

    def set(self, key: str, value: dict):
        self.conn.execute(
            "INSERT OR REPLACE INTO cache (key, value, timestamp) VALUES (?, ?, ?)",
            (key, json.dumps(value), datetime.now())
        )
        self.conn.commit()