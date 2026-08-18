from pathlib import Path
import importlib.util

from app.models.match_event import MatchEvent
from app.services.video_clipper import VideoClipper


def parse_events(text: str) -> list[MatchEvent]:
    """
    Convierte el texto MATCH_EVENTS en una lista de MatchEvent.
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
                f"Formato inválido:\n{line}\n\n"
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


print("=" * 45)
print("PLAYERMIND - CLIP GENERATOR")
print("=" * 45)

video_name = input(
    "Nombre del video:\n"
    "(Ej: Torneo Nacional U17A. Kanteranos Vs Fortaleza.mp4)\n> "
).strip()

video_path = Path("videos") / video_name

if not video_path.exists():
    print()
    print("ERROR")
    print(f"No existe el video:\n{video_path}")
    raise SystemExit(1)

event_file = Path("events") / f"{video_path.stem}.py"

if not event_file.exists():
    print()
    print("ERROR")
    print(f"No existe el archivo de eventos:\n{event_file}")
    raise SystemExit(1)

spec = importlib.util.spec_from_file_location(
    "match_events",
    event_file,
)

module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

if not hasattr(module, "MATCH_EVENTS"):
    print()
    print("ERROR")
    print("El archivo de eventos no contiene MATCH_EVENTS.")
    raise SystemExit(1)

events = parse_events(module.MATCH_EVENTS)

clipper = VideoClipper()

clips = clipper.extract_clips(
    video_path=str(video_path),
    events=events,
)

print()
print("=" * 45)
print("PLAYERMIND - CLIPS")
print("=" * 45)
print(f"Video              : {video_name}")
print(f"Archivo eventos    : {event_file.name}")
print(f"Eventos procesados : {len(events)}")
print(f"Clips generados    : {len(clips)}")
print()

for clip in clips:
    print(clip)

print()
print("=" * 45)
print("Proceso finalizado")
print("=" * 45)