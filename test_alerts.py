import unittest
from collections import deque
from unittest.mock import Mock, patch
from pathlib import Path

from main import MonitoringApp
from boundary import BoundaryDetector


class TestAlertHandling(unittest.TestCase):
    def setUp(self):
        # Exercise application methods without creating a GUI or using a camera.
        self.app = MonitoringApp.__new__(MonitoringApp)
        self.app.pending_alerts = deque()
        self.app.alerted_tracks = {}
        self.app.source_type = "Simulation"
        self.app.incident_count = 0
        self.app.boundary = BoundaryDetector(direction="down")
        self.app.capture = None
        self.app.after_id = None

        for name in (
            "alert_text", "alert_label", "acknowledge_button",
            "incident_total", "evidence_text", "database", "preview",
            "people_count", "status", "webcam_button", "video_button",
            "demo_button", "stop_button"
        ):
            setattr(self.app, name, Mock())

    def record(self, ids):
        people = [
            (i, (10, 10, 20, 20, 1.0))
            for i in ids
        ]

        with patch("main.winsound.PlaySound"), patch(
            "main.save_incident_snapshot",
            return_value=Path("test.jpg")
        ):
            self.app.record_incidents(None, people, ids)

    def test_empty_queue_disables_acknowledgement(self):
        self.app.refresh_alert()

        self.app.alert_text.set.assert_called_with(
            "No unacknowledged alerts"
        )

        self.app.acknowledge_button.configure.assert_called_with(
            state="disabled"
        )

    def test_new_alert_does_not_replace_old_alert(self):
        self.record([1])
        self.record([2])

        self.assertEqual(
            list(self.app.pending_alerts), [1, 2]
        )

        self.app.alert_text.set.assert_called_with(
            "SIMULATED OVERBOARD: Track ID 1 | Pending: 2"
        )

        self.assertEqual(
            self.app.database.add_incident.call_count, 2
        )

    def test_acknowledges_one_incident_at_a_time(self):
        self.record([1, 2])
        self.app.acknowledge_alert()

        self.assertEqual(
            list(self.app.pending_alerts), [2]
        )

        self.app.alert_text.set.assert_called_with(
            "SIMULATED OVERBOARD: Track ID 2 | Pending: 1"
        )

        self.app.acknowledge_alert()

        self.assertFalse(self.app.pending_alerts)
        self.assertEqual(self.app.incident_count, 2)

        self.app.acknowledge_button.configure.assert_called_with(
            state="disabled"
        )

    def test_repeated_crossings_are_separate_alerts(self):
        self.record([1])
        self.record([1])

        self.app.acknowledge_alert()

        self.assertEqual(
            list(self.app.pending_alerts), [1]
        )

    def test_stop_preserves_unacknowledged_alerts(self):
        self.record([1, 2])
        self.app.stop()

        self.assertEqual(
            list(self.app.pending_alerts), [1, 2]
        )

        self.app.alert_text.set.assert_called_with(
            "SIMULATED OVERBOARD: Track ID 1 | Pending: 2"
        )

    def test_new_session_blocked_until_alerts_acknowledged(self):
        self.record([1])

        with patch("main.messagebox.showinfo") as info, patch(
            "main.cv2.VideoCapture"
        ) as capture:
            self.app.start(0)

            info.assert_called_once()
            capture.assert_not_called()

        self.assertEqual(
            list(self.app.pending_alerts), [1]
        )


if __name__ == "__main__":
    unittest.main()