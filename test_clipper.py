from pathlib import Path
import importlib.util

from app.services.video_clipper import VideoClipper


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

events = module.events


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