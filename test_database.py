import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from database import IncidentDatabase


class TestIncidentDatabase(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.path = Path(self.temp.name) / "incidents.db"
        self.database = IncidentDatabase(self.path)

    def test_records_incident(self):
        incident_id = self.database.add_incident(
            1, "Webcam", "right", 0.5, 0.90, "test.jpg"
        )

        records = self.database.get_incidents()

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], incident_id)
        self.assertEqual(records[0]["track_id"], 1)
        self.assertEqual(records[0]["source"], "Webcam")
        self.assertEqual(records[0]["direction"], "right")
        self.assertEqual(records[0]["boundary_position"], 0.5)
        self.assertAlmostEqual(records[0]["confidence"], 0.90)
        self.assertEqual(
            records[0]["screenshot_filename"], "test.jpg"
        )
        self.assertTrue(records[0]["timestamp"])

    def test_preserves_records_after_reopening(self):
        self.database.add_incident(
            1, "Webcam", "right", 0.5, 0.90
        )

        reopened = IncidentDatabase(self.path)

        records = reopened.get_incidents()

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["track_id"], 1)

    def test_returns_newest_incident_first(self):
        self.database.add_incident(
            1, "Webcam", "right", 0.5, 0.90
        )

        self.database.add_incident(
            2, "Recorded video", "left", 0.4, 0.85
        )

        records = self.database.get_incidents()

        self.assertEqual(
            [record["track_id"] for record in records],
            [2, 1]
        )

    def test_records_incident_without_screenshot(self):
        self.database.add_incident(
            1, "Webcam", "right", 0.5, 0.90
        )

        records = self.database.get_incidents()

        self.assertIsNone(
            records[0]["screenshot_filename"]
        )

    def test_parameterized_query(self):
        source = "Test'; DROP TABLE incidents; --"

        self.database.add_incident(
            1, source, "right", 0.5, 0.90
        )

        records = self.database.get_incidents()

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["source"], source)

    def test_rejects_missing_required_field(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.database.add_incident(
                None, "Webcam", "right", 0.5, 0.90
            )

        self.assertEqual(self.database.get_incidents(), [])


if __name__ == "__main__":
    unittest.main()