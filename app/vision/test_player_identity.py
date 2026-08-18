"""
PlayerMind - test_player_identity.py

PRUEBA RÁPIDA DE IDENTIDAD VISUAL DEL JUGADOR #30

Objetivo
--------

Comprobar si podemos encontrar visualmente al mismo jugador
#30 alrededor de una detección OCR confirmada, SIN volver
a ejecutar YOLO ni OCR.

La prueba utiliza:

    output/vision_output.json

y los crops que ya existen en:

    output/crops/

Prueba por defecto:

    Ancla: 1242 segundos
    Ventana: +/- 10 segundos

La prueba:

1. Busca una detección OCR #30 confirmada en el segundo elegido.
2. Utiliza su crop como referencia.
3. Busca todos los jugadores detectados alrededor de
   esa aparición.
4. Compara visualmente los crops mediante características
   simples de imagen.
5. Muestra los candidatos ordenados por similitud.

IMPORTANTE
----------

Esto NO pretende ser todavía el Identity Engine definitivo.

Es únicamente un experimento rápido para responder:

    "¿La apariencia visual del jugador puede ayudarnos
     a reconocerlo cuando el dorsal no está visible?"

No modifica vision_output.json.
No modifica target_player_tracking.json.
No procesa el MP4.
No ejecuta YOLO.
No ejecuta OCR.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np


# ============================================================
# CONFIGURACIÓN
# ============================================================

INPUT_FILE = Path(
    "output/vision_output.json"
)

CROPS_FOLDER = Path(
    "output/crops"
)

# ------------------------------------------------------------
# Ancla que vamos a estudiar.
#
# Tenemos una lectura OCR #30 con confianza 1.00
# en 1242 segundos.
# ------------------------------------------------------------

ANCHOR_SECOND = 1242.0

# Ventana alrededor del ancla.

WINDOW_BEFORE = 10.0
WINDOW_AFTER = 10.0

# Número máximo de candidatos que mostramos.

TOP_CANDIDATES = 15

# Tamaño normalizado utilizado para comparar imágenes.

IMAGE_WIDTH = 128
IMAGE_HEIGHT = 256


# ============================================================
# JSON
# ============================================================

def load_json(
    path: Path,
) -> dict[str, Any]:

    if not path.exists():

        raise FileNotFoundError(
            f"No existe:\n{path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


# ============================================================
# DISTANCIA EUCLIDIANA
# ============================================================

def euclidean_distance(
    first: np.ndarray,
    second: np.ndarray,
) -> float:

    return float(
        np.linalg.norm(
            first - second
        )
    )


# ============================================================
# HISTOGRAMA DE COLOR
# ============================================================

def color_histogram(
    image: np.ndarray,
) -> np.ndarray:

    hsv = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2HSV,
    )

    histogram = cv2.calcHist(
        [hsv],
        [0, 1],
        None,
        [16, 16],
        [0, 180, 0, 256],
    )

    cv2.normalize(
        histogram,
        histogram,
    )

    return histogram.flatten()


# ============================================================
# CARACTERÍSTICAS VISUALES
# ============================================================

def extract_features(
    image: np.ndarray,
) -> np.ndarray:

    if image is None:
        raise ValueError(
            "Imagen inválida."
        )

    # --------------------------------------------------------
    # Normalizar tamaño
    # --------------------------------------------------------

    image = cv2.resize(
        image,
        (
            IMAGE_WIDTH,
            IMAGE_HEIGHT,
        ),
        interpolation=cv2.INTER_AREA,
    )

    # --------------------------------------------------------
    # Histograma de color
    # --------------------------------------------------------

    histogram = color_histogram(
        image
    )

    # --------------------------------------------------------
    # Imagen en escala de grises
    # --------------------------------------------------------

    gray = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY,
    )

    gray = cv2.resize(
        gray,
        (
            32,
            64,
        ),
        interpolation=cv2.INTER_AREA,
    )

    gray = gray.astype(
        np.float32
    )

    gray /= 255.0

    # --------------------------------------------------------
    # Bordes
    # --------------------------------------------------------

    edges = cv2.Canny(
        (
            gray * 255
        ).astype(
            np.uint8
        ),
        50,
        150,
    )

    edges = cv2.resize(
        edges,
        (
            16,
            32,
        ),
        interpolation=cv2.INTER_AREA,
    )

    edges = edges.astype(
        np.float32
    )

    edges /= 255.0

    # --------------------------------------------------------
    # Combinar características
    # --------------------------------------------------------

    histogram = histogram.astype(
        np.float32
    )

    # Normalizar histograma.

    histogram_norm = (
        histogram
        /
        (
            np.linalg.norm(
                histogram
            )
            + 1e-8
        )
    )

    gray_flat = gray.flatten()

    edges_flat = edges.flatten()

    features = np.concatenate(
        [
            histogram_norm,
            gray_flat,
            edges_flat,
        ]
    )

    return features.astype(
        np.float32
    )


# ============================================================
# SIMILITUD
# ============================================================

def cosine_similarity(
    first: np.ndarray,
    second: np.ndarray,
) -> float:

    denominator = (

        np.linalg.norm(first)
        *
        np.linalg.norm(second)

    )

    if denominator == 0:
        return 0.0

    value = float(

        np.dot(
            first,
            second,
        )
        /
        denominator

    )

    return max(
        0.0,
        min(
            1.0,
            value,
        ),
    )


# ============================================================
# DISTANCIA ENTRE CENTROS
# ============================================================

def center_distance(
    first: list[float],
    second: list[float],
) -> float:

    return math.hypot(

        first[0] - second[0],

        first[1] - second[1],

    )


# ============================================================
# ENCONTRAR ANCLA
# ============================================================

def find_anchor(
    detections: list[
        dict[str, Any]
    ],
) -> dict[str, Any]:

    candidates = []

    for detection in detections:

        if detection.get(
            "jersey_number"
        ) != 30:

            continue

        confidence = float(
            detection.get(
                "jersey_confidence",
                0.0,
            )
        )

        if confidence < 0.90:
            continue

        timestamp = float(
            detection[
                "timestamp_seconds"
            ]
        )

        difference = abs(
            timestamp
            -
            ANCHOR_SECOND
        )

        candidates.append(
            (
                difference,
                confidence,
                detection,
            )
        )

    if not candidates:

        raise RuntimeError(
            "No se encontró una lectura OCR "
            f"#30 cerca de {ANCHOR_SECOND}s."
        )

    # Preferimos:
    # 1. cercanía temporal
    # 2. mayor confianza OCR

    candidates.sort(
        key=lambda item: (
            item[0],
            -item[1],
        )
    )

    return candidates[0][2]


# ============================================================
# ENCONTRAR CROP
# ============================================================

def resolve_crop_path(
    detection: dict[str, Any],
) -> Path | None:

    crop_path = detection.get(
        "crop_path"
    )

    if not crop_path:
        return None

    path = Path(
        crop_path
    )

    if path.exists():
        return path

    # --------------------------------------------------------
    # Algunas rutas pueden venir relativas a otra raíz.
    # Intentamos buscar únicamente por nombre.
    # --------------------------------------------------------

    filename = path.name

    alternative = (
        CROPS_FOLDER
        /
        filename
    )

    if alternative.exists():
        return alternative

    return None


# ============================================================
# CARGAR IMAGEN
# ============================================================

def load_crop(
    detection: dict[str, Any],
) -> tuple[
    np.ndarray | None,
    Path | None,
]:

    path = resolve_crop_path(
        detection
    )

    if path is None:
        return (
            None,
            None,
        )

    image = cv2.imread(
        str(path)
    )

    if image is None:
        return (
            None,
            path,
        )

    return (
        image,
        path,
    )


# ============================================================
# CANDIDATOS
# ============================================================

def build_candidates(
    detections: list[
        dict[str, Any]
    ],
    anchor: dict[str, Any],
) -> list[
    dict[str, Any]
]:

    anchor_time = float(
        anchor[
            "timestamp_seconds"
        ]
    )

    start_time = (
        anchor_time
        -
        WINDOW_BEFORE
    )

    end_time = (
        anchor_time
        +
        WINDOW_AFTER
    )

    candidates = []

    for detection in detections:

        timestamp = float(
            detection[
                "timestamp_seconds"
            ]
        )

        if timestamp < start_time:
            continue

        if timestamp > end_time:
            continue

        # No usamos el mismo registro como candidato.

        if (
            detection[
                "frame_number"
            ]
            ==
            anchor[
                "frame_number"
            ]
        ):
            continue

        # Track excluido previamente como falso OCR.

        if detection.get(
            "track_id"
        ) == 1334:

            continue

        # Necesitamos TrackID para poder estudiar
        # continuidad posteriormente.

        if detection.get(
            "track_id"
        ) is None:

            continue

        candidates.append(
            detection
        )

    return candidates


# ============================================================
# AGRUPAR POR TRACK
# ============================================================

def group_by_track(
    detections: list[
        dict[str, Any]
    ],
) -> dict[
    int,
    list[
        dict[str, Any]
    ],
]:

    grouped: dict[
        int,
        list[
            dict[str, Any]
        ],
    ] = {}

    for detection in detections:

        track_id = detection.get(
            "track_id"
        )

        if track_id is None:
            continue

        grouped.setdefault(
            int(track_id),
            [],
        ).append(
            detection
        )

    return grouped


# ============================================================
# MEJOR CROP POR TRACK
# ============================================================

def choose_best_crop(
    detections: list[
        dict[str, Any]
    ],
    anchor_time: float,
) -> tuple[
    dict[str, Any] | None,
    np.ndarray | None,
    Path | None,
]:

    best_detection = None
    best_image = None
    best_path = None

    best_score = float(
        "inf"
    )

    for detection in detections:

        image, path = load_crop(
            detection
        )

        if image is None:
            continue

        timestamp = float(
            detection[
                "timestamp_seconds"
            ]
        )

        time_distance = abs(
            timestamp
            -
            anchor_time
        )

        # Preferimos detecciones cercanas al ancla.

        if time_distance < best_score:

            best_score = (
                time_distance
            )

            best_detection = (
                detection
            )

            best_image = image

            best_path = path

    return (
        best_detection,
        best_image,
        best_path,
    )


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    print()
    print("=" * 72)
    print(
        "PLAYERMIND - TEST PLAYER IDENTITY"
    )
    print("=" * 72)

    print()
    print(
        "Esta prueba NO ejecuta YOLO ni OCR."
    )

    print(
        f"Ancla objetivo...... "
        f"{ANCHOR_SECOND:.2f}s"
    )

    print(
        f"Ventana............. "
        f"-{WINDOW_BEFORE:.0f}s / "
        f"+{WINDOW_AFTER:.0f}s"
    )

    print()

    # --------------------------------------------------------
    # Cargar datos
    # --------------------------------------------------------

    data = load_json(
        INPUT_FILE
    )

    detections = data.get(
        "detections",
        [],
    )

    print(
        f"Detecciones cargadas: "
        f"{len(detections)}"
    )

    # --------------------------------------------------------
    # Buscar ancla
    # --------------------------------------------------------

    anchor = find_anchor(
        detections
    )

    anchor_time = float(
        anchor[
            "timestamp_seconds"
        ]
    )

    anchor_track = anchor.get(
        "track_id"
    )

    print()
    print("=" * 72)
    print(
        "ANCLA #30"
    )
    print("=" * 72)

    print(
        f"Tiempo.............. "
        f"{anchor_time:.2f}s"
    )

    print(
        f"Frame............... "
        f"{anchor['frame_number']}"
    )

    print(
        f"Track............... "
        f"{anchor_track}"
    )

    print(
        f"OCR................. "
        f"{anchor.get('jersey_confidence', 0.0):.2f}"
    )

    anchor_image, anchor_path = (
        load_crop(
            anchor
        )
    )

    if anchor_image is None:

        raise RuntimeError(
            "No fue posible cargar el crop "
            "del ancla #30.\n"
            f"Crop: {anchor.get('crop_path')}"
        )

    print(
        f"Crop................ "
        f"{anchor_path}"
    )

    # --------------------------------------------------------
    # Características del jugador conocido
    # --------------------------------------------------------

    anchor_features = (
        extract_features(
            anchor_image
        )
    )

    # --------------------------------------------------------
    # Candidatos
    # --------------------------------------------------------

    candidates = build_candidates(
        detections,
        anchor,
    )

    print()
    print(
        f"Candidatos en ventana: "
        f"{len(candidates)}"
    )

    # --------------------------------------------------------
    # Agrupar por TrackID
    # --------------------------------------------------------

    grouped = group_by_track(
        candidates
    )

    print(
        f"Tracks candidatos.... "
        f"{len(grouped)}"
    )

    # --------------------------------------------------------
    # Comparar cada track
    # --------------------------------------------------------

    results = []

    for track_id, track_detections in (
        grouped.items()
    ):

        best_detection, best_image, best_path = (
            choose_best_crop(
                track_detections,
                anchor_time,
            )
        )

        if best_detection is None:
            continue

        features = extract_features(
            best_image
        )

        similarity = cosine_similarity(
            anchor_features,
            features,
        )

        time_difference = abs(

            float(
                best_detection[
                    "timestamp_seconds"
                ]
            )
            -
            anchor_time

        )

        spatial_distance = center_distance(

            anchor[
                "center"
            ],

            best_detection[
                "center"
            ],

        )

        results.append({

            "track_id":
                track_id,

            "timestamp_seconds":
                float(
                    best_detection[
                        "timestamp_seconds"
                    ]
                ),

            "frame_number":
                int(
                    best_detection[
                        "frame_number"
                    ]
                ),

            "similarity":
                similarity,

            "time_difference":
                time_difference,

            "spatial_distance":
                spatial_distance,

            "jersey_number":
                best_detection.get(
                    "jersey_number"
                ),

            "jersey_confidence":
                float(
                    best_detection.get(
                        "jersey_confidence",
                        0.0,
                    )
                ),

            "crop_path":
                str(
                    best_path
                )
                if best_path
                else None,

        })

    # --------------------------------------------------------
    # Ordenar por similitud
    # --------------------------------------------------------

    results.sort(
        key=lambda item: (
            item["similarity"]
        ),
        reverse=True,
    )

    # --------------------------------------------------------
    # Mostrar resultados
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "TOP CANDIDATOS POR SIMILITUD VISUAL"
    )
    print("=" * 72)

    print()

    print(
        "Rank | Track | Tiempo | Similitud | "
        "Distancia | OCR"
    )

    print(
        "-" * 72
    )

    for rank, result in enumerate(
        results[
            :TOP_CANDIDATES
        ],
        start=1,
    ):

        print(

            f"{rank:4d} | "
            f"{result['track_id']:5d} | "
            f"{result['timestamp_seconds']:7.2f} | "
            f"{result['similarity']:.4f}    | "
            f"{result['spatial_distance']:9.1f} | "
            f"{result['jersey_number']}"

        )

    # --------------------------------------------------------
    # Resumen
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "MEJORES CANDIDATOS"
    )
    print("=" * 72)

    for rank, result in enumerate(
        results[:5],
        start=1,
    ):

        print()

        print(
            f"{rank}. "
            f"Track {result['track_id']}"
        )

        print(
            f"   Tiempo...... "
            f"{result['timestamp_seconds']:.2f}s"
        )

        print(
            f"   Similitud... "
            f"{result['similarity']:.4f}"
        )

        print(
            f"   Distancia... "
            f"{result['spatial_distance']:.1f}px"
        )

        print(
            f"   OCR......... "
            f"{result['jersey_number']} "
            f"("
            f"{result['jersey_confidence']:.2f}"
            ")"
        )

        print(
            f"   Crop........ "
            f"{result['crop_path']}"
        )

    # --------------------------------------------------------
    # Conclusión experimental
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "PRUEBA COMPLETADA"
    )
    print("=" * 72)

    if results:

        best = results[0]

        print()
        print(
            "Mejor candidato:"
        )

        print(
            f"  Track........ "
            f"{best['track_id']}"
        )

        print(
            f"  Similitud.... "
            f"{best['similarity']:.4f}"
        )

        print(
            f"  Tiempo....... "
            f"{best['timestamp_seconds']:.2f}s"
        )

        print()
        print(
            "IMPORTANTE:"
        )

        print(
            "La similitud visual obtenida en esta "
            "prueba NO es todavía un porcentaje de "
            "identidad del jugador."
        )

        print(
            "La utilizaremos únicamente para saber "
            "si la apariencia visual aporta una señal "
            "útil para el Identity Engine."
        )

    else:

        print()
        print(
            "No se encontraron candidatos con crops "
            "válidos en la ventana analizada."
        )

    print()
    print("=" * 72)


if __name__ == "__main__":
    main()