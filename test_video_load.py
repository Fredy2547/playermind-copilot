from app.services.analysis_planner import AnalysisPlanner
from app.services.video_downloader import VideoDownloader
from app.services.video_inspector import VideoInspector


def main():

    print("=" * 50)
    print("PLAYERMIND - VIDEO LOAD")
    print("=" * 50)
    print()

    # ---------------------------------
    # 1. URL
    # ---------------------------------

    url = input(
        "Ingrese la URL del video:\n> "
    ).strip()

    if not url:
        print()
        print("ERROR")
        print("Debe ingresar una URL.")
        return

    # ---------------------------------
    # 2. Obtener nombre detectado
    # ---------------------------------

    downloader = VideoDownloader()

    source_info = downloader.get_video_info(url)

    if not source_info:
        print()
        print("ERROR")
        print("No fue posible obtener la información del video.")
        return

    default_name = source_info["title"]

    print()
    print("=" * 60)
    print("PLAYERMIND - NOMBRE DEL VIDEO")
    print("=" * 60)
    print()
    print("Nombre detectado:")
    print(f"> {default_name}")
    print()

    use_default = input(
        "¿Desea utilizar este nombre? [S/N]\n> "
    ).strip().lower()

    if use_default in ("s", "si", "sí", "y", "yes"):

        video_name = default_name

    else:

        video_name = input(
            "\nIngrese el nombre del video:\n> "
        ).strip()

        if not video_name:
            print()
            print("ERROR")
            print("Debe ingresar un nombre.")
            return

    print()
    print("Nombre seleccionado:")
    print(f"> {video_name}")
    print()

    # ---------------------------------
    # 3. Descargar video
    # ---------------------------------

    download = downloader.download(
        url=url,
        output_name=video_name,
    )

    print(download.message)

    if not download.success:
        print()
        print("No fue posible descargar el video.")
        return

    # ---------------------------------
    # 4. Inspeccionar video
    # ---------------------------------

    inspector = VideoInspector()

    metadata = inspector.inspect(
        download.video.file_path
    )

    print(metadata)

    # ---------------------------------
    # 5. Crear plan de análisis
    # ---------------------------------

    planner = AnalysisPlanner()

    plan = planner.create(
        metadata
    )

    print(plan)

    # ---------------------------------
    # 6. Resultado final
    # ---------------------------------

    print()
    print("=" * 50)
    print("PLAYERMIND - PROCESO FINALIZADO")
    print("=" * 50)
    print(
        f"Video   : {download.video.file_path}"
    )
    print(
        f"Formato : {download.video.file_path.suffix}"
    )
    print("=" * 50)


if __name__ == "__main__":
    main()