from pathlib import Path

from yt_dlp import YoutubeDL

from app.infrastructure.system_tools import SystemTools
from app.models.download_result import DownloadResult
from app.models.downloaded_video import DownloadedVideo
from app.services.video_index import VideoIndex


class VideoDownloader:
    """
    Descarga videos utilizando yt-dlp.
    """

    def __init__(self, output_folder: Path | str = "videos"):
        self.output_folder = Path(output_folder)
        self.output_folder.mkdir(parents=True, exist_ok=True)

        self.video_index = VideoIndex(self.output_folder)

    def _progress_hook(self, d):
        if d["status"] == "downloading":
            print(
                f"\r{d.get('_percent_str','').strip()} "
                f"{d.get('_speed_str','')} "
                f"ETA {d.get('_eta_str','')}",
                end=""
            )

        elif d["status"] == "finished":
            print("\n\nDescarga finalizada.")
            print("Iniciando unión de audio y video...\n")

    def _build_options(self) -> dict:

        options = {

            "format": "bv*[height<=1080]+ba/b",

            "concurrent_fragment_downloads": 8,

            "merge_output_format": "mp4",

            "continuedl": True,

            "retries": 10,

            "fragment_retries": 10,

            "socket_timeout": 30,

            "outtmpl": str(self.output_folder / "%(title)s.%(ext)s"),

            "noplaylist": True,

            "writesubtitles": False,

            "writeautomaticsub": False,

            "progress_hooks": [self._progress_hook],

            "quiet": False,

            "no_warnings": False,
        }

        ffmpeg = SystemTools.find_ffmpeg()
        if ffmpeg:
            options["ffmpeg_location"] = ffmpeg

        deno = SystemTools.find_deno()
        if deno:
            options["js_runtimes"] = {
                "deno": {
                    "path": deno
                }
            }

        return options

    def download(self, url: str) -> DownloadResult:

        options = self._build_options()

        with YoutubeDL(options) as ydl:

            # -------------------------------------------------
            # Obtener información sin descargar
            # -------------------------------------------------

            info = ydl.extract_info(url, download=False)

            video_id = info["id"]

            # -------------------------------------------------
            # Buscar en caché
            # -------------------------------------------------

            cached_video = self.video_index.get(video_id)

            if cached_video:

                cached_video.url = url

                return DownloadResult(
                    success=True,
                    video=cached_video,
                    message="Video recuperado del caché.",
                )

            # -------------------------------------------------
            # Descargar
            # -------------------------------------------------

            print("\n===================================")
            print("Descargando video...")
            print("===================================\n")

            info = ydl.extract_info(url, download=True)

            file_path = Path(ydl.prepare_filename(info))

            mp4_path = file_path.with_suffix(".mp4")

            if mp4_path.exists():
                file_path = mp4_path

            size_mb = file_path.stat().st_size / (1024 * 1024)

            # -------------------------------------------------
            # Modelo de dominio
            # -------------------------------------------------

            video = DownloadedVideo(

                video_id=video_id,

                url=url,

                title=info["title"],

                file_path=file_path,

                width=info.get("width", 0),

                height=info.get("height", 0),

                fps=info.get("fps", 0.0),

                duration_seconds=info.get("duration", 0.0),

                size_mb=size_mb,
            )

            # -------------------------------------------------
            # Guardar en índice
            # -------------------------------------------------

            self.video_index.put(video)

            # -------------------------------------------------
            # Mostrar información
            # -------------------------------------------------

            print("\n===================================")
            print("Video descargado")
            print("===================================")
            print(f"Título      : {video.title}")
            print(f"Resolución  : {video.width} x {video.height}")
            print(f"FPS         : {video.fps}")
            print(f"Duración    : {video.duration_seconds:.2f} s")
            print(f"Extensión   : {video.file_path.suffix}")
            print(f"Archivo     : {video.file_path}")
            print(f"Tamaño      : {video.size_mb:.2f} MB")
            print("===================================\n")

            return DownloadResult(
                success=True,
                video=video,
                message="Video descargado correctamente.",
            )