import time
import cv2
import tkinter as tk
from tkinter import filedialog, messagebox

from detector import PersonDetector
from tracker import PersonTracker


def select_video_source():
    root = tk.Tk()
    root.withdraw()

    try:
        choice = messagebox.askyesnocancel(
            "Video Source",
            "Use live webcam?\n\n"
            "Yes: Webcam\n"
            "No: Recorded video\n"
            "Cancel: Exit"
        )

        if choice is True:
            return 0

        if choice is False:
            path = filedialog.askopenfilename(
                title="Select Video",
                filetypes=[
                    ("Video Files", "*.mp4 *.avi *.mov *.mkv"),
                    ("All Files", "*.*")
                ]
            )
            return path if path else None

        return None

    finally:
        root.destroy()


def main():
    source = select_video_source()

    if source is None:
        return

    detector = PersonDetector()
    tracker = PersonTracker()
    capture = cv2.VideoCapture(source)
    window_name = "Man Overboard Detection"

    try:
        if not capture.isOpened():
            print("Unable to open video source.")
            return

        frame_interval = 0

        if isinstance(source, str):
            fps = capture.get(cv2.CAP_PROP_FPS)

            if fps > 0:
                frame_interval = 1 / fps

        while True:
            start_time = time.perf_counter()
            success, frame = capture.read()

            if not success:
                print("Video ended or frame unavailable.")
                break

            height, width = frame.shape[:2]
            people = detector.detect(frame)
            tracked_people = tracker.update(people, width, height)

            for track_id, detection in tracked_people:
                x1, y1, x2, y2, confidence = detection

                cv2.rectangle(
                    frame, (x1, y1), (x2, y2),
                    (0, 255, 0), 2
                )

                label = f"Person {track_id}: {confidence:.0%}"

                cv2.putText(
                    frame, label,
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (0, 255, 0), 2
                )

            cv2.putText(
                frame,
                f"People detected: {len(tracked_people)}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 255, 0), 2
            )

            cv2.imshow(window_name, frame)

            elapsed = time.perf_counter() - start_time
            delay = max(1, int((frame_interval - elapsed) * 1000))

            if cv2.waitKey(delay) & 0xFF == ord("q"):
                break

            try:
                if cv2.getWindowProperty(
                    window_name, cv2.WND_PROP_VISIBLE
                ) < 1:
                    break
            except cv2.error:
                break

    finally:
        capture.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()