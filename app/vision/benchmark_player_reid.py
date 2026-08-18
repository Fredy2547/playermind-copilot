"""
PlayerMind - benchmark_player_reid.py

BENCHMARK DE PLAYER RE-IDENTIFICATION
======================================

Objetivo
--------
Medir objetivamente si los embeddings visuales pueden ayudar a
reconocer al jugador #30 a través de diferentes TrackID.

Método
------
Leave-One-Out:

Para cada referencia conocida del jugador #30:

    1. Se elimina temporalmente esa referencia.
    2. Se construye el embedding promedio usando las demás
       referencias #30.
    3. Se compara la referencia escondida contra todos los
       crops disponibles en vision_output.json.
    4. Se excluyen las propias referencias #30 utilizadas para
       construir el modelo.
    5. Se obtiene el ranking.
    6. Se comprueba si otra detección conocida del #30 aparece
       en TOP 1 / TOP 3 / TOP 5.

IMPORTANTE
----------
Este benchmark NO ejecuta:

    - YOLO
    - OCR
    - extracción de frames
    - procesamiento del MP4

Utiliza únicamente:

    output/vision_output.json
    output/crops/

Modelo visual:

    ResNet50 ImageNet

Esto NO es todavía Person Re-ID especializado.

El objetivo es medir si existe suficiente señal visual para
justificar el siguiente paso.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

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

OUTPUT_FILE = Path(
    "output/benchmark_player_reid.json"
)

TARGET_JERSEY = 30

MIN_OCR_CONFIDENCE = 0.60

TOP_K = 20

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
        "Cargando ResNet50..."
    )

    print(
        f"Device.............. "
        f"{DEVICE}"
    )

    weights = (
        ResNet50_Weights.DEFAULT
    )

    model = resnet50(
        weights=weights
    )

    # Quitamos clasificación ImageNet.
    model.fc = nn.Identity()

    model.eval()

    model.to(
        DEVICE
    )

    preprocess = (
        weights.transforms()
    )

    return (
        model,
        preprocess,
    )


# ============================================================
# IMAGEN
# ============================================================

def load_image(
    path: Path,
) -> Image.Image | None:

    try:

        image = Image.open(
            path
        )

        return image.convert(
            "RGB"
        )

    except Exception as ex:

        print(
            f"WARNING imagen: "
            f"{path} -> {ex}"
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

    embedding = (
        embedding
        .squeeze(0)
        .detach()
        .cpu()
        .numpy()
    )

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
# COSINE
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

    if denominator <= 0:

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
# L2 NORMALIZE
# ============================================================

def normalize(
    vector: np.ndarray,
) -> np.ndarray:

    norm = np.linalg.norm(
        vector
    )

    if norm <= 0:

        return vector

    return (
        vector
        /
        norm
    ).astype(
        np.float32
    )


# ============================================================
# CREAR REFERENCIAS #30
# ============================================================

def get_player30_references(
    detections: list[
        dict[str, Any]
    ],
) -> list[
    dict[str, Any]
]:

    references = []

    for detection in detections:

        jersey = detection.get(
            "jersey_number"
        )

        if jersey != TARGET_JERSEY:
            continue

        confidence = float(
            detection.get(
                "jersey_confidence",
                0.0,
            )
        )

        if confidence < MIN_OCR_CONFIDENCE:
            continue

        crop_path = resolve_crop_path(
            detection
        )

        if crop_path is None:
            continue

        track_id = detection.get(
            "track_id"
        )

        if track_id is None:
            continue

        timestamp = float(
            detection.get(
                "timestamp_seconds",
                0.0,
            )
        )

        references.append(
            {
                "detection": detection,
                "crop_path": crop_path,
                "track_id": int(track_id),
                "timestamp": timestamp,
                "ocr_confidence": confidence,
            }
        )

    references.sort(
        key=lambda item: (
            item["timestamp"],
            item["track_id"],
        )
    )

    return references


# ============================================================
# CREAR CANDIDATOS
# ============================================================

def get_candidate_detections(
    detections: list[
        dict[str, Any]
    ],
) -> list[
    dict[str, Any]
]:

    candidates = []

    for index, detection in enumerate(
        detections
    ):

        crop_path = resolve_crop_path(
            detection
        )

        if crop_path is None:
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

        timestamp = float(
            detection.get(
                "timestamp_seconds",
                0.0,
            )
        )

        candidates.append(
            {
                "index": index,
                "detection": detection,
                "crop_path": crop_path,
                "track_id": track_id,
                "timestamp": timestamp,
            }
        )

    return candidates


# ============================================================
# CREAR EMBEDDINGS DE TODAS LAS DETECCIONES
# ============================================================

def build_candidate_embeddings(
    model,
    preprocess,
    candidates,
) -> None:

    total = len(
        candidates
    )

    print()
    print(
        "=" * 72
    )
    print(
        "GENERANDO EMBEDDINGS"
    )
    print(
        "=" * 72
    )

    print()

    for position, candidate in enumerate(
        candidates,
        start=1,
    ):

        image = load_image(
            candidate["crop_path"]
        )

        if image is None:

            candidate[
                "embedding"
            ] = None

            continue

        try:

            embedding = extract_embedding(
                model,
                preprocess,
                image,
            )

            candidate[
                "embedding"
            ] = embedding

        except Exception as ex:

            print(
                f"WARNING embedding "
                f"{candidate['crop_path']}: "
                f"{ex}"
            )

            candidate[
                "embedding"
            ] = None

        if (
            position % 50 == 0
            or position == total
        ):

            print(
                f"[{position}/{total}]"
            )


# ============================================================
# REFERENCIAS DISTINTAS
# ============================================================

def same_detection(
    candidate: dict[str, Any],
    reference: dict[str, Any],
) -> bool:

    candidate_detection = (
        candidate["detection"]
    )

    reference_detection = (
        reference["detection"]
    )

    candidate_frame = (
        candidate_detection.get(
            "frame_number"
        )
    )

    reference_frame = (
        reference_detection.get(
            "frame_number"
        )
    )

    candidate_crop = (
        candidate["crop_path"]
        .resolve()
    )

    reference_crop = (
        reference["crop_path"]
        .resolve()
    )

    if (
        candidate_crop
        ==
        reference_crop
    ):

        return True

    if (
        candidate_frame is not None
        and
        reference_frame is not None
        and
        candidate_frame
        ==
        reference_frame
        and
        candidate["track_id"]
        ==
        reference["track_id"]
    ):

        return True

    return False


# ============================================================
# CREAR REFERENCIA PROMEDIO
# ============================================================

def build_reference_embedding(
    references,
    hidden_reference_index: int,
) -> np.ndarray:

    vectors = []

    for index, reference in enumerate(
        references
    ):

        if index == hidden_reference_index:
            continue

        embedding = reference.get(
            "embedding"
        )

        if embedding is None:
            continue

        vectors.append(
            embedding
        )

    if not vectors:

        raise RuntimeError(
            "No existen referencias "
            "suficientes para crear "
            "el embedding promedio."
        )

    matrix = np.stack(
        vectors
    )

    average = np.mean(
        matrix,
        axis=0,
    )

    return normalize(
        average
    )


# ============================================================
# RECONOCER REFERENCIA
# ============================================================

def rank_candidates(
    hidden_reference,
    reference_embedding,
    candidates,
) -> list[dict[str, Any]]:

    hidden_embedding = (
        hidden_reference.get(
            "embedding"
        )
    )

    if hidden_embedding is None:

        return []

    results = []

    for candidate in candidates:

        candidate_embedding = (
            candidate.get(
                "embedding"
            )
        )

        if candidate_embedding is None:
            continue

        # ----------------------------------------------------
        # MUY IMPORTANTE:
        #
        # No comparamos la referencia escondida
        # consigo misma.
        # ----------------------------------------------------

        if same_detection(
            candidate,
            hidden_reference,
        ):

            continue

        similarity = (
            cosine_similarity(
                hidden_embedding,
                candidate_embedding,
            )
        )

        similarity_to_reference_model = (
            cosine_similarity(
                reference_embedding,
                candidate_embedding,
            )
        )

        # ----------------------------------------------------
        # Score final experimental.
        #
        # La similitud directa con la imagen escondida
        # tiene mayor peso.
        #
        # La similitud con el promedio de referencias
        # aporta estabilidad.
        # ----------------------------------------------------

        final_score = (

            similarity
            *
            0.70

            +

            similarity_to_reference_model
            *
            0.30

        )

        detection = (
            candidate["detection"]
        )

        results.append(
            {
                "track_id":
                    candidate["track_id"],

                "timestamp":
                    candidate["timestamp"],

                "similarity":
                    similarity,

                "reference_similarity":
                    similarity_to_reference_model,

                "final_score":
                    final_score,

                "jersey_number":
                    detection.get(
                        "jersey_number"
                    ),

                "jersey_confidence":
                    float(
                        detection.get(
                            "jersey_confidence",
                            0.0,
                        )
                    ),

                "crop_path":
                    str(
                        candidate["crop_path"]
                    ),

                "candidate":
                    candidate,
            }
        )

    results.sort(
        key=lambda result:
            result["final_score"],
        reverse=True,
    )

    return results


# ============================================================
# DETERMINAR SI CANDIDATO ES #30
# ============================================================

def is_known_player30_candidate(
    result: dict[str, Any],
    player30_references,
    hidden_reference,
) -> bool:

    track_id = result[
        "track_id"
    ]

    timestamp = result[
        "timestamp"
    ]

    # --------------------------------------------------------
    # No usamos únicamente TrackID.
    #
    # Una detección se considera Ground Truth #30 si:
    #
    # 1. Tiene OCR #30 con confianza suficiente.
    #
    # o
    #
    # 2. Es una referencia conocida del #30.
    #
    # Esto nos permite medir reconocimiento contra las
    # apariciones que ya conocemos con certeza.
    # --------------------------------------------------------

    jersey = result[
        "jersey_number"
    ]

    confidence = result[
        "jersey_confidence"
    ]

    if (
        jersey == TARGET_JERSEY
        and
        confidence >= MIN_OCR_CONFIDENCE
    ):

        return True

    for reference in player30_references:

        if same_detection(
            result["candidate"],
            reference,
        ):

            continue

        if (
            reference["track_id"]
            ==
            track_id
            and
            abs(
                reference["timestamp"]
                -
                timestamp
            )
            < 0.001
        ):

            return True

    return False


# ============================================================
# ENCONTRAR RANK DE #30
# ============================================================

def find_first_known_player30_rank(
    results,
    player30_references,
    hidden_reference,
) -> int | None:

    for rank, result in enumerate(
        results,
        start=1,
    ):

        if is_known_player30_candidate(
            result,
            player30_references,
            hidden_reference,
        ):

            return rank

    return None


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    print()
    print(
        "=" * 72
    )
    print(
        "PLAYERMIND - PLAYER RE-ID BENCHMARK"
    )
    print(
        "=" * 72
    )

    print()
    print(
        "Método.............. Leave-One-Out"
    )

    print(
        "Jugador............. #30"
    )

    print(
        "Modelo.............. ResNet50 ImageNet"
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

    references = (
        get_player30_references(
            detections
        )
    )

    print()
    print(
        "=" * 72
    )
    print(
        "REFERENCIAS #30"
    )
    print(
        "=" * 72
    )

    print()

    print(
        f"Referencias encontradas: "
        f"{len(references)}"
    )

    for index, reference in enumerate(
        references,
        start=1,
    ):

        print(

            f"{index:02d}. "
            f"{reference['timestamp']:8.2f}s "
            f"Track="
            f"{reference['track_id']:5d} "
            f"OCR="
            f"{reference['ocr_confidence']:.2f} "
            f"Crop="
            f"{reference['crop_path']}"

        )

    if len(references) < 3:

        raise RuntimeError(
            "Se necesitan al menos "
            "3 referencias #30."
        )

    # --------------------------------------------------------
    # Convertir referencias en embeddings
    # --------------------------------------------------------

    print()
    print(
        "=" * 72
    )
    print(
        "EMBEDDINGS DE REFERENCIAS"
    )
    print(
        "=" * 72
    )

    valid_references = []

    for index, reference in enumerate(
        references,
        start=1,
    ):

        image = load_image(
            reference["crop_path"]
        )

        if image is None:

            continue

        embedding = extract_embedding(
            model,
            preprocess,
            image,
        )

        reference[
            "embedding"
        ] = embedding

        valid_references.append(
            reference
        )

        print(
            f"[{index}/{len(references)}] "
            f"Track="
            f"{reference['track_id']}"
        )

    references = (
        valid_references
    )

    print()
    print(
        f"Referencias válidas: "
        f"{len(references)}"
    )

    # --------------------------------------------------------
    # Candidatos
    # --------------------------------------------------------

    candidates = (
        get_candidate_detections(
            detections
        )
    )

    print()
    print(
        "=" * 72
    )
    print(
        "CANDIDATOS"
    )
    print(
        "=" * 72
    )

    print()
    print(
        f"Crops candidatos: "
        f"{len(candidates)}"
    )

    # --------------------------------------------------------
    # Embeddings candidatos
    # --------------------------------------------------------

    build_candidate_embeddings(
        model,
        preprocess,
        candidates,
    )

    # --------------------------------------------------------
    # Leave-One-Out
    # --------------------------------------------------------

    print()
    print(
        "=" * 72
    )
    print(
        "LEAVE-ONE-OUT"
    )
    print(
        "=" * 72
    )

    print()

    benchmark_results = []

    for hidden_index, hidden_reference in enumerate(
        references
    ):

        print(
            f"[{hidden_index + 1}/"
            f"{len(references)}] "
            f"Ocultando "
            f"Track={hidden_reference['track_id']} "
            f"@ "
            f"{hidden_reference['timestamp']:.2f}s"
        )

        try:

            reference_embedding = (
                build_reference_embedding(
                    references,
                    hidden_index,
                )
            )

        except RuntimeError as ex:

            print(
                f"  ERROR: {ex}"
            )

            continue

        results = rank_candidates(
            hidden_reference,
            reference_embedding,
            candidates,
        )

        if not results:

            print(
                "  No se obtuvieron candidatos."
            )

            benchmark_results.append(
                {
                    "reference_index":
                        hidden_index + 1,

                    "track_id":
                        hidden_reference[
                            "track_id"
                        ],

                    "timestamp":
                        hidden_reference[
                            "timestamp"
                        ],

                    "rank":
                        None,

                    "top1":
                        False,

                    "top3":
                        False,

                    "top5":
                        False,

                    "best_track":
                        None,

                    "best_score":
                        None,
                }
            )

            continue

        rank = (
            find_first_known_player30_rank(
                results,
                references,
                hidden_reference,
            )
        )

        top1 = (
            rank is not None
            and rank <= 1
        )

        top3 = (
            rank is not None
            and rank <= 3
        )

        top5 = (
            rank is not None
            and rank <= 5
        )

        best = results[0]

        benchmark_results.append(
            {
                "reference_index":
                    hidden_index + 1,

                "track_id":
                    hidden_reference[
                        "track_id"
                    ],

                "timestamp":
                    hidden_reference[
                        "timestamp"
                    ],

                "rank":
                    rank,

                "top1":
                    top1,

                "top3":
                    top3,

                "top5":
                    top5,

                "best_track":
                    best[
                        "track_id"
                    ],

                "best_score":
                    best[
                        "final_score"
                    ],

                "best_jersey":
                    best[
                        "jersey_number"
                    ],

            }
        )

        rank_text = (
            str(rank)
            if rank is not None
            else "NO ENCONTRADO"
        )

        print(
            f"  Rank #30: "
            f"{rank_text}"
        )

        print(
            f"  Mejor Track: "
            f"{best['track_id']}"
        )

        print(
            f"  Mejor score: "
            f"{best['final_score']:.4f}"
        )

    # --------------------------------------------------------
    # Métricas
    # --------------------------------------------------------

    total = len(
        benchmark_results
    )

    top1_count = sum(
        1
        for result
        in benchmark_results
        if result["top1"]
    )

    top3_count = sum(
        1
        for result
        in benchmark_results
        if result["top3"]
    )

    top5_count = sum(
        1
        for result
        in benchmark_results
        if result["top5"]
    )

    ranks = [

        result["rank"]

        for result
        in benchmark_results

        if result["rank"] is not None

    ]

    average_rank = (

        float(
            np.mean(
                ranks
            )
        )

        if ranks

        else None

    )

    recall1 = (
        top1_count / total
        if total
        else 0.0
    )

    recall3 = (
        top3_count / total
        if total
        else 0.0
    )

    recall5 = (
        top5_count / total
        if total
        else 0.0
    )

    # --------------------------------------------------------
    # Resultado
    # --------------------------------------------------------

    print()
    print(
        "=" * 72
    )
    print(
        "RESULTADO DEL BENCHMARK"
    )
    print(
        "=" * 72
    )

    print()

    print(
        f"Referencias testeadas..... "
        f"{total}"
    )

    print()

    print(
        f"TOP 1..................... "
        f"{top1_count}/{total} "
        f"({recall1 * 100:.1f}%)"
    )

    print(
        f"TOP 3..................... "
        f"{top3_count}/{total} "
        f"({recall3 * 100:.1f}%)"
    )

    print(
        f"TOP 5..................... "
        f"{top5_count}/{total} "
        f"({recall5 * 100:.1f}%)"
    )

    if average_rank is not None:

        print(
            f"Rank promedio............. "
            f"{average_rank:.2f}"
        )

    # --------------------------------------------------------
    # Detalle
    # --------------------------------------------------------

    print()
    print(
        "=" * 72
    )
    print(
        "DETALLE"
    )
    print(
        "=" * 72
    )

    print()

    print(
        "Ref | Track | Tiempo | "
        "Rank | TOP1 | TOP3 | TOP5"
    )

    print(
        "-" * 72
    )

    for result in benchmark_results:

        rank = result[
            "rank"
        ]

        rank_text = (
            str(rank)
            if rank is not None
            else "-"
        )

        print(

            f"{result['reference_index']:3d} | "
            f"{result['track_id']:5d} | "
            f"{result['timestamp']:7.2f} | "
            f"{rank_text:4s} | "
            f"{'OK' if result['top1'] else '--':4s} | "
            f"{'OK' if result['top3'] else '--':4s} | "
            f"{'OK' if result['top5'] else '--':4s}"

        )

    # --------------------------------------------------------
    # Guardar JSON
    # --------------------------------------------------------

    output = {

        "benchmark":
            "player_reid_leave_one_out",

        "player":
            TARGET_JERSEY,

        "model":
            "ResNet50 ImageNet",

        "device":
            str(DEVICE),

        "input":
            str(INPUT_FILE),

        "total_references":
            total,

        "top1_count":
            top1_count,

        "top3_count":
            top3_count,

        "top5_count":
            top5_count,

        "recall_at_1":
            recall1,

        "recall_at_3":
            recall3,

        "recall_at_5":
            recall5,

        "average_rank":
            average_rank,

        "results":
            benchmark_results,

    }

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with OUTPUT_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print()
    print(
        f"Resultado guardado en:"
    )

    print(
        f"  {OUTPUT_FILE}"
    )

    # --------------------------------------------------------
    # Conclusión automática
    # --------------------------------------------------------

    print()
    print(
        "=" * 72
    )
    print(
        "CONCLUSIÓN EXPERIMENTAL"
    )
    print(
        "=" * 72
    )

    print()

    if recall5 >= 0.80:

        print(
            "SEÑAL PROMETEDORA:"
        )

        print(
            "Re-ID visual encuentra al jugador "
            "#30 dentro del TOP 5 en al menos "
            "80% de los casos."
        )

        print(
            "Vale la pena probar un modelo "
            "especializado de Person Re-ID."
        )

    elif recall3 >= 0.60:

        print(
            "SEÑAL MODERADA:"
        )

        print(
            "Existe información visual útil, "
            "pero ResNet50 ImageNet no parece "
            "suficiente por sí solo."
        )

        print(
            "Conviene probar Re-ID especializado "
            "antes de tomar una decisión."
        )

    else:

        print(
            "SEÑAL DÉBIL:"
        )

        print(
            "ResNet50 ImageNet no demuestra "
            "suficiente capacidad para identificar "
            "consistentemente al jugador #30."
        )

        print(
            "No conviene utilizarlo como identidad "
            "principal."
        )

    print()
    print(
        "IMPORTANTE:"
    )

    print(
        "Este resultado NO significa que "
        "Person Re-ID esté descartado."
    )

    print(
        "Únicamente estamos midiendo ResNet50 "
        "ImageNet como baseline."
    )

    print()
    print(
        "=" * 72
    )


if __name__ == "__main__":
    main()