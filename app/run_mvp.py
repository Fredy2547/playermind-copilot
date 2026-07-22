"""
PlayerMind MVP

Primer pipeline funcional:

Video
    ↓
FrameExtractor
    ↓
PlayerDetector (YOLO)
    ↓
JerseyReader (EasyOCR)
"""

from pathlib import Path

from app.models.analysis_plan import AnalysisPlan
from app.services.video_inspector import VideoInspector
from app.services.frame_extractor import FrameExtractor
from app.vision.player_detector import PlayerDetector
from app.vision.jersey_reader import JerseyReader


# -------------------------------------------------------------------
# CONFIGURACIÓN
# -------------------------------------------------------------------

VIDEO = Path("videos/Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4")

FRAME_INTERVAL = 5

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
        raise FileNotFoundError(f"No existe el video: {VIDEO}")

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
    # Inspección
    # ---------------------------------------------------------

    inspector = VideoInspector()

    metadata = inspector.inspect(str(VIDEO))

    print(metadata)

    # ---------------------------------------------------------
    # Plan
    # ---------------------------------------------------------

    plan = AnalysisPlan(
        analysis_type="summary",
        frame_interval_seconds=FRAME_INTERVAL,
        max_frames=999999,
        ai_model="YOLO11 + EasyOCR",
        estimated_time_minutes=0,
        estimated_cost_usd=0,
        workspace=workspace,
        frames_folder=frames_folder,
    )

    print(plan)

    # ---------------------------------------------------------
    # Extraer Frames
    # ---------------------------------------------------------

    extractor = FrameExtractor()

    frame_collection = extractor.extract(
        VIDEO,
        plan,
    )

    print(frame_collection)

    # ---------------------------------------------------------
    # Detectores
    # ---------------------------------------------------------

    detector = PlayerDetector(
        model_path=YOLO_MODEL,
    )

    reader = JerseyReader()

    # ---------------------------------------------------------
    # Estadísticas
    # ---------------------------------------------------------

    total_players = 0
    total_numbers = 0

    print()
    print("=" * 60)
    print("ANALIZANDO FRAMES")
    print("=" * 60)

    # ---------------------------------------------------------
    # Procesamiento
    # ---------------------------------------------------------

    for index, frame_path in enumerate(frame_collection.files, start=1):

        timestamp = (index - 1) * FRAME_INTERVAL

        print(
            f"\n[{index}/{frame_collection.total_frames}] "
            f"{frame_path.name}"
        )

        try:

            detections = detector.detect(
                frame_path=frame_path,
                frame_number=index,
                timestamp_seconds=timestamp,
                crops_folder=crops_folder,
            )

            detections = reader.read_all(detections)

            print(f"Jugadores detectados: {len(detections)}")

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
    # Resumen
    # ---------------------------------------------------------

    print()
    print("=" * 60)
    print("RESUMEN")
    print("=" * 60)

    print(f"Frames procesados : {frame_collection.total_frames}")
    print(f"Jugadores         : {total_players}")
    print(f"Dorsales leídos   : {total_numbers}")

    print("=" * 60)


if __name__ == "__main__":
    main()