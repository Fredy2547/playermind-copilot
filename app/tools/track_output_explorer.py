"""
PlayerMind - Track Output Explorer

Explora el archivo vision_output.json agrupando las detecciones
por TrackID.

Uso:

python -m app.tools.track_output_explorer
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path


VISION_OUTPUT = Path("output/vision_output.json")


def main():

    if not VISION_OUTPUT.exists():
        raise FileNotFoundError(VISION_OUTPUT)

    with open(VISION_OUTPUT, "r", encoding="utf-8") as file:
        data = json.load(file)

    detections = data["detections"]

    tracks = defaultdict(list)

    for detection in detections:

        track_id = detection.get("track_id")

        if track_id is None:
            continue

        tracks[track_id].append(detection)

    print()
    print("=" * 60)
    print("PLAYERMIND TRACK REPORT")
    print("=" * 60)

    print(f"Tracks encontrados : {len(tracks)}")
    print()

    for track_id in sorted(tracks):

        detections = tracks[track_id]

        frames = [d["frame_number"] for d in detections]

        ocr_numbers = [
            d["jersey_number"]
            for d in detections
            if d["jersey_number"] is not None
        ]

        confidences = [
            d["jersey_confidence"]
            for d in detections
            if d["jersey_number"] is not None
        ]

        first_frame = min(frames)
        last_frame = max(frames)

        print("-" * 60)
        print(f"TRACK #{track_id}")
        print("-" * 60)

        print(f"Detecciones............. {len(detections)}")
        print(f"Primer frame............ {first_frame}")
        print(f"Último frame............ {last_frame}")

        if ocr_numbers:

            print()

            print("OCR encontrados")

            for number, confidence in zip(
                ocr_numbers,
                confidences,
            ):

                print(
                    f"   #{number:02d}"
                    f"   ({confidence:.2f})"
                )

        else:

            print()
            print("OCR encontrados......... Ninguno")

    print()
    print("=" * 60)


if __name__ == "__main__":
    main()