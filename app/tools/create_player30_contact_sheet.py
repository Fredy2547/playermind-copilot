
"""
PlayerMind - Create Player #30 Contact Sheet

Utiliza exclusivamente los datos ya procesados en:

    output/vision_output.json

Busca las detecciones donde EasyOCR identificó el dorsal #30
y utiliza el crop_path existente para construir una hoja visual.

NO ejecuta:

    - YOLO
    - EasyOCR
    - FFmpeg
    - procesamiento del video

Objetivo:
--------

Poder comprobar visualmente si los diferentes TrackID que
reportaron #30 corresponden realmente al mismo jugador.

Salida:

    output/player30_contact_sheet.jpg

Cada tarjeta muestra:

    - imagen del jugador
    - TrackID
    - segundo
    - frame
    - confianza OCR
"""


from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np


# ============================================================
# CONFIGURACIÓN
# ============================================================

INPUT_FILE = Path(
    "output/vision_output.json"
)

OUTPUT_FILE = Path(
    "output/player30_contact_sheet.jpg"
)

TARGET_JERSEY = 30

MIN_OCR_CONFIDENCE = 0.50

# Número de columnas
COLUMNS = 4

# Tamaño de cada tarjeta
CARD_WIDTH = 360
CARD_HEIGHT = 320

# Márgenes
MARGIN = 20

# Fondo de la hoja
BACKGROUND = 240


# ============================================================
# JSON
# ============================================================


