import cv2
import supervision as sv


class Renderer:

    def __init__(self):

        self.box_annotator = sv.BoxAnnotator(
            thickness=2
        )

        self.label_annotator = sv.LabelAnnotator(
            text_scale=0.5,
            text_thickness=1
        )

    def draw(
        self,
        frame,
        detections,
        frame_number
    ):

        labels = []

        if detections.tracker_id is not None:

            labels = [
                f"#{tracker_id}"
                for tracker_id in detections.tracker_id
            ]

        frame = self.box_annotator.annotate(
            scene=frame,
            detections=detections
        )

        frame = self.label_annotator.annotate(
            scene=frame,
            detections=detections,
            labels=labels
        )

        cv2.putText(
            frame,
            f"Frame: {frame_number}",
            (20,30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0,255,0),
            2
        )

        cv2.putText(
            frame,
            f"Players: {len(detections)}",
            (20,60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0,255,0),
            2
        )

        return frame