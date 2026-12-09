import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from database import IncidentDatabase
from history import IncidentHistory


class TestIncidentHistory(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.directory = Path(self.temp.name) / "incidents"
        self.directory.mkdir()

        self.database = IncidentDatabase(
            Path(self.temp.name) / "incidents.db"
        )

        self.history = IncidentHistory.__new__(IncidentHistory)
        self.history.database = self.database
        self.history.records = {}
        self.history.table = Mock()
        self.history.table.get_children.return_value = ()
        self.history.status = Mock()

        directory_patcher = patch(
            "history.get_incident_directory",
            return_value=self.directory
        )
        directory_patcher.start()
        self.addCleanup(directory_patcher.stop)

        self.screenshot = self.directory / "test.jpg"

        # Only file existence and path validation are tested here.
        self.screenshot.touch()

    def add_incident(
        self, source="Simulation", filename=None,
        session_id="test-session"
    ):
        return self.database.add_incident(
            track_id=1,
            source=source,
            direction="down",
            boundary_position=0.5,
            confidence=0.9,
            screenshot_filename=filename,
            session_id=session_id
        )

    def test_refresh_displays_records_and_session_counts(self):
        self.add_incident(filename="test.jpg")
        self.add_incident(filename="missing.jpg")
        self.add_incident(
            source="Webcam", session_id=None
        )

        self.history.refresh()

        rows = [
            call.kwargs["values"]
            for call in self.history.table.insert.call_args_list
        ]

        self.assertEqual([row[0] for row in rows], [3, 2, 1])
        self.assertEqual(rows[0][2], "Legacy / unknown")
        self.assertEqual(rows[0][7], "90%")
        self.assertEqual(rows[0][8], "Not saved")
        self.assertEqual(rows[1][2], "test-session")
        self.assertEqual(rows[1][7], "N/A (Demo)")
        self.assertEqual(rows[1][8], "Missing")
        self.assertEqual(rows[2][8], "Available")

        self.history.status.set.assert_called_with(
            "Total records: 3 | Simulated: 2"
            " | Camera/video: 1 | Identified sessions: 1"
        )

    def test_refresh_removes_stale_rows(self):
        self.history.records["99"] = {"id": 99}
        self.history.table.get_children.return_value = ("99",)

        self.add_incident()
        self.history.refresh()

        self.history.table.delete.assert_called_once_with("99")
        self.assertEqual(list(self.history.records), ["1"])

    def test_database_failure_preserves_existing_rows(self):
        self.history.records["99"] = {"id": 99}

        with patch.object(
            self.database, "get_incidents",
            side_effect=sqlite3.OperationalError("Test read failure")
        ), patch("history.messagebox.showerror") as error:
            self.history.refresh()

            error.assert_called_once_with(
                "Database Error", "Test read failure"
            )

        self.history.table.delete.assert_not_called()
        self.history.table.insert.assert_not_called()
        self.assertIn("99", self.history.records)

    def test_accepts_existing_local_screenshot(self):
        self.assertEqual(
            self.history.get_screenshot_path("test.jpg"),
            self.screenshot.resolve()
        )

    def test_rejects_unsafe_or_missing_screenshot_paths(self):
        outside = self.directory.parent / "outside.jpg"
        outside.touch()

        (self.directory / "test.txt").touch()
        (self.directory / "folder.jpg").mkdir()

        for filename in (
            None, "", "missing.jpg", "test.txt", "folder.jpg",
            "../outside.jpg", str(outside), str(self.screenshot)
        ):
            with self.subTest(filename=filename):
                self.assertIsNone(
                    self.history.get_screenshot_path(filename)
                )

    def test_open_without_selection(self):
        self.history.table.selection.return_value = ()

        with patch("history.messagebox.showinfo") as info, patch(
            "history.os.startfile", create=True
        ) as opener:
            self.history.open_screenshot()

            info.assert_called_once_with(
                "Incident History", "Select an incident first."
            )
            opener.assert_not_called()

    def test_opens_selected_screenshot(self):
        self.add_incident(filename="test.jpg")
        self.history.refresh()
        self.history.table.selection.return_value = ("1",)

        with patch("history.os.startfile", create=True) as opener:
            self.history.open_screenshot()

            opener.assert_called_once_with(
                str(self.screenshot.resolve())
            )

    def test_open_missing_screenshot(self):
        self.add_incident(filename="missing.jpg")
        self.history.refresh()
        self.history.table.selection.return_value = ("1",)

        with patch("history.messagebox.showinfo") as info, patch(
            "history.os.startfile", create=True
        ) as opener:
            self.history.open_screenshot()

            info.assert_called_once()
            opener.assert_not_called()

    def test_screenshot_open_failure(self):
        self.add_incident(filename="test.jpg")
        self.history.refresh()
        self.history.table.selection.return_value = ("1",)

        with patch(
            "history.os.startfile", create=True,
            side_effect=OSError("Test open failure")
        ), patch("history.messagebox.showerror") as error:
            self.history.open_screenshot()

            error.assert_called_once_with(
                "Screenshot Error", "Test open failure"
            )


if __name__ == "__main__":
    unittest.main()