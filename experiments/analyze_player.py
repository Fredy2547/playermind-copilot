"""
PlayerMind

Primer experimento completo.

Objetivo
--------
1. Cargar un partido.
2. Registrar el jugador que queremos seguir.
3. Ejecutar todo el pipeline.
4. Mostrar el resumen final.

Este script será el punto de entrada para el MVP.
"""

from pathlib import Path

from app.football.analysis_session import AnalysisSession
from app.football.models import Player


# ==========================================================
# Configuración
# ==========================================================

VIDEO_PATH = Path(
    "videos/Torneo Nacional U17A. Fortaleza Vs Santa Fe.mp4"
)


# ==========================================================
# Jugador a analizar
# ==========================================================

PLAYER = Player(
    name="Sebas Viera",
    team="Fortaleza",
    jersey_number=30,
    position="Volante",
)


# ==========================================================
# Programa principal
# ==========================================================

def main():

    session = AnalysisSession()

    try:

        #
        # Cargar video
        #
        session.load_video(VIDEO_PATH)

        #
        # Registrar jugador
        #
        session.register_player(PLAYER)

        print()
        print("=" * 60)
        print("PLAYERMIND")
        print("=" * 60)
        print(f"Video............. {VIDEO_PATH.name}")
        print(f"Jugador........... {PLAYER.name}")
        print(f"Número............ {PLAYER.jersey_number}")
        print()

        #
        # Ejecutar análisis
        #
        session.run()

        #
        # Mostrar resultados
        #
        session.print_summary()

    finally:

        session.close()


if __name__ == "__main__":
    main()