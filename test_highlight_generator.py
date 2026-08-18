from pathlib import Path

from app.services.highlight_generator import HighlightGenerator


print("=" * 60)
print("PLAYERMIND - HIGHLIGHT GENERATOR")
print("=" * 60)
print()

clips_folder = input(
    "Ruta de la carpeta de clips\n"
    "(Ej: clips/VIERA_30/U17A_Fortaleza_Vs_Millonarios/Negativo)\n"
    "> "
).strip()

folder = Path(clips_folder)


# =========================================================
# VALIDAR CARPETA
# =========================================================

if not folder.exists():

    print()
    print("ERROR")
    print(
        f"La carpeta no existe:\n"
        f"{folder}"
    )

    raise SystemExit(1)


if not folder.is_dir():

    print()
    print("ERROR")
    print(
        f"La ruta no es una carpeta:\n"
        f"{folder}"
    )

    raise SystemExit(1)


# =========================================================
# BUSCAR CLIPS
# =========================================================

clips = sorted(
    folder.glob("*.mp4")
)


if not clips:

    print()
    print("ERROR")
    print(
        "No existen videos para unir."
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
    f"Carpeta origen : "
    f"{folder}"
)

print(
    f"Clips          : "
    f"{len(clips)}"
)

print(
    f"Jugador        : "
    f"{folder.parents[1].name}"
)

print(
    f"Partido        : "
    f"{folder.parent.name}"
)

print(
    f"Categoría      : "
    f"{folder.name}"
)

print("=" * 60)
print()


# =========================================================
# GENERADOR
# =========================================================

generator = HighlightGenerator()


# =========================================================
# GENERAR HIGHLIGHTS
# =========================================================

video = generator.generate_highlights(
    clips_folder=folder,
)


# =========================================================
# RESULTADO
# =========================================================

print()
print("=" * 60)
print("PLAYERMIND - HIGHLIGHTS")
print("=" * 60)

print(
    f"Carpeta origen : "
    f"{folder}"
)

print(
    f"Clips          : "
    f"{len(clips)}"
)

print(
    f"Video generado : "
    f"{video}"
)

print("=" * 60)