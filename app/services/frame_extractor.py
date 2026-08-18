"""
PlayerMind - Frame Extractor

Extrae frames de un video utilizando FFmpeg.

Ventajas frente a la versión anterior:

- No recorre todos los frames del video con OpenCV.
- FFmpeg realiza directamente la extracción.
- Permite trabajar con videos de alta frecuencia de frames
  sin decodificar innecesariamente todos los frames.
- Mantiene la misma interfaz pública utilizada por run_mvp.py.

Entrada:

    Video
        +
    AnalysisPlan

Salida:

    FrameCollection
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.models.analysis_plan import AnalysisPlan
from app.models.extracted_frame import ExtractedFrame
from app.models.frame_collection import FrameCollection


class FrameExtractor:

    # ========================================================
    # FFmpeg
    # ========================================================

    @staticmethod
    def _find_ffmpeg() -> str:

        ffmpeg = shutil.which("ffmpeg")

        if ffmpeg is None:

            raise RuntimeError(
                "No se encontró FFmpeg en PATH."
            )

        return ffmpeg

    # ========================================================
    # Extract
    # ========================================================

    def extract(
        self,
        video_path: Path,
        plan: AnalysisPlan,
    ) -> FrameCollection:

        video_path = Path(video_path)

        if not video_path.exists():

            raise FileNotFoundError(
                f"No existe el video:\n{video_path}"
            )

        ffmpeg = self._find_ffmpeg()

        # ----------------------------------------------------
        # Validar intervalo
        # ----------------------------------------------------

        if plan.frame_interval_seconds <= 0:

            raise ValueError(
                "frame_interval_seconds debe ser mayor que 0."
            )

        if plan.start_second < 0:

            raise ValueError(
                "start_second no puede ser negativo."
            )

        if plan.end_second <= plan.start_second:

            raise ValueError(
                "end_second debe ser mayor que start_second."
            )

        # ----------------------------------------------------
        # Crear carpeta de frames
        # ----------------------------------------------------

        frames_folder = Path(
            plan.frames_folder
        )

        frames_folder.mkdir(
            parents=True,
            exist_ok=True,
        )

        # ----------------------------------------------------
        # Limpiar frames anteriores
        #
        # Importante:
        # evitamos mezclar frames de ejecuciones anteriores.
        # ----------------------------------------------------

        for old_frame in frames_folder.glob(
            "*.jpg"
        ):

            old_frame.unlink()

        # ----------------------------------------------------
        # Intervalo
        # ----------------------------------------------------

        interval = float(
            plan.frame_interval_seconds
        )

        duration = (
            float(plan.end_second)
            - float(plan.start_second)
        )

        # ----------------------------------------------------
        # Filtro FFmpeg
        #
        # Ejemplo:
        #
        # interval = 1.0
        #
        # fps=1
        #
        # interval = 0.5
        #
        # fps=2
        #
        # interval = 0.25
        #
        # fps=4
        # ----------------------------------------------------

        output_fps = 1.0 / interval

        # ----------------------------------------------------
        # Nombre temporal de salida
        #
        # FFmpeg genera inicialmente:
        #
        # frame_000001.jpg
        #
        # frame_000002.jpg
        #
        # etc.
        # ----------------------------------------------------

        output_pattern = (
            frames_folder
            / "frame_%06d.jpg"
        )

        # ----------------------------------------------------
        # FFmpeg command
        # ----------------------------------------------------
        #
        # -ss
        #     Busca el punto inicial.
        #
        # -i
        #     Video.
        #
        # -t
        #     Duración a procesar.
        #
        # -vf fps
        #     Selecciona únicamente los frames necesarios.
        #
        # -q:v 2
        #     Calidad JPEG alta.
        #
        # -y
        #     Sobrescribe archivos existentes.
        # ----------------------------------------------------

        command = [

            ffmpeg,

            "-hide_banner",

            "-loglevel",
            "error",

            "-ss",
            str(plan.start_second),

            "-i",
            str(video_path),

            "-t",
            str(duration),

            "-vf",
            f"fps={output_fps}",

            "-q:v",
            "2",

            "-y",

            str(output_pattern),
        ]

        # ----------------------------------------------------
        # Ejecutar FFmpeg
        # ----------------------------------------------------

        try:

            subprocess.run(
                command,
                check=True,
            )

        except subprocess.CalledProcessError as ex:

            raise RuntimeError(
                "FFmpeg no pudo extraer los frames."
            ) from ex

        # ----------------------------------------------------
        # Leer frames generados
        # ----------------------------------------------------

        generated_files = sorted(
            frames_folder.glob(
                "frame_*.jpg"
            )
        )

        if not generated_files:

            raise RuntimeError(
                "FFmpeg terminó correctamente, "
                "pero no generó frames."
            )

        # ----------------------------------------------------
        # Construir FrameCollection
        # ----------------------------------------------------

        extracted_frames = []

        fps = None

        # ----------------------------------------------------
        # Obtener FPS original
        #
        # No utilizamos OpenCV para leer el video.
        #
        # El timestamp se calcula utilizando el intervalo
        # solicitado por el plan.
        # ----------------------------------------------------

        for index, output_file in enumerate(
            generated_files,
            start=0,
        ):

            timestamp = (
                float(plan.start_second)
                +
                (
                    index
                    * interval
                )
            )

            # ------------------------------------------------
            # video_frame
            #
            # No tenemos que conocer aquí el FPS exacto
            # para extraer el frame.
            #
            # El consumidor utiliza principalmente:
            #
            # timestamp_seconds
            #
            # El video_frame se mantiene como una estimación
            # basada en el FPS reportado por OpenCV solamente
            # si está disponible.
            #
            # Para mantener compatibilidad, calcularemos
            # posteriormente usando VideoCapture.
            # ------------------------------------------------

            extracted_frames.append(
                ExtractedFrame(
                    file_path=output_file,
                    video_frame=0,
                    timestamp_seconds=timestamp,
                )
            )

        # ----------------------------------------------------
        # Obtener FPS original para video_frame
        #
        # Esto no decodifica el video.
        # OpenCV solamente consulta metadata.
        # ----------------------------------------------------

        try:

            import cv2

            cap = cv2.VideoCapture(
                str(video_path)
            )

            if cap.isOpened():

                fps = cap.get(
                    cv2.CAP_PROP_FPS
                )

            cap.release()

        except Exception:

            fps = None

        # ----------------------------------------------------
        # Completar video_frame
        # ----------------------------------------------------

        if fps is not None and fps > 0:

            corrected_frames = []

            for frame in extracted_frames:

                video_frame = round(
                    frame.timestamp_seconds
                    * fps
                )

                corrected_frames.append(
                    ExtractedFrame(
                        file_path=frame.file_path,
                        video_frame=video_frame,
                        timestamp_seconds=(
                            frame.timestamp_seconds
                        ),
                    )
                )

            extracted_frames = (
                corrected_frames
            )

        # ----------------------------------------------------
        # FrameCollection
        # ----------------------------------------------------

        return FrameCollection(

            video_title=video_path.stem,

            folder=frames_folder,

            frames=extracted_frames,

            frame_interval_seconds=(
                plan.frame_interval_seconds
            ),

            original_total_frames=(
                len(extracted_frames)
            ),

        )