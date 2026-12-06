import cv2
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox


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
    print("OpenCV version:", cv2.__version__)
    print("NumPy version:", np.__version__)

    source = select_video_source()

    if source is None:
        return

    capture = cv2.VideoCapture(source)
    window_name = "Video Preview"

    try:
        if not capture.isOpened():
            print("Unable to open video source.")
            return

        delay = 1

        if isinstance(source, str):
            fps = capture.get(cv2.CAP_PROP_FPS)

            if fps > 0:
                delay = max(1, int(1000 / fps))

        while True:
            success, frame = capture.read()

            if not success:
                print("Video ended or frame unavailable.")
                break

            cv2.imshow(window_name, frame)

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