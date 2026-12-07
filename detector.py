from pathlib import Path

import cv2
import numpy as np

from models.nanodet import NanoDet


class PersonDetector:
    def __init__(self):
        model_path = (
            Path(__file__).resolve().parent
            / "models"
            / "object_detection_nanodet_2022nov.onnx"
        )

        self.model = NanoDet(
            modelPath=str(model_path),
            prob_threshold=0.50,
            backend_id=cv2.dnn.DNN_BACKEND_OPENCV,
            target_id=cv2.dnn.DNN_TARGET_CPU
        )

    def detect(self, frame):
        height, width = frame.shape[:2]
        size = 416

        scale = size / max(height, width)
        new_width = max(1, int(width * scale))
        new_height = max(1, int(height * scale))

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (new_width, new_height))

        left = (size - new_width) // 2
        top = (size - new_height) // 2

        image = np.zeros((size, size, 3), dtype=np.uint8)
        image[top:top + new_height,
              left:left + new_width] = resized

        predictions = self.model.infer(image)
        people = []

        for prediction in predictions:
            x1, y1, x2, y2, confidence, class_id = prediction

            if int(class_id) != 0:
                continue

            x1 = int((x1 - left) * width / new_width)
            y1 = int((y1 - top) * height / new_height)
            x2 = int((x2 - left) * width / new_width)
            y2 = int((y2 - top) * height / new_height)

            x1 = max(0, min(x1, width - 1))
            y1 = max(0, min(y1, height - 1))
            x2 = max(0, min(x2, width - 1))
            y2 = max(0, min(y2, height - 1))

            if x2 > x1 and y2 > y1:
                people.append(
                    (x1, y1, x2, y2, float(confidence))
                )

        return people