from __future__ import annotations

import re
import subprocess
from pathlib import Path

import cv2
import numpy as np

from app.infrastructure.system_tools import SystemTools


class HighlightRenderer:
    """
    Genera un banner PNG y utiliza FFmpeg para
    superponerlo al clip.

    Ventajas

    - Conserva audio.
    - Muchísimo más rápido.
    - No usa drawtext.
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
                "No se encontró FFmpeg."
            )

        self.player_name = player_name.upper()
        self.player_number = player_number
        self.match_name = match_name

    # ---------------------------------------------------------

    def _parse_filename(
        self,
        clip_path: Path,
    ):

        """
        07_40_Pase_Atras.mp4

        -->

        07
        40
        PASE ATRAS
        """

        match = re.match(
            r"(\d+)_(\d+)_(.*)",
            clip_path.stem,
        )

        if match is None:

            return (
                "00",
                "00",
                clip_path.stem.upper(),
            )

        minute = match.group(1)

        second = match.group(2)

        
        event = (
            match.group(3)
            .replace("_TEMP", "")
            .replace("_RENDER", "")
            .replace("_", " ")
            .upper()
            .strip()
        )

        return (
            minute,
            second,
            event,
        )

    # ---------------------------------------------------------

    def _fit_font(
        self,
        text: str,
        max_width: int,
        thickness: int,
    ) -> float:
        """
        Calcula automáticamente el tamaño
        de la fuente para que el texto quepa.
        """

        scale = 1.0

        while scale > 0.45:

            (width, _), _ = cv2.getTextSize(
                text,
                cv2.FONT_HERSHEY_SIMPLEX,
                scale,
                thickness,
            )

            if width <= max_width:
                return scale

            scale -= 0.05

        return 0.45

    # ---------------------------------------------------------

    def _create_banner(
        self,
        clip_path: Path,
    ) -> Path:

        minute, second, event = self._parse_filename(
            clip_path
        )

        width = 1920
        height = 110

        image = np.zeros(
            (
                height,
                width,
                3,
            ),
            dtype=np.uint8,
        )

        #
        # Fondo
        #

        image[:] = (25, 25, 25)

        #
        # Línea verde
        #

        cv2.line(
            image,
            (0, height - 2),
            (width, height - 2),
            (0, 220, 0),
            2,
        )

        #
        # Primera línea
        #

        title = (
            f"{self.player_name} "
            f"#{self.player_number} - "
            f"{self.match_name}"
        )

        title_scale = self._fit_font(
            title,
            max_width=1850,
            thickness=2,
        )

        cv2.putText(
            image,
            title,
            (25, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            title_scale,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        #
        # Tiempo
        #

        cv2.putText(
            image,
            f"{minute}:{second}",
            (25, 82),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )

        #
        # Evento
        #

        cv2.putText(
            image,
            event,
            (180, 82),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )

        banner_file = clip_path.with_name(
            clip_path.stem + "_banner.png"
        )

        cv2.imwrite(
            str(banner_file),
            image,
        )

        return banner_file

    # ---------------------------------------------------------

    def render(
        self,
        clip_path: Path | str,
    ) -> Path:

        clip_path = Path(clip_path)

        if not clip_path.exists():
            raise FileNotFoundError(
                clip_path
            )

        banner = self._create_banner(
            clip_path
        )

        output_file = clip_path.with_name(
            clip_path.stem + "_RENDER.mp4"
        )

        command = [

            str(self.ffmpeg),

            "-hide_banner",
            "-loglevel",
            "error",

            "-y",

            "-i",
            str(clip_path),

            "-i",
            str(banner),

            #
            # Banner
            #

            "-filter_complex",

            "overlay=0:0",

            #
            # Video
            #

            "-c:v",

            "libx264",

            "-preset",

            "superfast",

            "-crf",

            "23",

            #
            # Audio
            #

            "-c:a",

            "copy",

            #
            # Optimización MP4
            #

            "-movflags",

            "+faststart",

            str(output_file),

        ]

     #   print()
     #   print("=" * 60)
     #   print("PLAYERMIND - HIGHLIGHT RENDERER")
     #   print("=" * 60)
     #   print(f"Clip    : {clip_path.name}")
     #   print(f"Banner  : {banner.name}")
        print(f"Salida  : {output_file.name}")
     #   print("=" * 60)
     #   print()

        subprocess.run(
            command,
            check=True,
        )

        #
        # Eliminar PNG temporal
        #

        if banner.exists():
            banner.unlink()

        return output_file