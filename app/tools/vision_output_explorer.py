"""
PlayerMind - Vision Output Explorer

Analiza el archivo vision_output.json generado por el Vision Engine
y presenta estadísticas útiles para evaluar la calidad de las detecciones.

Uso:

    python -m app.tools.vision_output_explorer
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


VISION_FILE = Path("output/vision_output.json")


def main():

    if not VISION_FILE.exists():
        print(f"No existe {VISION_FILE}")
        return

    with open(VISION_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    detections = data["detections"]

    total = len(detections)

    ocr_ok = 0
    ocr_fail = 0

    jerseys = Counter()

    widths = []
    heights = []

    confidences = []

    discarded_small = 0

    for d in detections:

        bbox = d["bbox"]

        w = bbox[2]
        h = bbox[3]

        widths.append(w)
        heights.append(h)

        if w < 35 or h < 70:
            discarded_small += 1

        jersey = d.get("jersey_number")

        if jersey is None:
            ocr_fail += 1
        else:
            ocr_ok += 1
            jerseys[jersey] += 1

            conf = d.get("jersey_confidence", 0)

            if conf:
                confidences.append(conf)

    print()
    print("=" * 60)
    print("PLAYERMIND VISION REPORT")
    print("=" * 60)

    print(f"Detecciones................ {total}")
    print(f"OCR exitosos............... {ocr_ok}")
    print(f"OCR fallidos............... {ocr_fail}")

    print()

    print(f"Jugadores pequeños......... {discarded_small}")

    print()

    print("-" * 60)
    print("BOUNDING BOX")
    print("-" * 60)

    print(f"Ancho promedio............. {sum(widths)/len(widths):.1f}px")
    print(f"Alto promedio.............. {sum(heights)/len(heights):.1f}px")

    print(f"Ancho mínimo............... {min(widths)}")
    print(f"Ancho máximo............... {max(widths)}")

    print(f"Alto mínimo................ {min(heights)}")
    print(f"Alto máximo................ {max(heights)}")

    print()

    print("-" * 60)
    print("DORSALES DETECTADOS")
    print("-" * 60)

    if jerseys:

        for number, count in jerseys.most_common():

            print(
                f"#{number:02d} "
                f"{count:4d} veces"
            )

    else:

        print("No se detectó ningún dorsal.")

    print()

    if confidences:

        avg = sum(confidences) / len(confidences)

        print(f"Confianza promedio OCR..... {avg:.2f}")

        print(f"Confianza máxima........... {max(confidences):.2f}")

        print(f"Confianza mínima........... {min(confidences):.2f}")

    print()

    print("=" * 60)


if __name__ == "__main__":
    main()