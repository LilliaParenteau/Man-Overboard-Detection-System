import unittest
from collections import deque
from unittest.mock import Mock

import numpy as np

from main import MonitoringApp
from boundary import BoundaryDetector


class TestMonitoringVisuals(unittest.TestCase):
    def setUp(self):
        self.app = MonitoringApp.__new__(MonitoringApp)

        self.app.pending_alerts = deque()
        self.app.source_type = "Simulation"
        self.app.boundary = BoundaryDetector(direction="down")

        self.app.alert_text = Mock()
        self.app.alert_label = Mock()
        self.app.acknowledge_button = Mock()

        self.people = [
            (1, (10, 25, 30, 45, 1.0)),
            (2, (70, 25, 90, 45, 1.0))
        ]

        self.green = (0, 255, 0)
        self.red = (0, 0, 255)

    def draw(self, crossings=None):
        frame = np.zeros(
            (100, 100, 3), dtype=np.uint8
        )

        self.app.draw_detections(
            frame,
            self.people,
            crossings or []
        )

        return frame

    def test_normal_tracks_are_green(self):
        frame = self.draw()

        self.assertEqual(
            tuple(frame[30, 10]), self.green
        )

        self.assertEqual(
            tuple(frame[30, 70]), self.green
        )

    def test_new_crossing_is_red(self):
        frame = self.draw([1])

        self.assertEqual(
            tuple(frame[30, 10]), self.red
        )

        self.assertEqual(
            tuple(frame[30, 70]), self.green
        )

    def test_pending_alert_remains_red(self):
        self.app.pending_alerts.extend([1, 2])

        for _ in range(150):
            frame = self.draw()

            self.assertEqual(
                tuple(frame[30, 10]), self.red
            )

            self.assertEqual(
                tuple(frame[30, 70]), self.red
            )

    def test_acknowledgement_restores_green(self):
        self.app.pending_alerts.extend([1, 2])

        self.app.acknowledge_alert()
        frame = self.draw()

        self.assertEqual(
            tuple(frame[30, 10]), self.green
        )

        self.assertEqual(
            tuple(frame[30, 70]), self.red
        )

    def test_repeated_pending_alert_preserves_red(self):
        self.app.pending_alerts.extend([1, 1])

        self.app.acknowledge_alert()
        frame = self.draw()

        self.assertEqual(
            tuple(frame[30, 10]), self.red
        )

        self.app.acknowledge_alert()
        frame = self.draw()

        self.assertEqual(
            tuple(frame[30, 10]), self.green
        )

    def test_center_marker_is_visible(self):
        frame = self.draw()

        self.assertEqual(
            tuple(frame[35, 20]),
            (255, 255, 255)
        )

    def test_horizontal_boundary_limits(self):
        frame = self.draw()

        self.assertEqual(
            tuple(frame[47, 40]),
            (0, 180, 180)
        )

        self.assertEqual(
            tuple(frame[50, 40]),
            (0, 255, 255)
        )

        self.assertEqual(
            tuple(frame[53, 40]),
            (0, 180, 180)
        )

    def test_vertical_boundary_limits(self):
        self.app.boundary = BoundaryDetector(
            direction="right"
        )

        frame = self.draw()

        self.assertEqual(
            tuple(frame[40, 47]),
            (0, 180, 180)
        )

        self.assertEqual(
            tuple(frame[40, 50]),
            (0, 255, 255)
        )

        self.assertEqual(
            tuple(frame[40, 53]),
            (0, 180, 180)
        )


if __name__ == "__main__":
    unittest.main()