from pathlib import Path
import json
import cv2
from ultralytics import YOLO

# ==========================================
# Configuración
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VIDEO_PATH = (
    PROJECT_ROOT
    / "videos"
    / "Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
)

OUTPUT_JSON = PROJECT_ROOT / "workspace" / "detections.json"

MODEL = YOLO("yolo11n.pt")

# Clases COCO
PERSON = 0
SPORTS_BALL = 32

# ==========================================
# Abrir video
# ==========================================

cap = cv2.VideoCapture(str(VIDEO_PATH))

if not cap.isOpened():
    raise Exception("No fue posible abrir el video.")

fps = cap.get(cv2.CAP_PROP_FPS)

print(f"FPS: {fps}")

# Ir al minuto 5
frame_number = int(fps * 60 * 5)
cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

results_json = []

MAX_FRAMES = 100

print(f"\nAnalizando {MAX_FRAMES} frames...\n")

# ==========================================
# Procesamiento
# ==========================================

for i in range(MAX_FRAMES):

    ret, frame = cap.read()

    if not ret:
        break

    current_frame = frame_number + i

    results = MODEL(
        frame,
        imgsz=960,
        verbose=False
    )

    frame_result = {
        "frame": current_frame,
        "timestamp": round(current_frame / fps, 3),
        "detections": []
    }

    boxes = results[0].boxes

    detection_id = 1

    for box in boxes:

        cls = int(box.cls.item())

        # Solo nos interesan jugadores y balón
        if cls not in [PERSON, SPORTS_BALL]:
            continue

        x1, y1, x2, y2 = box.xyxy[0].tolist()

        center_x = round((x1 + x2) / 2, 1)
        center_y = round((y1 + y2) / 2, 1)

        frame_result["detections"].append({

            "detection_id": detection_id,

            "class_id": cls,

            "class_name": MODEL.names[cls],

            "confidence": round(float(box.conf.item()), 3),

            "bbox": [
                round(x1, 1),
                round(y1, 1),
                round(x2, 1),
                round(y2, 1)
            ],

            "center": [
                center_x,
                center_y
            ]

        })

        detection_id += 1

    results_json.append(frame_result)

cap.release()

OUTPUT_JSON.parent.mkdir(exist_ok=True)

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(results_json, f, indent=4)

print("\n====================================")
print("Proceso terminado correctamente")
print("====================================")
print(f"Frames procesados : {len(results_json)}")
print(f"Archivo generado  : {OUTPUT_JSON}")