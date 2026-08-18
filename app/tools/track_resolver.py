"""
PlayerMind - Track Resolver V1

Objetivo
--------
Encontrar automáticamente qué TrackID pertenecen al mismo jugador.

Entrada
-------
output/vision_output.json

Salida (V1)
-----------
output/track_scores.txt

Uso
---
python -m app.tools.track_resolver
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

INPUT_FILE = Path("output/vision_output.json")
OUTPUT_FILE = Path("output/track_scores.txt")

TARGET_JERSEY = 30

TRANSITION_WINDOW = 5


# ==========================================================
# MODELOS
# ==========================================================

@dataclass
class TrackInfo:

    track_id: int

    detections: list

    first_frame: int

    last_frame: int

    first_center: tuple

    last_center: tuple

    first_bbox: list

    last_bbox: list

    jersey_counter: Counter


# ==========================================================
# UTILIDADES
# ==========================================================

def load_json(path: Path):

    with path.open(
        "r",
        encoding="utf-8",
    ) as f:

        return json.load(f)


def distance(p1, p2):

    dx = p1[0] - p2[0]
    dy = p1[1] - p2[1]

    return (dx * dx + dy * dy) ** 0.5


# ==========================================================
# CONSTRUIR TRACKS
# ==========================================================

def build_tracks(data):

    grouped = {}

    for det in data["detections"]:

        track = det.get("track_id")

        if track is None:
            continue

        grouped.setdefault(track, []).append(det)

    tracks = []

    for track_id, detections in grouped.items():

        detections.sort(
            key=lambda d: d["frame_number"]
        )

        jerseys = Counter()

        for det in detections:

            jersey = det.get("jersey_number")

            if jersey is not None:
                jerseys[jersey] += 1

        if TARGET_JERSEY not in jerseys:
            continue

        first = detections[0]
        last = detections[-1]

        tracks.append(

            TrackInfo(

                track_id=track_id,

                detections=detections,

                first_frame=first["frame_number"],

                last_frame=last["frame_number"],

                first_center=tuple(first["center"]),

                last_center=tuple(last["center"]),

                first_bbox=first["bbox"],

                last_bbox=last["bbox"],

                jersey_counter=jerseys,

            )

        )

    tracks.sort(
        key=lambda t: t.first_frame
    )

    return tracks


# ==========================================================
# MAIN
# ==========================================================

def main():

    print("=" * 60)
    print("PLAYERMIND TRACK RESOLVER V1")
    print("=" * 60)

    if not INPUT_FILE.exists():

        raise FileNotFoundError(INPUT_FILE)

    data = load_json(INPUT_FILE)

    tracks = build_tracks(data)

    print()

    print(
        f"Tracks candidatos encontrados : {len(tracks)}"
    )

    print()

    for t in tracks:

        print(
            f"Track {t.track_id:>4}"
            f"   Frames {t.first_frame} - {t.last_frame}"
            f"   Det={len(t.detections):>3}"
            f"   OCR30={t.jersey_counter[TARGET_JERSEY]}"
        )


    print_scores(tracks)

# Parte 2

# ==========================================================
# SCORE FUNCTIONS (V2)
# ==========================================================

def minimum_distance(track1: TrackInfo, track2: TrackInfo):

    best = 999999.0

    # Últimas detecciones del primer track
    detections1 = track1.detections[-TRANSITION_WINDOW:]

    # Primeras detecciones del segundo track
    detections2 = track2.detections[:TRANSITION_WINDOW]

    for d1 in detections1:

        c1 = tuple(d1["center"])

        for d2 in detections2:

            c2 = tuple(d2["center"])

            d = distance(c1, c2)

            if d < best:
                best = d

    return best


def minimum_frame_gap(track1: TrackInfo, track2: TrackInfo):

    best = 999999

    detections1 = track1.detections[-TRANSITION_WINDOW:]
    detections2 = track2.detections[:TRANSITION_WINDOW]

    for d1 in detections1:

        f1 = d1["frame_number"]

        for d2 in detections2:

            f2 = d2["frame_number"]

            gap = abs(f2 - f1)

            if gap < best:
                best = gap

    return best

def tracks_overlap(track1: TrackInfo, track2: TrackInfo):

    return not (

        track1.last_frame < track2.first_frame

        or

        track2.last_frame < track1.first_frame

    )


def time_score(track1: TrackInfo, track2: TrackInfo):

    gap = minimum_frame_gap(track1, track2)

    score = 1.0 - (gap / 600)

    return max(0.0, min(score, 1.0))


def distance_score(track1: TrackInfo, track2: TrackInfo):

    d = minimum_distance(track1, track2)

    score = 1.0 - (d / 300)

    return max(0.0, min(score, 1.0))


def bbox_score(track1: TrackInfo, track2: TrackInfo):

    best = 999999

    detections1 = track1.detections[-TRANSITION_WINDOW:]
    detections2 = track2.detections[:TRANSITION_WINDOW]

    for d1 in detections1:

        h1 = d1["bbox"][3]

        for d2 in detections2:

            h2 = d2["bbox"][3]

            diff = abs(h1 - h2)

            if diff < best:
                best = diff

    score = 1.0 - (best / 150)

    return max(0.0, min(score, 1.0))


def ocr_score(track1: TrackInfo, track2: TrackInfo):

    s1 = track1.jersey_counter[TARGET_JERSEY]

    s2 = track2.jersey_counter[TARGET_JERSEY]

    if s1 == 0 or s2 == 0:
        return 0.0

    return 1.0


def calculate_score(track1: TrackInfo, track2: TrackInfo):

    # --------------------------------------------------
    # Regla nueva:
    # si viven al mismo tiempo NO pueden ser continuidad
    # --------------------------------------------------

    if tracks_overlap(track1, track2):

        return None

    t = time_score(track1, track2)

    d = distance_score(track1, track2)

    b = bbox_score(track1, track2)

    o = ocr_score(track1, track2)

    total = (

        t * 0.30 +

        d * 0.35 +

        b * 0.20 +

        o * 0.15

    )

    return {

        "time": t,

        "distance": d,

        "bbox": b,

        "ocr": o,

        "total": total,

    }


# ==========================================================
# REPORT
# ==========================================================

def print_scores(tracks):

    print()

    print("=" * 60)
    print("TRACK COMPATIBILITY")
    print("=" * 60)

    report_lines = []

    for current in tracks:

        print()

        print("=" * 60)
        print(f"TRACK {current.track_id}")
        print("=" * 60)

        ranking = []

        for other in tracks:

            if current.track_id == other.track_id:
                continue

            score = calculate_score(
                current,
                other,
            )

            if score is None:
                continue

            ranking.append(
                (
                    score["total"],
                    other.track_id,
                    score,
                )
            )

        ranking.sort(
            reverse=True,
        )

        for total, track_id, score in ranking:

            line = (
                f"{track_id:>4}"
                f"  TOTAL={score['total']:.3f}"
                f"  Time={score['time']:.2f}"
                f"  Dist={score['distance']:.2f}"
                f"  Box={score['bbox']:.2f}"
                f"  OCR={score['ocr']:.2f}"
            )

            print(line)

            report_lines.append(
                f"Track {current.track_id} -> {line}"
            )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
    ) as f:

        for line in report_lines:

            f.write(line + "\n")

    print()

    print("=" * 60)
    print("Reporte generado")
    print(OUTPUT_FILE)
    print("=" * 60)

if __name__ == "__main__":
    main()