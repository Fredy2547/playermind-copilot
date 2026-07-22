from typing import Dict
from typing import Optional

from .models import Player


class PlayerRegistry:

    """
    Registro central de jugadores conocidos.

    En esta primera versión el registro es manual.

    Más adelante será alimentado por:

        - OCR
        - ReID
        - IA
        - Configuración del usuario
    """

    def __init__(self):

        self.players: Dict[str, Player] = {}

    # --------------------------------------------------
    # Registro
    # --------------------------------------------------

    def register(self, player: Player):

        self.players[player.name] = player

    # --------------------------------------------------
    # Consultas
    # --------------------------------------------------

    def get(self, name: str) -> Optional[Player]:

        return self.players.get(name)

    def get_by_track(self, track_id: int) -> Optional[Player]:

        for player in self.players.values():

            if player.current_track_id == track_id:
                return player

        return None

    # --------------------------------------------------
    # Asociación Track ↔ Jugador
    # --------------------------------------------------

    def assign_track(

        self,

        player_name: str,

        track_id: int

    ):

        player = self.get(player_name)

        if player is None:
            return

        player.register_track(track_id)

    def remove_track(

        self,

        player_name: str

    ):

        player = self.get(player_name)

        if player is None:
            return

        player.unregister_track()

    # --------------------------------------------------
    # Estadísticas
    # --------------------------------------------------

    def add_touch(self, track_id: int):

        player = self.get_by_track(track_id)

        if player:

            player.add_touch()

    def add_completed_pass(self, track_id: int):

        player = self.get_by_track(track_id)

        if player:

            player.add_completed_pass()

    def add_failed_pass(self, track_id: int):

        player = self.get_by_track(track_id)

        if player:

            player.add_failed_pass()

    def add_recovery(self, track_id: int):

        player = self.get_by_track(track_id)

        if player:

            player.add_recovery()

    # --------------------------------------------------
    # Resumen
    # --------------------------------------------------

    def print_summary(self):

        print()

        print("=" * 60)
        print("PLAYER REGISTRY")
        print("=" * 60)

        for player in self.players.values():

            print()

            print(player.name)

            print(f"Equipo.............. {player.team}")
            print(f"Número.............. {player.jersey_number}")
            print(f"Posición............ {player.position}")

            print(f"Track............... {player.current_track_id}")

            print(f"Toques.............. {player.touches}")

            print(
                f"Pases completos..... "
                f"{player.completed_passes}"
            )

            print(
                f"Pases fallados...... "
                f"{player.failed_passes}"
            )

            print(
                f"Recuperaciones...... "
                f"{player.recoveries}"
            )