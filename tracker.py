from math import dist


class PersonTracker:
    def __init__(self, max_distance=0.12, max_missed=10):
        self.max_distance = max_distance
        self.max_missed = max_missed
        self.next_id = 1
        self.tracks = {}

    def update(self, detections, frame_width, frame_height):
        centers = [
            (
                (x1 + x2) / (2 * frame_width),
                (y1 + y2) / (2 * frame_height)
            )
            for x1, y1, x2, y2, confidence in detections
        ]

        matches = []
        assigned = {}
        matched_ids = set()

        for track_id, (old_center, velocity, missed) in self.tracks.items():
            steps = min(missed + 1, 3)

            predicted = (
                old_center[0] + velocity[0] * steps,
                old_center[1] + velocity[1] * steps
            )

            limit = self.max_distance + min(missed, 4) * 0.02

            for index, center in enumerate(centers):
                distance = dist(predicted, center)

                if distance <= limit:
                    matches.append((distance, track_id, index))

        matches.sort()

        for distance, track_id, index in matches:
            if track_id in matched_ids or index in assigned:
                continue

            old_center, velocity, missed = self.tracks[track_id]
            center = centers[index]
            steps = missed + 1

            new_velocity = (
                (center[0] - old_center[0]) / steps,
                (center[1] - old_center[1]) / steps
            )

            assigned[index] = track_id
            matched_ids.add(track_id)

            self.tracks[track_id] = (center, new_velocity, 0)

        for track_id in list(self.tracks):
            if track_id in matched_ids:
                continue

            center, velocity, missed = self.tracks[track_id]
            missed += 1

            if missed > self.max_missed:
                del self.tracks[track_id]
            else:
                self.tracks[track_id] = (center, velocity, missed)

        for index, center in enumerate(centers):
            if index not in assigned:
                track_id = self.next_id
                self.next_id += 1

                assigned[index] = track_id

                self.tracks[track_id] = (
                    center, (0.0, 0.0), 0
                )

        return [
            (assigned[index], detection)
            for index, detection in enumerate(detections)
        ]