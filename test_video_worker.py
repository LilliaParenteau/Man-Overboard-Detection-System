import time
import unittest
from threading import Event, get_ident
from unittest.mock import Mock, patch

import numpy as np

from video_worker import VideoWorker


class TestVideoWorker(unittest.TestCase):
    def setUp(self):
        self.frame = np.zeros(
            (30, 40, 3), dtype=np.uint8
        )

        self.people = [
            (1, 2, 20, 25, 0.9)
        ]

        self.capture = Mock()
        self.capture.isOpened.return_value = True
        self.capture.get.return_value = 25.0
        self.capture.read.return_value = (True, self.frame)

        self.detector = Mock()
        self.detector.detect.return_value = self.people

        capture_patch = patch(
            "video_worker.cv2.VideoCapture",
            return_value=self.capture
        )

        detector_patch = patch(
            "video_worker.PersonDetector",
            return_value=self.detector
        )

        self.capture_factory = capture_patch.start()
        self.detector_factory = detector_patch.start()

        self.addCleanup(capture_patch.stop)
        self.addCleanup(detector_patch.stop)

    def launch(self, source=0):
        worker = VideoWorker(source)

        self.addCleanup(
            self.cleanup_worker, worker
        )

        worker.start()

        return worker

    def cleanup_worker(self, worker):
        worker.stop()
        worker.thread.join(timeout=3)

        self.assertFalse(worker.is_alive())

    def receive(self, worker, kind):
        deadline = time.monotonic() + 3

        while time.monotonic() < deadline:
            result = worker.poll()

            if result is not None:
                self.assertEqual(result.kind, kind)
                return result

            time.sleep(0.005)

        self.fail(
            f"Worker did not return {kind!r}"
        )

    def test_ready_reports_video_fps_without_reading_frame(self):
        worker = self.launch("example.mp4")

        result = self.receive(worker, "ready")

        self.assertEqual(result.fps, 25.0)

        self.capture.read.assert_not_called()
        self.detector.detect.assert_not_called()

    def test_frame_processed_on_background_thread(self):
        thread_ids = []

        def detect(frame):
            thread_ids.append(get_ident())
            return self.people

        self.detector.detect.side_effect = detect

        worker = self.launch()

        self.receive(worker, "ready")

        self.assertTrue(worker.request_frame())

        result = self.receive(worker, "frame")

        self.assertIs(result.frame, self.frame)
        self.assertEqual(result.people, self.people)

        self.assertEqual(len(thread_ids), 1)
        self.assertNotEqual(thread_ids[0], get_ident())

    def test_only_one_frame_request_can_be_pending(self):
        worker = self.launch()

        self.receive(worker, "ready")

        self.assertTrue(worker.request_frame())
        self.assertFalse(worker.request_frame())

        self.receive(worker, "frame")

        self.assertTrue(worker.request_frame())

        self.receive(worker, "frame")

        self.assertEqual(
            self.capture.read.call_count, 2
        )

    def test_unavailable_source_releases_capture(self):
        self.capture.isOpened.return_value = False

        worker = self.launch()

        self.receive(worker, "source_error")

        worker.thread.join(timeout=3)

        self.assertFalse(worker.is_alive())

        self.capture.release.assert_called_once()
        self.detector_factory.assert_not_called()

    def test_detector_initialization_failure_releases_capture(self):
        self.detector_factory.side_effect = RuntimeError(
            "Test model failure"
        )

        worker = self.launch()

        result = self.receive(worker, "detector_error")

        self.assertEqual(
            result.message, "Test model failure"
        )

        worker.thread.join(timeout=3)

        self.assertFalse(worker.is_alive())
        self.capture.release.assert_called_once()

    def test_end_of_source_releases_capture(self):
        self.capture.read.return_value = (False, None)

        worker = self.launch("example.mp4")

        self.receive(worker, "ready")

        worker.request_frame()

        self.receive(worker, "end")

        worker.thread.join(timeout=3)

        self.assertFalse(worker.is_alive())
        self.capture.release.assert_called_once()

    def test_empty_frame_is_reported(self):
        self.capture.read.return_value = (True, None)

        worker = self.launch()

        self.receive(worker, "ready")

        worker.request_frame()

        self.receive(worker, "frame_error")

        self.detector.detect.assert_not_called()

    def test_inference_failure_is_reported(self):
        self.detector.detect.side_effect = RuntimeError(
            "Test inference failure"
        )

        worker = self.launch()

        self.receive(worker, "ready")

        worker.request_frame()

        result = self.receive(worker, "frame_error")

        self.assertEqual(
            result.message, "Test inference failure"
        )

        worker.thread.join(timeout=3)

        self.capture.release.assert_called_once()

    def test_stop_during_inference_discards_late_result(self):
        entered = Event()
        resume = Event()

        def detect(frame):
            entered.set()
            resume.wait(timeout=3)
            return self.people

        self.detector.detect.side_effect = detect

        worker = self.launch()

        self.addCleanup(resume.set)

        self.receive(worker, "ready")

        worker.request_frame()

        self.assertTrue(
            entered.wait(timeout=3)
        )

        worker.stop()

        self.assertFalse(worker.request_frame())

        resume.set()

        worker.thread.join(timeout=3)

        self.assertFalse(worker.is_alive())
        self.assertIsNone(worker.poll())

        self.capture.release.assert_called_once()


if __name__ == "__main__":
    unittest.main()