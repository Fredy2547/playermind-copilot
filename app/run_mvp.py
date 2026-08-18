"""
PlayerMind MVP

Pipeline actual

Video
    ↓
FrameExtractor
    ↓
PlayerDetector (YOLO)
    ↓
JerseyReader (EasyOCR)
    ↓
DetectionWriter
    ↓
vision_output.json
"""

from pathlib import Path

from app.models.analysis_plan import AnalysisPlan
from app.services.video_inspector import VideoInspector
from app.services.frame_extractor import FrameExtractor
from app.vision.player_detector import PlayerDetector
from app.vision.jersey_reader import JerseyReader
from app.vision.detection_writer import DetectionWriter


# -------------------------------------------------------------------
# CONFIGURACIÓN
# -------------------------------------------------------------------

VIDEO = Path("videos/Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4")

# Analizar únicamente del minuto 15 al 17
START_SECOND = 15 * 60
END_SECOND = 30 * 60

# Un frame cada 1 segundos
FRAME_INTERVAL = 1.0

YOLO_MODEL = "yolo11m.pt"


# -------------------------------------------------------------------
# MAIN
# -------------------------------------------------------------------

def main():

    print()
    print("=" * 60)
    print("PLAYERMIND MVP")
    print("=" * 60)

    if not VIDEO.exists():
        raise FileNotFoundError(f"No existe el video:\n{VIDEO}")

    # ---------------------------------------------------------
    # Workspace
    # ---------------------------------------------------------

    workspace = Path("output")
    workspace.mkdir(exist_ok=True)

    frames_folder = workspace / "frames"
    frames_folder.mkdir(parents=True, exist_ok=True)

    crops_folder = workspace / "crops"
    crops_folder.mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------
    # Inspección del video
    # ---------------------------------------------------------

    inspector = VideoInspector()

    metadata = inspector.inspect(str(VIDEO))

    print(metadata)

    # ---------------------------------------------------------
    # Plan de análisis
    # ---------------------------------------------------------

    plan = AnalysisPlan(
        analysis_type="summary",
        frame_interval_seconds=FRAME_INTERVAL,
        start_second=START_SECOND,
        end_second=END_SECOND,
        max_frames=999999,
        ai_model="YOLO11 + EasyOCR",
        estimated_time_minutes=0,
        estimated_cost_usd=0,
        workspace=workspace,
        frames_folder=frames_folder,
    )

    print(plan)

    # ---------------------------------------------------------
    # Extraer frames
    # ---------------------------------------------------------

    extractor = FrameExtractor()

    frame_collection = extractor.extract(
        VIDEO,
        plan,
    )

    print(frame_collection)

    # ---------------------------------------------------------
    # Vision Engine
    # ---------------------------------------------------------

    detector = PlayerDetector(
        model_path=YOLO_MODEL,
    )

    reader = JerseyReader()

    detection_writer = DetectionWriter()

    # ---------------------------------------------------------
    # Estadísticas
    # ---------------------------------------------------------

    total_players = 0
    total_numbers = 0

    all_detections = []

    print()
    print("=" * 60)
    print("ANALIZANDO FRAMES")
    print("=" * 60)

    # ---------------------------------------------------------
    # Procesamiento
    # ---------------------------------------------------------

    for index, frame in enumerate(
        frame_collection.frames,
        start=1,
    ):

        print(
            f"\n[{index}/{frame_collection.total_frames}] "
            f"{frame.file_path.name}"
        )

        print(
            f"Video Frame : {frame.video_frame}    "
            f"Tiempo : {frame.timestamp_seconds:.2f}s"
        )

        try:

            detections = detector.detect(
                frame_path=frame.file_path,
                frame_number=frame.video_frame,
                timestamp_seconds=frame.timestamp_seconds,
                crops_folder=crops_folder,
            )

            detections = reader.read_all(detections)

            all_detections.extend(detections)

            print(
                f"Jugadores detectados: {len(detections)}"
            )

            total_players += len(detections)

            for detection in detections:

                if detection.jersey_number is None:
                    continue

                total_numbers += 1

                print(
                    f"   Camiseta #{detection.jersey_number}"
                    f"   OCR={detection.jersey_confidence:.2f}"
                )

        except Exception as ex:

            print(f"ERROR: {ex}")

    # ---------------------------------------------------------
    # Guardar Vision Output
    # ---------------------------------------------------------

    output_file = workspace / "vision_output.json"

    detection_writer.write(
        output_file=output_file,
        video_path=VIDEO,
        metadata=metadata,
        detections=all_detections,
    )

    # ---------------------------------------------------------
    # Resumen
    # ---------------------------------------------------------

    print()
    print("=" * 60)
    print("RESUMEN")
    print("=" * 60)

    print(f"Frames procesados : {frame_collection.total_frames}")
    print(f"Jugadores         : {total_players}")
    print(f"Dorsales leídos   : {total_numbers}")

    print()
    print(f"Vision Output : {output_file}")

    print("=" * 60)


if __name__ == "__main__":
    main()