"""
PlayerMind - Football Domain Models

Modelos del dominio del fútbol.

Estos modelos NO dependen de YOLO, OpenCV ni ByteTrack.
Representan únicamente la lógica del negocio.
"""

from dataclasses import dataclass, field
from typing import List, Optional


# ==========================================================
# Trayectoria
# ==========================================================

@dataclass
class TrajectoryPoint:
    """
    Representa la posición de un jugador
    en un frame determinado.
    """

    frame_number: int

    x: float
    y: float


# ==========================================================
# Jugador
# ==========================================================

@dataclass
class Player:

    # ------------------------------------------------------
    # Información fija
    # ------------------------------------------------------

    name: str

    jersey_number: int

    team: str

    position: str

    # ------------------------------------------------------
    # Estado del tracking
    # ------------------------------------------------------

    current_track_id: Optional[int] = None

    active: bool = False

    # ------------------------------------------------------
    # Estadísticas
    # ------------------------------------------------------

    touches: int = 0

    completed_passes: int = 0

    failed_passes: int = 0

    recoveries: int = 0

    # ------------------------------------------------------
    # Visibilidad
    # ------------------------------------------------------

    first_frame: Optional[int] = None

    last_frame: Optional[int] = None

    frames_visible: int = 0

    # ------------------------------------------------------
    # Posición actual
    # ------------------------------------------------------

    current_x: float = 0.0

    current_y: float = 0.0

    # ------------------------------------------------------
    # Historial
    # ------------------------------------------------------

    trajectory: List[TrajectoryPoint] = field(default_factory=list)

    # ======================================================
    # Tracking
    # ======================================================

    def register_track(self, track_id: int):

        self.current_track_id = track_id

        self.active = True

    def unregister_track(self):

        self.current_track_id = None

        self.active = False

    # ======================================================
    # Posición
    # ======================================================

    def add_position(

        self,

        frame_number: int,

        x: float,

        y: float,

    ):

        if self.first_frame is None:

            self.first_frame = frame_number

        self.last_frame = frame_number

        self.frames_visible += 1

        self.current_x = x

        self.current_y = y

        self.trajectory.append(

            TrajectoryPoint(

                frame_number=frame_number,

                x=x,

                y=y,

            )

        )

    # ======================================================
    # Estadísticas
    # ======================================================

    def add_touch(self):

        self.touches += 1

    def add_completed_pass(self):

        self.completed_passes += 1

    def add_failed_pass(self):

        self.failed_passes += 1

    def add_recovery(self):

        self.recoveries += 1

    # ======================================================
    # Utilidades
    # ======================================================

    @property
    def current_position(self):

        return (

            self.current_x,

            self.current_y,

        )

    @property
    def trajectory_size(self):

        return len(self.trajectory)