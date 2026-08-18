"""
PlayerMind - Analyze Player #30 Candidates

Analiza los TrackID que contienen evidencia OCR del dorsal #30.

NO ejecuta:
    - YOLO
    - EasyOCR
    - FFmpeg
    - procesamiento del video

Trabaja exclusivamente con:

    output/vision_output.json

Objetivo
--------

Determinar si diferentes TrackID que contienen OCR #30
pueden corresponder al mismo jugador.

Para cada TrackID candidato calcula:

    - inicio
    - fin
    - duración
    - número de detecciones
    - número de OCR #30
    - confianza OCR
    - centro inicial
    - centro final
    - centro promedio

Además analiza pares de tracks que se solapan temporalmente:

    - duración del solapamiento
    - distancia mínima entre centros
    - distancia promedio
    - IoU máximo
    - IoU promedio
    - distancia normalizada

Esto NO decide todavía quién es Sebas.

Es una herramienta de diagnóstico para diseñar correctamente
la siguiente versión del Player Identity Resolver.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any


# ============================================================
# CONFIGURACIÓN
# ============================================================

INPUT_FILE = Path(
    "output/vision_output.json"
)

OUTPUT_FILE = Path(
    "output/player30_candidates_analysis.json"
)

TARGET_JERSEY = 30

MIN_OCR_CONFIDENCE = 0.50

# Solo analizamos pares cuyo solapamiento temporal
# sea al menos de este valor.
MIN_OVERLAP_SECONDS = 1.0


# ============================================================
# JSON
# ============================================================


def load_json(
    path: Path,
) -> dict[str, Any]:

    if not path.exists():

        raise FileNotFoundError(
            f"No existe el archivo:\n{path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


def save_json(
    path: Path,
    data: dict[str, Any],
) -> None:

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with path.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
        )


# ============================================================
# GEOMETRÍA
# ============================================================


def distance(
    first: list[float],
    second: list[float],
) -> float:

    return math.hypot(
        first[0] - second[0],
        first[1] - second[1],
    )


def bbox_diagonal(
    bbox: list[float],
) -> float:

    return max(
        1.0,
        math.hypot(
            bbox[2],
            bbox[3],
        ),
    )


def bbox_iou(
    first: list[float],
    second: list[float],
) -> float:

    """
    Bbox format:

        [x, y, width, height]
    """

    fx, fy, fw, fh = first
    sx, sy, sw, sh = second

    fx2 = fx + fw
    fy2 = fy + fh

    sx2 = sx + sw
    sy2 = sy + sh

    ix1 = max(
        fx,
        sx,
    )

    iy1 = max(
        fy,
        sy,
    )

    ix2 = min(
        fx2,
        sx2,
    )

    iy2 = min(
        fy2,
        sy2,
    )

    iw = max(
        0.0,
        ix2 - ix1,
    )

    ih = max(
        0.0,
        iy2 - iy1,
    )

    intersection = iw * ih

    if intersection <= 0:

        return 0.0

    area_first = (
        max(0.0, fw)
        *
        max(0.0, fh)
    )

    area_second = (
        max(0.0, sw)
        *
        max(0.0, sh)
    )

    union = (
        area_first
        +
        area_second
        -
        intersection
    )

    if union <= 0:

        return 0.0

    return intersection / union


# ============================================================
# NORMALIZACIÓN
# ============================================================


def normalize_detection(
    detection: dict[str, Any],
) -> dict[str, Any]:

    result = dict(
        detection
    )

    result["frame_number"] = int(
        result["frame_number"]
    )

    result["timestamp_seconds"] = float(
        result["timestamp_seconds"]
    )

    result["track_id"] = result.get(
        "track_id"
    )

    center = result.get(
        "center"
    )

    if (
        not center
        or len(center) != 2
    ):

        raise ValueError(
            "Detección sin center válido."
        )

    result["center"] = [
        float(center[0]),
        float(center[1]),
    ]

    bbox = result.get(
        "bbox"
    )

    if (
        not bbox
        or len(bbox) != 4
    ):

        raise ValueError(
            "Detección sin bbox válido."
        )

    result["bbox"] = [
        float(bbox[0]),
        float(bbox[1]),
        float(bbox[2]),
        float(bbox[3]),
    ]

    result["confidence"] = float(
        result.get(
            "confidence",
            0.0,
        )
    )

    result["jersey_confidence"] = float(
        result.get(
            "jersey_confidence",
            0.0,
        )
    )

    jersey = result.get(
        "jersey_number"
    )

    if jersey is not None:

        try:

            result["jersey_number"] = int(
                jersey
            )

        except (
            TypeError,
            ValueError,
        ):

            result["jersey_number"] = None

    return result


# ============================================================
# AGRUPACIÓN POR TRACK
# ============================================================


def build_track_index(
    detections: list[
        dict[str, Any]
    ],
) -> dict[
    int,
    list[dict[str, Any]],
]:

    tracks: dict[
        int,
        list[dict[str, Any]],
    ] = {}

    for detection in detections:

        track_id = detection.get(
            "track_id"
        )

        if track_id is None:
            continue

        track_id = int(
            track_id
        )

        tracks.setdefault(
            track_id,
            [],
        ).append(
            detection
        )

    for track_detections in tracks.values():

        track_detections.sort(
            key=lambda d: (
                d[
                    "timestamp_seconds"
                ]
            )
        )

    return tracks


# ============================================================
# OCR #30
# ============================================================


def is_valid_ocr30(
    detection: dict[str, Any],
) -> bool:

    return (

        detection.get(
            "jersey_number"
        )
        ==
        TARGET_JERSEY

        and

        detection.get(
            "jersey_confidence",
            0.0,
        )
        >=
        MIN_OCR_CONFIDENCE

    )


# ============================================================
# TRACK SUMMARY
# ============================================================


def build_track_summary(
    track_id: int,
    detections: list[
        dict[str, Any]
    ],
) -> dict[str, Any]:

    detections = sorted(

        detections,

        key=lambda d: (
            d[
                "timestamp_seconds"
            ]
        ),

    )

    first = detections[0]

    last = detections[-1]

    ocr30 = [

        detection

        for detection
        in detections

        if is_valid_ocr30(
            detection
        )

    ]

    ocr_confidences = [

        float(
            detection.get(
                "jersey_confidence",
                0.0,
            )
        )

        for detection
        in ocr30

    ]

    centers = [

        detection[
            "center"
        ]

        for detection
        in detections

    ]

    average_center = [

        sum(
            center[0]
            for center
            in centers
        )
        /
        len(centers),

        sum(
            center[1]
            for center
            in centers
        )
        /
        len(centers),

    ]

    return {

        "track_id": track_id,

        "first_second": first[
            "timestamp_seconds"
        ],

        "last_second": last[
            "timestamp_seconds"
        ],

        "duration_seconds": (

            last[
                "timestamp_seconds"
            ]
            -
            first[
                "timestamp_seconds"
            ]

        ),

        "first_frame": first[
            "frame_number"
        ],

        "last_frame": last[
            "frame_number"
        ],

        "detections": len(
            detections
        ),

        "ocr30_count": len(
            ocr30
        ),

        "ocr30_confidences": (
            ocr_confidences
        ),

        "ocr30_max_confidence": (

            max(
                ocr_confidences
            )

            if ocr_confidences

            else 0.0

        ),

        "ocr30_average_confidence": (

            sum(
                ocr_confidences
            )
            /
            len(
                ocr_confidences
            )

            if ocr_confidences

            else 0.0

        ),

        "first_center": first[
            "center"
        ],

        "last_center": last[
            "center"
        ],

        "average_center": (
            average_center
        ),

        "first_bbox": first[
            "bbox"
        ],

        "last_bbox": last[
            "bbox"
        ],

    }


# ============================================================
# TRACKS CANDIDATOS
# ============================================================


def find_candidate_tracks(
    track_index: dict[
        int,
        list[dict[str, Any]]
    ],
) -> list[
    dict[str, Any]
]:

    candidates = []

    for track_id, detections in (
        track_index.items()
    ):

        ocr30 = [

            detection

            for detection
            in detections

            if is_valid_ocr30(
                detection
            )

        ]

        if not ocr30:

            continue

        candidates.append(

            build_track_summary(

                track_id=track_id,

                detections=detections,

            )

        )

    candidates.sort(

        key=lambda track: (
            track[
                "first_second"
            ]
        )

    )

    return candidates


# ============================================================
# INTERVALO DE SOLAPAMIENTO
# ============================================================


def calculate_overlap(
    first: dict[str, Any],
    second: dict[str, Any],
) -> tuple[
    float,
    float,
    float,
]:

    start = max(

        first[
            "first_second"
        ],

        second[
            "first_second"
        ],

    )

    end = min(

        first[
            "last_second"
        ],

        second[
            "last_second"
        ],

    )

    overlap = max(
        0.0,
        end - start,
    )

    return (
        start,
        end,
        overlap,
    )


# ============================================================
# DETECCIONES DURANTE SOLAPAMIENTO
# ============================================================


def get_overlap_detections(
    first: list[
        dict[str, Any]
    ],
    second: list[
        dict[str, Any]
    ],
) -> tuple[
    list[
        tuple[
            dict[str, Any],
            dict[str, Any],
        ]
    ],
    list[float],
    list[float],
]:

    """
    Compara detecciones temporalmente cercanas.

    Como el análisis puede estar hecho a 1 segundo,
    no exigimos necesariamente el mismo frame exacto.

    Para cada detección del primer track buscamos
    la detección temporalmente más cercana del segundo.
    """

    pairs = []

    distances = []

    ious = []

    for first_detection in first:

        best_second = None

        best_time_gap = float(
            "inf"
        )

        first_time = float(
            first_detection[
                "timestamp_seconds"
            ]
        )

        for second_detection in second:

            second_time = float(
                second_detection[
                    "timestamp_seconds"
                ]
            )

            time_gap = abs(
                first_time
                -
                second_time
            )

            if time_gap < best_time_gap:

                best_time_gap = (
                    time_gap
                )

                best_second = (
                    second_detection
                )

        if best_second is None:
            continue

        # ----------------------------------------------------
        # Solamente comparamos detecciones que estén
        # razonablemente cerca en tiempo.
        # ----------------------------------------------------

        if best_time_gap > 1.0:

            continue

        pairs.append(
            (
                first_detection,
                best_second,
            )
        )

        distances.append(

            distance(

                first_detection[
                    "center"
                ],

                best_second[
                    "center"
                ],

            )

        )

        ious.append(

            bbox_iou(

                first_detection[
                    "bbox"
                ],

                best_second[
                    "bbox"
                ],

            )

        )

    return (
        pairs,
        distances,
        ious,
    )


# ============================================================
# ANALIZAR PAR DE TRACKS
# ============================================================


def analyze_track_pair(
    first_summary: dict[str, Any],
    second_summary: dict[str, Any],
    track_index: dict[
        int,
        list[dict[str, Any]]
    ],
) -> dict[str, Any] | None:

    (
        overlap_start,
        overlap_end,
        overlap_duration,
    ) = calculate_overlap(

        first_summary,
        second_summary,

    )

    if (
        overlap_duration
        <
        MIN_OVERLAP_SECONDS
    ):

        return None

    first_detections = track_index.get(

        first_summary[
            "track_id"
        ],

        [],

    )

    second_detections = track_index.get(

        second_summary[
            "track_id"
        ],

        [],

    )

    (
        pairs,
        distances,
        ious,
    ) = get_overlap_detections(

        first_detections,

        second_detections,

    )

    if not pairs:

        return {

            "track_a":
                first_summary[
                    "track_id"
                ],

            "track_b":
                second_summary[
                    "track_id"
                ],

            "overlap_start":
                overlap_start,

            "overlap_end":
                overlap_end,

            "overlap_duration":
                overlap_duration,

            "matched_pairs":
                0,

            "min_center_distance":
                None,

            "average_center_distance":
                None,

            "max_iou":
                None,

            "average_iou":
                None,

            "interpretation":
                "no_temporal_pairs",

        }

    return {

        "track_a":
            first_summary[
                "track_id"
            ],

        "track_b":
            second_summary[
                "track_id"
            ],

        "overlap_start":
            overlap_start,

        "overlap_end":
            overlap_end,

        "overlap_duration":
            overlap_duration,

        "matched_pairs":
            len(pairs),

        "min_center_distance":
            min(distances),

        "average_center_distance":
            (
                sum(distances)
                /
                len(distances)
            ),

        "max_iou":
            max(ious),

        "average_iou":
            (
                sum(ious)
                /
                len(ious)
            ),

        "interpretation":
            interpret_overlap(
                distances,
                ious,
            ),

    }


# ============================================================
# INTERPRETACIÓN
# ============================================================


def interpret_overlap(
    distances: list[float],
    ious: list[float],
) -> str:

    """
    Interpretación preliminar.

    NO es todavía una decisión definitiva
    de identidad.

    Sirve para orientar la siguiente versión.
    """

    if not distances:

        return (
            "insufficient_data"
        )

    min_distance = min(
        distances
    )

    average_distance = (
        sum(distances)
        /
        len(distances)
    )

    max_iou = max(
        ious
    )

    average_iou = (
        sum(ious)
        /
        len(ious)
    )

    # --------------------------------------------------------
    # Cajas muy cercanas y con IoU.
    # --------------------------------------------------------

    if (

        min_distance < 30

        and

        max_iou > 0.20

    ):

        return (
            "strong_spatial_overlap"
        )

    # --------------------------------------------------------
    # Muy cercanas pero sin IoU.
    # --------------------------------------------------------

    if (
        min_distance < 50
    ):

        return (
            "very_close_centers"
        )

    # --------------------------------------------------------
    # Separación clara.
    # --------------------------------------------------------

    if (
        average_distance > 150
        and
        average_iou < 0.05
    ):

        return (
            "spatially_separated"
        )

    return (
        "ambiguous"
    )


# ============================================================
# ANALIZAR TODOS LOS PARES
# ============================================================


def analyze_all_overlaps(
    candidates: list[
        dict[str, Any]
    ],
    track_index: dict[
        int,
        list[dict[str, Any]]
    ],
) -> list[
    dict[str, Any]
]:

    results = []

    for index in range(
        len(candidates)
    ):

        for other_index in range(
            index + 1,
            len(candidates),
        ):

            result = analyze_track_pair(

                candidates[index],

                candidates[other_index],

                track_index,

            )

            if result is None:
                continue

            results.append(
                result
            )

    return results


# ============================================================
# TRACKS TEMPORALMENTE PRÓXIMOS
# ============================================================


def analyze_nearest_tracks(
    candidates: list[
        dict[str, Any]
    ],
) -> list[
    dict[str, Any]
]:

    """
    Analiza también tracks consecutivos aunque NO se solapen.

    Esto es importante para detectar posibles cambios de TrackID.
    """

    results = []

    candidates = sorted(

        candidates,

        key=lambda track: (
            track[
                "first_second"
            ]
        ),

    )

    for index in range(
        len(candidates) - 1
    ):

        first = candidates[index]

        second = candidates[
            index + 1
        ]

        gap = (

            second[
                "first_second"
            ]
            -
            first[
                "last_second"
            ]

        )

        if gap < 0:

            continue

        if gap > 10.0:

            continue

        distance_value = distance(

            first[
                "last_center"
            ],

            second[
                "first_center"
            ],

        )

        normalized = (

            distance_value
            /
            bbox_diagonal(
                first[
                    "last_bbox"
                ]
            )

        )

        results.append({

            "track_a":
                first[
                    "track_id"
                ],

            "track_b":
                second[
                    "track_id"
                ],

            "gap_seconds":
                gap,

            "center_distance":
                distance_value,

            "normalized_distance":
                normalized,

            "interpretation":
                interpret_transition(
                    gap,
                    normalized,
                ),

        })

    return results


# ============================================================
# INTERPRETAR TRANSICIÓN
# ============================================================


def interpret_transition(
    gap: float,
    normalized_distance: float,
) -> str:

    if (
        gap <= 1.0
        and
        normalized_distance < 1.0
    ):

        return (
            "possible_track_switch"
        )

    if (
        gap <= 2.0
        and
        normalized_distance < 2.0
    ):

        return (
            "candidate_track_switch"
        )

    if gap > 5.0:

        return (
            "large_temporal_gap"
        )

    return (
        "ambiguous"
    )


# ============================================================
# MAIN
# ============================================================


def main() -> None:

    print()
    print("=" * 72)
    print(
        "PLAYERMIND - ANALYZE PLAYER #30 CANDIDATES"
    )
    print("=" * 72)

    # --------------------------------------------------------
    # Cargar
    # --------------------------------------------------------

    data = load_json(
        INPUT_FILE
    )

    raw_detections = data.get(
        "detections",
        [],
    )

    if not raw_detections:

        raise RuntimeError(
            "vision_output.json "
            "no contiene detecciones."
        )

    # --------------------------------------------------------
    # Normalizar
    # --------------------------------------------------------

    detections = [

        normalize_detection(
            detection
        )

        for detection
        in raw_detections

    ]

    print(
        f"Detecciones totales : "
        f"{len(detections)}"
    )

    # --------------------------------------------------------
    # Tracks
    # --------------------------------------------------------

    track_index = (
        build_track_index(
            detections
        )
    )

    print(
        f"TrackID únicos      : "
        f"{len(track_index)}"
    )

    # --------------------------------------------------------
    # Candidatos
    # --------------------------------------------------------

    candidates = (
        find_candidate_tracks(
            track_index
        )
    )

    print(
        f"Tracks con OCR #30  : "
        f"{len(candidates)}"
    )

    if not candidates:

        raise RuntimeError(
            "No se encontraron "
            "tracks con OCR #30."
        )

    # --------------------------------------------------------
    # TABLA DE CANDIDATOS
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "TRACKS CANDIDATOS"
    )
    print("=" * 72)

    print()

    print(

        f"{'Track':>7} "
        f"{'Inicio':>9} "
        f"{'Fin':>9} "
        f"{'Dur.':>8} "
        f"{'Det.':>6} "
        f"{'OCR30':>7} "
        f"{'OCR Max':>9} "
        f"{'X prom':>9} "
        f"{'Y prom':>9}"

    )

    print(
        "-" * 90
    )

    for track in candidates:

        print(

            f"{track['track_id']:>7} "
            f"{track['first_second']:>9.1f} "
            f"{track['last_second']:>9.1f} "
            f"{track['duration_seconds']:>8.1f} "
            f"{track['detections']:>6} "
            f"{track['ocr30_count']:>7} "
            f"{track['ocr30_max_confidence']:>9.2f} "
            f"{track['average_center'][0]:>9.1f} "
            f"{track['average_center'][1]:>9.1f}"

        )

    # --------------------------------------------------------
    # SOLAPAMIENTOS
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "TRACKS QUE SE SOLAPAN TEMPORALMENTE"
    )
    print("=" * 72)

    overlaps = (
        analyze_all_overlaps(

            candidates,

            track_index,

        )
    )

    if not overlaps:

        print(
            "No existen solapamientos."
        )

    else:

        for result in overlaps:

            print()

            print(

                f"Track "
                f"{result['track_a']}"
                f" <-> "
                f"{result['track_b']}"

            )

            print(

                f"  Solapamiento : "
                f"{result['overlap_start']:.1f}s"
                f" -> "
                f"{result['overlap_end']:.1f}s"
                f" "
                f"({result['overlap_duration']:.1f}s)"

            )

            print(

                f"  Pares        : "
                f"{result['matched_pairs']}"

            )

            print(

                f"  Dist. mínima : "
                f"{format_number(result['min_center_distance'])}"

            )

            print(

                f"  Dist. promedio: "
                f"{format_number(result['average_center_distance'])}"

            )

            print(

                f"  IoU máximo   : "
                f"{format_number(result['max_iou'])}"

            )

            print(

                f"  IoU promedio : "
                f"{format_number(result['average_iou'])}"

            )

            print(

                f"  Interpretación: "
                f"{result['interpretation']}"

            )

    # --------------------------------------------------------
    # TRANSICIONES
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "TRACKS TEMPORALMENTE PRÓXIMOS"
    )
    print("=" * 72)

    transitions = (
        analyze_nearest_tracks(
            candidates
        )
    )

    if not transitions:

        print(
            "No existen transiciones cercanas."
        )

    else:

        for result in transitions:

            print()

            print(

                f"Track "
                f"{result['track_a']}"
                f" -> "
                f"{result['track_b']}"

            )

            print(

                f"  Gap       : "
                f"{result['gap_seconds']:.1f}s"

            )

            print(

                f"  Distancia : "
                f"{result['center_distance']:.1f}"

            )

            print(

                f"  Normalizada: "
                f"{result['normalized_distance']:.2f}"

            )

            print(

                f"  Resultado  : "
                f"{result['interpretation']}"

            )

    # --------------------------------------------------------
    # RESULTADO JSON
    # --------------------------------------------------------

    output = {

        "version": "1.0",

        "target_jersey":
            TARGET_JERSEY,

        "source":
            str(INPUT_FILE),

        "summary": {

            "detections":
                len(detections),

            "unique_tracks":
                len(track_index),

            "candidate_tracks":
                len(candidates),

            "overlapping_pairs":
                len(overlaps),

            "nearby_transitions":
                len(transitions),

        },

        "candidate_tracks":
            candidates,

        "overlaps":
            overlaps,

        "nearby_transitions":
            transitions,

    }

    save_json(
        OUTPUT_FILE,
        output,
    )

    # --------------------------------------------------------
    # FINAL
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "RESULTADO"
    )
    print("=" * 72)

    print(
        f"Tracks candidatos : "
        f"{len(candidates)}"
    )

    print(
        f"Solapamientos     : "
        f"{len(overlaps)}"
    )

    print(
        f"Transiciones      : "
        f"{len(transitions)}"
    )

    print()
    print(
        f"Archivo generado:"
    )

    print(
        OUTPUT_FILE
    )

    print("=" * 72)


# ============================================================
# UTILIDAD
# ============================================================


def format_number(
    value: float | None,
) -> str:

    if value is None:

        return "N/A"

    return f"{value:.2f}"


# ============================================================
# ENTRY POINT
# ============================================================


if __name__ == "__main__":

    main()