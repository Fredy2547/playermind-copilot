from pathlib import Path

from app.services.highlight_generator import HighlightGenerator


print("=" * 40)
print("PLAYERMIND - HIGHLIGHT GENERATOR")
print("=" * 40)

clips_folder = input(
    "Ruta de la carpeta de clips\n"
    "(ej: clips/Torneo Nacional U17A. Kanteranos Vs Fortaleza/Positivo)\n> "
).strip()

folder = Path(clips_folder)

if not folder.exists():
    print()
    print("ERROR")
    print(f"La carpeta no existe:\n{folder}")
    exit(1)

clips = list(folder.glob("*.mp4"))

if not clips:
    print()
    print("ERROR")
    print("No existen videos para unir.")
    exit(1)


match_name = folder.parent.name
category = folder.name.capitalize()

output_name = f"{match_name}_{category}.mp4"

generator = HighlightGenerator()

video = generator.generate_highlights(
    clips_folder=str(folder),
    output_name=output_name,
)

print()
print("=" * 40)
print("PLAYERMIND - HIGHLIGHTS")
print("=" * 40)
print(f"Carpeta origen : {folder}")
print(f"Clips          : {len(clips)}")
print(f"Video generado : {video}")
print("=" * 40)