import math
from dataclasses import dataclass
from queue import Empty, Queue
from threading import Event, Thread

import cv2

from detector import PersonDetector


@dataclass
class VideoResult:
    kind: str
    frame: object = None
    people: object = None
    fps: float = 0.0
    message: str = ""


class VideoWorker:
    def __init__(self, source):
        self.source = source
        self.requests = Queue(maxsize=1)
        self.results = Queue()
        self.stop_event = Event()
        self.ready = False
        self.pending = False

        self.thread = Thread(
            target=self.run,
            name="video-worker",
            daemon=True
        )

    def start(self):
        self.thread.start()

    def is_alive(self):
        return self.thread.is_alive()

    def stop(self):
        self.stop_event.set()

    def request_frame(self):
        if (
            not self.ready or self.pending
            or self.stop_event.is_set()
            or not self.is_alive()
        ):
            return False

        self.requests.put_nowait(True)
        self.pending = True
        return True

    def poll(self):
        try:
            result = self.results.get_nowait()

        except Empty:
            return None

        if result.kind == "ready":
            self.ready = True

        else:
            self.pending = False

            if result.kind != "frame":
                self.ready = False

        return result

    def publish(self, result):
        if not self.stop_event.is_set():
            self.results.put(result)

    def run(self):
        capture = None
        error_kind = "source_error"

        try:
            capture = cv2.VideoCapture(self.source)

            if not capture.isOpened():
                raise RuntimeError(
                    "Unable to open video source."
                )

            if self.stop_event.is_set():
                return

            error_kind = "detector_error"
            detector = PersonDetector()

            fps = 0.0

            if isinstance(self.source, str):
                try:
                    value = capture.get(cv2.CAP_PROP_FPS)

                    if math.isfinite(value) and value > 0:
                        fps = value

                except (cv2.error, ValueError, TypeError):
                    pass

            self.publish(
                VideoResult("ready", fps=fps)
            )

            error_kind = "frame_error"

            while not self.stop_event.is_set():
                try:
                    self.requests.get(timeout=0.05)

                except Empty:
                    continue

                if self.stop_event.is_set():
                    break

                success, frame = capture.read()

                if not success:
                    self.publish(VideoResult("end"))
                    break

                if frame is None or frame.size == 0:
                    raise RuntimeError(
                        "Video source returned an empty frame."
                    )

                if self.stop_event.is_set():
                    break

                people = detector.detect(frame)

                self.publish(
                    VideoResult("frame", frame, people)
                )

        except Exception as error:
            # Report unexpected worker failures to the GUI as well.
            self.publish(
                VideoResult(
                    error_kind,
                    message=str(error)
                )
            )

        finally:
            if capture is not None:
                try:
                    capture.release()

                except Exception as error:
                    print(
                        f"Unable to release video source: {error}"
                    )