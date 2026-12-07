import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cv2
import numpy as np

from incidents import save_incident_snapshot


class TestIncidents(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.directory = Path(self.temp.name) / "incidents"
        self.frame = np.zeros((100, 100, 3), dtype=np.uint8)

    def test_creates_incident_directory(self):
        save_incident_snapshot(self.frame, 1, self.directory)

        self.assertTrue(self.directory.is_dir())

    def test_saves_valid_screenshot(self):
        path = save_incident_snapshot(
            self.frame, 1, self.directory
        )

        self.assertTrue(path.is_file())
        self.assertEqual(path.suffix, ".jpg")
        self.assertIn("person_1", path.name)

        image = cv2.imdecode(
            np.frombuffer(path.read_bytes(), dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

        self.assertIsNotNone(image)
        self.assertEqual(image.shape, self.frame.shape)

    def test_creates_unique_filenames(self):
        first = save_incident_snapshot(
            self.frame, 1, self.directory
        )

        second = save_incident_snapshot(
            self.frame, 1, self.directory
        )

        self.assertNotEqual(first, second)
        self.assertTrue(first.exists())
        self.assertTrue(second.exists())

    def test_handles_encoding_failure(self):
        with patch(
            "incidents.cv2.imencode",
            return_value=(False, None)
        ):
            with self.assertRaises(OSError):
                save_incident_snapshot(
                    self.frame, 1, self.directory
                )


if __name__ == "__main__":
    unittest.main()