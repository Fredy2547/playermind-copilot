from pathlib import Path
import importlib.util

from app.models.match_event import MatchEvent
from app.services.video_clipper import VideoClipper


def parse_events(text: str) -> list[MatchEvent]:
    """
    Convierte el contenido de MATCH_EVENTS
    en una lista de MatchEvent.

    Formato esperado:

        minuto:segundo:categoria:evento

    Ejemplo:

        43:02:Positivo:Salida
        54:23:Negativo:Perdida
    """

    events = []

    # Permite usar ';' o saltos de línea
    text = text.replace(";", "\n")

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        # Ignorar comentarios
        if line.startswith("#"):
            continue

        parts = line.split(":", 3)

        if len(parts) != 4:
            raise ValueError(
                f"Formato inválido:\n"
                f"{line}\n\n"
                "Formato esperado:\n"
                "minuto:segundo:categoria:evento"
            )

        minute, second, cat, event = parts

        events.append(
            MatchEvent(
                minute=int(minute),
                second=int(second),
                cat=cat.strip(),
                event=event.strip(),
            )
        )

    return events


# =========================================================
# PLAYERMIND
# =========================================================

print()
print("=" * 60)
print("PLAYERMIND - GENERADOR DE CLIPS")
print("=" * 60)
print()


# =========================================================
# DATOS DEL JUGADOR
# =========================================================

player_name = input(
    "Jugador:\n> "
).strip()

if not player_name:

    print()
    print("ERROR")
    print("Debe ingresar el nombre del jugador.")
    raise SystemExit(1)


player_number_text = input(
    "Número:\n> "
).strip()

try:

    player_number = int(
        player_number_text
    )

except ValueError:

    print()
    print("ERROR")
    print(
        "El número de camiseta debe ser numérico."
    )

    raise SystemExit(1)


# =========================================================
# PARTIDO
# =========================================================

match_name = input(
    "Partido:\n> "
).strip()

if not match_name:

    print()
    print("ERROR")
    print("Debe ingresar el nombre del partido.")
    raise SystemExit(1)


# =========================================================
# VIDEO
# =========================================================

video_name = input(
    "Video:\n"
    "(Ej: Fortaleza.mp4)\n> "
).strip()

video_path = Path(
    "videos"
) / video_name


if not video_path.exists():

    print()
    print("ERROR")
    print(
        f"No existe el video:\n"
        f"{video_path}"
    )

    raise SystemExit(1)


# =========================================================
# ARCHIVO DE EVENTOS
# =========================================================

event_file_name = input(
    "Archivo de eventos:\n"
    "(Ej: Fortaleza.py)\n> "
).strip()

event_file = Path(
    "events"
) / event_file_name


if not event_file.exists():

    print()
    print("ERROR")
    print(
        f"No existe el archivo de eventos:\n"
        f"{event_file}"
    )

    raise SystemExit(1)


# =========================================================
# MOSTRAR CONFIGURACIÓN
# =========================================================

print()
print("=" * 60)
print("CONFIGURACIÓN")
print("=" * 60)

print(
    f"Jugador       : "
    f"{player_name.upper()} #{player_number}"
)

print(
    f"Partido       : "
    f"{match_name}"
)

print(
    f"Video         : "
    f"{video_path}"
)

print(
    f"Eventos       : "
    f"{event_file}"
)

print("=" * 60)
print()


# =========================================================
# CARGAR ARCHIVO DE EVENTOS
# =========================================================

spec = importlib.util.spec_from_file_location(
    "match_events",
    event_file,
)

if spec is None or spec.loader is None:

    print()
    print("ERROR")
    print(
        "No fue posible cargar el archivo "
        "de eventos."
    )

    raise SystemExit(1)


module = importlib.util.module_from_spec(
    spec
)

spec.loader.exec_module(
    module
)


# =========================================================
# VALIDAR MATCH_EVENTS
# =========================================================

if not hasattr(
    module,
    "MATCH_EVENTS",
):

    print()
    print("ERROR")
    print(
        "El archivo de eventos "
        "no contiene MATCH_EVENTS."
    )

    raise SystemExit(1)


# =========================================================
# CONVERTIR EVENTOS
# =========================================================

events = parse_events(
    module.MATCH_EVENTS
)


if not events:

    print()
    print("ERROR")
    print(
        "El archivo de eventos "
        "no contiene eventos."
    )

    raise SystemExit(1)


# =========================================================
# MOSTRAR EVENTOS
# =========================================================

print()
print("=" * 60)
print("EVENTOS A PROCESAR")
print("=" * 60)

for event in events:

    print(
        f"{event.minute:02d}:"
        f"{event.second:02d} | "
        f"{event.cat:<10} | "
        f"{event.event}"
    )

print("=" * 60)
print()


# =========================================================
# GENERAR CLIPS
# =========================================================

clipper = VideoClipper(
    player_name=player_name,
    player_number=player_number,
    match_name=match_name,
)

clips = clipper.extract_clips(
    video_path=video_path,
    events=events,
)


# =========================================================
# RESULTADO
# =========================================================

print()
print("=" * 60)
print("PLAYERMIND - CLIPS GENERADOS")
print("=" * 60)

print(
    f"Jugador           : "
    f"{player_name.upper()} #{player_number}"
)

print(
    f"Partido           : "
    f"{match_name}"
)

print(
    f"Video             : "
    f"{video_path.name}"
)

print(
    f"Archivo eventos   : "
    f"{event_file.name}"
)

print(
    f"Eventos procesados: "
    f"{len(events)}"
)

print(
    f"Clips generados   : "
    f"{len(clips)}"
)

print()

for clip in clips:

    print(
        f"  {clip}"
    )

print()
print("=" * 60)
print("Proceso finalizado")
print("=" * 60)