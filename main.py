import time
import sqlite3
import winsound
import cv2
import tkinter as tk
from tkinter import filedialog, messagebox

from detector import PersonDetector
from tracker import PersonTracker
from boundary import BoundaryDetector
from incidents import save_incident_snapshot
from database import IncidentDatabase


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

    try:
        database = IncidentDatabase()
    except (OSError, sqlite3.Error) as error:
        messagebox.showerror(
            "Database Error",
            f"Unable to initialize incident database: {error}"
        )
        return

    detector = PersonDetector()
    tracker = PersonTracker()
    boundary = BoundaryDetector()

    capture = cv2.VideoCapture(source)
    window_name = "Man Overboard Detection"

    source_type = (
        "Recorded video" if isinstance(source, str)
        else "Webcam"
    )

    incident_count = 0
    alert_until = 0
    alert_message = ""
    evidence_message = ""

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
            crossings = boundary.update(tracked_people, width)

            if crossings:
                incident_count += len(crossings)
                alert_until = time.monotonic() + 3

                ids = ", ".join(str(i) for i in crossings)
                alert_message = f"POTENTIAL OVERBOARD: Person {ids}"
                evidence_message = ""

                try:
                    winsound.PlaySound(
                        "SystemExclamation",
                        winsound.SND_ALIAS | winsound.SND_ASYNC
                    )
                except RuntimeError as error:
                    print(f"Unable to play alarm: {error}")

            for track_id, detection in tracked_people:
                x1, y1, x2, y2, confidence = detection

                color = (
                    (0, 0, 255)
                    if track_id in crossings
                    else (0, 255, 0)
                )

                cv2.rectangle(
                    frame, (x1, y1), (x2, y2), color, 2
                )

                label = f"Person {track_id}: {confidence:.0%}"

                cv2.putText(
                    frame, label,
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, color, 2
                )

            boundary_x = int(width * boundary.position)

            cv2.line(
                frame,
                (boundary_x, 0),
                (boundary_x, height - 1),
                (0, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"People detected: {len(tracked_people)}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (0, 255, 0), 2
            )

            cv2.putText(
                frame,
                f"Potential incidents: {incident_count}",
                (10, 55),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 255), 2
            )

            cv2.putText(
                frame,
                f"Overboard direction: {boundary.direction}",
                (10, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (0, 255, 255), 2
            )

            if time.monotonic() < alert_until:
                cv2.putText(
                    frame,
                    alert_message,
                    (10, 110),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 0, 255), 2
                )

            if crossings:
                saved_count = 0
                logged_count = 0

                for track_id, detection in tracked_people:
                    if track_id not in crossings:
                        continue

                    screenshot_filename = None

                    try:
                        path = save_incident_snapshot(
                            frame, track_id
                        )

                        screenshot_filename = path.name
                        saved_count += 1

                        print(f"Incident screenshot saved: {path}")

                    except (OSError, cv2.error) as error:
                        print(f"Unable to save screenshot: {error}")

                    try:
                        incident_id = database.add_incident(
                            track_id=track_id,
                            source=source_type,
                            direction=boundary.direction,
                            boundary_position=boundary.position,
                            confidence=detection[4],
                            screenshot_filename=screenshot_filename
                        )

                        logged_count += 1

                        print(f"Incident #{incident_id} recorded.")

                    except sqlite3.Error as error:
                        print(f"Unable to record incident: {error}")

                evidence_message = (
                    f"Screenshots: {saved_count}/{len(crossings)}"
                    f" | Logged: {logged_count}/{len(crossings)}"
                )

            if evidence_message:
                cv2.putText(
                    frame,
                    evidence_message,
                    (10, 135),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5, (255, 255, 255), 2
                )

            cv2.putText(
                frame,
                "A/D: Move boundary | R: Reverse | Q: Quit",
                (10, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, (255, 255, 255), 1
            )

            cv2.imshow(window_name, frame)

            elapsed = time.perf_counter() - start_time
            delay = max(1, int((frame_interval - elapsed) * 1000))

            key = cv2.waitKey(delay) & 0xFF

            if key == ord("q"):
                break

            elif key == ord("a"):
                boundary = BoundaryDetector(
                    max(0.1, boundary.position - 0.05),
                    boundary.direction
                )

            elif key == ord("d"):
                boundary = BoundaryDetector(
                    min(0.9, boundary.position + 0.05),
                    boundary.direction
                )

            elif key == ord("r"):
                direction = (
                    "left" if boundary.direction == "right"
                    else "right"
                )

                boundary = BoundaryDetector(
                    boundary.position, direction
                )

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