def load_json(
    path: Path,
) -> dict:

    if not path.exists():

        raise FileNotFoundError(
            f"No existe el archivo:\n{path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


# ============================================================
# RESOLVER CROP PATH
# ============================================================


def resolve_crop_path(
    crop_path_value: str | None,
) -> Path | None:

    if not crop_path_value:

        return None

    path = Path(
        crop_path_value
    )

    # --------------------------------------------------------
    # Caso 1:
    # El path ya funciona desde la raíz del proyecto.
    # --------------------------------------------------------

    if path.exists():

        return path

    # --------------------------------------------------------
    # Caso 2:
    # El JSON tiene un path relativo y debemos probar
    # relativo a la raíz del proyecto.
    # --------------------------------------------------------

    project_root = Path.cwd()

    candidate = (
        project_root
        /
        path
    )

    if candidate.exists():

        return candidate

    # --------------------------------------------------------
    # Caso 3:
    # Normalizar separadores.
    # --------------------------------------------------------

    normalized = Path(
        str(crop_path_value)
        .replace("\\", "/")
    )

    candidate = (
        project_root
        /
        normalized
    )

    if candidate.exists():

        return candidate

    return None


# ============================================================
# OBTENER CANDIDATOS
# ============================================================


def get_candidates(
    data: dict,
) -> list[dict]:

    detections = data.get(
        "detections",
        [],
    )

    candidates = []

    for detection in detections:

        jersey = detection.get(
            "jersey_number"
        )

        confidence = float(
            detection.get(
                "jersey_confidence",
                0.0,
            )
        )

        if jersey != TARGET_JERSEY:

            continue

        if confidence < MIN_OCR_CONFIDENCE:

            continue

        crop_path = resolve_crop_path(

            detection.get(
                "crop_path"
            )

        )

        if crop_path is None:

            print(
                "WARNING: crop no encontrado:"
            )

            print(
                f"  Track : "
                f"{detection.get('track_id')}"
            )

            print(
                f"  Tiempo: "
                f"{detection.get('timestamp_seconds')}"
            )

            print(
                f"  Crop  : "
                f"{detection.get('crop_path')}"
            )

            continue

        item = dict(
            detection
        )

        item[
            "_crop_path"
        ] = crop_path

        candidates.append(
            item
        )

    # --------------------------------------------------------
    # Ordenar por tiempo
    # --------------------------------------------------------

    candidates.sort(

        key=lambda item: (

            float(
                item.get(
                    "timestamp_seconds",
                    0.0,
                )
            )

        )

    )

    return candidates


# ============================================================
# REDIMENSIONAR IMAGEN
# ============================================================


def resize_to_fit(
    image,
    max_width: int,
    max_height: int,
):

    height, width = (
        image.shape[:2]
    )

    if (
        width <= 0
        or height <= 0
    ):

        return image

    scale = min(

        max_width / width,

        max_height / height,

    )

    scale = min(
        scale,
        1.0,
    )

    new_width = max(
        1,
        int(
            width * scale
        ),
    )

    new_height = max(
        1,
        int(
            height * scale
        ),
    )

    return cv2.resize(

        image,

        (
            new_width,
            new_height,
        ),

        interpolation=cv2.INTER_AREA,

    )


# ============================================================
# TEXTO
# ============================================================


def draw_text(
    image,
    text: str,
    position: tuple[int, int],
    scale: float = 0.65,
    thickness: int = 2,
):

    cv2.putText(

        image,

        text,

        position,

        cv2.FONT_HERSHEY_SIMPLEX,

        scale,

        (20, 20, 20),

        thickness,

        cv2.LINE_AA,

    )


# ============================================================
# CREAR TARJETA
# ============================================================


def create_card(
    detection: dict,
) -> np.ndarray:

    card = np.full(

        (
            CARD_HEIGHT,
            CARD_WIDTH,
            3,
        ),

        BACKGROUND,

        dtype=np.uint8,

    )

    crop_path = detection[
        "_crop_path"
    ]

    image = cv2.imread(
        str(crop_path)
    )

    if image is None:

        draw_text(

            card,

            "ERROR AL ABRIR CROP",

            (
                20,
                80,
            ),

            0.7,

            2,

        )

        return card

    # --------------------------------------------------------
    # Imagen
    # --------------------------------------------------------

    image_area_width = (
        CARD_WIDTH - 20
    )

    image_area_height = 230

    image = resize_to_fit(

        image,

        image_area_width,

        image_area_height,

    )

    image_height, image_width = (
        image.shape[:2]
    )

    x = (
        CARD_WIDTH
        -
        image_width
    ) // 2

    y = 10

    card[
        y:y + image_height,
        x:x + image_width
    ] = image

    # --------------------------------------------------------
    # Información
    # --------------------------------------------------------

    track_id = detection.get(
        "track_id",
        "?",
    )

    timestamp = float(
        detection.get(
            "timestamp_seconds",
            0.0,
        )
    )

    frame = detection.get(
        "frame_number",
        "?",
    )

    confidence = float(
        detection.get(
            "jersey_confidence",
            0.0,
        )
    )

    draw_text(

        card,

        f"Track: {track_id}",

        (
            12,
            258,
        ),

        0.65,

        2,

    )

    draw_text(

        card,

        f"Tiempo: {timestamp:.2f}s",

        (
            145,
            258,
        ),

        0.55,

        2,

    )

    draw_text(

        card,

        f"Frame: {frame}",

        (
            12,
            288,
        ),

        0.55,

        2,

    )

    draw_text(

        card,

        f"OCR #30: {confidence:.2f}",

        (
            145,
            288,
        ),

        0.55,

        2,

    )

    return card


# ============================================================
# CREAR CONTACT SHEET
# ============================================================


def create_contact_sheet(
    candidates: list[dict],
) -> np.ndarray:

    if not candidates:

        raise RuntimeError(
            "No existen candidatos #30 "
            "con crop disponible."
        )

    rows = (
        len(candidates)
        +
        COLUMNS
        -
        1
    ) // COLUMNS

    sheet_width = (

        COLUMNS
        *
        CARD_WIDTH

        +

        (COLUMNS + 1)
        *
        MARGIN

    )

    sheet_height = (

        rows
        *
        CARD_HEIGHT

        +

        (rows + 1)
        *
        MARGIN

    )

    sheet = np.full(

        (
            sheet_height,
            sheet_width,
            3,
        ),

        BACKGROUND,

        dtype=np.uint8,

    )

    for index, detection in enumerate(
        candidates
    ):

        card = create_card(
            detection
        )

        row = (
            index
            //
            COLUMNS
        )

        column = (
            index
            %
            COLUMNS
        )

        x = (

            MARGIN
            +
            column
            *
            (
                CARD_WIDTH
                +
                MARGIN
            )

        )

        y = (

            MARGIN
            +
            row
            *
            (
                CARD_HEIGHT
                +
                MARGIN
            )

        )

        sheet[
            y:y + CARD_HEIGHT,
            x:x + CARD_WIDTH
        ] = card

    return sheet


# ============================================================
# MAIN
# ============================================================


def main():

    print()
    print("=" * 72)
    print(
        "PLAYERMIND - PLAYER #30 CONTACT SHEET"
    )
    print("=" * 72)

    # --------------------------------------------------------
    # Cargar
    # --------------------------------------------------------

    data = load_json(
        INPUT_FILE
    )

    # --------------------------------------------------------
    # Candidatos
    # --------------------------------------------------------

    candidates = get_candidates(
        data
    )

    print()
    print(
        f"Detecciones OCR #30 : "
        f"{len(candidates)}"
    )

    if not candidates:

        raise RuntimeError(
            "No se encontraron "
            "crops para el dorsal #30."
        )

    # --------------------------------------------------------
    # Mostrar resumen
    # --------------------------------------------------------

    print()

    for index, detection in enumerate(
        candidates,
        start=1,
    ):

        print(

            f"{index:02d}. "
            f"Track={detection.get('track_id'):>5} "
            f"Tiempo="
            f"{float(detection.get('timestamp_seconds', 0.0)):>8.2f}s "
            f"OCR="
            f"{float(detection.get('jersey_confidence', 0.0)):.2f} "
            f"Crop="
            f"{detection['_crop_path']}"

        )

    # --------------------------------------------------------
    # Crear
    # --------------------------------------------------------

    sheet = create_contact_sheet(
        candidates
    )

    # --------------------------------------------------------
    # Guardar
    # --------------------------------------------------------

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    success = cv2.imwrite(

        str(OUTPUT_FILE),

        sheet,

    )

    if not success:

        raise RuntimeError(
            "No fue posible guardar "
            f"{OUTPUT_FILE}"
        )

    # --------------------------------------------------------
    # Resultado
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "RESULTADO"
    )
    print("=" * 72)

    print(
        f"Candidatos incluidos : "
        f"{len(candidates)}"
    )

    print(
        f"Columnas             : "
        f"{COLUMNS}"
    )

    print(
        f"Archivo generado     : "
        f"{OUTPUT_FILE}"
    )

    print("=" * 72)


if __name__ == "__main__":

    main()