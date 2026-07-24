"""
PlayerMind - Detection Writer

Responsabilidad:
- Persistir la salida del Vision Engine en un archivo JSON.

Este archivo representa el contrato entre:

Vision Engine
        ↓
vision_output.json
        ↓
PlayerMind Core
"""

from __future__ import annotations

import json
from pathlib import Path

from app.models.player_detection import PlayerDetection


class DetectionWriter:

    def write(
        self,
        output_file: str | Path,
        video_path: str | Path,
        metadata,
        detections: list[PlayerDetection],
    ) -> None:

        output_file = Path(output_file)
        video_path = Path(video_path)

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        document = {
            "version": "1.0",
            "video": {
                "path": video_path.as_posix(),
                "name": video_path.name,
                "duration_seconds": metadata.duration_seconds,
                "fps": metadata.fps,
                "width": metadata.width,
                "height": metadata.height,
            },
            "statistics": {
                "total_detections": len(detections),
            },
            "detections": [
                detection.to_dict()
                for detection in detections
            ],
        }

        with output_file.open(
            "w",
            encoding="utf-8",
        ) as file:

            json.dump(
                document,
                file,
                indent=4,
                ensure_ascii=False,
            )