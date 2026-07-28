from pathlib import Path
import cv2

from app.vision.player_detector import PlayerDetector

PROJECT_ROOT = Path(__file__).resolve().parents[2]

VIDEO = PROJECT_ROOT / "videos" / "fortaleza_vs_santafe_1080p.mp4"

TEMP_FOLDER = PROJECT_ROOT / "output" / "temp_frames"
CROPS_FOLDER = PROJECT_ROOT / "output" / "temp_crops"

TEMP_FOLDER.mkdir(parents=True, exist_ok=True)
CROPS_FOLDER.mkdir(parents=True, exist_ok=True)


def main():

    detector = PlayerDetector()

    cap = cv2.VideoCapture(str(VIDEO))

    fps = cap.get(cv2.CAP_PROP_FPS)

    start_second = 900

    start_frame = int(start_second * fps)

    cap.set(cv2.CAP_PROP_POS_FRAMES, start_frame)

    print("=" * 70)
    print("BYTE TRACK PERSISTENCE TEST")
    print("=" * 70)

    for i in range(10):

        ok, frame = cap.read()

        if not ok:
            break

        frame_number = start_frame + i

        timestamp = frame_number / fps

        frame_file = TEMP_FOLDER / f"frame_{frame_number}.jpg"

        cv2.imwrite(str(frame_file), frame)

        detections = detector.detect(
            frame_path=frame_file,
            frame_number=frame_number,
            timestamp_seconds=timestamp,
            crops_folder=CROPS_FOLDER,
        )

        track_ids = sorted(
            [
                d.track_id
                for d in detections
                if d.track_id is not None
            ]
        )

        print(
            f"Frame {frame_number} -> {track_ids}"
        )

    cap.release()


if __name__ == "__main__":
    main()