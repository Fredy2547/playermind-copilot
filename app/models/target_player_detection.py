"""
PlayerMind
Target Player Detection Model

Representa una detección del jugador objetivo en un frame del partido.

Este modelo es utilizado por:

- TargetPlayerLocator
- HeatMapGenerator
- PassEngine
- PossessionEngine
- ReportGenerator
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class TargetPlayerDetection:
    """
    Detección del jugador objetivo en un frame.

    Attributes
    ----------
    frame_number:
        Número consecutivo del frame.

    timestamp_seconds:
        Tiempo del partido correspondiente al frame.

    found:
        True si el jugador fue localizado.

    confidence:
        Confianza final de la detección.

    jersey_number:
        Número detectado por OCR.

    bbox:
        Bounding Box (x, y, width, height).

    center:
        Centro del jugador.

    crop_path:
        Ruta del recorte del jugador (opcional).

    detector_confidence:
        Confianza entregada por YOLO.

    ocr_confidence:
        Confianza entregada por EasyOCR.

    metadata:
        Información adicional.
    """

    frame_number: int

    timestamp_seconds: float

    found: bool

    confidence: float = 0.0

    jersey_number: int | None = None

    bbox: tuple[int, int, int, int] | None = None

    center: tuple[int, int] | None = None

    crop_path: str | None = None

    detector_confidence: float = 0.0

    ocr_confidence: float = 0.0

    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def x(self) -> int | None:
        if self.center is None:
            return None
        return self.center[0]

    @property
    def y(self) -> int | None:
        if self.center is None:
            return None
        return self.center[1]

    @property
    def width(self) -> int | None:
        if self.bbox is None:
            return None
        return self.bbox[2]

    @property
    def height(self) -> int | None:
        if self.bbox is None:
            return None
        return self.bbox[3]

    @property
    def area(self) -> int:
        if self.bbox is None:
            return 0

        _, _, w, h = self.bbox
        return w * h

    @property
    def is_detected(self) -> bool:
        return self.found

    def to_dict(self) -> dict:
        return {
            "frame_number": self.frame_number,
            "timestamp_seconds": self.timestamp_seconds,
            "found": self.found,
            "confidence": self.confidence,
            "jersey_number": self.jersey_number,
            "bbox": list(self.bbox) if self.bbox else None,
            "center": list(self.center) if self.center else None,
            "crop_path": self.crop_path,
            "detector_confidence": self.detector_confidence,
            "ocr_confidence": self.ocr_confidence,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TargetPlayerDetection":

        bbox = (
            tuple(data["bbox"])
            if data.get("bbox") is not None
            else None
        )

        center = (
            tuple(data["center"])
            if data.get("center") is not None
            else None
        )

        return cls(
            frame_number=data["frame_number"],
            timestamp_seconds=data["timestamp_seconds"],
            found=data["found"],
            confidence=data.get("confidence", 0.0),
            jersey_number=data.get("jersey_number"),
            bbox=bbox,
            center=center,
            crop_path=data.get("crop_path"),
            detector_confidence=data.get(
                "detector_confidence",
                0.0,
            ),
            ocr_confidence=data.get(
                "ocr_confidence",
                0.0,
            ),
            metadata=data.get("metadata", {}),
        )

    def __str__(self) -> str:

        if not self.found:
            return (
                f"Frame {self.frame_number} "
                f"[{self.timestamp_seconds:.2f}s] "
                f"NOT FOUND"
            )

        return (
            f"Frame {self.frame_number} "
            f"[{self.timestamp_seconds:.2f}s] "
            f"#{self.jersey_number} "
            f"bbox={self.bbox} "
            f"conf={self.confidence:.2f}"
        )