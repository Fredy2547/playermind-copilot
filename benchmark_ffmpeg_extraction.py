"""
PlayerMind - FFmpeg Extraction Benchmark

Benchmark C

Compara la velocidad de extracción de frames usando FFmpeg.

Prueba:

    Video
      ↓
    FFmpeg
      ↓
    1 frame / segundo
      ↓
    15:00 → 16:00
      ↓
    JPG

No modifica:

    vision_output.json
    target_player.json
    player30_timeline.json

Objetivo:

Comparar contra el FrameExtractor actual,
que tardó aproximadamente 70.94 segundos
para extraer 61 frames.
"""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path


# ============================================================
# CONFIGURACIÓN
# ============================================================

VIDEO = Path(
    "videos/Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
)

START_SECOND = 15 * 60

DURATION_SECONDS = 60

FRAME_INTERVAL = 1.0

WORKSPACE = Path(
    "output/benchmark_ffmpeg"
)

FRAMES_FOLDER = (
    WORKSPACE / "frames"
)


# ============================================================
# UTILIDADES
# ============================================================


def format_seconds(
    seconds: float,
) -> str:

    minutes = int(
        seconds // 60
    )

    remaining = (
        seconds % 60
    )

    return (
        f"{minutes:02d}:"
        f"{remaining:05.2f}"
    )


def find_ffmpeg() -> str | None:

    ffmpeg = shutil.which(
        "ffmpeg"
    )

    return ffmpeg


# ============================================================
# MAIN
# ============================================================


def main():

    print()
    print("=" * 70)
    print(
        "PLAYERMIND - FFMPEG EXTRACTION BENCHMARK"
    )
    print("=" * 70)

    print(
        f"Video.............. {VIDEO}"
    )

    print(
        f"Inicio............. "
        f"{format_seconds(START_SECOND)}"
    )

    print(
        f"Duración........... "
        f"{DURATION_SECONDS} segundos"
    )

    print(
        f"Intervalo.......... "
        f"{FRAME_INTERVAL} segundo"
    )

    # ========================================================
    # VALIDACIONES
    # ========================================================

    if not VIDEO.exists():

        raise FileNotFoundError(
            f"No existe el video:\n{VIDEO}"
        )

    ffmpeg = find_ffmpeg()

    if ffmpeg is None:

        raise RuntimeError(
            "No se encontró FFmpeg en PATH."
        )

    print(
        f"FFmpeg............. {ffmpeg}"
    )

    # ========================================================
    # PREPARAR CARPETA
    # ========================================================

    if FRAMES_FOLDER.exists():

        for file in FRAMES_FOLDER.glob(
            "*.jpg"
        ):

            file.unlink()

    FRAMES_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    # ========================================================
    # TIEMPO INICIAL
    # ========================================================

    start_time = time.perf_counter()

    # ========================================================
    # FFmpeg
    # ========================================================
    #
    # -ss
    #     Posiciona FFmpeg en el minuto 15.
    #
    # -t
    #     Procesa solamente 60 segundos.
    #
    # fps=1
    #     Produce 1 frame por segundo.
    #
    # ========================================================

    output_pattern = (
        FRAMES_FOLDER
        / "frame_%06d.jpg"
    )

    command = [

        ffmpeg,

        "-hide_banner",

        "-loglevel",
        "error",

        "-ss",
        str(START_SECOND),

        "-i",
        str(VIDEO),

        "-t",
        str(DURATION_SECONDS),

        "-vf",
        "fps=1",

        "-q:v",
        "2",

        "-y",

        str(output_pattern),
    ]

    print()
    print(
        "Ejecutando FFmpeg..."
    )

    print()

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
    )

    elapsed = (
        time.perf_counter()
        - start_time
    )

    # ========================================================
    # ERROR
    # ========================================================

    if result.returncode != 0:

        print()
        print(
            "ERROR FFmpeg"
        )

        print(
            result.stderr
        )

        raise RuntimeError(
            "FFmpeg no pudo extraer los frames."
        )

    # ========================================================
    # RESULTADOS
    # ========================================================

    frames = sorted(
        FRAMES_FOLDER.glob(
            "*.jpg"
        )
    )

    print()
    print("=" * 70)
    print(
        "RESULTADO DEL BENCHMARK"
    )
    print("=" * 70)

    print(
        f"Segmento............. "
        f"{format_seconds(START_SECOND)} "
        f"→ "
        f"{format_seconds(START_SECOND + DURATION_SECONDS)}"
    )

    print(
        f"Duración video....... "
        f"{DURATION_SECONDS} segundos"
    )

    print(
        f"Frames generados..... "
        f"{len(frames)}"
    )

    print(
        f"Tiempo FFmpeg........ "
        f"{elapsed:.2f} s"
    )

    if DURATION_SECONDS > 0:

        realtime_factor = (
            elapsed
            / DURATION_SECONDS
        )

        print(
            f"Tiempo / segundo..... "
            f"{realtime_factor:.4f} s"
        )

    # ========================================================
    # COMPARACIÓN
    # ========================================================

    OLD_TIME = 70.94

    print()
    print(
        "COMPARACIÓN"
    )

    print(
        "--------------------------------"
    )

    print(
        f"Extractor actual..... "
        f"{OLD_TIME:.2f} s"
    )

    print(
        f"FFmpeg............... "
        f"{elapsed:.2f} s"
    )

    if elapsed > 0:

        speedup = (
            OLD_TIME
            / elapsed
        )

        print(
            f"Mejora............... "
            f"{speedup:.2f}x"
        )

    # ========================================================
    # PROYECCIÓN
    # ========================================================

    projected_90_minutes = (
        elapsed
        * (
            (90 * 60)
            / DURATION_SECONDS
        )
    )

    print()
    print(
        "PROYECCIÓN PARA 90 MINUTOS"
    )

    print(
        "--------------------------------"
    )

    print(
        f"Tiempo estimado....... "
        f"{projected_90_minutes / 60:.1f} minutos"
    )

    print(
        f"Equivalente........... "
        f"{projected_90_minutes / 3600:.2f} horas"
    )

    # ========================================================
    # ARCHIVOS
    # ========================================================

    print()
    print(
        f"Frames guardados en.. "
        f"{FRAMES_FOLDER}"
    )

    print()
    print("=" * 70)
    print(
        "BENCHMARK TERMINADO"
    )
    print("=" * 70)


if __name__ == "__main__":

    main()