"""
PlayerMind - Timeline Player #30

Genera una línea de tiempo únicamente de los tracks que
alguna vez fueron reconocidos como el dorsal objetivo.

Uso:

python -m app.tools.timeline_player30
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

INPUT_FILE = Path("output/vision_output.json")
OUTPUT_FILE = Path("output/player30_timeline.png")

TARGET_JERSEY = 30


def load_json(path: Path):

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    data = load_json(INPUT_FILE)

    detections = data["detections"]

    # ---------------------------------------------------------
    # Agrupar por Track
    # ---------------------------------------------------------

    grouped = {}

    for det in detections:

        track = det.get("track_id")

        if track is None:
            continue

        grouped.setdefault(track, []).append(det)

    # ---------------------------------------------------------
    # Buscar únicamente los tracks donde apareció el dorsal 30
    # ---------------------------------------------------------

    tracks = []

    for track_id, items in grouped.items():

        items = sorted(
            items,
            key=lambda x: x["frame_number"]
        )

        jerseys = Counter()

        for d in items:

            if d["jersey_number"] is not None:
                jerseys[d["jersey_number"]] += 1

        if TARGET_JERSEY not in jerseys:
            continue

        first = items[0]["frame_number"]
        last = items[-1]["frame_number"]

        tracks.append({

            "track": track_id,

            "first": first,

            "last": last,

            "detections": len(items),

            "ocr30": jerseys[TARGET_JERSEY],

            "ocr": jerseys,

        })

    tracks.sort(
        key=lambda t: t["first"]
    )

    # ---------------------------------------------------------
    # Crear gráfica
    # ---------------------------------------------------------

    fig, ax = plt.subplots(
        figsize=(18, max(5, len(tracks) * 0.8))
    )

    y = 0

    for t in tracks:

        ax.hlines(

            y=y,

            xmin=t["first"],

            xmax=t["last"],

            linewidth=8,

            color="red",

        )

        # Track a la izquierda

        ax.text(

            t["first"] - 40,

            y,

            f"Track {t['track']}",

            ha="right",

            va="center",

            fontsize=10,

            fontweight="bold",

        )

        # Información a la derecha

        ax.text(

            t["last"] + 20,

            y,

            f"Det={t['detections']}  OCR30={t['ocr30']}",

            va="center",

            fontsize=9,

            color="darkred",

        )

        # Si OCR leyó otros dorsales también los mostramos

        others = []

        for jersey, qty in t["ocr"].items():

            if jersey != TARGET_JERSEY:

                others.append(f"{jersey}({qty})")

        if others:

            ax.text(

                t["last"] + 20,

                y - 0.25,

                "Otros OCR: " + ", ".join(others),

                fontsize=8,

                color="blue",

            )

        y += 1

    ax.set_title(

        f"PlayerMind - Timeline del Jugador #{TARGET_JERSEY}",

        fontsize=16,

    )

    ax.set_xlabel("Video Frame")

    ax.set_ylabel("Tracks candidatos")

    ax.grid(
        alpha=0.3
    )

    ax.set_ylim(-1, len(tracks))

    plt.tight_layout()

    OUTPUT_FILE.parent.mkdir(
        exist_ok=True
    )

    plt.savefig(
        OUTPUT_FILE,
        dpi=250,
    )

    plt.close()

    print("=" * 70)
    print(f"PLAYER #{TARGET_JERSEY} TIMELINE")
    print("=" * 70)
    print(f"Tracks encontrados : {len(tracks)}")
    print(f"Salida             : {OUTPUT_FILE}")
    print("=" * 70)


if __name__ == "__main__":
    main()