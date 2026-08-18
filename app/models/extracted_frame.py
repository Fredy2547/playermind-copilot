from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True, frozen=True)
class ExtractedFrame:
    """
    Representa un frame extraído del video.
    """

    file_path: Path

    # Número real de frame dentro del video
    video_frame: int

    # Tiempo real dentro del video
    timestamp_seconds: float