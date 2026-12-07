import unittest

from tracker import PersonTracker


class TestPersonTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = PersonTracker()

    def test_assigns_first_id(self):
        detections = [(10, 10, 30, 40, 0.90)]

        result = self.tracker.update(detections, 100, 100)

        self.assertEqual(result[0][0], 1)

    def test_maintains_id_during_movement(self):
        self.tracker.update(
            [(10, 10, 30, 40, 0.90)], 100, 100
        )

        result = self.tracker.update(
            [(15, 10, 35, 40, 0.90)], 100, 100
        )

        self.assertEqual(result[0][0], 1)

    def test_assigns_unique_ids(self):
        detections = [
            (10, 10, 30, 40, 0.90),
            (60, 10, 80, 40, 0.85)
        ]

        result = self.tracker.update(detections, 100, 100)

        self.assertEqual([person[0] for person in result], [1, 2])

    def test_handles_missing_detections(self):
        detections = [(10, 10, 30, 40, 0.90)]

        self.tracker.update(detections, 100, 100)
        result = self.tracker.update([], 100, 100)

        self.assertEqual(result, [])

        result = self.tracker.update(detections, 100, 100)

        self.assertEqual(result[0][0], 1)

    def test_expired_track_receives_new_id(self):
        tracker = PersonTracker(max_missed=2)
        detections = [(10, 10, 30, 40, 0.90)]

        tracker.update(detections, 100, 100)

        for _ in range(3):
            tracker.update([], 100, 100)

        result = tracker.update(detections, 100, 100)

        self.assertEqual(result[0][0], 2)

    def test_tracks_people_when_detection_order_changes(self):
        first = (10, 10, 30, 40, 0.90)
        second = (60, 10, 80, 40, 0.85)

        self.tracker.update([first, second], 100, 100)

        result = self.tracker.update(
            [second, first], 100, 100
        )

        self.assertEqual([person[0] for person in result], [2, 1])


if __name__ == "__main__":
    unittest.main()