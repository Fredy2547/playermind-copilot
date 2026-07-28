"""
PlayerMind - HeatMap Generator

Genera un mapa de calor simple utilizando los centros
del jugador objetivo.

Uso:

python -m app.tools.heatmap_generator
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np


TARGET_PLAYER = Path("output/target_player.json")
OUTPUT_IMAGE = Path("output/heatmap.png")

# Tamaño aproximado del video 1080p
WIDTH = 1920
HEIGHT = 1080


def main():

    if not TARGET_PLAYER.exists():
        raise FileNotFoundError(TARGET_PLAYER)

    with open(TARGET_PLAYER, "r", encoding="utf-8") as file:
        player = json.load(file)

    centers = player["centers"]

    # Fondo negro
    heatmap = np.zeros((HEIGHT, WIDTH), dtype=np.float32)

    # Dibujar un círculo por cada posición del jugador
    for center in centers:

        x = int(center[0])
        y = int(center[1])

        cv2.circle(
            heatmap,
            (x, y),
            80,
            1,
            -1,
        )

    # Suavizar
    heatmap = cv2.GaussianBlur(
        heatmap,
        (0, 0),
        sigmaX=35,
        sigmaY=35,
    )

    # Normalizar
    heatmap = cv2.normalize(
        heatmap,
        None,
        0,
        255,
        cv2.NORM_MINMAX,
    )

    heatmap = heatmap.astype(np.uint8)

    # Aplicar colores
    heatmap = cv2.applyColorMap(
        heatmap,
        cv2.COLORMAP_JET,
    )

    cv2.imwrite(
        str(OUTPUT_IMAGE),
        heatmap,
    )

    print()
    print("=" * 60)
    print("PLAYERMIND HEATMAP")
    print("=" * 60)

    print(f"Jugador............. #{player['jersey_number']}")
    print(f"Track............... {player['track_id']}")
    print(f"Posiciones.......... {len(centers)}")

    print()
    print(f"HeatMap generado: {OUTPUT_IMAGE}")

    print("=" * 60)


if __name__ == "__main__":
    main()  