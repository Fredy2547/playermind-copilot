"""
PlayerMind - Jersey Reader (MVP)

Responsabilidad:
- Leer el número de camiseta usando EasyOCR.
- Enriquecer un PlayerDetection existente.

Requisitos:
    pip install easyocr opencv-python
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import cv2
import easyocr

from app.models.player_detection import PlayerDetection

LOGGER = logging.getLogger(__name__)


class JerseyReader:
    """Lector sencillo de dorsales para el MVP."""

    def __init__(
        self,
        languages: list[str] | None = None,
        gpu: bool = False,
        min_confidence: float = 0.30,
    ) -> None:

        if languages is None:
            languages = ["en"]

        self._reader = easyocr.Reader(languages, gpu=gpu)
        self._min_confidence = min_confidence

    def read(self, detection: PlayerDetection) -> PlayerDetection:
        """Lee el dorsal de un jugador."""

        crop_path = Path(detection.crop_path)

        if not crop_path.exists():
            LOGGER.warning("Crop no encontrado: %s", crop_path)
            return detection

        image = cv2.imread(str(crop_path))

        if image is None:
            LOGGER.warning("No fue posible abrir %s", crop_path)
            return detection

        results = self._reader.readtext(image)

        best_number = None
        best_confidence = 0.0

        for _, text, confidence in results:

            if confidence < self._min_confidence:
                continue

            text = self._normalize(text)

            numbers = re.findall(r"\d+", text)

            for value in numbers:

                try:
                    number = int(value)
                except ValueError:
                    continue

                if confidence > best_confidence:
                    best_number = number
                    best_confidence = float(confidence)

        detection.jersey_number = best_number
        detection.jersey_confidence = best_confidence

        return detection

    def read_all(
        self,
        detections: list[PlayerDetection],
    ) -> list[PlayerDetection]:

        return [self.read(d) for d in detections]

    @staticmethod
    def _normalize(text: str) -> str:
        text = text.upper()
        text = text.replace("O", "0")
        text = text.replace("I", "1")
        text = text.replace("L", "1")
        text = text.replace("S", "5")
        text = text.replace("B", "8")
        text = text.strip()
        return text
