from pathlib import Path
import json
import cv2
import numpy as np
import supervision as sv


class FieldFilter:

    def __init__(self):

        project_root = Path(__file__).resolve().parent.parent.parent

        config = (
            project_root
            / "config"
            / "field_polygon.json"
        )

        with open(config, encoding="utf8") as f:
            data = json.load(f)

        self.polygon = np.array(
            data["polygon"],
            dtype=np.int32,
        )

    def filter(
        self,
        detections: sv.Detections,
    ) -> sv.Detections:

        if len(detections) == 0:
            return detections

        keep = []

        for box in detections.xyxy:

            x1, y1, x2, y2 = box

            cx = (x1 + x2) / 2
            cy = (y1 + y2) / 2

            inside = cv2.pointPolygonTest(
                self.polygon,
                (float(cx), float(cy)),
                False,
            )

            keep.append(inside >= 0)

        return detections[np.array(keep)]