from pathlib import Path
import cv2
from ultralytics import YOLO

# ==========================
# Configuración
# ==========================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VIDEOS_DIR = PROJECT_ROOT / "videos"

VIDEO_NAME = "Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"

VIDEO_PATH = VIDEOS_DIR / VIDEO_NAME

print("Video:", VIDEO_PATH)
print("Existe:", VIDEO_PATH.exists())

# ==========================
# Abrir video
# ==========================

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    print("No fue posible abrir el video.")
    exit()

fps = cap.get(cv2.CAP_PROP_FPS)

print(f"FPS: {fps}")

# Ir al minuto 5
frame_number = int(fps * 60 * 5)

cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

ret, frame = cap.read()

if not ret:
    print("No fue posible leer el frame.")
    exit()

print("Frame leído correctamente.")

# ==========================
# YOLO
# ==========================

model = YOLO("yolo11n.pt")

results = model(frame)

annotated = results[0].plot()

output = PROJECT_ROOT / "workspace" / "frame_detection.jpg"

output.parent.mkdir(exist_ok=True)

cv2.imwrite(str(output), annotated)

print(f"Imagen guardada en:\n{output}")

cap.release()