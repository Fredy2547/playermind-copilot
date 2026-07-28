import re
import subprocess
from pathlib import Path

from app.infrastructure.system_tools import SystemTools
from app.models.match_event import MatchEvent


class VideoClipper:
    """
    Extrae clips de un video utilizando FFmpeg.
    """

    def __init__(self):

        self.ffmpeg = SystemTools.find_ffmpeg()

        if self.ffmpeg is None:
            raise RuntimeError(
                "No se encontró FFmpeg. Verifique la instalación."
            )

    def extract_clip(
        self,
        video_path: Path | str,
        event: MatchEvent,
        seconds_before: int = 10,
        seconds_after: int = 10,
        output_folder: Path | str = "clips",
    ) -> Path:
        """
        Extrae un clip alrededor de un evento.
        """

        video_path = Path(video_path)

        if not video_path.exists():
            raise FileNotFoundError(video_path)

        # clips/NOMBRE_VIDEO/CATEGORIA/
        output_folder = (
            Path(output_folder)
            / video_path.stem
            / self._safe_filename(event.cat)
        )

        output_folder.mkdir(
            parents=True,
            exist_ok=True,
        )

        center_seconds = (
            event.minute * 60
            + event.second
        )

        start_seconds = max(
            0,
            center_seconds - seconds_before,
        )

        duration = (
            seconds_before
            + seconds_after
        )

        output_file = (
            output_folder
            / (
                f"{event.minute:02d}"
                f"_{event.second:02d}"
                f"_{self._safe_filename(event.event)}.mp4"
            )
        )

        command = [
            str(self.ffmpeg),
            "-y",
            "-ss",
            str(start_seconds),
            "-i",
            str(video_path),
            "-t",
            str(duration),
            "-c",
            "copy",
            str(output_file),
        ]

        print()
        print("===================================")
        print("Extrayendo clip")
        print("===================================")
        print(f"Video      : {video_path.name}")
        print(f"Categoría  : {event.cat}")
        print(f"Evento     : {event.event}")
        print(
            f"Tiempo     : "
            f"{event.minute:02d}:{event.second:02d}"
        )
        print(f"Inicio     : {start_seconds} s")
        print(f"Duración   : {duration} s")
        print(f"Salida     : {output_file}")
        print("===================================")
        print()

        subprocess.run(
            command,
            check=True,
        )

        return output_file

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
        """

        clips: list[Path] = []

        for event in events:

            clip = self.extract_clip(
                video_path=video_path,
                event=event,
                seconds_before=seconds_before,
                seconds_after=seconds_after,
                output_folder=output_folder,
            )

            clips.append(clip)

        return clips

    @staticmethod
    def _safe_filename(text: str) -> str:
        """
        Convierte un texto en un nombre válido para archivos.
        """

        text = "_".join(text.strip().split())
        text = text.replace("/", "_")
        text = text.replace("\\", "_")

        text = re.sub(
            r"[^A-Za-z0-9_]",
            "",
            text,
        )

        return text