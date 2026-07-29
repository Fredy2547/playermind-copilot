from pathlib import Path
import json
import cv2

from app.vision.player_detector import PlayerDetector


def main():

    print("=" * 50)
    print("PLAYERMIND - PLAYER DETECTOR")
    print("=" * 50)

    frame_path = input(
        "Ruta del frame:\n"
        "(Ej: workspace/partido_01/frames/frame_000001_000.0s.jpg)\n> "
    ).strip()

    frame_path = Path(frame_path)

    if not frame_path.exists():
        print()
        print("ERROR")
        print(f"No existe el archivo:\n{frame_path}")
        return

    image = cv2.imread(str(frame_path))

    if image is None:
        print("No fue posible abrir la imagen.")
        return

    workspace = frame_path.parent.parent

    detections_folder = workspace / "detections"
    crops_folder = detections_folder / "crops"

    detections_folder.mkdir(exist_ok=True)
    crops_folder.mkdir(exist_ok=True)

    detector = PlayerDetector()

    detections = detector.detect_frame(
        image=image,
        frame_number=1,
        timestamp_seconds=0.0,
        crops_folder=crops_folder,
    )

    output_json = detections_folder / "detections.json"

    with open(output_json, "w", encoding="utf8") as f:
        json.dump(
            [d.to_dict() for d in detections],
            f,
            indent=4,
            ensure_ascii=False,
        )

    output_image = image.copy()

    for detection in detections:

        x, y, w, h = detection.bbox

        cv2.rectangle(
            output_image,
            (x, y),
            (x + w, y + h),
            (0, 255, 0),
            2,
        )

        label = f"ID:{detection.track_id}"

        cv2.putText(
            output_image,
            label,
            (x, y - 5),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 0),
            2,
        )

    output_file = detections_folder / "detections.jpg"

    cv2.imwrite(
        str(output_file),
        output_image,
    )

    print()
    print("=" * 50)
    print("RESULTADOS")
    print("=" * 50)
    print(f"Jugadores detectados : {len(detections)}")
    print(f"Imagen              : {output_file}")
    print(f"JSON                : {output_json}")
    print(f"Crops              : {crops_folder}")


if __name__ == "__main__":
    main()