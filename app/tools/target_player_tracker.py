from __future__ import annotations

import json
from pathlib import Path

import cv2


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_target_player():
    json_path = PROJECT_ROOT / "output" / "target_player.json"

    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def main():

    data = load_target_player()

    video_path = Path(data["video"]["path"])

    detections = data["player_detections"]

    start_second = detections[0]["timestamp_seconds"]
    end_second = detections[-1]["timestamp_seconds"]

    print("=" * 60)
    print("TARGET PLAYER TRACKER")
    print("=" * 60)

    print(f"Video      : {video_path}")
    print(f"Inicio     : {start_second:.2f}s")
    print(f"Fin        : {end_second:.2f}s")

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError(f"No fue posible abrir el video: {video_path}")

    fps = cap.get(cv2.CAP_PROP_FPS)

    start_frame = int(start_second * fps)
    end_frame = int(end_second * fps)

    print(f"FPS        : {fps:.2f}")
    print(f"Frame ini  : {start_frame}")
    print(f"Frame fin  : {end_frame}")

    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

    current = start_frame

    while current <= end_frame:

        ok, frame = cap.read()

        if not ok:
            break

        if current % 300 == 0:
            second = current / fps
            print(f"Frame {current}  ({second:.2f}s)")

        current += 1

    cap.release()

    print()
    print("Segmento recorrido correctamente.")
    print(f"Frames recorridos: {current - start_frame:,}")


if __name__ == "__main__":
    main()