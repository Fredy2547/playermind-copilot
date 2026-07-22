"""
PlayerMind - Player Selector

Responsabilidad
---------------

Permite asociar manualmente un jugador conocido
con un TrackID generado por ByteTrack.

Esta es la primera versión.

Más adelante será reemplazada por:

- OCR del dorsal
- ReID (Person Re-Identification)
- Reconocimiento automático mediante IA
"""

from typing import Optional

from .player_registry import PlayerRegistry


class PlayerSelector:

    def __init__(self, registry: PlayerRegistry):

        self.registry = registry

    # ---------------------------------------------------------
    # Asociación manual
    # ---------------------------------------------------------

    def select_player(
        self,
        player_name: str,
        track_id: int,
    ) -> bool:
        """
        Asocia un TrackID con un jugador conocido.

        Returns
        -------
        bool

            True  -> Asociación realizada.
            False -> Jugador inexistente.
        """

        player = self.registry.get(player_name)

        if player is None:
            return False

        self.registry.assign_track(
            player_name,
            track_id
        )

        return True

    # ---------------------------------------------------------
    # Eliminar asociación
    # ---------------------------------------------------------

    def unselect_player(
        self,
        player_name: str,
    ) -> bool:

        player = self.registry.get(player_name)

        if player is None:
            return False

        self.registry.remove_track(player_name)

        return True

    # ---------------------------------------------------------
    # Consultas
    # ---------------------------------------------------------

    def get_selected_track(
        self,
        player_name: str,
    ) -> Optional[int]:

        player = self.registry.get(player_name)

        if player is None:
            return None

        return player.current_track_id

    def is_selected(
        self,
        player_name: str,
    ) -> bool:

        player = self.registry.get(player_name)

        if player is None:
            return False

        return player.current_track_id is not None

    # ---------------------------------------------------------
    # Mostrar jugadores registrados
    # ---------------------------------------------------------

    def print_registered_players(self):

        print()
        print("=" * 60)
        print("REGISTERED PLAYERS")
        print("=" * 60)

        if len(self.registry.players) == 0:

            print("No hay jugadores registrados.")
            return

        for player in self.registry.players.values():

            print()

            print(f"Nombre........... {player.name}")
            print(f"Equipo........... {player.team}")
            print(f"Número........... {player.jersey_number}")
            print(f"Posición......... {player.position}")

            if player.current_track_id is None:

                print("Track............ No asignado")

            else:

                print(f"Track............ {player.current_track_id}")

    # ---------------------------------------------------------
    # Mostrar selección
    # ---------------------------------------------------------

    def print_selection(
        self,
        player_name: str,
    ):

        player = self.registry.get(player_name)

        if player is None:

            print(f"Jugador '{player_name}' no encontrado.")
            return

        print()
        print("=" * 60)
        print("PLAYER SELECTION")
        print("=" * 60)

        print(f"Jugador.......... {player.name}")
        print(f"Equipo........... {player.team}")
        print(f"Número........... {player.jersey_number}")
        print(f"Posición......... {player.position}")

        if player.current_track_id is None:

            print("Track............ No asignado")

        else:

            print(f"Track............ {player.current_track_id}")