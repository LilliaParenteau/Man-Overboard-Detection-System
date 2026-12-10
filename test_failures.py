import sqlite3
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from main import MonitoringApp
from boundary import BoundaryDetector
from video_worker import VideoResult


class TestMonitoringFailures(unittest.TestCase):
    def setUp(self):
        self.app = MonitoringApp.__new__(MonitoringApp)

        self.app.capture = None
        self.app.after_id = None
        self.app.stopping = False
        self.app.session_id = "test-session"
        self.app.source_type = "Webcam"
        self.app.reset_session_counts()
        self.app.pending_alerts = deque()
        self.app.boundary = BoundaryDetector(direction="down")

        for name in (
            "root", "status", "people_count", "incident_total",
            "evidence_text", "alert_text", "alert_label",
            "acknowledge_button", "webcam_button", "video_button",
            "demo_button", "stop_button", "preview", "database"
        ):
            setattr(self.app, name, Mock())

        self.app.save_camera_screenshots = Mock()
        self.app.save_camera_screenshots.get.return_value = False

        self.people = [
            (1, (10, 10, 20, 20, 0.90))
        ]

        self.worker = Mock()
        self.worker.is_alive.return_value = False
        self.worker.request_frame.return_value = True

    def attach(self, result, alive=False):
        self.worker.poll.return_value = result
        self.worker.is_alive.return_value = alive
        self.app.capture = self.worker

    def test_unavailable_camera(self):
        self.attach(
            VideoResult("source_error", message="Unavailable")
        )

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()

            error.assert_called_once_with(
                "Video Error", "Unavailable"
            )

        self.worker.stop.assert_called_once()
        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Video source unavailable"
        )

    def test_worker_start_failure(self):
        self.worker.start.side_effect = RuntimeError(
            "Test start failure"
        )

        with patch(
            "main.VideoWorker", return_value=self.worker
        ), patch("main.messagebox.showerror") as error:
            self.app.start(0)
            error.assert_called_once()

        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Video worker unavailable"
        )

    def test_detector_initialization_failure(self):
        self.attach(
            VideoResult(
                "detector_error",
                message="Test model failure"
            )
        )

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()

            error.assert_called_once_with(
                "Detection Error", "Test model failure"
            )

        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Detector unavailable"
        )

    def test_camera_interruption(self):
        self.attach(VideoResult("end"))

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()
            error.assert_called_once()

        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Camera frame unavailable"
        )

        self.app.webcam_button.configure.assert_called_with(
            state="normal"
        )

    def test_recorded_video_ends(self):
        self.app.source_type = "Recorded video"
        self.attach(VideoResult("end"))

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()
            error.assert_not_called()

        self.assertIsNone(self.app.capture)

        self.app.status.set.assert_called_with(
            "Video ended or unavailable"
        )

    def test_frame_error_stops_monitoring(self):
        self.attach(
            VideoResult("frame_error", message="Empty frame")
        )

        with patch("main.messagebox.showerror") as error:
            self.app.update_frame()

            error.assert_called_once_with(
                "Monitoring Error", "Empty frame"
            )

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
        ):
            self.app.record_incidents(
                None, self.people, [1]
            )

        self.assertEqual(
            list(self.app.pending_alerts), [1]
        )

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

    def test_start_schedules_poll_without_waiting(self):
        with patch(
            "main.VideoWorker", return_value=self.worker
        ):
            self.app.start(0)

        self.worker.start.assert_called_once()
        self.worker.poll.assert_not_called()

        self.app.root.after.assert_called_with(
            1, self.app.update_frame
        )

        self.app.status.set.assert_called_with(
            "Starting: Webcam"
        )

    def test_ready_requests_first_frame(self):
        self.attach(
            VideoResult("ready", fps=25),
            alive=True
        )

        self.app.update_frame()

        self.assertEqual(
            self.app.frame_interval, 0.04
        )

        self.worker.request_frame.assert_called_once()

        self.app.root.after.assert_called_with(
            10, self.app.update_frame
        )

    def test_frame_is_processed_before_next_request(self):
        frame = np.zeros(
            (30, 40, 3), dtype=np.uint8
        )

        self.attach(
            VideoResult("frame", frame, self.people),
            alive=True
        )

        self.app.frame_started = 0
        self.app.frame_interval = 0
        self.app.process_frame = Mock()

        self.app.update_frame()

        self.app.process_frame.assert_called_once_with(
            frame, self.people
        )

        self.worker.request_frame.assert_not_called()

        self.app.root.after.assert_called_with(
            1, self.app.request_worker_frame
        )

    def test_stop_blocks_new_sessions_until_worker_exits(self):
        self.attach(None, alive=True)

        self.app.stop()

        self.worker.stop.assert_called_once()

        self.assertIs(
            self.app.capture, self.worker
        )

        self.app.status.set.assert_called_with(
            "Stopping video worker..."
        )

        with patch("main.VideoWorker") as constructor:
            self.app.start(0)
            constructor.assert_not_called()

        self.worker.is_alive.return_value = False

        callback = self.app.root.after.call_args.args[1]
        callback()

        self.assertIsNone(self.app.capture)

        self.app.webcam_button.configure.assert_called_with(
            state="normal"
        )

    def test_close_waits_for_worker(self):
        self.attach(None, alive=True)
        self.app.close_history = Mock()

        self.app.close()

        self.app.root.destroy.assert_not_called()

        self.worker.is_alive.return_value = False

        callback = self.app.root.after.call_args.args[1]
        callback()

        self.app.close_history.assert_called_once()
        self.app.root.destroy.assert_called_once()

    def test_idle_poll_does_not_block(self):
        self.attach(None, alive=True)

        self.app.update_frame()

        self.app.root.after.assert_called_with(
            10, self.app.update_frame
        )

        self.worker.request_frame.assert_not_called()


if __name__ == "__main__":
    unittest.main()