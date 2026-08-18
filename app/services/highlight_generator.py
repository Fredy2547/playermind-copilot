import re
import subprocess
from pathlib import Path

from app.infrastructure.system_tools import SystemTools


class HighlightGenerator:
    """
    Une clips MP4 que ya están completamente procesados.

    Los clips ya contienen:

        - Banner PlayerMind
        - Jugador
        - Número
        - Partido
        - Minuto
        - Evento

    Por lo tanto este servicio NO:

        - genera banners
        - procesa eventos
        - modifica clips
        - elimina clips originales

    Su única responsabilidad es:

        Clips
            ↓
        Orden cronológico
            ↓
        FFmpeg Concat
            ↓
        Highlight final
    """

    def __init__(self):

        self.ffmpeg = SystemTools.find_ffmpeg()

        if self.ffmpeg is None:
            raise RuntimeError(
                "No se encontró FFmpeg."
            )

    # ---------------------------------------------------------
    # FFmpeg
    # ---------------------------------------------------------

    def _run_ffmpeg(
        self,
        command: list[str],
    ) -> bool:

        try:

            subprocess.run(
                command,
                check=True,
            )

            return True

        except subprocess.CalledProcessError:

            return False

    # ---------------------------------------------------------
    # ORDEN CRONOLÓGICO
    # ---------------------------------------------------------

    def _clip_time(
        self,
        clip: Path,
    ) -> tuple[int, int]:

        """
        Extrae minuto y segundo del nombre del clip.

        Ejemplo:

            07_40_Pase.mp4

        devuelve:

            (7, 40)
        """

        match = re.match(
            r"(\d+)_(\d+)",
            clip.stem,
        )

        if match is None:

            return (
                9999,
                9999,
            )

        return (
            int(match.group(1)),
            int(match.group(2)),
        )

    # ---------------------------------------------------------
    # NOMBRE DEL VIDEO
    # ---------------------------------------------------------

    def _build_output_name(
        self,
        clips_folder: Path,
    ) -> str:

        """
        Construye automáticamente el nombre
        del video final utilizando la estructura:

            clips/
                VIERA_30/
                    U17A_Fortaleza_Vs_Millonarios/
                        Negativo/

        Resultado:

            VIERA_30_U17A_Fortaleza_Vs_Millonarios_Negativo.mp4
        """

        category = self._safe_filename(
            clips_folder.name
        )

        match_name = self._safe_filename(
            clips_folder.parent.name
        )

        player_name = self._safe_filename(
            clips_folder.parent.parent.name
        )

        return (
            f"{player_name}_"
            f"{match_name}_"
            f"{category}.mp4"
        )

    # ---------------------------------------------------------
    # UNIR HIGHLIGHTS
    # ---------------------------------------------------------

    def generate_highlights(
        self,
        clips_folder: Path | str,
    ) -> Path:

        clips_folder = Path(
            clips_folder
        )

        # -----------------------------------------------------
        # Validar carpeta
        # -----------------------------------------------------

        if not clips_folder.exists():

            raise FileNotFoundError(
                clips_folder
            )

        if not clips_folder.is_dir():

            raise NotADirectoryError(
                clips_folder
            )

        # -----------------------------------------------------
        # Buscar clips
        # -----------------------------------------------------

        clips = sorted(
            clips_folder.glob("*.mp4"),
            key=self._clip_time,
        )

        if not clips:

            raise RuntimeError(
                "No existen clips para unir."
            )

        # -----------------------------------------------------
        # Mostrar orden
        # -----------------------------------------------------

        print()
        print("=" * 60)
        print("ORDEN CRONOLÓGICO")
        print("=" * 60)

        for clip in clips:

            print(
                clip.name
            )

        print("=" * 60)

        # -----------------------------------------------------
        # Archivo temporal FFmpeg
        # -----------------------------------------------------

        list_file = (
            clips_folder
            / "clips.txt"
        )

        with open(
            list_file,
            "w",
            encoding="utf-8",
        ) as file:

            for clip in clips:

                file.write(
                    f"file '{clip.resolve().as_posix()}'\n"
                )

        # -----------------------------------------------------
        # Nombre automático
        # -----------------------------------------------------

        output_name = (
            self._build_output_name(
                clips_folder
            )
        )

        #
        # El video final queda en la carpeta
        # del partido, no dentro de Positivo/Negativo.
        #

        output_video = (
            clips_folder.parent
            / output_name
        )

        # -----------------------------------------------------
        # Mostrar información
        # -----------------------------------------------------

        print()
        print("=" * 60)
        print("PLAYERMIND - GENERANDO HIGHLIGHTS")
        print("=" * 60)

        print(
            f"Carpeta : "
            f"{clips_folder}"
        )

        print(
            f"Clips   : "
            f"{len(clips)}"
        )

        print(
            f"Salida  : "
            f"{output_video}"
        )

        print("=" * 60)
        print()

        # -----------------------------------------------------
        # FFmpeg CONCAT
        # -----------------------------------------------------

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

            #
            # Los clips ya tienen el mismo formato.
            # No necesitamos recodificar.
            #

            "-c",
            "copy",

            "-movflags",
            "+faststart",

            str(output_video),
        ]

        # -----------------------------------------------------
        # Ejecutar
        # -----------------------------------------------------

        ok = self._run_ffmpeg(
            command
        )

        # -----------------------------------------------------
        # Error
        # -----------------------------------------------------

        if not ok:

            if list_file.exists():
                list_file.unlink()

            raise RuntimeError(
                "No fue posible generar "
                "los highlights."
            )

        # -----------------------------------------------------
        # Eliminar archivo temporal
        # -----------------------------------------------------

        if list_file.exists():
            list_file.unlink()

        # -----------------------------------------------------
        # IMPORTANTE:
        #
        # NO eliminamos los clips originales.
        #
        # Son la biblioteca de clips de PlayerMind.
        # -----------------------------------------------------

        print()
        print(
            "Highlights generados correctamente."
        )

        print(
            f"Video : "
            f"{output_video}"
        )

        return output_video

    # ---------------------------------------------------------
    # NOMBRE SEGURO
    # ---------------------------------------------------------

    @staticmethod
    def _safe_filename(
        text: str,
    ) -> str:

        """
        Convierte un texto en un nombre
        válido para archivos.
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