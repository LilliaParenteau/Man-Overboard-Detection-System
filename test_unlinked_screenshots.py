import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from database import IncidentDatabase
from history import IncidentHistory


class TestUnlinkedScreenshots(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.directory = Path(temp.name) / "incidents"
        self.directory.mkdir()

        self.database = IncidentDatabase(
            Path(temp.name) / "incidents.db"
        )

        self.history = IncidentHistory.__new__(IncidentHistory)
        self.history.database = self.database

        patcher = patch(
            "history.get_incident_directory",
            return_value=self.directory
        )
        patcher.start()
        self.addCleanup(patcher.stop)

        self.linked = "incident_linked_person_1.jpg"
        self.unlinked = "incident_unlinked_person_2.jpg"

    def create_file(self, filename):
        path = self.directory / filename
        path.touch()
        return path

    def add_record(self, filename):
        self.database.add_incident(
            track_id=1,
            source="Simulation",
            direction="down",
            boundary_position=0.5,
            confidence=1.0,
            screenshot_filename=filename
        )

    def test_finds_only_unlinked_incident_images(self):
        self.create_file(self.linked)
        self.create_file(self.unlinked)
        self.create_file("unrelated.jpg")
        self.create_file("incident_notes.txt")
        (self.directory / "incident_folder.jpg").mkdir()

        self.add_record(self.linked)
        self.add_record(None)

        results = self.history.get_unlinked_screenshots(
            self.database.get_incidents()
        )

        self.assertEqual(results, [self.unlinked])

    def test_missing_directory_is_empty(self):
        self.directory.rmdir()

        self.assertEqual(
            self.history.get_unlinked_screenshots([]), []
        )

    def test_review_preserves_files_and_database(self):
        path = self.create_file(self.unlinked)

        with patch(
            "history.messagebox.askyesno", return_value=False
        ) as prompt, patch(
            "history.os.startfile", create=True
        ) as opener:
            self.history.review_unlinked_screenshots()

            self.assertIn(
                self.unlinked, prompt.call_args.args[1]
            )
            opener.assert_not_called()

        self.assertTrue(path.is_file())
        self.assertEqual(self.database.get_incidents(), [])

    def test_review_opens_folder_when_confirmed(self):
        self.create_file(self.unlinked)

        with patch(
            "history.messagebox.askyesno", return_value=True
        ), patch("history.os.startfile", create=True) as opener:
            self.history.review_unlinked_screenshots()

            opener.assert_called_once_with(
                str(self.directory.resolve())
            )

    def test_review_reports_no_unlinked_files(self):
        self.create_file(self.linked)
        self.add_record(self.linked)

        with patch("history.messagebox.showinfo") as info:
            self.history.review_unlinked_screenshots()

            info.assert_called_once_with(
                "Unlinked Screenshots",
                "No unlinked incident screenshots were found."
            )

    def test_database_read_failure_prevents_review(self):
        self.create_file(self.unlinked)

        with patch.object(
            self.database, "get_incidents",
            side_effect=sqlite3.OperationalError("Test read failure")
        ), patch("history.messagebox.showerror") as error, patch(
            "history.messagebox.askyesno"
        ) as prompt:
            self.history.review_unlinked_screenshots()

            error.assert_called_once()
            prompt.assert_not_called()

    def test_folder_scan_failure_is_reported(self):
        with patch.object(
            Path, "iterdir",
            side_effect=PermissionError("Test access failure")
        ), patch("history.messagebox.showerror") as error:
            self.history.review_unlinked_screenshots()

            error.assert_called_once()

    def test_folder_open_failure_is_reported(self):
        self.create_file(self.unlinked)

        with patch(
            "history.messagebox.askyesno", return_value=True
        ), patch(
            "history.os.startfile", create=True,
            side_effect=OSError("Test open failure")
        ), patch("history.messagebox.showerror") as error:
            self.history.review_unlinked_screenshots()

            error.assert_called_once_with(
                "Screenshot Error", "Test open failure"
            )


if __name__ == "__main__":
    unittest.main()