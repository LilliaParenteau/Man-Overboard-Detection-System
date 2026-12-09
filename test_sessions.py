import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from database import IncidentDatabase


class TestMonitoringSessions(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.path = Path(self.temp.name) / "incidents.db"
        self.database = IncidentDatabase(self.path)

    def add_incident(self, session_id=None):
        return self.database.add_incident(
            track_id=1,
            source="Simulation",
            direction="down",
            boundary_position=0.5,
            confidence=1.0,
            session_id=session_id
        )

    def create_legacy_database(self):
        legacy_path = Path(self.temp.name) / "legacy.db"

        with closing(sqlite3.connect(legacy_path)) as connection:
            connection.execute("""
                CREATE TABLE incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    track_id INTEGER NOT NULL,
                    source TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    boundary_position REAL NOT NULL,
                    confidence REAL NOT NULL,
                    screenshot_filename TEXT
                )
            """)

            connection.execute("""
                INSERT INTO incidents (
                    timestamp,
                    track_id,
                    source,
                    direction,
                    boundary_position,
                    confidence,
                    screenshot_filename
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                "2026-01-01T12:00:00+00:00",
                1,
                "Simulation",
                "down",
                0.5,
                1.0,
                "test.jpg"
            ))

            connection.commit()

        return legacy_path

    def test_stores_session_identifier(self):
        self.add_incident("session-a")

        records = self.database.get_incidents()

        self.assertEqual(
            records[0]["session_id"], "session-a"
        )

    def test_distinguishes_separate_sessions(self):
        self.add_incident("session-a")
        self.add_incident("session-a")
        self.add_incident("session-b")

        records = self.database.get_incidents()

        self.assertEqual(
            [record["session_id"] for record in records],
            ["session-b", "session-a", "session-a"]
        )

        self.assertEqual(
            [record["track_id"] for record in records],
            [1, 1, 1]
        )

    def test_session_identifier_persists(self):
        self.add_incident("session-a")

        reopened = IncidentDatabase(self.path)
        records = reopened.get_incidents()

        self.assertEqual(
            records[0]["session_id"], "session-a"
        )

    def test_supports_missing_session_identifier(self):
        self.add_incident()

        records = self.database.get_incidents()

        self.assertIsNone(records[0]["session_id"])

    def test_migrates_existing_database(self):
        legacy_path = self.create_legacy_database()

        migrated = IncidentDatabase(legacy_path)
        records = migrated.get_incidents()

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], 1)
        self.assertEqual(records[0]["track_id"], 1)
        self.assertEqual(records[0]["source"], "Simulation")
        self.assertEqual(
            records[0]["screenshot_filename"], "test.jpg"
        )
        self.assertIsNone(records[0]["session_id"])

        new_id = migrated.add_incident(
            track_id=1,
            source="Simulation",
            direction="down",
            boundary_position=0.5,
            confidence=1.0,
            session_id="new-session"
        )

        self.assertEqual(new_id, 2)

        reopened = IncidentDatabase(legacy_path)
        records = reopened.get_incidents()

        self.assertEqual(len(records), 2)
        self.assertEqual(
            records[0]["session_id"], "new-session"
        )
        self.assertIsNone(records[1]["session_id"])


if __name__ == "__main__":
    unittest.main()