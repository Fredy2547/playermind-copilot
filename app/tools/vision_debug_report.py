"""
PlayerMind - Vision Debug Report v2

Herramienta de diagnóstico para el MVP.

Uso:

python -m app.tools.vision_debug_report

"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

INPUT_FILE = Path("output/vision_output.json")
CSV_OUTPUT = Path("output/vision_report.csv")

TARGET_JERSEY = 30


def load_json(path: Path):

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def summarize_track(items):

    items = sorted(items, key=lambda x: x["frame_number"])

    jerseys = Counter()

    for d in items:

        if d["jersey_number"] is not None:
            jerseys[d["jersey_number"]] += 1

    return {
        "count": len(items),
        "first": items[0]["frame_number"],
        "last": items[-1]["frame_number"],
        "items": items,
        "jerseys": jerseys,
    }


def print_track_detail(track, info):

    print("=" * 70)
    print(f"TRACK {track}")
    print("=" * 70)

    print(f"Detecciones : {info['count']}")
    print(f"Frames      : {info['first']} - {info['last']}")

    duration = info["last"] - info["first"]

    print(f"Duración    : {duration} frames")

    print()

    print("OCR encontrados")

    if info["jerseys"]:

        for j, c in info["jerseys"].most_common():

            print(f"#{j:>3} -> {c}")

    else:

        print("Sin OCR")

    print()

    frames = [d["frame_number"] for d in info["items"]]

    gaps = []

    for i in range(1, len(frames)):

        jump = frames[i] - frames[i - 1]

        if jump > 15:

            gaps.append((frames[i - 1], frames[i], jump))

    print("Huecos encontrados")

    if not gaps:

        print("Ninguno")

    else:

        for start, end, jump in gaps:

            print(
                f"{start} -> {end}  ({jump} frames)"
            )


def main():

    if not INPUT_FILE.exists():

        raise FileNotFoundError(INPUT_FILE)

    data = load_json(INPUT_FILE)

    detections = data["detections"]

    grouped = {}

    for d in detections:

        track = d.get("track_id")

        if track is None:

            continue

        grouped.setdefault(track, []).append(d)

    print("=" * 70)
    print("PLAYERMIND VISION REPORT V2")
    print("=" * 70)

    print()

    print(f"Detecciones : {len(detections)}")
    print(f"Tracks      : {len(grouped)}")

    print()

    # --------------------------------------------------------

    print("=" * 70)
    print("TOP TRACKS")
    print("=" * 70)

    summaries = {}

    rows = []

    for track, items in grouped.items():

        info = summarize_track(items)

        summaries[track] = info

        best = "-"

        if info["jerseys"]:

            best = info["jerseys"].most_common(1)[0][0]

        rows.append(
            (
                track,
                info["count"],
                info["first"],
                info["last"],
                best,
            )
        )

    rows.sort(key=lambda x: x[1], reverse=True)

    print(
        f"{'Track':>8}"
        f"{'Det':>8}"
        f"{'Inicio':>10}"
        f"{'Fin':>10}"
        f"{'OCR':>8}"
    )

    for r in rows[:30]:

        print(
            f"{r[0]:>8}"
            f"{r[1]:>8}"
            f"{r[2]:>10}"
            f"{r[3]:>10}"
            f"{str(r[4]):>8}"
        )

    print()

    # --------------------------------------------------------

    print("=" * 70)
    print(f"ANÁLISIS CAMISETA #{TARGET_JERSEY}")
    print("=" * 70)

    candidate_tracks = []

    for track, info in summaries.items():

        qty = info["jerseys"][TARGET_JERSEY]

        if qty == 0:

            continue

        candidate_tracks.append(
            (
                track,
                qty,
                info["count"],
                info["first"],
                info["last"],
            )
        )

    if not candidate_tracks:

        print("No se encontró esa camiseta.")

    else:

        candidate_tracks.sort(
            key=lambda x: x[1],
            reverse=True,
        )

        print(
            f"{'Track':>8}"
            f"{'OCR30':>8}"
            f"{'Det':>8}"
            f"{'Inicio':>10}"
            f"{'Fin':>10}"
        )

        for c in candidate_tracks:

            print(
                f"{c[0]:>8}"
                f"{c[1]:>8}"
                f"{c[2]:>8}"
                f"{c[3]:>10}"
                f"{c[4]:>10}"
            )

        print()

        print()

        print("Posible fragmentación")

        if len(candidate_tracks) == 1:

            print("NO")

        else:

            print("SI")

            print()

            print("El mismo dorsal aparece en varios track_id.")

    print()

    # --------------------------------------------------------

    if candidate_tracks:

        best_track = candidate_tracks[0][0]

        print_track_detail(
            best_track,
            summaries[best_track],
        )

    # --------------------------------------------------------

    print()

    print("=" * 70)
    print("EXPORTANDO CSV")
    print("=" * 70)

    CSV_OUTPUT.parent.mkdir(exist_ok=True)

    with CSV_OUTPUT.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as csvfile:

        writer = csv.writer(csvfile)

        writer.writerow(
            [
                "track",
                "frame",
                "timestamp",
                "jersey",
                "ocr_conf",
                "confidence",
                "x",
                "y",
                "w",
                "h",
            ]
        )

        for d in detections:

            x, y, w, h = d["bbox"]

            writer.writerow(
                [
                    d["track_id"],
                    d["frame_number"],
                    d["timestamp_seconds"],
                    d["jersey_number"],
                    d["jersey_confidence"],
                    d["confidence"],
                    x,
                    y,
                    w,
                    h,
                ]
            )

    print(CSV_OUTPUT)

    print()

    print("=" * 70)
    print("FIN")
    print("=" * 70)


if __name__ == "__main__":
    main()