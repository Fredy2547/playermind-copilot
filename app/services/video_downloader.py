from pathlib import Path
import re

from yt_dlp import YoutubeDL

from app.infrastructure.system_tools import SystemTools
from app.models.download_result import DownloadResult
from app.models.downloaded_video import DownloadedVideo
from app.services.video_index import VideoIndex


class VideoDownloader:
    """
    Descarga videos utilizando yt-dlp.

    Estrategia:

        1. Analizar el video
        2. Intentar MP4
        3. Si MP4 falla, intentar WEBM
        4. Mantener el nombre elegido por el usuario
        5. Conservar espacios en el nombre
        6. Utilizar Deno para resolver desafíos de YouTube
    """

    def __init__(
        self,
        output_folder: Path | str = "videos",
    ):

        self.output_folder = Path(
            output_folder
        )

        self.output_folder.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.video_index = VideoIndex(
            self.output_folder
        )

    # =========================================================
    # Información del video
    # =========================================================

    def get_video_info(
        self,
        url: str,
    ) -> dict | None:

        print()
        print("=" * 60)
        print("PLAYERMIND - ANALIZANDO FUENTE DE VIDEO")
        print("=" * 60)

        options = self._build_base_options()

        try:

            with YoutubeDL(options) as ydl:

                info = ydl.extract_info(
                    url,
                    download=False,
                )

            print(
                f"Título   : {info.get('title', '')}"
            )

            duration = info.get(
                "duration",
                0,
            )

            print(
                f"Duración : "
                f"{duration / 60:.2f} minutos"
            )

            print(
                f"ID       : {info.get('id', '')}"
            )

            return info

        except Exception as error:

            print()
            print("ERROR")
            print(
                f"No fue posible analizar el video:\n"
                f"{error}"
            )

            return None

    # =========================================================
    # Progress
    # =========================================================

    def _progress_hook(
        self,
        d,
    ):

        if d["status"] == "downloading":

            print(
                f"\r"
                f"{d.get('_percent_str', '').strip()} "
                f"{d.get('_speed_str', '')} "
                f"ETA {d.get('_eta_str', '')}",
                end="",
            )

        elif d["status"] == "finished":

            print()
            print()
            print("Descarga finalizada.")
            print(
                "Iniciando unión de audio y video..."
            )
            print()

    # =========================================================
    # Opciones comunes
    # =========================================================

    def _build_base_options(self) -> dict:

        options = {

            "concurrent_fragment_downloads": 8,

            "continuedl": True,

            "retries": 10,

            "fragment_retries": 10,

            "socket_timeout": 30,

            "noplaylist": True,

            "writesubtitles": False,

            "writeautomaticsub": False,

            "progress_hooks": [
                self._progress_hook
            ],

            "quiet": False,

            "no_warnings": False,
        }

        # -----------------------------------------------------
        # FFmpeg
        # -----------------------------------------------------

        ffmpeg = SystemTools.find_ffmpeg()

        if ffmpeg:

            options["ffmpeg_location"] = ffmpeg

        # -----------------------------------------------------
        # Deno
        # -----------------------------------------------------

        deno = SystemTools.find_deno()

        if deno:

            options["js_runtimes"] = {

                "deno": {

                    "path": deno

                }

            }

        return options

    # =========================================================
    # Opciones MP4
    # =========================================================

    def _build_mp4_options(
        self,
        output_name: str,
    ) -> dict:

        options = self._build_base_options()

        safe_name = self._safe_filename(
            output_name
        )

        options.update({

            #
            # Preferir MP4 hasta 1080p
            #

            "format":
                "bv*[height<=1080][ext=mp4]+"
                "ba[ext=m4a]/"
                "b[height<=1080][ext=mp4]",

            #
            # Resultado MP4
            #

            "merge_output_format":
                "mp4",

            #
            # Nombre final
            #

            "outtmpl":
                str(
                    self.output_folder
                    / f"{safe_name}.%(ext)s"
                ),

        })

        return options

    # =========================================================
    # Opciones WEBM
    # =========================================================

    def _build_webm_options(
        self,
        output_name: str,
    ) -> dict:

        options = self._build_base_options()

        safe_name = self._safe_filename(
            output_name
        )

        options.update({

            #
            # Preferir WEBM hasta 1080p
            #

            "format":
                "bv*[height<=1080][ext=webm]+"
                "ba[ext=webm]/"
                "b[height<=1080][ext=webm]",

            #
            # Resultado WEBM
            #

            "merge_output_format":
                "webm",

            #
            # Nombre final
            #

            "outtmpl":
                str(
                    self.output_folder
                    / f"{safe_name}.%(ext)s"
                ),

        })

        return options

    # =========================================================
    # Descargar
    # =========================================================

    def download(
        self,
        url: str,
        output_name: str | None = None,
    ) -> DownloadResult:

        # -----------------------------------------------------
        # Obtener información
        # -----------------------------------------------------

        info = self.get_video_info(
            url
        )

        if not info:

            return DownloadResult(
                success=False,
                video=None,
                message=(
                    "No fue posible obtener "
                    "la información del video."
                ),
            )

        video_id = info["id"]

        #
        # Si no se especificó nombre,
        # utilizar título de YouTube.
        #

        if not output_name:

            output_name = info.get(
                "title",
                video_id,
            )

        output_name = self._safe_filename(
            output_name
        )

        # -----------------------------------------------------
        # Intento 1 - MP4
        # -----------------------------------------------------

        print()
        print("=" * 50)
        print("PLAYERMIND - INTENTANDO MP4")
        print("=" * 50)

        mp4_result = self._download_format(
            url=url,
            output_name=output_name,
            options=self._build_mp4_options(
                output_name
            ),
            expected_extension=".mp4",
        )

        if mp4_result:

            print()
            print(
                "Formato seleccionado: MP4"
            )

            return self._build_result(
                url=url,
                video_id=video_id,
                info=info,
                file_path=mp4_result,
                message="Video descargado en MP4.",
            )

        # -----------------------------------------------------
        # Intento 2 - WEBM
        # -----------------------------------------------------

        print()
        print("MP4 no pudo descargarse.")
        print("Intentando WEBM...")

        print()
        print("=" * 50)
        print("PLAYERMIND - INTENTANDO WEBM")
        print("=" * 50)

        webm_result = self._download_format(
            url=url,
            output_name=output_name,
            options=self._build_webm_options(
                output_name
            ),
            expected_extension=".webm",
        )

        if webm_result:

            print()
            print(
                "Formato seleccionado: WEBM"
            )

            return self._build_result(
                url=url,
                video_id=video_id,
                info=info,
                file_path=webm_result,
                message="Video descargado en WEBM.",
            )

        # -----------------------------------------------------
        # Ningún formato funcionó
        # -----------------------------------------------------

        return DownloadResult(
            success=False,
            video=None,
            message=(
                "No fue posible descargar "
                "el video ni en MP4 ni en WEBM."
            ),
        )

    # =========================================================
    # Descarga de un formato
    # =========================================================

    def _download_format(
        self,
        url: str,
        output_name: str,
        options: dict,
        expected_extension: str,
    ) -> Path | None:

        try:

            with YoutubeDL(options) as ydl:

                info = ydl.extract_info(
                    url,
                    download=True,
                )

                prepared = Path(
                    ydl.prepare_filename(
                        info
                    )
                )

            #
            # Buscar archivo final.
            #

            candidates = [

                self.output_folder
                / f"{output_name}{expected_extension}",

                prepared.with_suffix(
                    expected_extension
                ),

            ]

            for candidate in candidates:

                if candidate.exists():

                    return candidate

            #
            # Último intento:
            # buscar por nombre.
            #

            matches = list(
                self.output_folder.glob(
                    f"{output_name}.*"
                )
            )

            for match in matches:

                if match.suffix.lower() == (
                    expected_extension
                ):

                    return match

            return None

        except Exception as error:

            print()
            print(
                f"No fue posible descargar "
                f"{expected_extension.upper()}."
            )

            print(
                f"Motivo: {error}"
            )

            return None

    # =========================================================
    # Construir resultado
    # =========================================================

    def _build_result(
        self,
        url: str,
        video_id: str,
        info: dict,
        file_path: Path,
        message: str,
    ) -> DownloadResult:

        if not file_path.exists():

            return DownloadResult(
                success=False,
                video=None,
                message=(
                    "La descarga terminó, "
                    "pero no se encontró "
                    "el archivo final."
                ),
            )

        size_mb = (
            file_path.stat().st_size
            / (1024 * 1024)
        )

        video = DownloadedVideo(

            video_id=video_id,

            url=url,

            title=info.get(
                "title",
                file_path.stem,
            ),

            file_path=file_path,

            width=info.get(
                "width",
                0,
            ),

            height=info.get(
                "height",
                0,
            ),

            fps=info.get(
                "fps",
                0.0,
            ),

            duration_seconds=info.get(
                "duration",
                0.0,
            ),

            size_mb=size_mb,
        )

        # -----------------------------------------------------
        # Guardar índice
        # -----------------------------------------------------

        self.video_index.put(
            video
        )

        # -----------------------------------------------------
        # Mostrar información
        # -----------------------------------------------------

        print()
        print("=" * 50)
        print("VIDEO DESCARGADO")
        print("=" * 50)
        print(
            f"Archivo : {video.file_path}"
        )
        print(
            f"Formato : "
            f"{video.file_path.suffix}"
        )
        print(
            f"Tamaño  : "
            f"{video.size_mb:.2f} MB"
        )
        print("=" * 50)

        return DownloadResult(
            success=True,
            video=video,
            message=message,
        )

    # =========================================================
    # Limpiar nombre
    # =========================================================

    @staticmethod
    def _safe_filename(
        text: str,
    ) -> str:
        """
        Limpia únicamente caracteres no permitidos
        por Windows.

        IMPORTANTE:

        - Conserva espacios.
        - Conserva puntos.
        - Conserva mayúsculas.
        - Conserva guiones.
        """

        text = text.strip()

        #
        # Caracteres no permitidos en Windows:
        #
        # < > : " / \ | ? *
        #

        text = re.sub(
            r'[<>:"/\\|?*]',
            "_",
            text,
        )

        #
        # Evitar caracteres de control
        #

        text = re.sub(
            r"[\x00-\x1F]",
            "",
            text,
        )

        #
        # Evitar nombre terminado en
        # espacio o punto.
        #

        text = text.rstrip(
            " ."
        )

        #
        # Si quedó vacío
        #

        if not text:

            text = "video"

        return text