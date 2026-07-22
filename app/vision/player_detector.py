"""
PlayerMind - Player Detector
"""
from __future__ import annotations
import logging
from pathlib import Path
import cv2
from ultralytics import YOLO
from app.models.player_detection import PlayerDetection

LOGGER = logging.getLogger(__name__)

class PlayerDetector:
    PERSON_CLASS_ID = 0

    def __init__(self, model_path: str="yolo11m.pt", confidence: float=0.35, device: str|None=None):
        self._confidence = confidence
        self._model = YOLO(model_path)
        if device:
            self._model.to(device)

    def detect(self, frame_path: str|Path, frame_number: int, timestamp_seconds: float, crops_folder: str|Path) -> list[PlayerDetection]:
        frame_path = Path(frame_path)
        crops_folder = Path(crops_folder)
        crops_folder.mkdir(parents=True, exist_ok=True)

        image = cv2.imread(str(frame_path))
        if image is None:
            raise FileNotFoundError(frame_path)

        results = self._model.predict(source=image, conf=self._confidence, verbose=False)
        detections: list[PlayerDetection] = []

        for result in results:
            if result.boxes is None:
                continue

            for idx, box in enumerate(result.boxes):
                if int(box.cls[0]) != self.PERSON_CLASS_ID:
                    continue

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
                w = x2 - x1
                h = y2 - y1
                center = (x1 + w // 2, y1 + h // 2)

                crop = image[max(0,y1):max(0,y2), max(0,x1):max(0,x2)]
                crop_file = crops_folder / f"frame_{frame_number:06d}_{idx:03d}.jpg"
                if crop.size != 0:
                    cv2.imwrite(str(crop_file), crop)

                detections.append(
                    PlayerDetection(
                        frame_number=frame_number,
                        timestamp_seconds=timestamp_seconds,
                        confidence=float(box.conf[0]),
                        bbox=(x1,y1,w,h),
                        center=center,
                        crop_path=str(crop_file),
                    )
                )
        return detections
