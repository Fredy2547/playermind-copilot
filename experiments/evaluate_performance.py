
# evaluate_performance.py
from pathlib import Path
import cv2, time
from ultralytics import YOLO

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VIDEO_PATH = PROJECT_ROOT/"videos"/"Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
MODEL_PATH = PROJECT_ROOT/"yolo11n.pt"

FRAME_STRIDE = 3
MAX_VIDEO_FRAMES = 900
START_MINUTE = 5

model = YOLO(str(MODEL_PATH))
cap = cv2.VideoCapture(str(VIDEO_PATH))
fps = cap.get(cv2.CAP_PROP_FPS)
cap.set(cv2.CAP_PROP_POS_FRAMES, int(fps*60*START_MINUTE))

video_frames = 0
yolo_calls = 0
yolo_time = 0.0
start = time.perf_counter()

while video_frames < MAX_VIDEO_FRAMES:
    ok, frame = cap.read()
    if not ok:
        break
    video_frames += 1

    if (video_frames - 1) % FRAME_STRIDE != 0:
        continue

    t = time.perf_counter()
    _ = model(frame, imgsz=960, verbose=False)[0]
    yolo_time += time.perf_counter() - t
    yolo_calls += 1

cap.release()
total = time.perf_counter() - start

print(f"Frames leídos: {video_frames}")
print(f"Inferencias YOLO: {yolo_calls}")
print(f"Tiempo total: {total:.2f}s")
print(f"Tiempo YOLO: {yolo_time:.2f}s")
