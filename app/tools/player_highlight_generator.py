
"""
PlayerMind - Player Highlight Generator (v2)

Genera un highlight únicamente del segmento analizado, evitando
recorrer el video completo.

Uso:
    python -m app.tools.player_highlight_generator
"""

from __future__ import annotations

import json
from pathlib import Path

import cv2
from matplotlib.pylab import det

from app.vision.video_overlay_renderer import VideoOverlayRenderer

TARGET_PLAYER_FILE = Path("output/target_player.json")
OUTPUT_VIDEO = Path("output/player_highlight.mp4")


def load_target():
    with TARGET_PLAYER_FILE.open("r", encoding="utf-8") as f:
        return json.load(f)


def main():

    if not TARGET_PLAYER_FILE.exists():
        raise FileNotFoundError(TARGET_PLAYER_FILE)

    data = load_target()

    video_path = Path(data["video"]["path"])

    if not video_path.exists():
        raise FileNotFoundError(video_path)

    detections = sorted(
        data["player_detections"],
        key=lambda d: d["timestamp_seconds"]
    )

    if not detections:
        raise RuntimeError("No existen detecciones del jugador.")

    fps = float(data["video"]["fps"])

    first_second = detections[0]["timestamp_seconds"]
    last_second = detections[-1]["timestamp_seconds"]

    # margen antes y después del segmento analizado
    start_second = max(0.0, first_second - 2.0)
    end_second = last_second + 2.0

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        raise RuntimeError("No fue posible abrir el video.")

    cap.set(cv2.CAP_PROP_POS_MSEC, start_second * 1000)

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    OUTPUT_VIDEO.parent.mkdir(parents=True, exist_ok=True)

    writer = cv2.VideoWriter(
        str(OUTPUT_VIDEO),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height),
    )

    renderer = VideoOverlayRenderer()

    detection_index = {
    int(d["video_frame"]): d
    for d in detections
}

    current_frame = 1
    next_detection = 0

    while True:

        ok, frame = cap.read()

        if not ok:
            break

        current_time = cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0

        if current_time > end_second:
            break

    
        current_video_frame = int(cap.get(cv2.CAP_PROP_POS_FRAMES))

        det = detection_index.get(current_video_frame)

        print(current_video_frame, det is not None)

        if det is not None:
            renderer.draw(
                frame=frame,
                detection=det,
                jersey_number=data["jersey_number"],
                track_id=data["track_id"],
            )

        writer.write(frame)

    cap.release()
    writer.release()

    print("=" * 60)
    print("PLAYER HIGHLIGHT GENERATOR")
    print("=" * 60)
    print(f"Video origen : {video_path}")
    print(f"Segmento     : {start_second:.1f}s - {end_second:.1f}s")
    print(f"Salida       : {OUTPUT_VIDEO}")
    print("=" * 60)


if __name__ == "__main__":
    main()
