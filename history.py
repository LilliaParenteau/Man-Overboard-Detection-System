import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

from database import IncidentDatabase
from incidents import get_incident_directory


class IncidentHistory(ttk.Frame):
    def __init__(self, parent, database):
        super().__init__(parent, padding=12)

        self.database = database
        self.records = {}

        ttk.Label(
            self,
            text="Incident History",
            font=("Segoe UI", 18, "bold")
        ).pack(anchor="w")

        ttk.Label(
            self,
            text=(
                "Previously recorded potential overboard incidents. "
                "Track IDs restart for each monitoring session."
            )
        ).pack(anchor="w", pady=(0, 10))

        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 10))

        ttk.Button(
            controls,
            text="Refresh",
            command=self.refresh
        ).pack(side="left", padx=(0, 5))

        ttk.Button(
            controls,
            text="Open Screenshot",
            command=self.open_screenshot
        ).pack(side="left")

        ttk.Button(
            controls,
            text="Review Unlinked Screenshots",
            command=self.review_unlinked_screenshots
        ).pack(side="left", padx=5)

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True)

        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        columns = (
            "id", "timestamp", "session_id", "track_id",
            "source", "direction", "boundary",
            "confidence", "screenshot"
        )

        self.table = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse"
        )

        headings = [
            ("id", "Incident ID", 80),
            ("timestamp", "Date and Time (UTC)", 180),
            ("session_id", "Session ID", 260),
            ("track_id", "Session Track ID", 120),
            ("source", "Source", 120),
            ("direction", "Direction", 85),
            ("boundary", "Boundary", 85),
            ("confidence", "Confidence", 100),
            ("screenshot", "Screenshot", 100)
        ]

        for column, title, width in headings:
            self.table.heading(column, text=title)

            self.table.column(
                column,
                width=width,
                minwidth=width,
                anchor="center",
                stretch=False
            )

        vertical_scroll = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.table.yview
        )

        horizontal_scroll = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.table.xview
        )

        self.table.configure(
            yscrollcommand=vertical_scroll.set,
            xscrollcommand=horizontal_scroll.set
        )

        self.table.grid(row=0, column=0, sticky="nsew")
        vertical_scroll.grid(row=0, column=1, sticky="ns")
        horizontal_scroll.grid(row=1, column=0, sticky="ew")

        self.status = tk.StringVar()

        ttk.Label(
            self, textvariable=self.status
        ).pack(anchor="w", pady=(10, 0))

        self.refresh()

    def refresh(self):
        try:
            records = self.database.get_incidents()

        except sqlite3.Error as error:
            messagebox.showerror("Database Error", str(error))
            return

        for item in self.table.get_children():
            self.table.delete(item)

        self.records.clear()

        simulation_count = 0
        sessions = set()

        for record in records:
            item_id = str(record["id"])
            self.records[item_id] = record

            filename = record["screenshot_filename"]
            session_id = record["session_id"]

            if session_id:
                sessions.add(session_id)

            if not filename:
                screenshot_status = "Not saved"

            elif self.get_screenshot_path(filename) is None:
                screenshot_status = "Missing"

            else:
                screenshot_status = "Available"

            if record["source"] == "Simulation":
                confidence = "N/A (Demo)"
                simulation_count += 1

            else:
                confidence = f'{record["confidence"]:.0%}'

            self.table.insert(
                "", "end", iid=item_id,
                values=(
                    record["id"],
                    record["timestamp"][:19].replace("T", " "),
                    session_id or "Legacy / unknown",
                    record["track_id"],
                    record["source"],
                    record["direction"].title(),
                    f'{record["boundary_position"]:.0%}',
                    confidence,
                    screenshot_status
                )
            )

        self.status.set(
            f"Total records: {len(records)}"
            f" | Simulated: {simulation_count}"
            f" | Camera/video: {len(records) - simulation_count}"
            f" | Identified sessions: {len(sessions)}"
        )

    def get_unlinked_screenshots(self, records):
        linked = {
            os.path.normcase(record["screenshot_filename"])
            for record in records
            if record["screenshot_filename"]
        }

        directory = get_incident_directory()

        try:
            entries = list(directory.iterdir())

        except FileNotFoundError:
            return []

        return sorted(
            entry.name
            for entry in entries
            if entry.name.startswith("incident_")
            and entry.suffix.lower() == ".jpg"
            and os.path.normcase(entry.name) not in linked
            and not entry.is_symlink()
            and self.get_screenshot_path(entry.name) is not None
        )

    def review_unlinked_screenshots(self):
        try:
            records = self.database.get_incidents()
            filenames = self.get_unlinked_screenshots(records)

        except (sqlite3.Error, OSError, RuntimeError) as error:
            messagebox.showerror(
                "Screenshot Review Error", str(error)
            )
            return

        if not filenames:
            messagebox.showinfo(
                "Unlinked Screenshots",
                "No unlinked incident screenshots were found."
            )
            return

        preview = "\n".join(filenames[:10])

        if len(filenames) > 10:
            preview += f"\n... and {len(filenames) - 10} more"

        if messagebox.askyesno(
            "Unlinked Screenshots",
            f"Found {len(filenames)} screenshot(s) without a "
            f"matching database record.\n\n{preview}\n\n"
            "These files may remain after a database write failure. "
            "They have not been deleted or relinked.\n\n"
            "Open the screenshot folder?"
        ):
            try:
                os.startfile(
                    str(get_incident_directory().resolve())
                )

            except (OSError, RuntimeError) as error:
                messagebox.showerror(
                    "Screenshot Error", str(error)
                )

    def get_screenshot_path(self, filename):
        if not filename or Path(filename).name != filename:
            return None

        try:
            directory = get_incident_directory().resolve()
            path = (directory / filename).resolve()

            if (
                path.parent == directory
                and path.suffix.lower() == ".jpg"
                and path.is_file()
            ):
                return path

        except (OSError, RuntimeError):
            pass

        return None

    def open_screenshot(self):
        selected = self.table.selection()

        if not selected:
            messagebox.showinfo(
                "Incident History",
                "Select an incident first."
            )
            return

        record = self.records[selected[0]]

        path = self.get_screenshot_path(
            record["screenshot_filename"]
        )

        if path is None:
            messagebox.showinfo(
                "Screenshot Unavailable",
                "The screenshot was not saved or no longer exists."
            )
            return

        try:
            os.startfile(str(path))

        except OSError as error:
            messagebox.showerror("Screenshot Error", str(error))


if __name__ == "__main__":
    root = tk.Tk()
    root.title("Incident History")
    root.geometry("1250x450")
    root.minsize(650, 300)

    try:
        database = IncidentDatabase()

        IncidentHistory(root, database).pack(
            fill="both", expand=True
        )

    except (OSError, sqlite3.Error) as error:
        messagebox.showerror("Database Error", str(error))
        root.destroy()

    else:
        root.mainloop()