from pathlib import Path
import shutil

from app.services.video_index import VideoIndex
from app.services.video_inspector import VideoInspector


VIDEOS_FOLDER = Path("videos")


def main():

    print("=" * 80)
    print("MIGRACIÓN DEL VIDEO INDEX")
    print("=" * 80)

    index = VideoIndex()
    inspector = VideoInspector()

    # --------------------------------------------------
    # Cargar índice
    # --------------------------------------------------

    data = index.load()

    if not data:
        print("El index.json está vacío.")
        return

    # --------------------------------------------------
    # Backup
    # --------------------------------------------------

    backup_file = index.index_file.with_suffix(".backup.json")

    shutil.copy(
        index.index_file,
        backup_file
    )

    print(f"Backup creado: {backup_file}")

    actualizados = 0
    errores = 0

    # --------------------------------------------------
    # Recorrer videos
    # --------------------------------------------------

    for video_id, metadata in data.items():

        print("\n" + "-" * 80)
        print(f"Video ID : {video_id}")

        file_name = metadata.get("file_name")

        if not file_name:

            print("No existe file_name.")
            errores += 1
            continue

        video_file = VIDEOS_FOLDER / file_name

        if not video_file.exists():

            print(f"No existe el archivo: {video_file}")
            errores += 1
            continue

        try:

            video_metadata = inspector.inspect(video_file)

            metadata["width"] = video_metadata.width
            metadata["height"] = video_metadata.height
            metadata["fps"] = video_metadata.fps
            metadata["duration_seconds"] = video_metadata.duration_seconds

            metadata["size_mb"] = round(
                video_file.stat().st_size / (1024 * 1024),
                2
            )

            actualizados += 1

            print(f"Archivo     : {file_name}")
            print(f"Resolución  : {metadata['width']} x {metadata['height']}")
            print(f"FPS         : {metadata['fps']}")
            print(f"Duración    : {metadata['duration_seconds']} s")
            print(f"Tamaño      : {metadata['size_mb']} MB")

        except Exception as ex:

            print(f"ERROR: {ex}")
            errores += 1

    # --------------------------------------------------
    # Guardar
    # --------------------------------------------------

    index.save(data)

    print("\n" + "=" * 80)
    print("MIGRACIÓN FINALIZADA")
    print("=" * 80)
    print(f"Videos actualizados : {actualizados}")
    print(f"Errores             : {errores}")
    print("=" * 80)


if __name__ == "__main__":
    main()  