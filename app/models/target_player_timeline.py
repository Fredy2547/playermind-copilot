"""
PlayerMind
Target Player Timeline

Contiene toda la línea de tiempo del jugador objetivo durante un partido.
"""

from __future__ import annotations

import json

from dataclasses import dataclass, field
from pathlib import Path

from app.models.target_player_detection import TargetPlayerDetection


@dataclass(slots=True)
class TargetPlayerTimeline:
    """
    Timeline completo del jugador objetivo.

    Contiene una detección por cada frame procesado.
    """

    player_name: str

    jersey_number: int

    video_title: str

    frame_interval_seconds: float

    detections: list[TargetPlayerDetection] = field(default_factory=list)

    # ---------------------------------------------------------
    # Métodos principales
    # ---------------------------------------------------------

    def add(self, detection: TargetPlayerDetection) -> None:
        self.detections.append(detection)

    def sort(self) -> None:
        self.detections.sort(key=lambda x: x.frame_number)

    # ---------------------------------------------------------
    # Propiedades
    # ---------------------------------------------------------

    @property
    def total_frames(self) -> int:
        return len(self.detections)

    @property
    def detected_frames(self) -> int:
        return sum(
            1
            for detection in self.detections
            if detection.found
        )

    @property
    def missing_frames(self) -> int:
        return self.total_frames - self.detected_frames

    @property
    def detection_rate(self) -> float:

        if self.total_frames == 0:
            return 0.0

        return self.detected_frames / self.total_frames

    @property
    def first_detection(self) -> TargetPlayerDetection | None:

        for detection in self.detections:
            if detection.found:
                return detection

        return None

    @property
    def last_detection(self) -> TargetPlayerDetection | None:

        for detection in reversed(self.detections):
            if detection.found:
                return detection

        return None

    @property
    def minutes_played(self) -> float:

        first = self.first_detection
        last = self.last_detection

        if first is None or last is None:
            return 0.0

        return (
            last.timestamp_seconds
            - first.timestamp_seconds
        ) / 60.0

    @property
    def heatmap_points(self) -> list[tuple[int, int]]:

        points: list[tuple[int, int]] = []

        for detection in self.detections:

            if detection.center is None:
                continue

            points.append(detection.center)

        return points

    # ---------------------------------------------------------
    # Consultas
    # ---------------------------------------------------------

    def get_detection(
        self,
        frame_number: int,
    ) -> TargetPlayerDetection | None:

        for detection in self.detections:

            if detection.frame_number == frame_number:
                return detection

        return None

    def get_detected_frames(
        self,
    ) -> list[TargetPlayerDetection]:

        return [
            detection
            for detection in self.detections
            if detection.found
        ]

    # ---------------------------------------------------------
    # Serialización
    # ---------------------------------------------------------

    def to_dict(self) -> dict:

        return {
            "player_name": self.player_name,
            "jersey_number": self.jersey_number,
            "video_title": self.video_title,
            "frame_interval_seconds": self.frame_interval_seconds,
            "detections": [
                detection.to_dict()
                for detection in self.detections
            ],
        }

    @classmethod
    def from_dict(
        cls,
        data: dict,
    ) -> "TargetPlayerTimeline":

        timeline = cls(
            player_name=data["player_name"],
            jersey_number=data["jersey_number"],
            video_title=data["video_title"],
            frame_interval_seconds=data[
                "frame_interval_seconds"
            ],
        )

        timeline.detections = [

            TargetPlayerDetection.from_dict(item)

            for item in data["detections"]
        ]

        return timeline

    # ---------------------------------------------------------
    # JSON
    # ---------------------------------------------------------

    def save(
        self,
        output_file: str | Path,
    ) -> None:

        output_file = Path(output_file)

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with output_file.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                self.to_dict(),
                file,
                indent=4,
                ensure_ascii=False,
            )

    @classmethod
    def load(
        cls,
        json_file: str | Path,
    ) -> "TargetPlayerTimeline":

        json_file = Path(json_file)

        with json_file.open(
            "r",
            encoding="utf-8",
        ) as file:

            data = json.load(file)

        return cls.from_dict(data)

    # ---------------------------------------------------------
    # Estadísticas
    # ---------------------------------------------------------

    def summary(self) -> dict:

        return {

            "player": self.player_name,

            "jersey": self.jersey_number,

            "frames": self.total_frames,

            "detected_frames": self.detected_frames,

            "missing_frames": self.missing_frames,

            "detection_rate": round(
                self.detection_rate * 100,
                2,
            ),

            "minutes_played": round(
                self.minutes_played,
                2,
            ),
        }

    # ---------------------------------------------------------

    def __len__(self) -> int:
        return len(self.detections)

    def __iter__(self):
        return iter(self.detections)

    def __getitem__(
        self,
        index: int,
    ) -> TargetPlayerDetection:

        return self.detections[index]

    def __str__(self) -> str:

        return (
            f"TargetPlayerTimeline("
            f"player={self.player_name}, "
            f"jersey={self.jersey_number}, "
            f"frames={self.total_frames}, "
            f"detected={self.detected_frames})"
        )