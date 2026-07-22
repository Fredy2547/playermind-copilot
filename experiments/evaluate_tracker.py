from pathlib import Path
import sys
import time
import cv2

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.vision.config import *
from app.vision.detector import PlayerDetector
from app.vision.tracker import PlayerTracker
from app.vision.player_filter import PlayerFilter
from app.vision.evaluator import TrackerEvaluator


print("=" * 60)
print("PLAYERMIND TRACKER EVALUATION")
print("=" * 60)

detector = PlayerDetector()
tracker = PlayerTracker()
player_filter = PlayerFilter()
evaluator = TrackerEvaluator()

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise RuntimeError("No fue posible abrir el video.")

fps = cap.get(cv2.CAP_PROP_FPS)

cap.set(
    cv2.CAP_PROP_POS_FRAMES,
    int(fps * 60 * START_MINUTE)
)

total_start = time.perf_counter()

while evaluator.frames < MAX_FRAMES:

    success, frame = cap.read()

    if not success:
        break

    # -----------------------------
    # YOLO
    # -----------------------------

    evaluator.start_timer()

    detections = detector.detect(frame)

    evaluator.stop_yolo()

    # -----------------------------
    # Player Filter
    # -----------------------------

    evaluator.start_timer()

    detections = player_filter.filter(detections)

    evaluator.stop_filter()

    # -----------------------------
    # ByteTrack
    # -----------------------------

    evaluator.start_timer()

    detections = tracker.update(detections)

    evaluator.stop_tracker()

    # -----------------------------
    # Métricas
    # -----------------------------

    evaluator.update(detections)

cap.release()

total_time = time.perf_counter() - total_start

evaluator.print_report(total_time)