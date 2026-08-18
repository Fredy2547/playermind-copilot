"""
PlayerMind - player_tracker.py
Versión 2.0

Actualización:
- Agrega `video_frame` a cada detección.
- Mantiene compatibilidad con target_player.json.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

INPUT_FILE = Path("output/vision_output.json")
OUTPUT_FILE = Path("output/target_player.json")
TARGET_JERSEY = 30


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def build_target_player(data: dict):
    fps = float(data["video"]["fps"])

    grouped = {}

    for det in data["detections"]:
        track = det.get("track_id")
        if track is None:
            continue
        grouped.setdefault(track, []).append(det)
#-------------
    print()
    print("=" * 60)
    print(f"TRACKS CANDIDATOS PARA EL DORSAL {TARGET_JERSEY}")
    print("=" * 60)

    candidates = []

    for track, detections in grouped.items():

        ocr_hits = [
            d for d in detections
            if d.get("jersey_number") == TARGET_JERSEY
        ]

        if not ocr_hits:
            continue

        first_frame = min(
            d["frame_number"]
            for d in detections
        )

        last_frame = max(
            d["frame_number"]
            for d in detections
        )

        best_conf = max(
            float(d.get("jersey_confidence", 0))
            for d in ocr_hits
        )

        candidates.append(
            (
                len(ocr_hits),
                track,
                len(detections),
                first_frame,
                last_frame,
                best_conf,
            )
        )

    candidates.sort(reverse=True)

    for (
        hits,
        track,
        total,
        first_frame,
        last_frame,
        conf,
    ) in candidates:

        print(f"Track {track}")
        print(f"  OCR30.............. {hits}")
        print(f"  Detecciones........ {total}")
        print(f"  Frames............. {first_frame} - {last_frame}")
        print(f"  OCR Conf........... {conf:.2f}")
        print()

#-------------

    best_track = None
    best_score = -1
    best_conf = 0.0

    for track, detections in grouped.items():
        score = 0
        conf = 0.0
        for d in detections:
            if d.get("jersey_number") == TARGET_JERSEY:
                score += 1
                conf = max(conf, float(d.get("jersey_confidence", 0)))
        if score > best_score:
            best_score = score
            best_track = track
            best_conf = conf

    if best_track is None:
        raise RuntimeError(f"No se encontró el jugador #{TARGET_JERSEY}")

    selected = sorted(grouped[best_track], key=lambda x: x["frame_number"])

    ocr_counter = Counter(
        str(d["jersey_number"])
        for d in selected
        if d.get("jersey_number") is not None
    )

    player_detections = []

    for d in selected:
        timestamp = float(d["timestamp_seconds"])
        new_det = {
            "frame_number": d["frame_number"],
            "timestamp_seconds": timestamp,
            "video_frame": round(timestamp * fps),
            "bbox": d["bbox"],
            "center": d["center"],
            "confidence": d["confidence"],
            "track_id": d["track_id"],
            "jersey_number": d.get("jersey_number"),
            "jersey_confidence": d.get("jersey_confidence", 0.0),
            "crop_path": d.get("crop_path"),
            "metadata": d.get("metadata", {}),
        }
        player_detections.append(new_det)

    result = {
        "video": data["video"],
        "track_id": best_track,
        "jersey_number": TARGET_JERSEY,
        "detections": len(player_detections),
        "first_frame": player_detections[0]["frame_number"],
        "last_frame": player_detections[-1]["frame_number"],
        "ocr_counter": dict(ocr_counter),
        "ocr_confidence": best_conf,
        "player_detections": player_detections,
    }

    return result


def main():
    print("=" * 60)
    print("PLAYER TRACK RESOLVER")
    print("=" * 60)

    data = load_json(INPUT_FILE)
    result = build_target_player(data)
    save_json(OUTPUT_FILE, result)

    print(f"Jugador............... #{result['jersey_number']}")
    print(f"Track................. {result['track_id']}")
    print(f"Detecciones........... {result['detections']}")
    print(f"Frames................ {result['first_frame']} - {result['last_frame']}")
    print(f"OCR confianza......... {result['ocr_confidence']:.2f}")
    print()
    print(f"Archivo generado: {OUTPUT_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()
