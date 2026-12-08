import unittest

from demo import DemoSource
from tracker import PersonTracker
from boundary import BoundaryDetector


class TestDemoSource(unittest.TestCase):
    def setUp(self):
        self.demo = DemoSource()

    def test_frame_dimensions(self):
        frame, detections = self.demo.read()

        self.assertEqual(frame.shape, (360, 640, 3))

    def test_two_simulated_people(self):
        frame, detections = self.demo.read()

        self.assertEqual(len(detections), 2)

    def test_valid_detection_coordinates(self):
        while True:
            frame, detections = self.demo.read()

            if frame is None:
                break

            for x1, y1, x2, y2, confidence in detections:
                self.assertGreaterEqual(x1, 0)
                self.assertGreaterEqual(y1, 0)
                self.assertLess(x2, self.demo.width)
                self.assertLess(y2, self.demo.height)
                self.assertLess(x1, x2)
                self.assertLess(y1, y2)
                self.assertEqual(confidence, 1.0)

    def test_demo_ends(self):
        for _ in range(self.demo.total_frames):
            frame, detections = self.demo.read()
            self.assertIsNotNone(frame)

        frame, detections = self.demo.read()

        self.assertIsNone(frame)
        self.assertEqual(detections, [])

    def test_tracking_ids_remain_consistent(self):
        tracker = PersonTracker()

        while True:
            frame, detections = self.demo.read()

            if frame is None:
                break

            tracked = tracker.update(
                detections,
                self.demo.width,
                self.demo.height
            )

            self.assertEqual(
                [track_id for track_id, detection in tracked],
                [1, 2]
            )

    def run_simulation(self, direction):
        demo = DemoSource()
        tracker = PersonTracker()

        boundary = BoundaryDetector(
            position=0.5,
            direction=direction
        )

        incidents = []

        while True:
            frame, detections = demo.read()

            if frame is None:
                break

            tracked = tracker.update(
                detections, demo.width, demo.height
            )

            crossings = boundary.update(
                tracked, demo.width, demo.height
            )

            incidents.extend(crossings)

        return incidents

    def test_two_downward_crossings(self):
        incidents = self.run_simulation("down")

        self.assertEqual(incidents, [1, 2])

    def test_no_upward_crossings(self):
        incidents = self.run_simulation("up")

        self.assertEqual(incidents, [])

    def test_no_alerts_during_initial_deck_movement(self):
        tracker = PersonTracker()
        boundary = BoundaryDetector(direction="down")

        for _ in range(40):
            frame, detections = self.demo.read()

            tracked = tracker.update(
                detections,
                self.demo.width,
                self.demo.height
            )

            crossings = boundary.update(
                tracked,
                self.demo.width,
                self.demo.height
            )

            self.assertEqual(crossings, [])


if __name__ == "__main__":
    unittest.main()