"""
PlayerMind - Vision Benchmark

PRUEBA B

Mide el tiempo necesario para procesar 60 segundos
de partido utilizando:

    Frame Extraction
        ↓
       YOLO
        ↓
      SIN OCR

Objetivo:

Determinar cuánto cuesta realmente el detector
de jugadores sin EasyOCR.

El benchmark NO modifica:

    output/vision_output.json
    output/target_player.json
    output/player30_timeline.json
"""

from __future__ import annotations

import time
from pathlib import Path

from app.services.video_inspector import VideoInspector
from app.services.frame_extractor import FrameExtractor
from app.models.analysis_plan import AnalysisPlan
from app.vision.player_detector import PlayerDetector


# ============================================================
# CONFIGURACIÓN
# ============================================================

VIDEO = Path(
    "videos/Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
)

# ------------------------------------------------------------
# Segmento real del partido
# ------------------------------------------------------------
#
# El video tiene aproximadamente 15 minutos iniciales
# sin contenido de partido.
#
# Por eso analizamos:
#
#       15:00 → 16:00
#
# exactamente 60 segundos reales de partido.
#

START_SECOND = 15 * 60

BENCHMARK_SECONDS = 60

END_SECOND = (
    START_SECOND
    + BENCHMARK_SECONDS
)


# ------------------------------------------------------------
# Frecuencia de análisis
# ------------------------------------------------------------
#
# 1 frame cada segundo
#

FRAME_INTERVAL = 1.0


# ------------------------------------------------------------
# Modelo YOLO
# ------------------------------------------------------------

YOLO_MODEL = "yolo11m.pt"


# ------------------------------------------------------------
# OCR
# ------------------------------------------------------------
#
# PRUEBA B:
#
# OCR completamente desactivado.
#

RUN_OCR = False


# ------------------------------------------------------------
# Workspace
# ------------------------------------------------------------

WORKSPACE = Path(
    "output/benchmark"
)

FRAMES_FOLDER = (
    WORKSPACE / "frames"
)

