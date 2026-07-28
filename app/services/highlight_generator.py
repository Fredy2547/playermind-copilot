import subprocess
from pathlib import Path

from app.infrastructure.system_tools import SystemTools


class HighlightGenerator:
    """
    Genera un video de highlights uniendo múltiples clips.
    """

    def __init__(self):

        self.ffmpeg = SystemTools.find_ffmpeg()

        if self.ffmpeg is None:
            raise RuntimeError(
                "No se encontró FFmpeg."
            )

    def generate_highlights(
        self,
        clips_folder: Path | str,
        output_name: str,
    ) -> Path:
        """
        Une todos los clips de una carpeta en un único video.

        Parámetros
        ----------
        clips_folder
            Carpeta que contiene los clips.

        output_name
            Nombre del video de salida.

        Retorna
        -------
        Path
            Ruta del video generado.
        """

        clips_folder = Path(clips_folder)

        if not clips_folder.exists():
            raise FileNotFoundError(clips_folder)

        clips = sorted(
            clips_folder.glob("*.mp4")
        )

        if not clips:
            raise RuntimeError(
                "No existen clips para unir."
            )

        list_file = clips_folder / "clips.txt"

        with open(
            list_file,
            "w",
            encoding="utf-8",
        ) as file:

            for clip in clips:

                file.write(
                    f"file '{clip.resolve().as_posix()}'\n"
                )

        output_video = (
            clips_folder.parent
            / output_name
        )

        command = [

            str(self.ffmpeg),

            "-hide_banner",
            "-loglevel",
            "error",

            "-y",

            "-f",
            "concat",

            "-safe",
            "0",

            "-i",
            str(list_file),

            # Video
            "-c:v",
            "libx264",

            "-preset",
            "veryfast",

            "-crf",
            "22",

            # Audio
            "-c:a",
            "aac",

            "-b:a",
            "192k",

            # Compatibilidad MP4
            "-movflags",
            "+faststart",

            str(output_video),

        ]

        print()
        print("===================================")
        print("Generando Highlights")
        print("===================================")
        print(f"Carpeta : {clips_folder}")
        print(f"Clips   : {len(clips)}")
        print(f"Salida  : {output_video}")
        print("===================================")
        print()

        subprocess.run(
            command,
            check=True,
        )

        if list_file.exists():
            list_file.unlink()

        return output_video