import re
import subprocess
from pathlib import Path

from app.infrastructure.system_tools import SystemTools
from app.models.match_event import MatchEvent
from app.services.highlight_renderer import HighlightRenderer


class VideoClipper:
    """
    Extrae clips de un video utilizando FFmpeg
    y agrega el banner de PlayerMind.

    Pipeline

        Video
          ↓
        Evento
          ↓
        Extracción del clip
          ↓
        HighlightRenderer
          ↓
        Clip definitivo con banner
    """

    def __init__(
        self,
        player_name: str,
        player_number: int,
        match_name: str,
    ):

        self.ffmpeg = SystemTools.find_ffmpeg()

        if self.ffmpeg is None:
            raise RuntimeError(
                "No se encontró FFmpeg. "
                "Verifique la instalación."
            )

        self.player_name = player_name.strip()
        self.player_number = player_number
        self.match_name = match_name.strip()

        #
        # Renderer responsable del banner
        #

        self.renderer = HighlightRenderer(
            player_name=self.player_name,
            player_number=self.player_number,
            match_name=self.match_name,
        )

    # ---------------------------------------------------------
    # EXTRAER UN CLIP
    # ---------------------------------------------------------

    def extract_clip(
        self,
        video_path: Path | str,
        event: MatchEvent,
        seconds_before: int = 10,
        seconds_after: int = 10,
        output_folder: Path | str = "clips",
    ) -> Path:
        """
        Extrae un clip alrededor de un evento,
        agrega el banner y devuelve el MP4 definitivo.

        Ejemplo de evento:

            MatchEvent(
                minute=43,
                second=2,
                cat="Positivo",
                event="Salida",
            )
        """

        video_path = Path(video_path)

        if not video_path.exists():
            raise FileNotFoundError(
                video_path
            )

        # -----------------------------------------------------
        # Carpeta final
        #
        # clips/
        #   VIERA_30/
        #       Fortaleza_Vs_Millonarios/
        #           Positivo/
        # -----------------------------------------------------

        player_folder = (
            f"{self._safe_filename(self.player_name)}"
            f"_{self.player_number}"
        )

        match_folder = self._safe_filename(
            self.match_name
        )

        category_folder = self._safe_filename(
            event.cat
        )

        output_folder = (
            Path(output_folder)
            / player_folder
            / match_folder
            / category_folder
        )

        output_folder.mkdir(
            parents=True,
            exist_ok=True,
        )

        # -----------------------------------------------------
        # Tiempo central del evento
        # -----------------------------------------------------

        center_seconds = (
            event.minute * 60
            + event.second
        )

        # -----------------------------------------------------
        # Inicio del clip
        # -----------------------------------------------------

        start_seconds = max(
            0,
            center_seconds - seconds_before,
        )

        # -----------------------------------------------------
        # Duración total
        # -----------------------------------------------------

        duration = (
            seconds_before
            + seconds_after
        )

        # -----------------------------------------------------
        # Nombre base
        #
        # Ejemplo:
        #
        # 43_02_Salida.mp4
        # -----------------------------------------------------

        event_name = self._safe_filename(
            event.event
        )

        clip_name = (
            f"{event.minute:02d}"
            f"_{event.second:02d}"
            f"_{event_name}"
            ".mp4"
        )

        final_output = (
            output_folder
            / clip_name
        )

        # -----------------------------------------------------
        # Archivo temporal
        #
        # Primero generamos el clip sin banner.
        # Después HighlightRenderer genera
        # el MP4 definitivo.
        # -----------------------------------------------------

        temp_output = (
            output_folder
            / (
                f"{event.minute:02d}"
                f"_{event.second:02d}"
                f"_{event_name}"
                "_TEMP.mp4"
            )
        )

        # -----------------------------------------------------
        # FFmpeg - extracción
        # -----------------------------------------------------

        command = [

            str(self.ffmpeg),

            "-hide_banner",
            "-loglevel",
            "error",

            "-y",

            "-ss",
            str(start_seconds),

            "-i",
            str(video_path),

            "-t",
            str(duration),

            #
            # No recodificar el clip temporal
            #

            "-c",
            "copy",

            str(temp_output),
        ]

        print()
        print("=" * 60)
        print("PLAYERMIND - EXTRAYENDO CLIP")
        print("=" * 60)

        print(
            f"Jugador   : "
            f"{self.player_name.upper()} "
            f"#{self.player_number}"
        )

        print(
            f"Partido   : "
            f"{self.match_name}"
        )

        print(
            f"Video     : "
            f"{video_path.name}"
        )

        print(
            f"Categoría : "
            f"{event.cat}"
        )

        print(
            f"Evento    : "
            f"{event.event}"
        )

        print(
            f"Tiempo    : "
            f"{event.minute:02d}:"
            f"{event.second:02d}"
        )

        print(
            f"Inicio    : "
            f"{start_seconds} s"
        )

        print(
            f"Duración  : "
            f"{duration} s"
        )

        print(
            f"Temporal  : "
            f"{temp_output}"
        )

        print("=" * 60)
        print()

        subprocess.run(
            command,
            check=True,
        )

        # -----------------------------------------------------
        # Agregar banner
        # -----------------------------------------------------

        print()
        print(
            "Agregando banner PlayerMind..."
        )

        rendered_output = self.renderer.render(
            temp_output
        )

        # -----------------------------------------------------
        # Renombrar el resultado del renderer
        #
        # HighlightRenderer genera:
        #
        # 43_02_Salida_TEMP_RENDER.mp4
        #
        # Nosotros queremos:
        #
        # 43_02_Salida.mp4
        # -----------------------------------------------------

        if final_output.exists():
            final_output.unlink()

        rendered_output.replace(
            final_output
        )

        # -----------------------------------------------------
        # Eliminar clip temporal
        # -----------------------------------------------------

        if temp_output.exists():
            temp_output.unlink()

        print()
        print("=" * 60)
        print("CLIP GENERADO")
        print("=" * 60)
        print(
            f"Salida : {final_output}"
        )
        print("=" * 60)
        print()

        return final_output

    # ---------------------------------------------------------
    # EXTRAER MÚLTIPLES CLIPS
    # ---------------------------------------------------------

    def extract_clips(
        self,
        video_path: Path | str,
        events: list[MatchEvent],
        seconds_before: int = 10,
        seconds_after: int = 10,
        output_folder: Path | str = "clips",
    ) -> list[Path]:
        """
        Extrae múltiples clips.

        Cada clip:

        1. Se extrae del video.
        2. Se clasifica por categoría.
        3. Se agrega el banner.
        4. Se guarda como MP4 definitivo.
        """

        clips: list[Path] = []

        print()
        print("=" * 60)
        print("PLAYERMIND - PROCESANDO EVENTOS")
        print("=" * 60)
        print(
            f"Total eventos : {len(events)}"
        )
        print("=" * 60)

        for index, event in enumerate(
            events,
            start=1,
        ):

            print()
            print(
                f"Evento {index} "
                f"de {len(events)}"
            )

            clip = self.extract_clip(
                video_path=video_path,
                event=event,
                seconds_before=seconds_before,
                seconds_after=seconds_after,
                output_folder=output_folder,
            )

            clips.append(
                clip
            )

        print()
        print("=" * 60)
        print("PROCESAMIENTO TERMINADO")
        print("=" * 60)
        print(
            f"Clips generados : {len(clips)}"
        )
        print("=" * 60)

        return clips

    # ---------------------------------------------------------
    # NOMBRE SEGURO
    # ---------------------------------------------------------

    @staticmethod
    def _safe_filename(
        text: str,
    ) -> str:
        """
        Convierte un texto en un nombre
        válido para archivos y carpetas.
        """

        text = (
            "_".join(
                text.strip().split()
            )
        )

        text = text.replace(
            "/",
            "_",
        )

        text = text.replace(
            "\\",
            "_",
        )

        text = re.sub(
            r"[^A-Za-z0-9_]",
            "",
            text,
        )

        return text