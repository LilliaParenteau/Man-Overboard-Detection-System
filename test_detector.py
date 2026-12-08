import unittest
from unittest.mock import patch

import numpy as np

from detector import PersonDetector


class TestPersonDetector(unittest.TestCase):
    def setUp(self):
        patcher = patch("detector.NanoDet")
        self.mock_model = patcher.start()
        self.addCleanup(patcher.stop)

        self.detector = PersonDetector()
        self.model = self.mock_model.return_value

        self.frame = np.zeros(
            (416, 416, 3), dtype=np.uint8
        )

    def test_no_detections(self):
        self.model.infer.return_value = np.empty((0, 6))

        result = self.detector.detect(self.frame)

        self.assertEqual(result, [])

    def test_filters_non_human_classes(self):
        self.model.infer.return_value = np.array([
            [10, 20, 100, 200, 0.95, 0],
            [20, 30, 120, 210, 0.90, 14],
            [30, 40, 130, 220, 0.85, 15],
            [40, 50, 140, 230, 0.92, 16]
        ])

        result = self.detector.detect(self.frame)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][:4], (10, 20, 100, 200))
        self.assertAlmostEqual(result[0][4], 0.95)

    def test_landscape_coordinates(self):
        frame = np.zeros(
            (416, 832, 3), dtype=np.uint8
        )

        self.model.infer.return_value = np.array([
            [52, 130, 156, 208, 0.90, 0]
        ])

        result = self.detector.detect(frame)

        self.assertEqual(
            result[0][:4], (104, 52, 312, 208)
        )

    def test_portrait_coordinates(self):
        frame = np.zeros(
            (832, 416, 3), dtype=np.uint8
        )

        self.model.infer.return_value = np.array([
            [130, 52, 208, 156, 0.90, 0]
        ])

        result = self.detector.detect(frame)

        self.assertEqual(
            result[0][:4], (52, 104, 208, 312)
        )

    def test_clips_coordinates_to_frame(self):
        self.model.infer.return_value = np.array([
            [-20, -10, 450, 460, 0.90, 0]
        ])

        result = self.detector.detect(self.frame)

        self.assertEqual(
            result[0][:4], (0, 0, 415, 415)
        )

    def test_rejects_invalid_bounding_boxes(self):
        self.model.infer.return_value = np.array([
            [100, 50, 100, 200, 0.90, 0],
            [50, 200, 150, 100, 0.90, 0],
            [500, 500, 600, 600, 0.90, 0]
        ])

        result = self.detector.detect(self.frame)

        self.assertEqual(result, [])

    def test_color_conversion_and_padding(self):
        frame = np.full(
            (416, 832, 3),
            (10, 20, 30),
            dtype=np.uint8
        )

        self.model.infer.return_value = np.empty((0, 6))

        self.detector.detect(frame)

        model_input = self.model.infer.call_args.args[0]

        self.assertEqual(
            model_input.shape, (416, 416, 3)
        )

        np.testing.assert_array_equal(
            model_input[208, 208],
            [30, 20, 10]
        )

        np.testing.assert_array_equal(
            model_input[0, 0],
            [0, 0, 0]
        )


class TestNanoDetIntegration(unittest.TestCase):
    def test_real_model_on_empty_frame(self):
        detector = PersonDetector()

        frame = np.zeros(
            (480, 640, 3), dtype=np.uint8
        )

        result = detector.detect(frame)

        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()