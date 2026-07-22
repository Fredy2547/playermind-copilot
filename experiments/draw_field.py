from pathlib import Path
import json
import cv2

PROJECT_ROOT = Path(__file__).resolve().parent.parent

VIDEO_PATH = (
    PROJECT_ROOT
    / "videos"
    / "Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
)

CONFIG_FILE = (
    PROJECT_ROOT
    / "config"
    / "field_polygon.json"
)

points = []


def mouse(event, x, y, flags, param):

    global frame

    if event == cv2.EVENT_LBUTTONDOWN:

        points.append([x, y])

        cv2.circle(frame, (x, y), 5, (0, 0, 255), -1)

        if len(points) > 1:
            cv2.line(
                frame,
                tuple(points[-2]),
                tuple(points[-1]),
                (0, 255, 0),
                2,
            )

        cv2.imshow("Field", frame)


cap = cv2.VideoCapture(str(VIDEO_PATH))

fps = cap.get(cv2.CAP_PROP_FPS)

frame_number = int(fps * 60 * 5)

cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

ret, frame = cap.read()

if not ret:
    raise Exception("No fue posible leer el frame.")

cv2.imshow("Field", frame)

cv2.setMouseCallback("Field", mouse)

print()
print("Seleccione los vértices del campo.")
print("ENTER = guardar")
print("ESC = cancelar")

while True:

    key = cv2.waitKey(1)

    if key == 13:

        if len(points) >= 3:

            if len(points) > 2:
                cv2.line(
                    frame,
                    tuple(points[-1]),
                    tuple(points[0]),
                    (0, 255, 0),
                    2,
                )

            CONFIG_FILE.parent.mkdir(exist_ok=True)

            with open(CONFIG_FILE, "w") as f:
                json.dump(
                    {
                        "polygon": points
                    },
                    f,
                    indent=4,
                )

            print("Polígono guardado.")
            break

    elif key == 27:
        break

cv2.destroyAllWindows()