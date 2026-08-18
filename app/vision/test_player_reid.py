"""
PlayerMind - test_player_reid.py

PRUEBA EXPERIMENTAL DE RE-IDENTIFICACIÓN VISUAL

Objetivo
--------
Comprobar si un embedding visual preentrenado puede ayudar a
reconocer al jugador #30 entre diferentes TrackID.

IMPORTANTE
----------
Esta prueba NO:

- ejecuta YOLO
- ejecuta OCR
- procesa el MP4
- modifica vision_output.json
- modifica target_player_tracking.json

Utiliza únicamente:

    output/vision_output.json
    output/crops/

VENTANA DE PRUEBA
-----------------
1238s -> 1248s

Dentro de esta ventana sabemos que:

    1242s -> Track 1762 -> #30
    1243s -> Track 2191 -> #30

La prueba utiliza las detecciones OCR confirmadas del #30
como referencias y compara sus embeddings visuales contra
TODOS los crops de jugadores de la ventana.

MODELO
------
Se utiliza ResNet50 preentrenado de torchvision como extractor
de características.

IMPORTANTE:
ResNet50 ImageNet NO es todavía un modelo especializado de
Person Re-Identification.

Esta prueba solamente responde:

    "¿Un embedding visual preentrenado general aporta una
     señal suficientemente fuerte para separar al #30?"

Si funciona razonablemente bien, el siguiente paso será probar
un modelo especializado de ReID.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from torchvision.models import (
    ResNet50_Weights,
    resnet50,
)


# ============================================================
# CONFIGURACIÓN
# ============================================================

INPUT_FILE = Path(
    "output/vision_output.json"
)

CROPS_FOLDER = Path(
    "output/crops"
)

START_SECOND = 1238.0
END_SECOND = 1248.0

TARGET_JERSEY = 30

# No utilizamos el track que ya descartamos manualmente.

EXCLUDED_TRACKS = {
    1334,
}

# Número de candidatos que mostraremos.

TOP_CANDIDATES = 20

# Para evitar comparar muchas veces el mismo TrackID,
# conservamos como máximo un crop por TrackID.

MAX_CANDIDATE_TRACKS = 100


# ============================================================
# MODELO
# ============================================================

DEVICE = torch.device(
    "cuda"
    if torch.cuda.is_available()
    else "cpu"
)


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
# RESOLVER CROP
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

    alternative = (
        CROPS_FOLDER
        /
        path.name
    )

    if alternative.exists():
        return alternative

    # Último intento: buscar por nombre.

    filename = path.name

    for candidate in Path(".").rglob(
        filename
    ):

        if candidate.is_file():

            return candidate

    return None


# ============================================================
# CARGAR MODELO
# ============================================================

def load_model():

    print()
    print(
        "Cargando ResNet50 preentrenado..."
    )

    print(
        f"Device.............. "
        f"{DEVICE}"
    )

    try:

        weights = (
            ResNet50_Weights.DEFAULT
        )

        model = resnet50(
            weights=weights
        )

    except Exception as ex:

        raise RuntimeError(
            "\nNo fue posible cargar los pesos "
            "preentrenados de ResNet50.\n\n"
            "El modelo puede necesitar descargar "
            "los pesos por primera vez.\n\n"
            f"Detalle: {ex}\n"
        )

    # --------------------------------------------------------
    # Quitamos la capa de clasificación.
    #
    # Nos interesa el embedding de características.
    # --------------------------------------------------------

    model.fc = nn.Identity()

    model.eval()

    model.to(
        DEVICE
    )

    preprocess = (
        weights.transforms()
    )

    print(
        "Modelo.............. ResNet50"
    )

    print(
        "Modo................ embedding"
    )

    return (
        model,
        preprocess,
    )


# ============================================================
# CARGAR IMAGEN
# ============================================================

def load_image(
    path: Path,
) -> Image.Image | None:

    try:

        image = Image.open(
            path
        )

        image = image.convert(
            "RGB"
        )

        return image

    except Exception as ex:

        print(
            f"WARNING: no se pudo abrir "
            f"{path}: {ex}"
        )

        return None


# ============================================================
# EMBEDDING
# ============================================================

@torch.no_grad()
def extract_embedding(
    model,
    preprocess,
    image: Image.Image,
) -> np.ndarray:

    tensor = preprocess(
        image
    )

    tensor = tensor.unsqueeze(
        0
    )

    tensor = tensor.to(
        DEVICE
    )

    embedding = model(
        tensor
    )

    embedding = embedding.squeeze(
        0
    )

    embedding = embedding.detach().cpu().numpy()

    # --------------------------------------------------------
    # Normalización L2
    # --------------------------------------------------------

    norm = np.linalg.norm(
        embedding
    )

    if norm > 0:

        embedding = (
            embedding
            /
            norm
        )

    return embedding.astype(
        np.float32
    )


# ============================================================
# SIMILITUD COSENO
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
        -1.0,
        min(
            1.0,
            value,
        ),
    )


# ============================================================
# PREPARAR REFERENCIAS #30
# ============================================================

def get_reference_detections(
    detections: list[
        dict[str, Any]
    ],
) -> list[
    dict[str, Any]
]:

    references = []

    for detection in detections:

        if detection.get(
            "jersey_number"
        ) != TARGET_JERSEY:

            continue

        track_id = detection.get(
            "track_id"
        )

        if track_id is None:
            continue

        try:

            track_id = int(
                track_id
            )

        except (
            TypeError,
            ValueError,
        ):

            continue

        if track_id in EXCLUDED_TRACKS:
            continue

        confidence = float(
            detection.get(
                "jersey_confidence",
                0.0,
            )
        )

        if confidence < 0.60:
            continue

        timestamp = float(
            detection.get(
                "timestamp_seconds",
                0.0,
            )
        )

        crop_path = resolve_crop_path(
            detection
        )

        if crop_path is None:
            continue

        references.append(
            detection
        )

    references.sort(
        key=lambda detection: float(
            detection[
                "timestamp_seconds"
            ]
        )
    )

    return references


# ============================================================
# PREPARAR CANDIDATOS
# ============================================================

def get_candidate_detections(
    detections: list[
        dict[str, Any]
    ],
) -> list[
    dict[str, Any]
]:

    # --------------------------------------------------------
    # Un candidato por TrackID.
    #
    # Preferimos:
    # 1. detección con OCR
    # 2. crop válido
    # 3. cercanía al centro de la ventana
    # --------------------------------------------------------

    grouped: dict[
        int,
        list[
            dict[str, Any]
        ],
    ] = {}

    for detection in detections:

        timestamp = detection.get(
            "timestamp_seconds"
        )

        if timestamp is None:
            continue

        timestamp = float(
            timestamp
        )

        if timestamp < START_SECOND:
            continue

        if timestamp > END_SECOND:
            continue

        track_id = detection.get(
            "track_id"
        )

        if track_id is None:
            continue

        try:

            track_id = int(
                track_id
            )

        except (
            TypeError,
            ValueError,
        ):

            continue

        if track_id in EXCLUDED_TRACKS:
            continue

        crop_path = resolve_crop_path(
            detection
        )

        if crop_path is None:
            continue

        grouped.setdefault(
            track_id,
            [],
        ).append(
            detection
        )

    candidates = []

    window_center = (
        START_SECOND
        +
        END_SECOND
    ) / 2.0

    for track_id, track_detections in (
        grouped.items()
    ):

        def candidate_score(
            detection
        ):

            has_ocr = (
                detection.get(
                    "jersey_number"
                )
                is not None
            )

            ocr_bonus = (
                100000
                if has_ocr
                else 0
            )

            timestamp = float(
                detection[
                    "timestamp_seconds"
                ]
            )

            time_distance = abs(
                timestamp
                -
                window_center
            )

            return (
                -ocr_bonus,
                time_distance,
            )

        track_detections.sort(
            key=candidate_score
        )

        candidates.append(
            track_detections[0]
        )

    return candidates


# ============================================================
# CREAR REFERENCIA PROMEDIO
# ============================================================

def create_reference_embedding(
    reference_embeddings: list[
        np.ndarray
    ],
) -> np.ndarray:

    if not reference_embeddings:

        raise RuntimeError(
            "No existen embeddings de referencia."
        )

    matrix = np.stack(
        reference_embeddings
    )

    average = np.mean(
        matrix,
        axis=0,
    )

    norm = np.linalg.norm(
        average
    )

    if norm > 0:

        average = (
            average
            /
            norm
        )

    return average.astype(
        np.float32
    )


# ============================================================
# SCORE DE REFERENCIAS
# ============================================================

def reference_similarity(
    candidate_embedding: np.ndarray,
    reference_embeddings: list[
        np.ndarray
    ],
) -> tuple[
    float,
    float,
    float,
]:

    similarities = [

        cosine_similarity(
            candidate_embedding,
            reference,
        )

        for reference in reference_embeddings

    ]

    average_similarity = float(
        np.mean(
            similarities
        )
    )

    maximum_similarity = float(
        np.max(
            similarities
        )
    )

    minimum_similarity = float(
        np.min(
            similarities
        )
    )

    return (
        average_similarity,
        maximum_similarity,
        minimum_similarity,
    )


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    print()
    print("=" * 72)
    print(
        "PLAYERMIND - TEST PLAYER RE-ID"
    )
    print("=" * 72)

    print()
    print(
        f"Ventana............. "
        f"{START_SECOND:.2f}s -> "
        f"{END_SECOND:.2f}s"
    )

    print(
        "YOLO................ NO"
    )

    print(
        "OCR................. NO"
    )

    print(
        "MP4................. NO"
    )

    print(
        "Extractor........... ResNet50"
    )

    # --------------------------------------------------------
    # Cargar JSON
    # --------------------------------------------------------

    data = load_json(
        INPUT_FILE
    )

    detections = data.get(
        "detections",
        [],
    )

    print()
    print(
        f"Detecciones totales: "
        f"{len(detections)}"
    )

    # --------------------------------------------------------
    # Modelo
    # --------------------------------------------------------

    model, preprocess = load_model()

    # --------------------------------------------------------
    # Referencias #30
    # --------------------------------------------------------

    references = get_reference_detections(
        detections
    )

    print()
    print("=" * 72)
    print(
        "REFERENCIAS #30"
    )
    print("=" * 72)

    print()

    if not references:

        raise RuntimeError(
            "No se encontraron crops válidos "
            "del jugador #30."
        )

    reference_embeddings = []

    valid_reference_detections = []

    for index, detection in enumerate(
        references,
        start=1,
    ):

        crop_path = resolve_crop_path(
            detection
        )

        if crop_path is None:
            continue

        image = load_image(
            crop_path
        )

        if image is None:
            continue

        embedding = extract_embedding(
            model,
            preprocess,
            image,
        )

        reference_embeddings.append(
            embedding
        )

        valid_reference_detections.append(
            detection
        )

        print(

            f"{index:02d}. "
            f"{float(detection['timestamp_seconds']):7.2f}s "
            f"Track="
            f"{int(detection['track_id']):5d} "
            f"OCR="
            f"{float(detection.get('jersey_confidence', 0.0)):.2f} "
            f"Crop="
            f"{crop_path}"

        )

    if not reference_embeddings:

        raise RuntimeError(
            "No fue posible generar embeddings "
            "para las referencias #30."
        )

    print()
    print(
        f"Referencias válidas: "
        f"{len(reference_embeddings)}"
    )

    # --------------------------------------------------------
    # Referencia promedio
    # --------------------------------------------------------

    average_reference = (
        create_reference_embedding(
            reference_embeddings
        )
    )

    # --------------------------------------------------------
    # Candidatos
    # --------------------------------------------------------

    candidates = get_candidate_detections(
        detections
    )

    print()
    print("=" * 72)
    print(
        "CANDIDATOS"
    )
    print("=" * 72)

    print()
    print(
        f"Tracks candidatos: "
        f"{len(candidates)}"
    )

    if len(candidates) > MAX_CANDIDATE_TRACKS:

        candidates = candidates[
            :MAX_CANDIDATE_TRACKS
        ]

    # --------------------------------------------------------
    # Comparación
    # --------------------------------------------------------

    results = []

    for index, detection in enumerate(
        candidates,
        start=1,
    ):

        crop_path = resolve_crop_path(
            detection
        )

        if crop_path is None:
            continue

        image = load_image(
            crop_path
        )

        if image is None:
            continue

        embedding = extract_embedding(
            model,
            preprocess,
            image,
        )

        similarity_to_average = (
            cosine_similarity(
                embedding,
                average_reference,
            )
        )

        (
            average_similarity,
            maximum_similarity,
            minimum_similarity,
        ) = reference_similarity(
            embedding,
            reference_embeddings,
        )

        timestamp = float(
            detection[
                "timestamp_seconds"
            ]
        )

        track_id = int(
            detection[
                "track_id"
            ]
        )

        jersey_number = detection.get(
            "jersey_number"
        )

        jersey_confidence = float(
            detection.get(
                "jersey_confidence",
                0.0,
            )
        )

        # ----------------------------------------------------
        # Score final experimental
        #
        # Damos más peso al promedio de todas las referencias.
        # ----------------------------------------------------

        final_score = (

            average_similarity
            *
            0.60

            +

            similarity_to_average
            *
            0.40

        )

        results.append({

            "track_id":
                track_id,

            "timestamp":
                timestamp,

            "similarity":
                similarity_to_average,

            "average_similarity":
                average_similarity,

            "maximum_similarity":
                maximum_similarity,

            "minimum_similarity":
                minimum_similarity,

            "final_score":
                final_score,

            "jersey_number":
                jersey_number,

            "jersey_confidence":
                jersey_confidence,

            "crop_path":
                str(
                    crop_path
                ),

        })

    # --------------------------------------------------------
    # Ordenar
    # --------------------------------------------------------

    results.sort(
        key=lambda item:
            item[
                "final_score"
            ],
        reverse=True,
    )

    # --------------------------------------------------------
    # Ranking
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "TOP CANDIDATOS RE-ID"
    )
    print("=" * 72)

    print()

    print(
        "Rank | Track | Tiempo | "
        "Final | Promedio | Máx | OCR"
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

        jersey = result[
            "jersey_number"
        ]

        if jersey is None:

            jersey_text = "-"

        else:

            jersey_text = (
                f"{jersey}"
            )

        print(

            f"{rank:4d} | "
            f"{result['track_id']:5d} | "
            f"{result['timestamp']:7.2f} | "
            f"{result['final_score']:.4f} | "
            f"{result['average_similarity']:.4f} | "
            f"{result['maximum_similarity']:.4f} | "
            f"{jersey_text}"

        )

    # --------------------------------------------------------
    # Referencias conocidas
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "REFERENCIAS CONOCIDAS EN EL RANKING"
    )
    print("=" * 72)

    reference_tracks = {

        int(
            detection[
                "track_id"
            ]
        )

        for detection
        in valid_reference_detections

    }

    for rank, result in enumerate(
        results,
        start=1,
    ):

        if result[
            "track_id"
        ] not in reference_tracks:

            continue

        print(

            f"Track {result['track_id']} "
            f"-> rank {rank} "
            f"score={result['final_score']:.4f} "
            f"tiempo={result['timestamp']:.2f}s "
            f"OCR={result['jersey_number']}"

        )

    # --------------------------------------------------------
    # Dónde quedaron 1762 y 2191
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "CASO CLAVE: TRACK 1762 vs TRACK 2191"
    )
    print("=" * 72)

    for target_track in (
        1762,
        2191,
    ):

        matches = [

            (
                rank,
                result
            )

            for rank, result
            in enumerate(
                results,
                start=1,
            )

            if result[
                "track_id"
            ] == target_track

        ]

        if not matches:

            print()
            print(
                f"Track {target_track}: "
                "NO encontrado."
            )

            continue

        rank, result = matches[0]

        print()
        print(
            f"Track {target_track}"
        )

        print(
            f"  Rank............. "
            f"{rank}"
        )

        print(
            f"  Tiempo........... "
            f"{result['timestamp']:.2f}s"
        )

        print(
            f"  Score............ "
            f"{result['final_score']:.4f}"
        )

        print(
            f"  Promedio......... "
            f"{result['average_similarity']:.4f}"
        )

        print(
            f"  Máximo........... "
            f"{result['maximum_similarity']:.4f}"
        )

        print(
            f"  OCR.............. "
            f"{result['jersey_number']}"
        )

    # --------------------------------------------------------
    # Resumen
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "RESULTADO EXPERIMENTAL"
    )
    print("=" * 72)

    if results:

        best = results[0]

        print()
        print(
            f"Mejor candidato: "
            f"Track {best['track_id']}"
        )

        print(
            f"Score: "
            f"{best['final_score']:.4f}"
        )

        print(
            f"Tiempo: "
            f"{best['timestamp']:.2f}s"
        )

        print(
            f"OCR: "
            f"{best['jersey_number']}"
        )

    print()
    print(
        "IMPORTANTE:"
    )

    print(
        "Este experimento utiliza ResNet50 "
        "ImageNet como extractor visual."
    )

    print(
        "NO es todavía un modelo especializado "
        "de Person Re-ID."
    )

    print(
        "La prueba busca determinar si un embedding "
        "visual preentrenado aporta una señal útil."
    )

    print()
    print("=" * 72)


if __name__ == "__main__":
    main()    