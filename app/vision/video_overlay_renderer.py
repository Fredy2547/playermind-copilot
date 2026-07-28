"""
PlayerMind - Video Overlay Renderer

Responsabilidad

Renderizar información visual sobre un frame.

Este componente NO conoce:

- YOLO
- OCR
- ByteTrack

Únicamente dibuja overlays.

Será reutilizado por:

- Player Highlight
- Clip Generator
- Ball Tracker
- HeatMap Overlay
- Trajectory Renderer
- Match Summary
"""

from __future__ import annotations

import cv2


class VideoOverlayRenderer:

    def __init__(self):

        self.box_color = (0, 255, 0)

        self.banner_color = (20, 20, 20)

        self.banner_text = (255, 255, 255)

        self.track_color = (0, 255, 255)

        self.line_width = 3

        self.font = cv2.FONT_HERSHEY_SIMPLEX

    # -----------------------------------------------------

    def draw(

        self,

        frame,

        detection: dict,

        jersey_number: int,

        track_id: int,

    ):

        bbox = detection["bbox"]

        left = int(bbox[0])

        top = int(bbox[1])

        width = int(bbox[2])

        height = int(bbox[3])

        right = left + width

        bottom = top + height

        # ----------------------------------------------
        # Bounding Box
        # ----------------------------------------------

        cv2.rectangle(

            frame,

            (left, top),

            (right, bottom),

            self.box_color,

            self.line_width,

        )

        # ----------------------------------------------
        # Centro
        # ----------------------------------------------

        center = detection["center"]

        cx = int(center[0])

        cy = int(center[1])

        cv2.circle(

            frame,

            (cx, cy),

            5,

            self.track_color,

            -1,

        )

        # ----------------------------------------------
        # Banner superior
        # ----------------------------------------------

        banner_height = 55

        banner_top = max(0, top - banner_height)

        banner_bottom = top

        banner_right = min(right + 40, frame.shape[1])

        cv2.rectangle(

            frame,

            (left, banner_top),

            (banner_right, banner_bottom),

            self.banner_color,

            -1,

        )

        # ----------------------------------------------
        # PLAYERMIND
        # ----------------------------------------------

        cv2.putText(

            frame,

            "PLAYERMIND",

            (left + 8, banner_top + 18),

            self.font,

            0.45,

            self.banner_text,

            1,

            cv2.LINE_AA,

        )

        # ----------------------------------------------
        # Camiseta
        # ----------------------------------------------

        cv2.putText(

            frame,

            f"#{jersey_number}",

            (left + 8, banner_top + 42),

            self.font,

            0.65,

            (0, 255, 0),

            2,

            cv2.LINE_AA,

        )

        # ----------------------------------------------
        # Track
        # ----------------------------------------------

        cv2.putText(

            frame,

            f"Track {track_id}",

            (left + 65, banner_top + 42),

            self.font,

            0.50,

            self.track_color,

            1,

            cv2.LINE_AA,

        )

        # ----------------------------------------------
        # Línea desde banner
        # ----------------------------------------------

        cv2.line(

            frame,

            (left + 10, banner_bottom),

            (left + 10, top),

            self.track_color,

            2,

        )

        # ----------------------------------------------
        # Punto superior
        # ----------------------------------------------

        cv2.circle(

            frame,

            (left + 10, top),

            4,

            self.track_color,

            -1,

        )

        return frame