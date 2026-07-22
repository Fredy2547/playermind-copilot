"""
PlayerMind - Match Engine

Responsabilidad
---------------

Orquestar el análisis de un partido de fútbol.

El MatchEngine NO realiza detección de objetos.
NO ejecuta YOLO.
NO ejecuta ByteTrack.

Su trabajo consiste en coordinar la información proveniente
del Vision Engine y construir el modelo lógico del partido.

Pipeline

Vision Engine
    ↓
Detections
    ↓
FootballPlayerTracker
    ↓
MatchEngine
    ↓
Touch Detector
Pass Detector
Recovery Detector
Report Generator
"""

from typing import Optional

import supervision as sv

from .player_registry import PlayerRegistry
from .player_tracker import FootballPlayerTracker


class MatchEngine:

    def __init__(
        self,
        registry: PlayerRegistry,
        player_tracker: FootballPlayerTracker,
    ):

        self.registry = registry
        self.player_tracker = player_tracker

        self.current_frame = 0

        self.ball_position = None
        self.ball_owner = None

        self.total_frames = 0

        self.total_touches = 0
        self.total_passes = 0
        self.total_recoveries = 0

    # ---------------------------------------------------------
    # Procesamiento principal
    # ---------------------------------------------------------

    def process_frame(
        self,
        detections: sv.Detections,
    ):

        self.current_frame += 1
        self.total_frames += 1

        #
        # 1. Actualizar jugadores
        #
        self.player_tracker.update(detections)

        #
        # 2. (Futuro)
        # Actualizar balón
        #

        #
        # 3. (Futuro)
        # Detectar toques
        #

        #
        # 4. (Futuro)
        # Detectar pases
        #

        #
        # 5. (Futuro)
        # Detectar recuperaciones
        #

    # ---------------------------------------------------------
    # Registro de eventos
    # ---------------------------------------------------------

    def register_touch(
        self,
        track_id: int,
    ):

        self.registry.add_touch(track_id)

        self.total_touches += 1

    def register_completed_pass(
        self,
        track_id: int,
    ):

        self.registry.add_completed_pass(track_id)

        self.total_passes += 1

    def register_failed_pass(
        self,
        track_id: int,
    ):

        self.registry.add_failed_pass(track_id)

        self.total_passes += 1

    def register_recovery(
        self,
        track_id: int,
    ):

        self.registry.add_recovery(track_id)

        self.total_recoveries += 1

    # ---------------------------------------------------------
    # Información
    # ---------------------------------------------------------

    def get_player(self, name: str):

        return self.registry.get(name)

    def get_player_track(self, name: str):

        return self.player_tracker.get_track(name)

    def get_ball_owner(self):

        return self.ball_owner

    # ---------------------------------------------------------
    # Debug
    # ---------------------------------------------------------

    def print_summary(self):

        print()

        print("=" * 60)
        print("PLAYERMIND MATCH ENGINE")
        print("=" * 60)

        print(f"Frames procesados..... {self.total_frames}")
        print(f"Toques................ {self.total_touches}")
        print(f"Pases................. {self.total_passes}")
        print(f"Recuperaciones........ {self.total_recoveries}")

        print()

        self.registry.print_summary()