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
            "demo_button", "stop_button", "preview",
            "orientation", "orientation_selector", "boundary_text",
            "negative_button", "positive_button", "reverse_button"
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

    def test_demo_uses_fixed_boundary_and_restores_settings(self):
        self.app.boundary = BoundaryDetector(0.7, "left")
        self.app.start(DemoSource())

        self.assertEqual(self.app.boundary.position, 0.5)
        self.assertEqual(self.app.boundary.direction, "down")

        self.app.orientation.set.assert_called_with(
            "Horizontal"
        )

        self.app.orientation_selector.configure.assert_called_with(
            state="disabled"
        )

        self.app.stop()

        self.assertEqual(self.app.boundary.position, 0.7)
        self.assertEqual(self.app.boundary.direction, "left")

        self.app.orientation.set.assert_called_with(
            "Vertical"
        )

        self.app.orientation_selector.configure.assert_called_with(
            state="readonly"
        )

    def test_demo_ignores_boundary_changes(self):
        self.app.start(DemoSource())

        self.app.move_boundary(0.05)
        self.app.reverse_direction()

        self.app.orientation.get.return_value = "Vertical"
        self.app.change_orientation()

        self.assertEqual(self.app.boundary.position, 0.5)
        self.assertEqual(self.app.boundary.direction, "down")

    def test_demo_produces_two_incidents_with_custom_prior_settings(self):
        self.app.boundary = BoundaryDetector(0.8, "up")
        self.app.start(DemoSource())

        self.app.display_frame = Mock()

        with patch("main.winsound.PlaySound"), patch(
            "main.save_incident_snapshot",
            return_value=Path("test.jpg")
        ):
            for _ in range(241):
                self.app.update_frame()

        records = self.database.get_incidents()

        self.assertEqual(len(records), 2)
        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 2/2 | Logged: 2/2"
        )

        self.assertTrue(
            all(r["direction"] == "down" for r in records)
        )

        self.assertTrue(
            all(r["boundary_position"] == 0.5 for r in records)
        )

        self.assertEqual(self.app.boundary.position, 0.8)
        self.assertEqual(self.app.boundary.direction, "up")
        self.assertIsNone(self.app.capture)

        self.assertEqual(
            list(self.app.pending_alerts), [1, 2]
        )


    def test_evidence_counts_reset_for_new_session(self):
        self.app.start(DemoSource())
        self.record_incident(1)
        self.record_incident(2)
        self.app.acknowledge_alert()
        self.app.acknowledge_alert()
        self.app.stop()

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 2/2 | Logged: 2/2"
        )
        self.app.start(DemoSource())
        self.assertEqual(self.app.incident_count, 0)
        self.assertEqual(self.app.screenshot_requested_count, 0)
        self.assertEqual(self.app.screenshot_saved_count, 0)
        self.assertEqual(self.app.logged_count, 0)
        self.app.evidence_text.set.assert_called_with(
            "No incidents recorded this session"
        )
        self.record_incident(1)
        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 1/1 | Logged: 1/1"
        )
        self.assertEqual(len(self.database.get_incidents()), 3)


if __name__ == "__main__":
    unittest.main()