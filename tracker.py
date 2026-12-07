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

        for track_id, (old_center, missed) in self.tracks.items():
            for index, center in enumerate(centers):
                distance = dist(old_center, center)

                if distance <= self.max_distance:
                    matches.append((distance, track_id, index))

        matches.sort()

        for distance, track_id, index in matches:
            if track_id in matched_ids or index in assigned:
                continue

            assigned[index] = track_id
            matched_ids.add(track_id)
            self.tracks[track_id] = (centers[index], 0)

        for track_id in list(self.tracks):
            if track_id in matched_ids:
                continue

            center, missed = self.tracks[track_id]
            missed += 1

            if missed > self.max_missed:
                del self.tracks[track_id]
            else:
                self.tracks[track_id] = (center, missed)

        for index, center in enumerate(centers):
            if index not in assigned:
                track_id = self.next_id
                self.next_id += 1

                assigned[index] = track_id
                self.tracks[track_id] = (center, 0)

        return [
            (assigned[index], detection)
            for index, detection in enumerate(detections)
        ]