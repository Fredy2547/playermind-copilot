from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.models.extracted_frame import ExtractedFrame


@dataclass(slots=True)
class FrameCollection:

    video_title: str

    folder: Path

    frames: list[ExtractedFrame]

    frame_interval_seconds: float

    original_total_frames: int

    @property
    def total_frames(self):

        return len(self.frames)