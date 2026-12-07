import os
from datetime import datetime, timezone
from pathlib import Path

import cv2


def get_incident_directory():
    data_directory = Path(
        os.getenv("LOCALAPPDATA") or Path.home()
    )

    return data_directory / "ManOverboardDetection" / "incidents"


def save_incident_snapshot(frame, track_id, directory=None):
    if directory is None:
        directory = get_incident_directory()

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    filename = f"incident_{timestamp}_person_{track_id}.jpg"
    path = directory / filename

    success, image = cv2.imencode(".jpg", frame)

    if not success:
        raise OSError("Unable to encode incident screenshot.")

    path.write_bytes(image.tobytes())

    return path