import unittest
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from uuid import UUID

from main import MonitoringApp
from boundary import BoundaryDetector
from database import IncidentDatabase
from demo import DemoSource


class TestSessionIntegration(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.database = IncidentDatabase(
            Path(self.temp.name) / "incidents.db"
        )

        self.app = MonitoringApp.__new__(MonitoringApp)

        self.app.database = self.database
        self.app.capture = None
        self.app.after_id = None
        self.app.session_id = None
        self.app.pending_alerts = deque()
        self.app.alerted_tracks = {}
        self.app.boundary = BoundaryDetector(direction="down")

        for name in (
            "root", "status", "people_count", "incident_total",
            "evidence_text", "alert_text", "alert_label",
            "acknowledge_button", "webcam_button", "video_button",
            "demo_button", "stop_button", "preview"
        ):
            setattr(self.app, name, Mock())

        self.app.root.after.return_value = "after-id"

    def record_incident(self, track_id):
        people = [
            (track_id, (10, 10, 20, 20, 1.0))
        ]

        with patch("main.winsound.PlaySound"), patch(
            "main.save_incident_snapshot",
            return_value=Path("test.jpg")
        ):
            self.app.record_incidents(
                None, people, [track_id]
            )

    def test_each_session_receives_unique_identifier(self):
        self.app.start(DemoSource())
        first_session = self.app.session_id

        self.assertEqual(
            UUID(first_session).version, 4
        )

        self.app.stop()
        self.app.start(DemoSource())

        second_session = self.app.session_id

        self.assertNotEqual(
            first_session, second_session
        )

    def test_incidents_are_linked_to_correct_session(self):
        self.app.start(DemoSource())
        first_session = self.app.session_id

        self.record_incident(1)
        self.record_incident(2)

        self.app.acknowledge_alert()
        self.app.acknowledge_alert()

        self.app.stop()
        self.app.start(DemoSource())

        second_session = self.app.session_id

        self.record_incident(1)

        records = self.database.get_incidents()

        self.assertEqual(
            [record["session_id"] for record in records],
            [second_session, first_session, first_session]
        )

        self.assertEqual(
            [record["track_id"] for record in records],
            [1, 2, 1]
        )


if __name__ == "__main__":
    unittest.main()