import time
import sqlite3
import winsound
from collections import deque
from uuid import uuid4

import cv2
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from video_worker import VideoWorker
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

        self.reset_session_counts()
        self.pending_alerts = deque()
        self.session_id = None
        self.demo_previous_boundary = None
        self.frame_started = 0.0
        self.stopping = False

        self.root.title("Man Overboard Detection System")
        self.root.geometry("950x700")
        self.root.minsize(780, 550)

        self.status = tk.StringVar(value="Ready")
        self.people_count = tk.StringVar(value="People detected: 0")
        self.incident_total = tk.StringVar(value="Potential incidents: 0")
        self.boundary_text = tk.StringVar()
        self.orientation = tk.StringVar(value="Horizontal")
        self.alert_text = tk.StringVar(value="No unacknowledged alerts")
        self.evidence_text = tk.StringVar(
            value="No incidents recorded this session"
        )

        self.save_camera_screenshots = tk.BooleanVar(value=False)

        self.build_interface()
        self.update_boundary_text()

        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.root.bind("a", lambda event: self.move_boundary(-0.05))
        self.root.bind("d", lambda event: self.move_boundary(0.05))
        self.root.bind("r", lambda event: self.reverse_direction())
        self.root.bind("q", lambda event: self.stop())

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
            text="Experimental monitoring application - not a certified safety system"
        ).grid(row=1, column=0, sticky="w", pady=(0, 8))

        controls = ttk.Frame(container)
        controls.grid(row=2, column=0, sticky="ew", pady=(0, 8))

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
            controls, textvariable=self.status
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
            "<<ComboboxSelected>>", self.change_orientation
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

        self.reverse_button = ttk.Button(
            boundary_controls,
            text="Reverse Direction",
            command=self.reverse_direction
        )
        self.reverse_button.pack(side="left", padx=3)

        ttk.Label(
            boundary_controls,
            textvariable=self.boundary_text
        ).pack(side="right", padx=4)

        alert_frame = ttk.Frame(container)
        alert_frame.grid(row=4, column=0, sticky="ew", pady=(0, 8))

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
        self.acknowledge_button.pack(side="right", padx=(8, 0))

        preview_frame = ttk.Frame(container)
        preview_frame.grid(row=5, column=0, sticky="nsew")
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
        statistics.grid(row=6, column=0, sticky="ew", pady=8)

        statistics.columnconfigure(0, weight=1)
        statistics.columnconfigure(2, weight=1)

        ttk.Label(
            statistics, textvariable=self.people_count
        ).grid(row=0, column=0, sticky="w")

        ttk.Button(
            statistics,
            text="Incident History",
            command=self.open_history
        ).grid(row=0, column=1, padx=10)

        ttk.Label(
            statistics, textvariable=self.incident_total
        ).grid(row=0, column=2, sticky="e")

        ttk.Separator(container).grid(row=7, column=0, sticky="ew")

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
            textvariable=self.evidence_text,
            wraplength=900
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
        self.history_window.geometry("1250x450")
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
        self.stopping = False
        self.tracker = PersonTracker()
        self.session_id = uuid4().hex
        self.reset_session_counts()

        if isinstance(source, DemoSource):
            self.capture = source
            self.source_type = "Simulation"
            self.frame_interval = 1 / source.fps

            self.demo_previous_boundary = (
                self.boundary.position, self.boundary.direction
            )

            self.boundary = BoundaryDetector(0.5, "down")
            self.orientation.set("Horizontal")
            self.update_boundary_text()
            self.set_boundary_controls(False)

            status = "Monitoring: Simulation"

        else:
            self.capture = VideoWorker(source)

            self.source_type = (
                "Recorded video" if isinstance(source, str)
                else "Webcam"
            )

            self.boundary = BoundaryDetector(
                self.boundary.position, self.boundary.direction
            )

            status = f"Starting: {self.source_type}"

        self.refresh_alert()
        self.incident_total.set("Potential incidents: 0")
        self.evidence_text.set("No incidents recorded this session")
        self.status.set(status)
        self.set_source_controls(False)

        if not isinstance(self.capture, DemoSource):
            try:
                self.capture.start()

            except RuntimeError as error:
                self.stop("Video worker unavailable")
                messagebox.showerror("Video Error", str(error))
                return

        self.schedule(1, self.update_frame)

    def set_source_controls(self, idle):
        for button in (
            self.webcam_button,
            self.video_button,
            self.demo_button
        ):
            button.configure(
                state="normal" if idle else "disabled"
            )

        self.stop_button.configure(
            state="disabled" if idle else "normal"
        )

    def schedule(self, delay, callback):
        self.after_id = self.root.after(delay, callback)

    def update_frame(self):
        self.after_id = None

        if self.capture is None:
            return

        try:
            if isinstance(self.capture, DemoSource):
                started = time.perf_counter()
                frame, people = self.capture.read()

                if frame is None:
                    self.stop("Simulation complete")
                    return

                self.process_frame(frame, people)
                self.schedule_next_frame(started, self.update_frame)

            else:
                self.poll_worker()

        except (
            cv2.error, ValueError, IndexError, RuntimeError,
            OSError, TypeError, tk.TclError
        ) as error:
            self.stop("Monitoring error")
            messagebox.showerror("Monitoring Error", str(error))

    def request_worker_frame(self):
        self.after_id = None

        if self.capture is None:
            return

        self.frame_started = time.perf_counter()
        self.capture.request_frame()
        self.schedule(10, self.update_frame)

    def poll_worker(self):
        worker = self.capture
        result = worker.poll()

        if result is None:
            if not worker.is_alive():
                # A terminal result may have arrived after the first poll.
                result = worker.poll()

                if result is None:
                    self.stop("Video worker stopped unexpectedly")

                    messagebox.showerror(
                        "Monitoring Error",
                        "Video worker stopped unexpectedly."
                    )
                    return

            else:
                self.schedule(10, self.update_frame)
                return

        if result.kind == "ready":
            self.frame_interval = (
                1 / result.fps if result.fps > 0 else 0
            )

            self.status.set(f"Monitoring: {self.source_type}")
            self.request_worker_frame()

        elif result.kind == "frame":
            self.process_frame(result.frame, result.people)

            self.schedule_next_frame(
                self.frame_started, self.request_worker_frame
            )

        elif result.kind == "end":
            if self.source_type == "Recorded video":
                self.stop("Video ended or unavailable")

            else:
                self.stop("Camera frame unavailable")

                messagebox.showerror(
                    "Camera Interrupted",
                    "The camera stopped returning frames."
                )

        else:
            status, title = {
                "source_error": (
                    "Video source unavailable", "Video Error"
                ),
                "detector_error": (
                    "Detector unavailable", "Detection Error"
                )
            }.get(
                result.kind,
                ("Monitoring error", "Monitoring Error")
            )

            self.stop(status)
            messagebox.showerror(title, result.message)

    def schedule_next_frame(self, started, callback):
        elapsed = time.perf_counter() - started

        delay = max(
            1, int((self.frame_interval - elapsed) * 1000)
        )

        self.schedule(delay, callback)

    def process_frame(self, frame, people):
        height, width = frame.shape[:2]

        tracked_people = self.tracker.update(
            people, width, height
        )

        crossings = self.boundary.update(
            tracked_people, width, height
        )

        count_label = (
            "Simulated people" if self.source_type == "Simulation"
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

    def draw_boundary(self, frame):
        height, width = frame.shape[:2]

        position = self.boundary.position
        margin = self.boundary.margin

        positions = [
            (position - margin, (0, 180, 180), 1),
            (position + margin, (0, 180, 180), 1),
            (position, (0, 255, 255), 2)
        ]

        for location, color, thickness in positions:
            if self.boundary.orientation == "horizontal":
                y = max(
                    0, min(height - 1, round(height * location))
                )

                cv2.line(
                    frame, (0, y), (width - 1, y),
                    color, thickness
                )

            else:
                x = max(
                    0, min(width - 1, round(width * location))
                )

                cv2.line(
                    frame, (x, 0), (x, height - 1),
                    color, thickness
                )

    def draw_detections(self, frame, tracked_people, crossings):
        height, width = frame.shape[:2]

        self.draw_boundary(frame)

        active_alerts = set(self.pending_alerts)
        active_alerts.update(crossings)

        for track_id, detection in tracked_people:
            x1, y1, x2, y2, confidence = detection

            color = (
                (0, 0, 255) if track_id in active_alerts
                else (0, 255, 0)
            )

            cv2.rectangle(
                frame, (x1, y1), (x2, y2), color, 2
            )

            center_x = round((x1 + x2) / 2)
            center_y = round((y1 + y2) / 2)

            cv2.circle(
                frame, (center_x, center_y),
                5, (0, 0, 0), -1
            )

            cv2.circle(
                frame, (center_x, center_y),
                3, (255, 255, 255), -1
            )

            label = (
                f"Track ID {track_id}: Simulated"
                if self.source_type == "Simulation"
                else f"Track ID {track_id}: {confidence:.0%}"
            )

            cv2.putText(
                frame, label,
                (x1, max(20, y1 - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5, color, 2
            )

        if crossings:
            warning = (
                "SIMULATED OVERBOARD"
                if self.source_type == "Simulation"
                else "POTENTIAL OVERBOARD"
            )

            cv2.putText(
                frame, warning,
                (10, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (0, 0, 255), 2
            )

    def should_save_snapshot(self):
        return (
            self.source_type == "Simulation"
            or self.save_camera_screenshots.get()
        )

    def reset_session_counts(self):
        self.incident_count = 0
        self.screenshot_requested_count = 0
        self.screenshot_saved_count = 0
        self.logged_count = 0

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

        except (RuntimeError, OSError) as error:
            print(f"Unable to play alarm: {error}")
            sound_failed = True

        save_screenshots = self.should_save_snapshot()
        if save_screenshots:
            self.screenshot_requested_count += len(crossings)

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
                    self.screenshot_saved_count += 1

                except (OSError, cv2.error) as error:
                    print(f"Unable to save screenshot: {error}")

            try:
                self.database.add_incident(
                    track_id=track_id,
                    source=self.source_type,
                    direction=self.boundary.direction,
                    boundary_position=self.boundary.position,
                    confidence=detection[4],
                    screenshot_filename=screenshot_filename,
                    session_id=self.session_id
                )

                logged_count += 1

            except sqlite3.Error as error:
                print(f"Unable to record incident: {error}")

        self.logged_count += logged_count

        if self.screenshot_requested_count:
            message = (
                f"Screenshots: {self.screenshot_saved_count}/"
                f"{self.screenshot_requested_count}"
            )
            skipped_count = (
                self.incident_count - self.screenshot_requested_count
            )
            if skipped_count:
                message += f" ({skipped_count} skipped)"
        else:
            message = "Screenshots: disabled"

        message += (
            f" | Logged: {self.logged_count}/{self.incident_count}"
        )

        if sound_failed:
            message += " | Sound failed"

        if self.logged_count < self.incident_count:
            message += " | Database write failed"

        if logged_count < len(crossings):
            self.status.set("Monitoring | Database error")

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
            raise RuntimeError("Unable to display video frame.")

        self.preview_image = tk.PhotoImage(
            data=encoded.tobytes(), format="PPM"
        )

        self.preview.configure(
            image=self.preview_image, text=""
        )

    def set_boundary_controls(self, enabled):
        self.orientation_selector.configure(
            state="readonly" if enabled else "disabled"
        )

        for button in (
            self.negative_button,
            self.positive_button,
            self.reverse_button
        ):
            button.configure(
                state="normal" if enabled else "disabled"
            )

    def change_orientation(self, event=None):
        if isinstance(self.capture, DemoSource):
            return

        direction = (
            "down" if self.orientation.get() == "Horizontal"
            else "right"
        )

        self.boundary = BoundaryDetector(
            self.boundary.position, direction
        )

        self.update_boundary_text()

    def move_boundary(self, amount):
        if isinstance(self.capture, DemoSource):
            return

        position = max(
            0.1, min(0.9, self.boundary.position + amount)
        )

        self.boundary = BoundaryDetector(
            position, self.boundary.direction
        )

        self.update_boundary_text()

    def reverse_direction(self):
        if isinstance(self.capture, DemoSource):
            return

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

    def stop(self, message="Monitoring stopped", on_stopped=None):
        if (
            self.capture is not None
            and not isinstance(self.capture, DemoSource)
        ):
            if self.stopping and on_stopped is None:
                return

        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

        self.preview.configure(image="", text=message)
        self.preview_image = None
        self.people_count.set("People detected: 0")

        if isinstance(self.capture, DemoSource):
            self.capture.release()

            self.boundary = BoundaryDetector(
                *self.demo_previous_boundary
            )

            self.demo_previous_boundary = None

            self.orientation.set(
                self.boundary.orientation.title()
            )

            self.update_boundary_text()
            self.set_boundary_controls(True)

        elif self.capture is not None:
            self.stopping = True
            self.capture.stop()

            self.wait_for_worker(message, on_stopped)
            return

        self.finish_stop(message, on_stopped)

    def wait_for_worker(self, message, on_stopped):
        self.after_id = None

        if self.capture.is_alive():
            self.status.set("Stopping video worker...")
            self.stop_button.configure(state="disabled")

            self.schedule(
                50,
                lambda: self.wait_for_worker(message, on_stopped)
            )

        else:
            self.finish_stop(message, on_stopped)

    def finish_stop(self, message, on_stopped):
        self.capture = None
        self.stopping = False
        self.status.set(message)

        if on_stopped is None:
            self.set_source_controls(True)

        else:
            on_stopped()

    def close(self):
        self.root.unbind("q")
        self.stop(on_stopped=self.destroy_window)

    def destroy_window(self):
        self.close_history()
        self.root.destroy()


def main():
    root = tk.Tk()

    try:
        database = IncidentDatabase()

    except (OSError, sqlite3.Error) as error:
        root.withdraw()

        messagebox.showerror(
            "Database Error",
            f"Unable to initialize the incident database.\n\n{error}"
        )

        root.destroy()
        return

    MonitoringApp(root, database)
    root.mainloop()


if __name__ == "__main__":
    main()