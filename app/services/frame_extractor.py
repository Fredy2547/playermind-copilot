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

        fps = cap.get(cv2.CAP_PROP_FPS)

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        frame_step = max(
            1,
            int(fps * plan.frame_interval_seconds),
        )

        start_frame = int(plan.start_second * fps)

        if plan.end_second is None:
            end_frame = total_frames
        else:
            end_frame = min(
                total_frames,
                int(plan.end_second * fps),
            )

        cap.set(
            cv2.CAP_PROP_POS_FRAMES,
            start_frame,
        )

        saved_files = []

        extracted = 0

        current_frame = start_frame

        while current_frame < end_frame:

            success, frame = cap.read()

            if not success:
                break

            relative_frame = current_frame - start_frame

            if relative_frame % frame_step == 0:

                second = current_frame / fps

                filename = (
                    f"frame_{extracted + 1:06d}_{second:06.1f}s.jpg"
                )

                output_file = plan.frames_folder / filename

                cv2.imwrite(
                    str(output_file),
                    frame,
                )

                saved_files.append(output_file)

                extracted += 1

            current_frame += 1

        cap.release()

        return FrameCollection(
            video_title=video_path.stem,
            folder=plan.frames_folder,
            files=saved_files,
            frame_interval_seconds=plan.frame_interval_seconds,
            original_total_frames=extracted,
        )