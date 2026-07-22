from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

VIDEO_PATH = (
    PROJECT_ROOT
    / "videos"
    / "Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
)

MODEL_PATH = PROJECT_ROOT / "yolo11n.pt"

OUTPUT_VIDEO = (
    PROJECT_ROOT
    / "workspace"
    / "tracking.mp4"
)

PERSON_CLASS = 0

MAX_FRAMES = 900

START_MINUTE = 5

YOLO_IMAGE_SIZE = 960