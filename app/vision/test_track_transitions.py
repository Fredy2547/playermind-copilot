"""
PlayerMind - test_track_transitions.py

PRUEBA RÁPIDA DE TRANSICIONES DEL JUGADOR #30

Objetivo
--------
Analizar las anclas OCR confirmadas del dorsal #30 y estudiar
si dos TrackID diferentes pueden representar al mismo jugador.

NO ejecuta:
    - YOLO
    - OCR
    - procesamiento del MP4

Utiliza únicamente:
    output/vision_output.json

La prueba evalúa pares de anclas consecutivas utilizando:

    1. Diferencia temporal
    2. Distancia entre centros
    3. Solapamiento temporal
    4. Continuidad de TrackID
    5. Evidencia OCR #30
    6. Detecciones intermedias

IMPORTANTE
----------
Esta versión NO intenta construir todavía el tracking completo.

Su objetivo es responder:

    "¿Podemos conectar de forma objetiva dos TrackID
     cuando sabemos que ambos corresponden al #30?"

El resultado es experimental.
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

TARGET_JERSEY = 30

# Confianza mínima para considerar un OCR como ancla fuerte.

MIN_OCR_CONFIDENCE = 0.60

# ------------------------------------------------------------
# Umbrales experimentales
# ------------------------------------------------------------

# Si dos anclas están separadas por más de esto,
# no intentamos unirlas automáticamente.

MAX_GAP_SECONDS = 30.0

# Distancia máxima entre centros para una transición
# considerada espacialmente cercana.

MAX_CENTER_DISTANCE = 250.0

# Si hay overlap temporal entre tracks, nunca debemos
# unirlos automáticamente.

# ------------------------------------------------------------
# TrackID que ya identificamos visualmente como falso
# para el jugador #30.
# ------------------------------------------------------------

EXCLUDED_TRACKS = {
    1334,
}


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
# DISTANCIA
# ============================================================

def distance(
    first: list[float],
    second: list[float],
) -> float:

    return math.hypot(
        first[0] - second[0],
        first[1] - second[1],
    )


# ============================================================
# NORMALIZAR TRACK
# ============================================================

def normalize_track(
    detections: list[
        dict[str, Any]
    ],
) -> dict[int, list[dict[str, Any]]]:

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

        tracks.setdefault(
            track_id,
            [],
        ).append(
            detection
        )

    for track_id in tracks:

        tracks[
            track_id
        ].sort(
            key=lambda item: float(
                item[
                    "timestamp_seconds"
                ]
            )
        )

    return tracks


# ============================================================
# OBTENER ANCLAS OCR #30
# ============================================================

def get_anchors(
    detections: list[
        dict[str, Any]
    ],
) -> list[
    dict[str, Any]
]:

    anchors = []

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

        if confidence < MIN_OCR_CONFIDENCE:
            continue

        anchors.append(
            detection
        )

    anchors.sort(
        key=lambda item: float(
            item[
                "timestamp_seconds"
            ]
        )
    )

    return anchors


# ============================================================
# OBTENER EXTREMOS DEL TRACK
# ============================================================

def track_bounds(
    track: list[
        dict[str, Any]
    ],
) -> tuple[
    float,
    float,
]:

    times = [

        float(
            detection[
                "timestamp_seconds"
            ]
        )

        for detection in track

    ]

    return (
        min(times),
        max(times),
    )


# ============================================================
# OBTENER DETECCIÓN MÁS CERCANA A UN TIEMPO
# ============================================================

def nearest_detection(
    track: list[
        dict[str, Any]
    ],
    target_time: float,
) -> dict[str, Any] | None:

    if not track:
        return None

    return min(
        track,
        key=lambda detection: abs(
            float(
                detection[
                    "timestamp_seconds"
                ]
            )
            -
            target_time
        ),
    )


# ============================================================
# OVERLAP TEMPORAL
# ============================================================

def temporal_overlap(
    track_a: list[
        dict[str, Any]
    ],
    track_b: list[
        dict[str, Any]
    ],
) -> bool:

    a_start, a_end = track_bounds(
        track_a
    )

    b_start, b_end = track_bounds(
        track_b
    )

    return (
        a_start <= b_end
        and
        b_start <= a_end
    )


# ============================================================
# DETECCIONES ENTRE DOS ANCLAS
# ============================================================

def intermediate_detections(
    detections: list[
        dict[str, Any]
    ],
    first_time: float,
    second_time: float,
) -> list[
    dict[str, Any]
]:

    result = []

    start = min(
        first_time,
        second_time,
    )

    end = max(
        first_time,
        second_time,
    )

    for detection in detections:

        timestamp = float(
            detection[
                "timestamp_seconds"
            ]
        )

        if timestamp <= start:
            continue

        if timestamp >= end:
            continue

        result.append(
            detection
        )

    result.sort(
        key=lambda item: float(
            item[
                "timestamp_seconds"
            ]
        )
    )

    return result


# ============================================================
# EVIDENCIA INTERMEDIA
# ============================================================

def analyze_intermediate_evidence(
    detections: list[
        dict[str, Any]
    ],
    first_anchor: dict[str, Any],
    second_anchor: dict[str, Any],
) -> dict[str, Any]:

    first_time = float(
        first_anchor[
            "timestamp_seconds"
        ]
    )

    second_time = float(
        second_anchor[
            "timestamp_seconds"
        ]
    )

    between = intermediate_detections(
        detections,
        first_time,
        second_time,
    )

    first_track = int(
        first_anchor[
            "track_id"
        ]
    )

    second_track = int(
        second_anchor[
            "track_id"
        ]
    )

    first_track_hits = 0
    second_track_hits = 0

    jersey30_hits = 0

    unique_tracks = set()

    for detection in between:

        track_id = detection.get(
            "track_id"
        )

        if track_id is not None:

            try:
                track_id = int(
                    track_id
                )
            except (
                TypeError,
                ValueError,
            ):
                track_id = None

        if track_id is not None:

            unique_tracks.add(
                track_id
            )

        if track_id == first_track:
            first_track_hits += 1

        if track_id == second_track:
            second_track_hits += 1

        if detection.get(
            "jersey_number"
        ) == TARGET_JERSEY:

            confidence = float(
                detection.get(
                    "jersey_confidence",
                    0.0,
                )
            )

            if confidence >= (
                MIN_OCR_CONFIDENCE
            ):

                jersey30_hits += 1

    return {

        "intermediate_detections":
            len(between),

        "first_track_hits":
            first_track_hits,

        "second_track_hits":
            second_track_hits,

        "jersey30_hits":
            jersey30_hits,

        "unique_intermediate_tracks":
            sorted(
                unique_tracks
            ),

    }


# ============================================================
# EVALUAR TRANSICIÓN
# ============================================================

def evaluate_transition(
    first_anchor: dict[str, Any],
    second_anchor: dict[str, Any],
    tracks: dict[
        int,
        list[dict[str, Any]]
    ],
    detections: list[
        dict[str, Any]
    ],
) -> dict[str, Any]:

    first_track = int(
        first_anchor[
            "track_id"
        ]
    )

    second_track = int(
        second_anchor[
            "track_id"
        ]
    )

    first_time = float(
        first_anchor[
            "timestamp_seconds"
        ]
    )

    second_time = float(
        second_anchor[
            "timestamp_seconds"
        ]
    )

    gap = second_time - first_time

    first_center = first_anchor.get(
        "center"
    )

    second_center = second_anchor.get(
        "center"
    )

    if (
        isinstance(
            first_center,
            list,
        )
        and
        isinstance(
            second_center,
            list,
        )
    ):

        center_distance = distance(
            first_center,
            second_center,
        )

    else:

        center_distance = float(
            "inf"
        )

    first_track_data = tracks.get(
        first_track,
        [],
    )

    second_track_data = tracks.get(
        second_track,
        [],
    )

    overlap = temporal_overlap(
        first_track_data,
        second_track_data,
    )

    evidence = (
        analyze_intermediate_evidence(
            detections,
            first_anchor,
            second_anchor,
        )
    )

    # --------------------------------------------------------
    # Decisión
    # --------------------------------------------------------

    reasons = []

    # Mismo TrackID

    if first_track == second_track:

        decision = "SAME_TRACK"

        score = 1.00

        reasons.append(
            "mismo TrackID"
        )

    # Overlap temporal

    elif overlap:

        decision = "SEPARATE"

        score = 0.0

        reasons.append(
            "overlap temporal"
        )

    # Gap demasiado grande

    elif gap > MAX_GAP_SECONDS:

        decision = "SEPARATE"

        score = 0.0

        reasons.append(
            "gap demasiado grande"
        )

    else:

        # ----------------------------------------------------
        # Score experimental
        # ----------------------------------------------------

        score = 0.0

        # Cercanía temporal
        #
        # 0 segundos = 0.35
        # 30 segundos = 0.00

        temporal_score = max(
            0.0,
            1.0
            -
            (
                gap
                /
                MAX_GAP_SECONDS
            ),
        )

        score += (
            temporal_score
            *
            0.35
        )

        # Cercanía espacial

        if math.isfinite(
            center_distance
        ):

            spatial_score = max(
                0.0,
                1.0
                -
                (
                    center_distance
                    /
                    MAX_CENTER_DISTANCE
                ),
            )

            score += (
                spatial_score
                *
                0.40
            )

        else:

            spatial_score = 0.0

        # Evidencia OCR entre anclas

        if (
            evidence[
                "jersey30_hits"
            ]
            > 0
        ):

            score += 0.25

            reasons.append(
                "OCR #30 intermedio"
            )

        # ----------------------------------------------------
        # Decisión experimental
        # ----------------------------------------------------

        if score >= 0.70:

            decision = "MERGE"

        elif score >= 0.45:

            decision = "REVIEW"

        else:

            decision = "SEPARATE"

        if gap <= 5:

            reasons.append(
                "gap corto"
            )

        if (
            math.isfinite(
                center_distance
            )
            and
            center_distance
            <= MAX_CENTER_DISTANCE
        ):

            reasons.append(
                "distancia espacial cercana"
            )

        if not reasons:

            reasons.append(
                "evidencia insuficiente"
            )

    return {

        "first_track":
            first_track,

        "second_track":
            second_track,

        "first_time":
            first_time,

        "second_time":
            second_time,

        "gap":
            gap,

        "center_distance":
            center_distance,

        "overlap":
            overlap,

        "score":
            score,

        "decision":
            decision,

        "reasons":
            reasons,

        "intermediate":
            evidence,

    }


# ============================================================
# MAIN
# ============================================================

def main() -> None:

    print()
    print("=" * 72)
    print(
        "PLAYERMIND - TEST TRACK TRANSITIONS"
    )
    print("=" * 72)

    print()
    print(
        "Objetivo: estudiar continuidad "
        "entre TrackID del jugador #30."
    )

    print(
        "No se ejecutará YOLO."
    )

    print(
        "No se ejecutará OCR."
    )

    print(
        "No se procesará el MP4."
    )

    # --------------------------------------------------------
    # Cargar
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
        f"Detecciones visión : "
        f"{len(detections)}"
    )

    # --------------------------------------------------------
    # Tracks
    # --------------------------------------------------------

    tracks = normalize_track(
        detections
    )

    print(
        f"TrackID únicos     : "
        f"{len(tracks)}"
    )

    # --------------------------------------------------------
    # Anclas
    # --------------------------------------------------------

    anchors = get_anchors(
        detections
    )

    print(
        f"Anclas OCR #30     : "
        f"{len(anchors)}"
    )

    if len(anchors) < 2:

        raise RuntimeError(
            "Se necesitan al menos "
            "2 anclas OCR #30."
        )

    # --------------------------------------------------------
    # Mostrar anclas
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "ANCLAS #30"
    )
    print("=" * 72)

    for index, anchor in enumerate(
        anchors,
        start=1,
    ):

        timestamp = float(
            anchor[
                "timestamp_seconds"
            ]
        )

        track_id = int(
            anchor[
                "track_id"
            ]
        )

        confidence = float(
            anchor.get(
                "jersey_confidence",
                0.0,
            )
        )

        print(
            f"{index:02d}. "
            f"{timestamp:8.2f}s "
            f"Track={track_id:5d} "
            f"OCR={confidence:.2f}"
        )

    # --------------------------------------------------------
    # Evaluar pares consecutivos
    # --------------------------------------------------------

    results = []

    for index in range(
        len(anchors) - 1
    ):

        first = anchors[
            index
        ]

        second = anchors[
            index + 1
        ]

        result = evaluate_transition(
            first,
            second,
            tracks,
            detections,
        )

        results.append(
            result
        )

    # --------------------------------------------------------
    # Tabla
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "TRANSICIONES"
    )
    print("=" * 72)

    print()

    print(
        " # | Track A -> Track B | "
        "Tiempo A -> B | Gap | Dist | Score | Decisión"
    )

    print(
        "-" * 72
    )

    for index, result in enumerate(
        results,
        start=1,
    ):

        first_track = result[
            "first_track"
        ]

        second_track = result[
            "second_track"
        ]

        first_time = result[
            "first_time"
        ]

        second_time = result[
            "second_time"
        ]

        gap = result[
            "gap"
        ]

        center_distance = result[
            "center_distance"
        ]

        score = result[
            "score"
        ]

        decision = result[
            "decision"
        ]

        if math.isfinite(
            center_distance
        ):

            distance_text = (
                f"{center_distance:6.1f}"
            )

        else:

            distance_text = (
                "   N/A"
            )

        print(
            f"{index:02d} | "
            f"{first_track:5d} -> "
            f"{second_track:5d} | "
            f"{first_time:7.0f} -> "
            f"{second_time:7.0f} | "
            f"{gap:4.0f} | "
            f"{distance_text} | "
            f"{score:.2f} | "
            f"{decision}"
        )

    # --------------------------------------------------------
    # Detalle
    # --------------------------------------------------------

    print()
    print("=" * 72)
    print(
        "DETALLE DE DECISIONES"
    )
    print("=" * 72)

    for index, result in enumerate(
        results,
        start=1,
    ):

        print()

        print(
            f"{index:02d}. "
            f"Track {result['first_track']} "
            f"-> "
            f"Track {result['second_track']}"
        )

        print(
            f"    Tiempo: "
            f"{result['first_time']:.2f}s "
            f"-> "
            f"{result['second_time']:.2f}s"
        )

        print(
            f"    Gap: "
            f"{result['gap']:.2f}s"
        )

        if math.isfinite(
            result[
                "center_distance"
            ]
        ):

            print(
                f"    Distancia centros: "
                f"{result['center_distance']:.1f}px"
            )

        else:

            print(
                "    Distancia centros: N/A"
            )

        print(
            f"    Overlap: "
            f"{result['overlap']}"
        )

        print(
            f"    Score: "
            f"{result['score']:.2f}"
        )

        print(
            f"    Decisión: "
            f"{result['decision']}"
        )

        print(
            "    Razones: "
            +
            ", ".join(
                result[
                    "reasons"
                ]
            )
        )

        intermediate = result[
            "intermediate"
        ]

        print(
            f"    Detecciones intermedias: "
            f"{intermediate['intermediate_detections']}"
        )

        print(
            f"    OCR #30 intermedio: "
            f"{intermediate['jersey30_hits']}"
        )

        tracks_intermediate = (
            intermediate[
                "unique_intermediate_tracks"
            ]
        )

        if tracks_intermediate:

            print(
                "    Tracks intermedios: "
                +
                ", ".join(
                    str(track)
                    for track in tracks_intermediate
                )
            )

    # --------------------------------------------------------
    # Resumen
    # --------------------------------------------------------

    merge_count = sum(
        1
        for result in results
        if result[
            "decision"
        ] == "MERGE"
    )

    review_count = sum(
        1
        for result in results
        if result[
            "decision"
        ] == "REVIEW"
    )

    separate_count = sum(
        1
        for result in results
        if result[
            "decision"
        ] == "SEPARATE"
    )

    same_track_count = sum(
        1
        for result in results
        if result[
            "decision"
        ] == "SAME_TRACK"
    )

    print()
    print("=" * 72)
    print(
        "RESUMEN"
    )
    print("=" * 72)

    print()
    print(
        f"Transiciones evaluadas : "
        f"{len(results)}"
    )

    print(
        f"MERGE                   : "
        f"{merge_count}"
    )

    print(
        f"REVIEW                  : "
        f"{review_count}"
    )

    print(
        f"SEPARATE                : "
        f"{separate_count}"
    )

    print(
        f"SAME_TRACK              : "
        f"{same_track_count}"
    )

    print()
    print(
        "IMPORTANTE:"
    )

    print(
        "MERGE y REVIEW son resultados "
        "experimentales."
    )

    print(
        "Todavía NO se utilizarán para "
        "construir el tracking definitivo."
    )

    print()
    print("=" * 72)


if __name__ == "__main__":
    main()