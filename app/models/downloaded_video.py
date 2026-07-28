from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class DownloadedVideo:

    video_id: str

    url: str

    title: str

    file_path: Path

    width: int

    height: int

    fps: float

    duration_seconds: float

    size_mb: float