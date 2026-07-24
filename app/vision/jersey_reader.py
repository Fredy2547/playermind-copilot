"""
PlayerMind - Jersey Reader (MVP)

Lee el dorsal de un jugador utilizando EasyOCR.

Además, cuando DEBUG=True guarda las imágenes
intermedias para entender exactamente qué está
viendo el OCR.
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

    MIN_WIDTH = 35
    MIN_HEIGHT = 70

    DEBUG = False
   

    # Guarda únicamente los jugadores donde NO se leyó el dorsal
    DEBUG_ONLY_FAILED = True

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

        self._debug_folder = Path("output/debug")
        self._debug_folder.mkdir(parents=True, exist_ok=True)

    def read(self, detection: PlayerDetection) -> PlayerDetection:

        crop_path = Path(detection.crop_path)

        if not crop_path.exists():
            LOGGER.warning("Crop no encontrado: %s", crop_path)
            return detection

        image = cv2.imread(str(crop_path))

        if image is None:
            LOGGER.warning("No fue posible abrir %s", crop_path)
            return detection

        h, w = image.shape[:2]

        if w < self.MIN_WIDTH or h < self.MIN_HEIGHT:
            return detection

        jersey = self._extract_jersey_region(image)

        processed = self._preprocess(jersey)


        results = self._reader.readtext(
            processed,
            allowlist="0123456789",
            paragraph=False,
        )

        best_number = None
        best_confidence = 0.0

        for _, text, confidence in results:

            if confidence < self._min_confidence:
                continue

            text = self._normalize(text)

            if not text.isdigit():
                continue

            number = int(text)

            if number < 1 or number > 99:
                continue

            if confidence > best_confidence:
                best_number = number
                best_confidence = float(confidence)

    
        detection.jersey_number = best_number
        detection.jersey_confidence = best_confidence

        # -----------------------------------------
        # DEBUG
        # -----------------------------------------
        if self.DEBUG:

            if (
                not self.DEBUG_ONLY_FAILED
                or best_number is None
            ):
                self._save_debug_images(
                    crop_path.stem,
                    image,
                    jersey,
                    processed,
                )

        return detection    



    def read_all(
        self,
        detections: list[PlayerDetection],
    ) -> list[PlayerDetection]:

        return [self.read(d) for d in detections]

    # ----------------------------------------------------
    # DEBUG
    # ----------------------------------------------------

    def _save_debug_images(
        self,
        stem: str,
        original,
        jersey,
        processed,
    ) -> None:

        cv2.imwrite(
            str(self._debug_folder / f"{stem}_01_original.jpg"),
            original,
        )

        cv2.imwrite(
            str(self._debug_folder / f"{stem}_02_jersey.jpg"),
            jersey,
        )

        cv2.imwrite(
            str(self._debug_folder / f"{stem}_03_processed.png"),
            processed,
        )

    # ----------------------------------------------------
    # REGION
    # ----------------------------------------------------

    @staticmethod
    def _extract_jersey_region(image):

        h, w = image.shape[:2]

        # zona aproximada del dorsal

        top = int(h * 0.18)
        bottom = int(h * 0.60)

        left = int(w * 0.15)
        right = int(w * 0.85)

        return image[top:bottom, left:right]

    # ----------------------------------------------------
    # PREPROCESS
    # ----------------------------------------------------

    @staticmethod
    def _preprocess(image):

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY,
        )

        gray = cv2.resize(
            gray,
            None,
            fx=2,
            fy=2,
            interpolation=cv2.INTER_CUBIC,
        )

        gray = cv2.equalizeHist(gray)

        gray = cv2.GaussianBlur(
            gray,
            (3, 3),
            0,
        )

        # IMPORTANTE:
        # En esta prueba NO aplicamos binarización.
        # Dejamos la imagen en escala de grises para
        # comprobar si Otsu está destruyendo los dorsales.

        return gray

    # ----------------------------------------------------
    # OCR
    # ----------------------------------------------------

    @staticmethod
    def _normalize(text: str) -> str:

        text = text.upper()

        text = text.replace("O", "0")
        text = text.replace("I", "1")
        text = text.replace("L", "1")
        text = text.replace("S", "5")
        text = text.replace("B", "8")

        text = re.sub(r"[^0-9]", "", text)

        return text.strip()