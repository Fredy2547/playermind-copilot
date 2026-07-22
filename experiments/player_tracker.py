from pathlib import Path
import sys
import cv2

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.vision.config import *
from app.vision.detector import PlayerDetector
from app.vision.tracker import PlayerTracker
from app.vision.player_filter import PlayerFilter
from app.vision.renderer import Renderer


print("=" * 60)
print("PLAYERMIND TRACKER")
print("=" * 60)

detector = PlayerDetector()
tracker = PlayerTracker()
player_filter = PlayerFilter()
renderer = Renderer()

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise RuntimeError("No fue posible abrir el video.")

fps = cap.get(cv2.CAP_PROP_FPS)

width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

cap.set(
    cv2.CAP_PROP_POS_FRAMES,
    int(fps * 60 * START_MINUTE)
)

output = cv2.VideoWriter(
    str(OUTPUT_VIDEO),
    cv2.VideoWriter_fourcc(*"mp4v"),
    fps,
    (width, height)
)

frame_number = 0

while frame_number < MAX_FRAMES:

    success, frame = cap.read()

    if not success:
        break

    detections = detector.detect(frame)

    detections = player_filter.filter(detections)

    detections = tracker.update(detections)

    frame = renderer.draw(
        frame,
        detections,
        frame_number
    )

    output.write(frame)

    frame_number += 1

cap.release()
output.release()

print()
print("Video generado correctamente.")
print(OUTPUT_VIDEO)