CROPS_FOLDER = (
    WORKSPACE / "crops"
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


def print_header(
    title: str,
) -> None:

    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


# ============================================================
# MAIN
# ============================================================


def main():

    print_header(
        "PLAYERMIND - VISION BENCHMARK"
    )

    print(
        f"Video.............. {VIDEO}"
    )

    print(
        f"Inicio............. "
        f"{format_seconds(START_SECOND)}"
    )

    print(
        f"Duración........... "
        f"{BENCHMARK_SECONDS} segundos"
    )

    print(
        f"Intervalo.......... "
        f"{FRAME_INTERVAL} segundos"
    )

    print(
        f"YOLO............... "
        f"{YOLO_MODEL}"
    )

    print(
        f"OCR................ "
        f"{'ACTIVADO' if RUN_OCR else 'DESACTIVADO'}"
    )

    # ========================================================
    # VALIDAR VIDEO
    # ========================================================

    if not VIDEO.exists():

        raise FileNotFoundError(
            f"No existe el video:\n{VIDEO}"
        )

    # ========================================================
    # WORKSPACE
    # ========================================================

    WORKSPACE.mkdir(
        parents=True,
        exist_ok=True,
    )

    FRAMES_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    CROPS_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    # ========================================================
    # INSPECCIÓN DEL VIDEO
    # ========================================================

    print_header(
        "INSPECCIÓN DEL VIDEO"
    )

    inspector = VideoInspector()

    metadata = inspector.inspect(
        str(VIDEO)
    )

    print(
        f"FPS................ "
        f"{metadata.fps}"
    )

    print(
        f"Duración video..... "
        f"{format_seconds(metadata.duration_seconds)}"
    )

    # ========================================================
    # PLAN DE ANÁLISIS
    # ========================================================

    plan = AnalysisPlan(

        analysis_type="summary",

        frame_interval_seconds=(
            FRAME_INTERVAL
        ),

        start_second=START_SECOND,

        end_second=END_SECOND,

        max_frames=999999,

        ai_model="benchmark",

        estimated_time_minutes=0,

        estimated_cost_usd=0,

        workspace=WORKSPACE,

        frames_folder=FRAMES_FOLDER,

    )

    # ========================================================
    # TEST 1
    #
    # FRAME EXTRACTION
    # ========================================================

    print_header(
        "TEST 1 - FRAME EXTRACTION"
    )

    extractor = FrameExtractor()

    extraction_start = (
        time.perf_counter()
    )

    frame_collection = (
        extractor.extract(
            VIDEO,
            plan,
        )
    )

    extraction_time = (
        time.perf_counter()
        - extraction_start
    )

    frames = (
        frame_collection.frames
    )

    print()

    print(
        f"Frames generados... "
        f"{len(frames)}"
    )

    print(
        f"Tiempo extracción.. "
        f"{extraction_time:.2f} s"
    )

    # ========================================================
    # INICIALIZAR YOLO
    # ========================================================

    print_header(
        "INICIALIZANDO YOLO"
    )

    detector = PlayerDetector(
        model_path=YOLO_MODEL,
    )

    # ========================================================
    # TEST 2
    #
    # YOLO
    # ========================================================

    print_header(
        "TEST 2 - YOLO"
    )

    yolo_start = (
        time.perf_counter()
    )

    total_detections = 0

    yolo_results = []

    for index, frame in enumerate(
        frames,
        start=1,
    ):

        detections = detector.detect(

            frame_path=frame.file_path,

            frame_number=frame.video_frame,

            timestamp_seconds=(
                frame.timestamp_seconds
            ),

            crops_folder=CROPS_FOLDER,

        )

        total_detections += len(
            detections
        )

        yolo_results.append(
            (
                frame,
                detections,
            )
        )

        if index % 20 == 0:

            print(
                f"[{index}/{len(frames)}]"
            )

    yolo_time = (
        time.perf_counter()
        - yolo_start
    )

    print()

    print(
        f"Frames procesados.... "
        f"{len(frames)}"
    )

    print(
        f"Detecciones........... "
        f"{total_detections}"
    )

    print(
        f"Tiempo YOLO........... "
        f"{yolo_time:.2f} s"
    )

    if len(frames) > 0:

        print(
            f"YOLO por frame........ "
            f"{yolo_time / len(frames):.4f} s"
        )

    # ========================================================
    # TEST 3
    #
    # OCR
    # ========================================================

    ocr_time = 0.0

    total_numbers = 0

    ocr_detections = 0

    if RUN_OCR:

        # ----------------------------------------------------
        # Esta sección NO se ejecutará en la Prueba B.
        # ----------------------------------------------------

        from app.vision.jersey_reader import (
            JerseyReader,
        )

        print_header(
            "TEST 3 - EASYOCR"
        )

        reader = JerseyReader()

        ocr_start = (
            time.perf_counter()
        )

        for index, (
            frame,
            detections,
        ) in enumerate(
            yolo_results,
            start=1,
        ):

            processed = (
                reader.read_all(
                    detections
                )
            )

            ocr_detections += len(
                processed
            )

            for detection in processed:

                if (
                    detection.jersey_number
                    is not None
                ):

                    total_numbers += 1

            if index % 20 == 0:

                print(
                    f"[{index}/{len(frames)}]"
                )

        ocr_time = (
            time.perf_counter()
            - ocr_start
        )

        print()

        print(
            f"Detecciones OCR....... "
            f"{ocr_detections}"
        )

        print(
            f"Dorsales leídos....... "
            f"{total_numbers}"
        )

        print(
            f"Tiempo OCR............. "
            f"{ocr_time:.2f} s"
        )

        if ocr_detections > 0:

            print(
                f"OCR por jugador....... "
                f"{ocr_time / ocr_detections:.4f} s"
            )

    else:

        print_header(
            "TEST 3 - EASYOCR DESACTIVADO"
        )

        print(
            "OCR no se ejecutará "
            "en esta prueba."
        )

    # ========================================================
    # RESULTADO TOTAL
    # ========================================================

    total_pipeline_time = (
        extraction_time
        + yolo_time
        + ocr_time
    )

    print_header(
        "RESULTADO DEL BENCHMARK"
    )

    print(
        f"Video analizado....... "
        f"{BENCHMARK_SECONDS} segundos"
    )

    print(
        f"Frames................ "
        f"{len(frames)}"
    )

    print()

    print(
        f"Extracción............. "
        f"{extraction_time:.2f} s"
    )

    print(
        f"YOLO................... "
        f"{yolo_time:.2f} s"
    )

    print(
        f"OCR.................... "
        f"{ocr_time:.2f} s"
    )

    print(
        f"TOTAL.................. "
        f"{total_pipeline_time:.2f} s"
    )

    # ========================================================
    # PROYECCIÓN 90 MINUTOS
    # ========================================================

    factor_90_minutes = (
        (90 * 60)
        / BENCHMARK_SECONDS
    )

    projected_90_minutes = (
        total_pipeline_time
        * factor_90_minutes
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
    # CONCLUSIÓN DE ESTA PRUEBA
    # ========================================================

    print()

    if RUN_OCR:

        print(
            "Modo benchmark....... "
            "YOLO + OCR"
        )

    else:

        print(
            "Modo benchmark....... "
            "YOLO SIN OCR"
        )

    print()

    print("=" * 70)
    print(
        "BENCHMARK TERMINADO"
    )
    print("=" * 70)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    main()