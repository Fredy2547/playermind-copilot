"""
PlayerMind - Player Tracker

Encuentra automáticamente el TrackID correspondiente
a un dorsal determinado.

Uso:

python -m app.tools.player_tracker
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path


VISION_OUTPUT = Path("output/vision_output.json")
TARGET_OUTPUT = Path("output/target_player.json")

TARGET_JERSEY = 30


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

    winner = None
    winner_score = -1

    for track_id, dets in tracks.items():

        numbers = []

        for d in dets:

            jersey = d.get("jersey_number")

            if jersey is not None:
                numbers.append(jersey)

        if not numbers:
            continue

        counter = Counter(numbers)

        score = counter[TARGET_JERSEY]

        if score > winner_score:
            winner_score = score
            winner = (
                track_id,
                dets,
                counter,
            )

    if winner is None:

        print()
        print("No fue posible encontrar el jugador.")
        return

    track_id, dets, counter = winner

    frames = [
        d["frame_number"]
        for d in dets
    ]

    centers = [
        d["center"]
        for d in dets
    ]

    confidences = [
        d["jersey_confidence"]
        for d in dets
        if d["jersey_number"] == TARGET_JERSEY
    ]

    avg_confidence = (
        sum(confidences) / len(confidences)
        if confidences
        else 0
    )

    output = {
        "track_id": track_id,
        "jersey_number": TARGET_JERSEY,
        "detections": len(dets),
        "first_frame": min(frames),
        "last_frame": max(frames),
        "frames": frames,
        "centers": centers,
        "ocr_counter": dict(counter),
        "confidence": round(avg_confidence, 3),
    }

    with open(
        TARGET_OUTPUT,
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print()
    print("=" * 60)
    print("PLAYER TRACK RESOLVER")
    print("=" * 60)
    print()

    print(f"Jugador............... #{TARGET_JERSEY}")
    print(f"Track.................. {track_id}")
    print(f"Detecciones............ {len(dets)}")
    print(f"Frames................. {min(frames)} - {max(frames)}")
    print(f"Confianza OCR.......... {avg_confidence:.2f}")

    print()
    print("OCR encontrados")

    for jersey, qty in sorted(counter.items()):

        print(f"   #{jersey:02d} : {qty}")

    print()
    print(f"Archivo generado : {TARGET_OUTPUT}")

    print()
    print("=" * 60)


if __name__ == "__main__":
    main()