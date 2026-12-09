import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from incidents import get_incident_directory


class IncidentDatabase:
    def __init__(self, database_path=None):
        if database_path is None:
            database_path = (
                get_incident_directory().parent / "incidents.db"
            )

        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(
            parents=True, exist_ok=True
        )

        self.initialize()

    def initialize(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.execute("BEGIN IMMEDIATE")

            connection.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    track_id INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    boundary_position REAL NOT NULL,
                    confidence REAL NOT NULL,
                    screenshot_filename TEXT,
                    session_id TEXT
                )
            """)

            columns = {
                column[1]
                for column in connection.execute(
                    "PRAGMA table_info(incidents)"
                )
            }

            if "session_id" not in columns:
                connection.execute("""
                    ALTER TABLE incidents
                    ADD COLUMN session_id TEXT
                """)

            connection.commit()

    def add_incident(
        self, track_id, source, direction,
        boundary_position, confidence,
        screenshot_filename=None, session_id=None
    ):
        timestamp = datetime.now(timezone.utc).isoformat(
            timespec="milliseconds"
        )

        with closing(sqlite3.connect(self.database_path)) as connection:
            cursor = connection.execute("""
                INSERT INTO incidents (
                    timestamp,
                    track_id,
                    source,
                    direction,
                    boundary_position,
                    confidence,
                    screenshot_filename,
                    session_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                timestamp,
                track_id,
                source,
                direction,
                boundary_position,
                confidence,
                screenshot_filename,
                session_id
            ))

            connection.commit()

            return cursor.lastrowid

    def get_incidents(self):
        with closing(sqlite3.connect(self.database_path)) as connection:
            connection.row_factory = sqlite3.Row

            return connection.execute("""
                SELECT *
                FROM incidents
                ORDER BY id DESC
            """).fetchall()