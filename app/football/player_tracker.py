"""
PlayerMind - Football Player Tracker

Mantiene la identidad lógica de un jugador
durante todo el partido.

No realiza tracking visual.

Utiliza los TrackID generados por ByteTrack
para actualizar el modelo Player.
"""

from typing import Optional

import supervision as sv

from .models import Player
from .player_registry import PlayerRegistry


class FootballPlayerTracker:

    def __init__(

        self,

        registry: PlayerRegistry,

    ):

        self.registry = registry

        self.current_frame = 0

    # ======================================================
    # Asociación manual
    # ======================================================

    def assign_player(

        self,

        player_name: str,

        track_id: int,

    ):

        self.registry.assign_track(

            player_name,

            track_id,

        )

    # ======================================================
    # Actualización
    # ======================================================

    def update(

        self,

        detections: sv.Detections,

    ):

        self.current_frame += 1

        if detections.tracker_id is None:

            return

        for index, track_id in enumerate(

            detections.tracker_id

        ):

            player = self.registry.get_by_track(

                int(track_id)

            )

            if player is None:

                continue

            x1, y1, x2, y2 = detections.xyxy[index]

            center_x = (x1 + x2) / 2

            center_y = (y1 + y2) / 2

            player.add_position(

                frame_number=self.current_frame,

                x=center_x,

                y=center_y,

            )

    # ======================================================
    # Consultas
    # ======================================================

    def get_player(

        self,

        name: str,

    ) -> Optional[Player]:

        return self.registry.get(name)

    def get_track(

        self,

        name: str,

    ) -> Optional[int]:

        player = self.registry.get(name)

        if player is None:

            return None

        return player.current_track_id

    def is_visible(

        self,

        name: str,

    ) -> bool:

        player = self.registry.get(name)

        if player is None:

            return False

        return player.active

    # ======================================================
    # Debug
    # ======================================================

    def print_player(

        self,

        name: str,

    ):

        player = self.registry.get(name)

        if player is None:

            print("Jugador no encontrado.")

            return

        print()

        print("=" * 60)

        print(player.name)

        print("=" * 60)

        print(f"Track................. {player.current_track_id}")

        print(f"Visible............... {player.active}")

        print(f"Frames visibles....... {player.frames_visible}")

        print(

            f"Posición actual....... "

            f"({player.current_x:.1f}, "

            f"{player.current_y:.1f})"

        )

        print(

            f"Puntos trayectoria.... "

            f"{player.trajectory_size}"

        )