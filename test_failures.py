import sqlite3
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import Mock, patch

from main import MonitoringApp
from boundary import BoundaryDetector


class TestMonitoringFailures(unittest.TestCase):
    def setUp(self):
        self.app = MonitoringApp.__new__(MonitoringApp)

        self.app.capture = None
        self.app.detector = None
        self.app.after_id = None
        self.app.session_id = "test-session"
        self.app.source_type = "Webcam"
        self.app.incident_count = 0
        self.app.pending_alerts = deque()
        self.app.alerted_tracks = {}
        self.app.boundary = BoundaryDetector(direction="down")

        for name in (
            "root", "status", "people_count",
            "incident_total", "evidence_text",
            "alert_text", "alert_label",
            "acknowledge_button", "webcam_button",
            "video_button", "demo_button",
            "stop_button", "preview", "database"
        ):
            setattr(self.app, name, Mock())

        self.app.save_camera_screenshots = Mock()
        self.app.save_camera_screenshots.get.return_value = False

        self.people = [
            (1, (10, 10, 20, 20, 0.90))
        ]

    def test_unavailable_camera(self):
        capture = Mock()
        capture.isOpened.return_value = False

        with patch(
            "main.cv2.VideoCapture",
            return_value=capture
        ), patch("main.messagebox.showerror") as error:

            self.app.start(0)

            error.assert_called_once()

        capture.release.assert_called_once()
        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Video source unavailable"
        )

    def test_camera_initialization_exception(self):
        with patch(
            "main.cv2.VideoCapture",
            side_effect=RuntimeError("Test camera failure")
        ), patch("main.messagebox.showerror") as error:

            self.app.start(0)

            error.assert_called_once()

        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Video source unavailable"
        )

    def test_detector_initialization_failure(self):
        capture = Mock()
        capture.isOpened.return_value = True

        with patch(
            "main.cv2.VideoCapture",
            return_value=capture
        ), patch(
            "main.PersonDetector",
            side_effect=RuntimeError("Test model failure")
        ), patch("main.messagebox.showerror") as error:

            self.app.start(0)

            error.assert_called_once()

        capture.release.assert_called_once()
        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Detector unavailable"
        )

    def test_camera_interruption(self):
        capture = Mock()
        capture.read.return_value = (False, None)

        self.app.capture = capture

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()

            error.assert_called_once()

        capture.release.assert_called_once()
        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Camera frame unavailable"
        )

        self.app.webcam_button.configure.assert_called_with(
            state="normal"
        )

    def test_recorded_video_ends(self):
        capture = Mock()
        capture.read.return_value = (False, None)

        self.app.capture = capture
        self.app.source_type = "Recorded video"

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()

            error.assert_not_called()

        capture.release.assert_called_once()
        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Video ended or unavailable"
        )

    def test_empty_frame_stops_monitoring(self):
        capture = Mock()
        capture.read.return_value = (True, None)

        self.app.capture = capture

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()

            error.assert_called_once()

        capture.release.assert_called_once()
        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Monitoring error"
        )

    def test_database_failure_preserves_alert(self):
        self.app.source_type = "Simulation"

        self.app.database.add_incident.side_effect = (
            sqlite3.OperationalError("Test database failure")
        )

        with patch("main.winsound.PlaySound"), patch(
            "main.save_incident_snapshot",
            return_value=Path("test.jpg")
        ) as snapshot:

            self.app.record_incidents(
                None, self.people, [1]
            )

            snapshot.assert_called_once()

        self.assertEqual(
            list(self.app.pending_alerts), [1]
        )

        self.assertEqual(self.app.incident_count, 1)

        self.app.status.set.assert_called_with(
            "Monitoring | Database error"
        )

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 1/1 | Logged: 0/1"
            " | Database write failed"
        )

    def test_audio_failure_preserves_incident(self):
        with patch(
            "main.winsound.PlaySound",
            side_effect=RuntimeError("Test audio failure")
        ):
            self.app.record_incidents(
                None, self.people, [1]
            )

        self.app.database.add_incident.assert_called_once()

        self.assertEqual(
            list(self.app.pending_alerts), [1]
        )

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: disabled | Logged: 1/1"
            " | Sound failed"
        )


if __name__ == "__main__":
    unittest.main()