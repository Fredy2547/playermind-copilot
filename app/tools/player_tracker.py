"""
PlayerMind - Player Tracker

Resuelve automáticamente el TrackID correspondiente a un
dorsal determinado utilizando OCR + ByteTrack.

Genera:

output/target_player.json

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
        raise FileNotFoundError(
            f"No existe {VISION_OUTPUT}"
        )

    with open(VISION_OUTPUT, "r", encoding="utf-8") as file:
        data = json.load(file)

    # --------------------------------------------------
    # Información del video
    # --------------------------------------------------

    video_info = data.get("video", {})

    detections = data.get("detections", [])

    # --------------------------------------------------
    # Agrupar detecciones por TrackID
    # --------------------------------------------------

    tracks = defaultdict(list)

    for detection in detections:

        track_id = detection.get("track_id")

        if track_id is None:
            continue

        tracks[track_id].append(detection)

    # --------------------------------------------------
    # Buscar el Track ganador
    # --------------------------------------------------

    winner_track = None
    winner_counter = None
    winner_detections = None
    winner_score = -1

    for track_id, dets in tracks.items():

        jerseys = []

        for detection in dets:

            jersey = detection.get("jersey_number")

            if jersey is not None:
                jerseys.append(jersey)

        if not jerseys:
            continue

        counter = Counter(jerseys)

        score = counter.get(TARGET_JERSEY, 0)

        if score > winner_score:

            winner_score = score
            winner_track = track_id
            winner_counter = counter
            winner_detections = dets

    if winner_track is None:

        print()
        print("=" * 60)
        print("PLAYER TRACKER")
        print("=" * 60)
        print()
        print(f"No se encontró el dorsal #{TARGET_JERSEY}")
        print()

        return

    # --------------------------------------------------
    # Estadísticas
    # --------------------------------------------------

    frames = [
        d["frame_number"]
        for d in winner_detections
    ]

    confidences = [

        d["jersey_confidence"]

        for d in winner_detections

        if d.get("jersey_number") == TARGET_JERSEY
    ]

    avg_confidence = (

        sum(confidences) / len(confidences)

        if confidences

        else 0.0
    )

    # --------------------------------------------------
    # Construir lista completa de detecciones
    # --------------------------------------------------

    player_detections = []

    for detection in winner_detections:

        player_detections.append({

            "frame_number": detection.get("frame_number"),

            "timestamp_seconds": detection.get("timestamp_seconds"),

            "bbox": detection.get("bbox"),

            "center": detection.get("center"),

            "confidence": detection.get("confidence"),

            "track_id": detection.get("track_id"),

            "jersey_number": detection.get("jersey_number"),

            "jersey_confidence": detection.get("jersey_confidence"),

            "crop_path": detection.get("crop_path"),

            "metadata": detection.get("metadata", {})
        })

    # --------------------------------------------------
    # Crear JSON de salida
    # --------------------------------------------------

    output = {

        "video": video_info,

        "track_id": winner_track,

        "jersey_number": TARGET_JERSEY,

        "detections": len(player_detections),

        "first_frame": min(frames),

        "last_frame": max(frames),

        "ocr_counter": dict(winner_counter),

        "ocr_confidence": round(avg_confidence, 3),

        "player_detections": player_detections
    }

    TARGET_OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        TARGET_OUTPUT,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    # --------------------------------------------------
    # Consola
    # --------------------------------------------------

    print()
    print("=" * 60)
    print("PLAYER TRACK RESOLVER")
    print("=" * 60)
    print()

    print(f"Jugador............... #{TARGET_JERSEY}")
    print(f"Track.................. {winner_track}")
    print(f"Detecciones............ {len(player_detections)}")
    print(f"Frames................. {min(frames)} - {max(frames)}")
    print(f"Confianza OCR.......... {avg_confidence:.2f}")

    print()

    print("OCR encontrados:")

    for jersey, qty in sorted(winner_counter.items()):

        print(f"   #{jersey:02d} : {qty}")

    print()

    print(f"Archivo generado: {TARGET_OUTPUT}")

    print()

    print("=" * 60)


if __name__ == "__main__":
    main()