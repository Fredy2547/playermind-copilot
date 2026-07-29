from pathlib import Path

import cv2

from app.models.analysis_plan import AnalysisPlan
from app.models.frame_collection import FrameCollection


class FrameExtractor:

    def extract(
        self,
        video_path: Path,
        plan: AnalysisPlan,
    ) -> FrameCollection:

        cap = cv2.VideoCapture(str(video_path))

        if not cap.isOpened():
            raise RuntimeError(
                f"No fue posible abrir el video: {video_path}"
            )

        fps = cap.get(cv2.CAP_PROP_FPS)

        if fps <= 0:
            cap.release()
            raise RuntimeError(
                "No fue posible obtener el FPS del video."
            )

        # ---------------------------------------------------------
        # Posicionarse en el segundo inicial
        # ---------------------------------------------------------

        start_frame = int(plan.start_second * fps)

        cap.set(
            cv2.CAP_PROP_POS_FRAMES,
            start_frame,
        )

        frame_step = max(
            1,
            int(fps * plan.frame_interval_seconds),
        )

        saved_files = []

        current_frame = start_frame
        extracted = 0

        while True:

            # -----------------------------------------------------
            # Validar fin del segmento
            # -----------------------------------------------------

            current_second = current_frame / fps

            if (
                plan.end_second is not None
                and current_second > plan.end_second
            ):
                break

            success, frame = cap.read()

            if not success:
                break

            if (
                current_frame - start_frame
            ) % frame_step == 0:

                filename = (
                    f"frame_{extracted + 1:06d}_"
                    f"{current_second:06.1f}s.jpg"
                )

                output_file = (
                    plan.frames_folder / filename
                )

                cv2.imwrite(
                    str(output_file),
                    frame,
                )

                saved_files.append(output_file)

                extracted += 1

                # ---------------------------------------------
                # Máximo de frames
                # ---------------------------------------------

                if extracted >= plan.max_frames:
                    break

            current_frame += 1

        cap.release()

        return FrameCollection(
            video_title=video_path.stem,
            folder=plan.frames_folder,
            files=saved_files,
            frame_interval_seconds=plan.frame_interval_seconds,
            original_total_frames=extracted,
        )