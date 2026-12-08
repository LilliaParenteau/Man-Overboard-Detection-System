import unittest

from boundary import BoundaryDetector


class TestBoundaryDetector(unittest.TestCase):
    def setUp(self):
        self.boundary = BoundaryDetector()

        self.left = (1, (20, 10, 40, 60, 0.90))
        self.right = (1, (60, 10, 80, 60, 0.90))
        self.center = (1, (40, 10, 60, 60, 0.90))

        self.above = (1, (40, 10, 60, 30, 0.90))
        self.below = (1, (40, 70, 60, 90, 0.90))
        self.middle = (1, (40, 40, 60, 60, 0.90))

    def test_detects_right_crossing(self):
        self.boundary.update([self.left], 100)
        result = self.boundary.update([self.right], 100)

        self.assertEqual(result, [1])

    def test_ignores_opposite_direction(self):
        self.boundary.update([self.right], 100)
        result = self.boundary.update([self.left], 100)

        self.assertEqual(result, [])

    def test_reversed_direction(self):
        boundary = BoundaryDetector(direction="left")

        boundary.update([self.right], 100)
        result = boundary.update([self.left], 100)

        self.assertEqual(result, [1])

    def test_prevents_repeated_alerts(self):
        self.boundary.update([self.left], 100)
        self.boundary.update([self.right], 100)
        result = self.boundary.update([self.right], 100)

        self.assertEqual(result, [])

    def test_ignores_initial_position(self):
        result = self.boundary.update([self.right], 100)

        self.assertEqual(result, [])

    def test_boundary_margin(self):
        self.boundary.update([self.left], 100)

        result = self.boundary.update([self.center], 100)
        self.assertEqual(result, [])

        result = self.boundary.update([self.right], 100)
        self.assertEqual(result, [1])

    def test_brief_detection_loss(self):
        self.boundary.update([self.left], 100)

        for _ in range(3):
            self.boundary.update([], 100)

        result = self.boundary.update([self.right], 100)

        self.assertEqual(result, [1])

    def test_expired_boundary_history(self):
        self.boundary.update([self.left], 100)

        for _ in range(11):
            self.boundary.update([], 100)

        result = self.boundary.update([self.right], 100)

        self.assertEqual(result, [])

    def test_multiple_people_crossing(self):
        second_left = (2, self.left[1])
        second_right = (2, self.right[1])

        self.boundary.update(
            [self.left, second_left], 100
        )

        result = self.boundary.update(
            [self.right, second_right], 100
        )

        self.assertEqual(result, [1, 2])

    def test_repeated_crossings(self):
        self.boundary.update([self.left], 100)

        for _ in range(3):
            result = self.boundary.update([self.right], 100)
            self.assertEqual(result, [1])

            result = self.boundary.update([self.left], 100)
            self.assertEqual(result, [])

    def test_downward_crossing(self):
        boundary = BoundaryDetector(direction="down")

        boundary.update([self.above], 200, 100)
        result = boundary.update([self.below], 200, 100)

        self.assertEqual(result, [1])

    def test_upward_crossing(self):
        boundary = BoundaryDetector(direction="up")

        boundary.update([self.below], 200, 100)
        result = boundary.update([self.above], 200, 100)

        self.assertEqual(result, [1])

    def test_ignores_wrong_horizontal_direction(self):
        boundary = BoundaryDetector(direction="down")

        boundary.update([self.below], 200, 100)
        result = boundary.update([self.above], 200, 100)

        self.assertEqual(result, [])

    def test_horizontal_boundary_margin(self):
        boundary = BoundaryDetector(direction="down")

        boundary.update([self.above], 200, 100)

        result = boundary.update([self.middle], 200, 100)
        self.assertEqual(result, [])

        result = boundary.update([self.below], 200, 100)
        self.assertEqual(result, [1])

    def test_boundary_orientation(self):
        for direction in ("up", "down"):
            boundary = BoundaryDetector(direction=direction)
            self.assertEqual(boundary.orientation, "horizontal")

        for direction in ("left", "right"):
            boundary = BoundaryDetector(direction=direction)
            self.assertEqual(boundary.orientation, "vertical")

    def test_invalid_direction(self):
        with self.assertRaises(ValueError):
            BoundaryDetector(direction="invalid")

    def test_missing_frame_height(self):
        boundary = BoundaryDetector(direction="down")

        with self.assertRaises(ValueError):
            boundary.update([self.above], 200)


if __name__ == "__main__":
    unittest.main()