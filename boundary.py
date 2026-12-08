class BoundaryDetector:
    def __init__(self, position=0.5, direction="right"):
        if direction not in ("left", "right", "up", "down"):
            raise ValueError("Invalid crossing direction.")

        self.position = position
        self.direction = direction
        self.margin = 0.03
        self.max_missed = 10

        self.previous_sides = {}
        self.missed_frames = {}

    @property
    def orientation(self):
        if self.direction in ("up", "down"):
            return "horizontal"

        return "vertical"

    def update(self, tracked_people, frame_width, frame_height=None):
        if self.orientation == "horizontal":
            if frame_height is None or frame_height <= 0:
                raise ValueError("A valid frame height is required.")
        elif frame_width <= 0:
            raise ValueError("A valid frame width is required.")

        crossings = []
        active_ids = set()

        for track_id, detection in tracked_people:
            x1, y1, x2, y2, confidence = detection

            active_ids.add(track_id)
            self.missed_frames[track_id] = 0

            if self.orientation == "horizontal":
                center = (y1 + y2) / (2 * frame_height)
                negative_side = "up"
                positive_side = "down"
            else:
                center = (x1 + x2) / (2 * frame_width)
                negative_side = "left"
                positive_side = "right"

            if center < self.position - self.margin:
                current_side = negative_side

            elif center > self.position + self.margin:
                current_side = positive_side

            else:
                continue

            previous_side = self.previous_sides.get(track_id)

            if (
                previous_side is not None
                and previous_side != current_side
                and current_side == self.direction
            ):
                crossings.append(track_id)

            self.previous_sides[track_id] = current_side

        for track_id in list(self.missed_frames):
            if track_id not in active_ids:
                self.missed_frames[track_id] += 1

                if self.missed_frames[track_id] > self.max_missed:
                    self.previous_sides.pop(track_id, None)
                    del self.missed_frames[track_id]

        return crossings