from dataclasses import dataclass

import numpy as np
import supervision as sv


@dataclass
class PlayerFilterConfig:

    # Tamaño mínimo de una persona
    min_height: int = 35

    # Tamaño máximo
    max_height: int = 260

    # Zona útil de la imagen
    min_y_feet: int = 70

    max_y_feet: int = 355


class PlayerFilter:

    def __init__(self, config: PlayerFilterConfig = PlayerFilterConfig()):

        self.config = config

    def filter(self, detections: sv.Detections) -> sv.Detections:

        if len(detections) == 0:
            return detections

        keep = []

        for box in detections.xyxy:

            x1, y1, x2, y2 = box

            height = y2 - y1

            foot_y = y2

            valid = (

                height >= self.config.min_height
                and
                height <= self.config.max_height
                and
                foot_y >= self.config.min_y_feet
                and
                foot_y <= self.config.max_y_feet

            )

            keep.append(valid)

        return detections[np.array(keep)]