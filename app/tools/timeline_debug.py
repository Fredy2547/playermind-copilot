"""
PlayerMind - Track Timeline Debug

Genera una línea de tiempo de todos los tracks y resalta
los que alguna vez fueron identificados como el dorsal buscado.

Uso:

python -m app.tools.timeline_debug
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

INPUT_FILE = Path("output/vision_output.json")
OUTPUT_FILE = Path("output/track_timeline.png")

TARGET_JERSEY = 30


def load_json(path: Path):

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    data = load_json(INPUT_FILE)

    detections = data["detections"]

    grouped = {}

    for det in detections:

        track = det.get("track_id")

        if track is None:
            continue

        grouped.setdefault(track, []).append(det)

    rows = []

    for track, items in grouped.items():

        items = sorted(
            items,
            key=lambda x: x["frame_number"]
        )

        first = items[0]["frame_number"]
        last = items[-1]["frame_number"]

        jerseys = Counter()

        for d in items:

            if d["jersey_number"] is not None:
                jerseys[d["jersey_number"]] += 1

        has_target = TARGET_JERSEY in jerseys

        rows.append({

            "track": track,

            "first": first,

            "last": last,

            "count": len(items),

            "target": has_target,

            "ocr": jerseys,

        })

    rows.sort(
        key=lambda r: r["first"]
    )

    fig_height = max(6, len(rows) * 0.25)

    plt.figure(
        figsize=(18, fig_height)
    )

    ax = plt.gca()

    y = 0

    for row in rows:

        color = "red" if row["target"] else "steelblue"

        ax.hlines(
            y=y,
            xmin=row["first"],
            xmax=row["last"],
            linewidth=5,
            color=color,
        )

        ax.text(

            row["first"] - 40,

            y,

            str(row["track"]),

            fontsize=8,

            verticalalignment="center",

        )

        if row["target"]:

            ax.text(

                row["last"] + 20,

                y,

                "#30",

                fontsize=8,

                color="red",

                fontweight="bold",

            )

        y += 1

    ax.set_title(
        "PlayerMind - Track Timeline"
    )

    ax.set_xlabel(
        "Video Frame"
    )

    ax.set_ylabel(
        "Track ID"
    )

    ax.grid(
        alpha=0.30
    )

    plt.tight_layout()

    OUTPUT_FILE.parent.mkdir(
        exist_ok=True
    )

    plt.savefig(
        OUTPUT_FILE,
        dpi=200,
    )

    plt.close()

    print("=" * 60)
    print("PLAYERMIND TIMELINE")
    print("=" * 60)
    print(f"Tracks      : {len(rows)}")
    print(f"Salida      : {OUTPUT_FILE}")
    print("=" * 60)


if __name__ == "__main__":
    main()