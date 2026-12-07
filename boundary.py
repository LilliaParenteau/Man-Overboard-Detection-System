class BoundaryDetector:
    def __init__(self, position=0.5, direction="right"):
        self.position = position
        self.direction = direction
        self.margin = 0.03
        self.previous_sides = {}

    def update(self, tracked_people, frame_width):
        crossings = []
        active_ids = set()

        for track_id, detection in tracked_people:
            x1, y1, x2, y2, confidence = detection
            center_x = (x1 + x2) / (2 * frame_width)

            active_ids.add(track_id)

            if center_x < self.position - self.margin:
                current_side = "left"
            elif center_x > self.position + self.margin:
                current_side = "right"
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

        for track_id in list(self.previous_sides):
            if track_id not in active_ids:
                del self.previous_sides[track_id]

        return crossings