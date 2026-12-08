import cv2
import numpy as np


class DemoSource:
    def __init__(self):
        self.width = 640
        self.height = 360
        self.fps = 20
        self.frame_number = 0
        self.total_frames = 240

    def get_position(self, start, duration, first, last):
        progress = (self.frame_number - start) / duration
        progress = max(0.0, min(1.0, progress))

        return int(first + (last - first) * progress)

    def draw_person(self, frame, x, y, color):
        cv2.circle(frame, (x, y - 28), 10, color, -1)

        cv2.line(
            frame, (x, y - 18), (x, y + 12), color, 8
        )

        cv2.line(
            frame, (x - 15, y - 8),
            (x + 15, y - 8), color, 5
        )

        cv2.line(
            frame, (x, y + 12),
            (x - 12, y + 35), color, 5
        )

        cv2.line(
            frame, (x, y + 12),
            (x + 12, y + 35), color, 5
        )

        return (
            x - 20, y - 40,
            x + 20, y + 40,
            1.0
        )

    def read(self):
        if self.frame_number >= self.total_frames:
            return None, []

        frame = np.full(
            (self.height, self.width, 3),
            (135, 85, 35),
            dtype=np.uint8
        )

        # Vessel deck
        cv2.rectangle(
            frame, (0, 0), (639, 179),
            (105, 110, 115), -1
        )

        # Deck markings
        for x in range(40, 640, 80):
            cv2.line(
                frame, (x, 50), (x, 175),
                (120, 125, 130), 1
            )

        # Water markings
        for y in range(205, 360, 35):
            for x in range(10, 640, 75):
                cv2.line(
                    frame, (x, y), (x + 30, y),
                    (170, 115, 65), 2
                )

        cv2.line(
            frame, (0, 179), (639, 179),
            (210, 210, 210), 3
        )

        cv2.putText(
            frame,
            "SIMULATION - SYNTHETIC DETECTIONS",
            (15, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        cv2.putText(
            frame, "VESSEL DECK", (15, 160),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5, (230, 230, 230), 1
        )

        cv2.putText(
            frame, "WATER", (15, 205),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5, (230, 230, 230), 1
        )

        first_x = self.get_position(0, 30, 120, 220)
        first_y = self.get_position(40, 80, 95, 275)

        second_x = self.get_position(20, 60, 520, 420)
        second_y = self.get_position(120, 80, 95, 275)

        detections = [
            self.draw_person(
                frame, first_x, first_y, (220, 160, 60)
            ),
            self.draw_person(
                frame, second_x, second_y, (80, 160, 230)
            )
        ]

        self.frame_number += 1

        return frame, detections

    def release(self):
        pass


if __name__ == "__main__":
    demo = DemoSource()

    try:
        while True:
            frame, detections = demo.read()

            if frame is None:
                break

            cv2.imshow("Maritime Simulation", frame)

            if cv2.waitKey(50) & 0xFF == ord("q"):
                break

    finally:
        cv2.destroyAllWindows()