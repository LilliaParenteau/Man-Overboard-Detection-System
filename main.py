import time
import math
import sqlite3
import winsound
from collections import deque

import cv2
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from detector import PersonDetector
from tracker import PersonTracker
from boundary import BoundaryDetector
from incidents import save_incident_snapshot
from database import IncidentDatabase
from history import IncidentHistory
from demo import DemoSource


class MonitoringApp:
    def __init__(self, root, database):
        self.root = root
        self.database = database

        self.capture = None
        self.detector = None
        self.tracker = None

        self.boundary = BoundaryDetector(
            position=0.5,
            direction="down"
        )

        self.after_id = None
        self.preview_image = None
        self.history_window = None
        self.history_view = None
        self.source_type = ""
        self.frame_interval = 0

        self.incident_count = 0
        self.alerted_tracks = {}
        self.pending_alerts = deque()

        self.root.title("Man Overboard Detection System")
        self.root.geometry("950x700")
        self.root.minsize(780, 550)

        self.status = tk.StringVar(value="Ready")
        self.people_count = tk.StringVar(
            value="People detected: 0"
        )
        self.incident_total = tk.StringVar(
            value="Potential incidents: 0"
        )
        self.boundary_text = tk.StringVar()
        self.orientation = tk.StringVar(value="Horizontal")
        self.alert_text = tk.StringVar(
            value="No unacknowledged alerts"
        )
        self.evidence_text = tk.StringVar(
            value="No incidents recorded this session"
        )

        self.save_camera_screenshots = tk.BooleanVar(value=False)

        self.build_interface()
        self.update_boundary_text()

        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.root.bind(
            "a", lambda event: self.move_boundary(-0.05)
        )
        self.root.bind(
            "d", lambda event: self.move_boundary(0.05)
        )
        self.root.bind(
            "r", lambda event: self.reverse_direction()
        )
        self.root.bind(
            "q", lambda event: self.stop()
        )

    def build_interface(self):
        container = ttk.Frame(self.root, padding=12)
        container.pack(fill="both", expand=True)

        container.columnconfigure(0, weight=1)
        container.rowconfigure(5, weight=1)

        ttk.Label(
            container,
            text="Man Overboard Detection System",
            font=("Segoe UI", 19, "bold")
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            container,
            text="Experimental computer vision monitoring application"
        ).grid(row=1, column=0, sticky="w", pady=(0, 8))

        controls = ttk.Frame(container)
        controls.grid(
            row=2, column=0, sticky="ew", pady=(0, 8)
        )

        self.webcam_button = ttk.Button(
            controls,
            text="Start Webcam",
            command=self.start_webcam
        )
        self.webcam_button.pack(side="left", padx=(0, 5))

        self.video_button = ttk.Button(
            controls,
            text="Open Video",
            command=self.start_video
        )
        self.video_button.pack(side="left", padx=5)

        self.demo_button = ttk.Button(
            controls,
            text="Start Demo",
            command=self.start_demo
        )
        self.demo_button.pack(side="left", padx=5)

        self.stop_button = ttk.Button(
            controls,
            text="Stop Monitoring",
            command=self.stop,
            state="disabled"
        )
        self.stop_button.pack(side="left", padx=5)

        ttk.Label(
            controls,
            textvariable=self.status
        ).pack(side="right")

        boundary_controls = ttk.LabelFrame(
            container,
            text="Detection Boundary",
            padding=6
        )
        boundary_controls.grid(
            row=3, column=0, sticky="ew", pady=(0, 8)
        )

        self.orientation_selector = ttk.Combobox(
            boundary_controls,
            textvariable=self.orientation,
            values=("Horizontal", "Vertical"),
            state="readonly",
            width=11
        )
        self.orientation_selector.pack(side="left", padx=3)

        self.orientation_selector.bind(
            "<<ComboboxSelected>>",
            self.change_orientation
        )

        self.negative_button = ttk.Button(
            boundary_controls,
            command=lambda: self.move_boundary(-0.05)
        )
        self.negative_button.pack(side="left", padx=3)

        self.positive_button = ttk.Button(
            boundary_controls,
            command=lambda: self.move_boundary(0.05)
        )
        self.positive_button.pack(side="left", padx=3)

        ttk.Button(
            boundary_controls,
            text="Reverse Direction",
            command=self.reverse_direction
        ).pack(side="left", padx=3)

        ttk.Label(
            boundary_controls,
            textvariable=self.boundary_text
        ).pack(side="right", padx=4)

        alert_frame = ttk.Frame(container)
        alert_frame.grid(
            row=4, column=0, sticky="ew", pady=(0, 8)
        )

        self.alert_label = tk.Label(
            alert_frame,
            textvariable=self.alert_text,
            font=("Segoe UI", 12, "bold"),
            background="#e6f2e8",
            foreground="#287a38",
            anchor="w",
            padx=10,
            pady=10,
            wraplength=480
        )
        self.alert_label.pack(
            side="left", fill="both", expand=True
        )

        self.acknowledge_button = ttk.Button(
            alert_frame,
            text="Acknowledge Alert",
            command=self.acknowledge_alert,
            state="disabled"
        )
        self.acknowledge_button.pack(
            side="right", padx=(8, 0)
        )

        preview_frame = ttk.Frame(container)
        preview_frame.grid(
            row=5, column=0, sticky="nsew"
        )
        preview_frame.pack_propagate(False)

        self.preview = tk.Label(
            preview_frame,
            text="Select a monitoring source to begin",
            background="#20252b",
            foreground="white",
            font=("Segoe UI", 12),
            borderwidth=0
        )
        self.preview.pack(fill="both", expand=True)

        statistics = ttk.Frame(container)
        statistics.grid(
            row=6, column=0, sticky="ew", pady=8
        )

        statistics.columnconfigure(0, weight=1)
        statistics.columnconfigure(2, weight=1)

        ttk.Label(
            statistics,
            textvariable=self.people_count
        ).grid(row=0, column=0, sticky="w")

        ttk.Button(
            statistics,
            text="Incident History",
            command=self.open_history
        ).grid(row=0, column=1, padx=10)

        ttk.Label(
            statistics,
            textvariable=self.incident_total
        ).grid(row=0, column=2, sticky="e")

        ttk.Separator(container).grid(
            row=7, column=0, sticky="ew"
        )

        privacy_controls = ttk.Frame(container)
        privacy_controls.grid(
            row=8, column=0, sticky="ew", pady=(6, 0)
        )

        ttk.Checkbutton(
            privacy_controls,
            text="Save camera/video incident screenshots",
            variable=self.save_camera_screenshots
        ).pack(side="left")

        ttk.Label(
            privacy_controls,
            text="Demo screenshots are always saved"
        ).pack(side="right")

        ttk.Label(
            container,
            textvariable=self.evidence_text
        ).grid(row=9, column=0, sticky="w", pady=(6, 0))

    def open_history(self):
        if (
            self.history_window is not None
            and self.history_window.winfo_exists()
        ):
            self.history_view.refresh()
            self.history_window.deiconify()
            self.history_window.lift()
            return

        self.history_window = tk.Toplevel(self.root)
        self.history_window.title("Incident History")
        self.history_window.geometry("1050x450")
        self.history_window.minsize(650, 300)

        self.history_view = IncidentHistory(
            self.history_window, self.database
        )
        self.history_view.pack(fill="both", expand=True)

        self.history_window.protocol(
            "WM_DELETE_WINDOW", self.close_history
        )

    def close_history(self):
        if self.history_window is not None:
            self.history_window.destroy()
            self.history_window = None
            self.history_view = None

    def start_webcam(self):
        self.start(0)

    def start_video(self):
        path = filedialog.askopenfilename(
            title="Select Video",
            filetypes=[
                ("Video Files", "*.mp4 *.avi *.mov *.mkv"),
                ("All Files", "*.*")
            ]
        )

        if path:
            self.start(path)

    def start_demo(self):
        self.start(DemoSource())

    def start(self, source):
        if self.capture is not None:
            return

        if self.pending_alerts:
            messagebox.showinfo(
                "Unacknowledged Alerts",
                "Acknowledge the remaining alerts before starting "
                "a new monitoring session."
            )
            return

        self.frame_interval = 0

        if isinstance(source, DemoSource):
            capture = source
            self.source_type = "Simulation"
            self.frame_interval = 1 / source.fps

        else:
            capture = cv2.VideoCapture(source)

            if not capture.isOpened():
                capture.release()

                messagebox.showerror(
                    "Video Error",
                    "Unable to open video source."
                )
                return

            try:
                if self.detector is None:
                    self.detector = PersonDetector()

            except (OSError, cv2.error, RuntimeError) as error:
                capture.release()
                messagebox.showerror(
                    "Detection Error", str(error)
                )
                return

            self.source_type = (
                "Recorded video"
                if isinstance(source, str)
                else "Webcam"
            )

            if isinstance(source, str):
                fps = capture.get(cv2.CAP_PROP_FPS)

                if math.isfinite(fps) and fps > 0:
                    self.frame_interval = 1 / fps

        self.capture = capture
        self.tracker = PersonTracker()

        self.boundary = BoundaryDetector(
            self.boundary.position,
            self.boundary.direction
        )

        self.incident_count = 0
        self.alerted_tracks.clear()
        self.refresh_alert()

        self.incident_total.set("Potential incidents: 0")
        self.evidence_text.set(
            "No incidents recorded this session"
        )

        self.status.set(f"Monitoring: {self.source_type}")

        self.webcam_button.configure(state="disabled")
        self.video_button.configure(state="disabled")
        self.demo_button.configure(state="disabled")
        self.stop_button.configure(state="normal")

        self.after_id = self.root.after(
            1, self.update_frame
        )

    def update_frame(self):
        self.after_id = None

        if self.capture is None:
            return

        start_time = time.perf_counter()

        try:
            if isinstance(self.capture, DemoSource):
                frame, people = self.capture.read()

                if frame is None:
                    self.stop("Simulation complete")
                    return

            else:
                success, frame = self.capture.read()

                if not success:
                    message = (
                        "Video ended"
                        if self.source_type == "Recorded video"
                        else "Camera frame unavailable"
                    )
                    self.stop(message)
                    return

                people = self.detector.detect(frame)

            height, width = frame.shape[:2]

            tracked_people = self.tracker.update(
                people, width, height
            )

            crossings = self.boundary.update(
                tracked_people, width, height
            )

            current_time = time.monotonic()

            self.alerted_tracks = {
                track_id: expiry
                for track_id, expiry in self.alerted_tracks.items()
                if expiry > current_time
            }

            for track_id in crossings:
                self.alerted_tracks[track_id] = current_time + 5

            count_label = (
                "Simulated people"
                if self.source_type == "Simulation"
                else "People detected"
            )

            self.people_count.set(
                f"{count_label}: {len(tracked_people)}"
            )

            self.draw_detections(
                frame, tracked_people, crossings
            )

            if crossings:
                self.record_incidents(
                    frame, tracked_people, crossings
                )

            self.display_frame(frame)

        except (
            cv2.error, ValueError,
            IndexError, RuntimeError
        ) as error:
            self.stop("Monitoring error")
            messagebox.showerror(
                "Monitoring Error", str(error)
            )
            return

        elapsed = time.perf_counter() - start_time

        delay = max(
            1, int((self.frame_interval - elapsed) * 1000)
        )

        self.after_id = self.root.after(
            delay, self.update_frame
        )

    def draw_detections(self, frame, tracked_people, crossings):
        height, width = frame.shape[:2]

        for track_id, detection in tracked_people:
            x1, y1, x2, y2, confidence = detection

            color = (
                (0, 0, 255)
                if track_id in self.alerted_tracks
                else (0, 255, 0)
            )

            cv2.rectangle(
                frame, (x1, y1), (x2, y2), color, 2
            )

            label = (
                f"Track ID {track_id}: Simulated"
                if self.source_type == "Simulation"
                else f"Track ID {track_id}: {confidence:.0%}"
            )

            cv2.putText(
                frame,
                label,
                (x1, max(20, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, color, 2
            )

        if self.boundary.orientation == "horizontal":
            boundary_y = int(
                height * self.boundary.position
            )

            cv2.line(
                frame,
                (0, boundary_y),
                (width - 1, boundary_y),
                (0, 255, 255), 2
            )

        else:
            boundary_x = int(
                width * self.boundary.position
            )

            cv2.line(
                frame,
                (boundary_x, 0),
                (boundary_x, height - 1),
                (0, 255, 255), 2
            )

        if crossings:
            warning = (
                "SIMULATED OVERBOARD"
                if self.source_type == "Simulation"
                else "POTENTIAL OVERBOARD"
            )

            cv2.putText(
                frame,
                warning,
                (10, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 0, 255), 2
            )

    def should_save_snapshot(self):
        return (
            self.source_type == "Simulation"
            or self.save_camera_screenshots.get()
        )

    def record_incidents(self, frame, tracked_people, crossings):
        self.incident_count += len(crossings)

        self.pending_alerts.extend(crossings)
        self.refresh_alert()

        self.incident_total.set(
            f"Potential incidents: {self.incident_count}"
        )

        sound_failed = False

        try:
            winsound.PlaySound(
                "SystemExclamation",
                winsound.SND_ALIAS | winsound.SND_ASYNC
            )

        except RuntimeError as error:
            print(f"Unable to play alarm: {error}")
            sound_failed = True

        save_screenshots = self.should_save_snapshot()
        saved_count = 0
        logged_count = 0

        for track_id, detection in tracked_people:
            if track_id not in crossings:
                continue

            screenshot_filename = None

            if save_screenshots:
                try:
                    path = save_incident_snapshot(
                        frame, track_id
                    )

                    screenshot_filename = path.name
                    saved_count += 1

                except (OSError, cv2.error) as error:
                    print(f"Unable to save screenshot: {error}")

            try:
                self.database.add_incident(
                    track_id=track_id,
                    source=self.source_type,
                    direction=self.boundary.direction,
                    boundary_position=self.boundary.position,
                    confidence=detection[4],
                    screenshot_filename=screenshot_filename
                )

                logged_count += 1

            except sqlite3.Error as error:
                print(f"Unable to record incident: {error}")

        if save_screenshots:
            message = (
                f"Screenshots: {saved_count}/{len(crossings)}"
            )
        else:
            message = "Screenshots: disabled"

        message += (
            f" | Logged: {logged_count}/{len(crossings)}"
        )

        if sound_failed:
            message += " | Sound failed"

        self.evidence_text.set(message)

    def display_frame(self, frame):
        height, width = frame.shape[:2]

        scale = min(
            max(1, self.preview.winfo_width()) / width,
            max(1, self.preview.winfo_height()) / height,
            1.0
        )

        resized = cv2.resize(
            frame,
            (
                max(1, int(width * scale)),
                max(1, int(height * scale))
            ),
            interpolation=cv2.INTER_AREA
        )

        success, encoded = cv2.imencode(".ppm", resized)

        if not success:
            raise RuntimeError(
                "Unable to display video frame."
            )

        self.preview_image = tk.PhotoImage(
            data=encoded.tobytes(),
            format="PPM"
        )

        self.preview.configure(
            image=self.preview_image, text=""
        )

    def change_orientation(self, event=None):
        direction = (
            "down"
            if self.orientation.get() == "Horizontal"
            else "right"
        )

        self.boundary = BoundaryDetector(
            self.boundary.position, direction
        )

        self.update_boundary_text()

    def move_boundary(self, amount):
        position = max(
            0.1, min(0.9, self.boundary.position + amount)
        )

        self.boundary = BoundaryDetector(
            position, self.boundary.direction
        )

        self.update_boundary_text()

    def reverse_direction(self):
        directions = {
            "left": "right",
            "right": "left",
            "up": "down",
            "down": "up"
        }

        self.boundary = BoundaryDetector(
            self.boundary.position,
            directions[self.boundary.direction]
        )

        self.update_boundary_text()

    def update_boundary_text(self):
        self.boundary_text.set(
            f"Position: {self.boundary.position:.0%}"
            f" | Direction: {self.boundary.direction.title()}"
        )

        if self.boundary.orientation == "horizontal":
            self.negative_button.configure(text="Move Up")
            self.positive_button.configure(text="Move Down")

        else:
            self.negative_button.configure(text="Move Left")
            self.positive_button.configure(text="Move Right")

    def refresh_alert(self):
        if self.pending_alerts:
            warning = (
                "SIMULATED OVERBOARD"
                if self.source_type == "Simulation"
                else "POTENTIAL OVERBOARD"
            )

            self.alert_text.set(
                f"{warning}: Track ID {self.pending_alerts[0]}"
                f" | Pending: {len(self.pending_alerts)}"
            )

            self.alert_label.configure(
                background="#b71c1c", foreground="white"
            )

            self.acknowledge_button.configure(state="normal")

        else:
            self.alert_text.set("No unacknowledged alerts")

            self.alert_label.configure(
                background="#e6f2e8", foreground="#287a38"
            )

            self.acknowledge_button.configure(state="disabled")

    def acknowledge_alert(self):
        if self.pending_alerts:
            self.pending_alerts.popleft()

        self.refresh_alert()

    def stop(self, message="Monitoring stopped"):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

        if self.capture is not None:
            self.capture.release()
            self.capture = None

        self.preview.configure(
            image="", text=message
        )

        self.preview_image = None
        self.alerted_tracks.clear()

        self.people_count.set("People detected: 0")
        self.status.set(message)

        self.webcam_button.configure(state="normal")
        self.video_button.configure(state="normal")
        self.demo_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def close(self):
        self.stop()
        self.close_history()
        self.root.destroy()


def main():
    root = tk.Tk()

    try:
        database = IncidentDatabase()

    except (OSError, sqlite3.Error) as error:
        root.withdraw()
        messagebox.showerror("Database Error", str(error))
        root.destroy()
        return

    MonitoringApp(root, database)
    root.mainloop()


if __name__ == "__main__":
    main()