from pathlib import Path

from app.services.video_inspector import VideoInspector


print("=" * 50)
print("PLAYERMIND - VIDEO INSPECTOR")
print("=" * 50)


#video_path = Path(
#    "videos/2026-08-09 20-41-06.mp4"
#)

video_path = Path(
    "videos/#envivo ATLETICO GALICIA vs FORTALEZA CEIF ⧸⧸ NACIONAL SUB 17 INTERCLUBES DIFUTBOL⧸⧸ [DQ5XAvBFeng].webm"
)

if not video_path.exists():

    print()
    print("ERROR")
    print(f"No existe el video:")
    print(video_path)
    raise SystemExit(1)


print()
print(f"Video: {video_path}")
print()


inspector = VideoInspector()

metadata = inspector.inspect(
    video_path
)


print()
print("=" * 50)
print("RESULTADO")
print("=" * 50)

print(metadata)

print()
print("=" * 50)
print("PRUEBA FINALIZADA")
print("=" * 50)