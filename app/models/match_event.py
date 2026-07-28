from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class MatchEvent:
    """
    Representa un evento del partido.

    Categoria:
        Positivo
        Negativo

    Ejemplos:
        Recuperación
        Pase
        Remate
        Asistencia
        Gol
    """

    minute: int
    second: int
    cat: str
    event: str
