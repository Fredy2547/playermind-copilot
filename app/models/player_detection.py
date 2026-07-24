"""
PlayerMind
Player Detection Model

Representa una detección genérica de un jugador realizada por YOLO11.

Este modelo NO conoce el número de camiseta ni la identidad del jugador.
Su única responsabilidad es almacenar la información entregada por el detector.

Posteriormente será enriquecido por:

- JerseyReader
- TargetPlayerLocator
- ByteTrack
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class PlayerDetection:
    """
    Representa una detección de un jugador en un frame.

    Attributes
    ----------
    frame_number
        Número del frame.

    timestamp_seconds
        Tiempo del video.

    confidence
        Confianza entregada por YOLO.

    bbox
        Bounding Box (x, y, width, height).

    center
        Centro del bounding box.

    crop_path
        Ruta del recorte del jugador.

    track_id
        Identificador del tracker (ByteTrack).
        Será None hasta incorporar tracking.

    jersey_number
        Número detectado posteriormente por OCR.

    jersey_confidence
        Confianza del OCR.

    metadata
        Información adicional.
    """

    frame_number: int

    timestamp_seconds: float

    confidence: float

    bbox: tuple[int, int, int, int]

    center: tuple[int, int]

    crop_path: str | None = None

    track_id: int | None = None

    jersey_number: int | None = None

    jersey_confidence: float = 0.0

    metadata: dict[str, Any] = field(default_factory=dict)

    # -----------------------------------------------------
    # Propiedades
    # -----------------------------------------------------

    @property
    def x(self) -> int:
        return self.center[0]

    @property
    def y(self) -> int:
        return self.center[1]

    @property
    def left(self) -> int:
        return self.bbox[0]

    @property
    def top(self) -> int:
        return self.bbox[1]

    @property
    def width(self) -> int:
        return self.bbox[2]

    @property
    def height(self) -> int:
        return self.bbox[3]

    @property
    def right(self) -> int:
        return self.left + self.width

    @property
    def bottom(self) -> int:
        return self.top + self.height

    @property
    def area(self) -> int:
        return self.width * self.height

    # -----------------------------------------------------
    # Serialización
    # -----------------------------------------------------

    def to_dict(self) -> dict:

        return {
            "frame_number": int(self.frame_number),
            "timestamp_seconds": float(self.timestamp_seconds),
            "confidence": float(self.confidence),

            "bbox": [
                int(v)
                for v in self.bbox
            ],

            "center": [
                int(v)
                for v in self.center
            ],

            "crop_path": self.crop_path,

            "track_id": (
                int(self.track_id)
                if self.track_id is not None
                else None
            ),

            "jersey_number": (
                int(self.jersey_number)
                if self.jersey_number is not None
                else None
            ),

            "jersey_confidence": float(
                self.jersey_confidence
            ),

            "metadata": self.metadata,
    }
    
    @classmethod
    def from_dict(
        cls,
        data: dict,
    ) -> "PlayerDetection":

        return cls(
            frame_number=data["frame_number"],
            timestamp_seconds=data["timestamp_seconds"],
            confidence=data["confidence"],
            bbox=tuple(data["bbox"]),
            center=tuple(data["center"]),
            crop_path=data.get("crop_path"),
            track_id=data.get("track_id"),
            jersey_number=data.get("jersey_number"),
            jersey_confidence=data.get(
                "jersey_confidence",
                0.0,
            ),
            metadata=data.get("metadata", {}),
        )

    # -----------------------------------------------------

    def has_jersey(self) -> bool:
        return self.jersey_number is not None

    def has_track(self) -> bool:
        return self.track_id is not None

    # -----------------------------------------------------

    def __str__(self) -> str:

        return (
            f"PlayerDetection("
            f"frame={self.frame_number}, "
            f"bbox={self.bbox}, "
            f"conf={self.confidence:.2f}, "
            f"track={self.track_id}, "
            f"jersey={self.jersey_number})"
        )