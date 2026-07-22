from pathlib import Path
import cv2

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VIDEO = PROJECT_ROOT / "videos" / "Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"

cap = cv2.VideoCapture(str(VIDEO))

if not cap.isOpened():
    print("No se pudo abrir el video")
    exit()

print("=" * 40)
print("Información del video")
print("=" * 40)

print("Ancho :", cap.get(cv2.CAP_PROP_FRAME_WIDTH))
print("Alto  :", cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
print("FPS   :", cap.get(cv2.CAP_PROP_FPS))
print("Frames:", cap.get(cv2.CAP_PROP_FRAME_COUNT))

cap.release()