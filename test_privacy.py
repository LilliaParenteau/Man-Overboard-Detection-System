import sqlite3
import unittest
from collections import deque
from pathlib import Path
from unittest.mock import Mock, patch

from main import MonitoringApp
from boundary import BoundaryDetector


class TestScreenshotPrivacy(unittest.TestCase):
    def setUp(self):
        self.app = MonitoringApp.__new__(MonitoringApp)

        self.app.pending_alerts = deque()
        self.app.session_id = "test-session"
        self.app.alerted_tracks = {}
        self.app.reset_session_counts()
        self.app.source_type = "Webcam"
        self.app.boundary = BoundaryDetector(direction="down")

        self.app.save_camera_screenshots = Mock()
        self.app.save_camera_screenshots.get.return_value = False

        for name in (
            "alert_text",
            "alert_label",
            "acknowledge_button",
            "incident_total",
            "evidence_text",
            "status",
            "database"
        ):
            setattr(self.app, name, Mock())

        self.people = [
            (1, (10, 10, 20, 20, 0.90))
        ]

        sound_patcher = patch("main.winsound.PlaySound")
        self.sound = sound_patcher.start()
        self.addCleanup(sound_patcher.stop)

        screenshot_patcher = patch(
            "main.save_incident_snapshot",
            return_value=Path("test.jpg")
        )

        self.snapshot = screenshot_patcher.start()
        self.addCleanup(screenshot_patcher.stop)

    def test_webcam_screenshots_disabled(self):
        self.app.record_incidents(
            None, self.people, [1]
        )

        self.snapshot.assert_not_called()

        self.assertEqual(
            self.app.incident_count, 1
        )

        self.app.database.add_incident.assert_called_once()

        self.assertIsNone(
            self.app.database.add_incident.call_args.kwargs[
                "screenshot_filename"
            ]
        )

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: disabled | Logged: 1/1"
        )

        self.sound.assert_called_once()

    def test_recorded_video_screenshots_disabled(self):
        self.app.source_type = "Recorded video"

        self.app.record_incidents(
            None, self.people, [1]
        )

        self.snapshot.assert_not_called()

        self.app.database.add_incident.assert_called_once()

        self.assertIsNone(
            self.app.database.add_incident.call_args.kwargs[
                "screenshot_filename"
            ]
        )

    def test_camera_screenshots_enabled(self):
        for source in ("Webcam", "Recorded video"):
            with self.subTest(source=source):
                self.app.source_type = source

                self.app.save_camera_screenshots.get.return_value = True

                self.snapshot.reset_mock()
                self.app.database.add_incident.reset_mock()

                self.app.record_incidents(
                    None, self.people, [1]
                )

                self.snapshot.assert_called_once()

                self.assertEqual(
                    self.app.database.add_incident.call_args.kwargs[
                        "screenshot_filename"
                    ],
                    "test.jpg"
                )

    def test_simulation_always_saves_screenshots(self):
        self.app.source_type = "Simulation"

        self.app.record_incidents(
            None, self.people, [1]
        )

        self.snapshot.assert_called_once()

        self.assertEqual(
            self.app.database.add_incident.call_args.kwargs[
                "screenshot_filename"
            ],
            "test.jpg"
        )

    def test_screenshot_failure_preserves_incident(self):
        self.app.save_camera_screenshots.get.return_value = True
        self.snapshot.side_effect = OSError("Test write failure")

        self.app.record_incidents(
            None, self.people, [1]
        )

        self.app.database.add_incident.assert_called_once()

        self.assertIsNone(
            self.app.database.add_incident.call_args.kwargs[
                "screenshot_filename"
            ]
        )

        self.assertEqual(
            list(self.app.pending_alerts), [1]
        )

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 0/1 | Logged: 1/1"
        )


    def test_separate_simulated_crossings_accumulate_counts(self):
        self.app.source_type = "Simulation"
        self.app.record_incidents(None, self.people, [1])
        second_person = [(2, (10, 10, 20, 20, 0.90))]
        self.app.record_incidents(None, second_person, [2])

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 2/2 | Logged: 2/2"
        )
        self.assertEqual(self.snapshot.call_count, 2)
        self.assertEqual(self.app.database.add_incident.call_count, 2)

    def test_counts_respect_changes_to_screenshot_setting(self):
        self.app.record_incidents(None, self.people, [1])
        self.app.save_camera_screenshots.get.return_value = True
        self.app.record_incidents(None, self.people, [1])
        self.app.save_camera_screenshots.get.return_value = False
        self.app.record_incidents(None, self.people, [1])

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 1/1 (2 skipped) | Logged: 3/3"
        )
        self.snapshot.assert_called_once()

    def test_screenshot_failure_remains_in_session_total(self):
        self.app.source_type = "Simulation"
        self.snapshot.side_effect = [OSError("Test write failure"), Path("test.jpg")]
        self.app.record_incidents(None, self.people, [1])
        self.app.record_incidents(None, self.people, [1])

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 1/2 | Logged: 2/2"
        )

    def test_database_failure_remains_in_session_total(self):
        self.app.source_type = "Simulation"
        self.app.database.add_incident.side_effect = [
            sqlite3.OperationalError("Test database failure"), None
        ]
        self.app.record_incidents(None, self.people, [1])
        self.app.record_incidents(None, self.people, [1])

        self.app.evidence_text.set.assert_called_with(
            "Screenshots: 2/2 | Logged: 1/2 | Database write failed"
        )


if __name__ == "__main__":
    unittest.main()