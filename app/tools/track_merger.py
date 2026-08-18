"""
PlayerMind - Track Merger v1.0

Objetivo
--------
Reconstruir la trayectoria de un jugador objetivo cuando ByteTrack
le asigna diferentes TrackID durante el partido.

Entrada
-------
output/vision_output.json

Salida
------
output/player30_timeline.json

Estrategia
----------
1. Encontrar todos los TrackID que alguna vez fueron identificados
   mediante OCR como el dorsal objetivo.
2. Construir estadísticas de cada TrackID.
3. Comparar tracks candidatos utilizando:
      - proximidad temporal
      - solapamiento temporal
      - distancia espacial
4. Construir grupos de tracks compatibles.
5. Generar una única línea de tiempo del jugador.
6. Mantener el TrackID original para poder auditar el resultado.

IMPORTANTE
----------
Esta es una primera versión experimental.

NO vuelve a ejecutar:
    - YOLO
    - OCR
    - ByteTrack
    - OpenCV sobre el video

Trabaja exclusivamente con vision_output.json.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path


# ============================================================
# CONFIGURACIÓN
# ============================================================

INPUT_FILE = Path("output/vision_output.json")
OUTPUT_FILE = Path("output/player30_timeline.json")

TARGET_JERSEY = 30

# Máximo intervalo entre tracks para considerarlos relacionados.
MAX_TIME_GAP_SECONDS = 3.0

# Distancia máxima entre centros para considerar continuidad.
MAX_DISTANCE_PIXELS = 180.0

# Cuando dos tracks se solapan, buscamos detecciones cercanas
# temporalmente para comprobar si ocupan una posición compatible.
MAX_MATCH_TIME_SECONDS = 0.75

# Para evitar que una detección aislada produzca una unión
# demasiado agresiva.
MIN_SPATIAL_MATCHES = 1


# ============================================================
# MODELOS
# ============================================================


@dataclass
class TrackInfo:

    track_id: int

    detections: list[dict]

    first_frame: int
    last_frame: int

    first_time: float
    last_time: float

    first_center: tuple[float, float]
    last_center: tuple[float, float]

    ocr_hits: int
    best_ocr_confidence: float

    @property
    def detection_count(self) -> int:
        return len(self.detections)


@dataclass
class MergeDecision:

    source_track: int
    target_track: int

    time_gap: float
    distance: float

    spatial_matches: int

    compatible: bool
    reason: str


# ============================================================
# JSON
# ============================================================


def load_json(path: Path) -> dict:

    if not path.exists():

        raise FileNotFoundError(
            f"No existe el archivo: {path}"
        )

    with path.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


def save_json(
    path: Path,
    data: dict,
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
# UTILIDADES
# ============================================================


def distance(
    center_a: tuple[float, float],
    center_b: tuple[float, float],
) -> float:

    return math.sqrt(
        (center_a[0] - center_b[0]) ** 2
        +
        (center_a[1] - center_b[1]) ** 2
    )


def center_from_detection(
    detection: dict,
) -> tuple[float, float]:

    center = detection.get("center")

    if center is not None and len(center) >= 2:

        return (
            float(center[0]),
            float(center[1]),
        )

    # Fallback por si alguna detección no tiene center.
    bbox = detection.get("bbox")

    if bbox is None or len(bbox) < 4:

        return (
            0.0,
            0.0,
        )

    x = float(bbox[0])
    y = float(bbox[1])
    width = float(bbox[2])
    height = float(bbox[3])

    return (
        x + width / 2.0,
        y + height / 2.0,
    )


# ============================================================
# TRACKS
# ============================================================


def build_track_info(
    data: dict,
) -> dict[int, TrackInfo]:

    grouped: dict[int, list[dict]] = {}

    for detection in data.get(
        "detections",
        [],
    ):

        track_id = detection.get("track_id")

        if track_id is None:
            continue

        try:

            track_id = int(track_id)

        except (
            TypeError,
            ValueError,
        ):

            continue

        grouped.setdefault(
            track_id,
            [],
        ).append(detection)

    tracks: dict[int, TrackInfo] = {}

    for track_id, detections in grouped.items():

        detections = sorted(
            detections,
            key=lambda d: (
                float(d.get("timestamp_seconds", 0)),
                int(d.get("frame_number", 0)),
            ),
        )

        first = detections[0]
        last = detections[-1]

        ocr_detections = [

            d

            for d in detections

            if d.get("jersey_number")
            == TARGET_JERSEY

        ]

        best_confidence = 0.0

        for detection in ocr_detections:

            confidence = float(
                detection.get(
                    "jersey_confidence",
                    0.0,
                )
            )

            best_confidence = max(
                best_confidence,
                confidence,
            )

        tracks[track_id] = TrackInfo(

            track_id=track_id,

            detections=detections,

            first_frame=int(
                first.get(
                    "frame_number",
                    0,
                )
            ),

            last_frame=int(
                last.get(
                    "frame_number",
                    0,
                )
            ),

            first_time=float(
                first.get(
                    "timestamp_seconds",
                    0.0,
                )
            ),

            last_time=float(
                last.get(
                    "timestamp_seconds",
                    0.0,
                )
            ),

            first_center=center_from_detection(
                first
            ),

            last_center=center_from_detection(
                last
            ),

            ocr_hits=len(
                ocr_detections
            ),

            best_ocr_confidence=best_confidence,
        )

    return tracks


# ============================================================
# CANDIDATOS
# ============================================================


def find_candidate_tracks(
    tracks: dict[int, TrackInfo],
) -> dict[int, TrackInfo]:

    candidates = {

        track_id: track

        for track_id, track in tracks.items()

        if track.ocr_hits > 0

    }

    return candidates


# ============================================================
# DISTANCIA ENTRE TRACKS
# ============================================================


def compare_tracks(
    source: TrackInfo,
    target: TrackInfo,
) -> MergeDecision:
    """
    Compara dos tracks candidatos.

    source = track anterior
    target = track posterior

    Se permiten dos situaciones:

        A) No hay solapamiento.
           Comparamos último punto de A
           contra primer punto de B.

        B) Hay solapamiento.
           Buscamos detecciones temporalmente cercanas
           y comparamos sus posiciones.
    """

    # --------------------------------------------------------
    # Orden temporal
    # --------------------------------------------------------

    if target.first_time < source.first_time:

        return MergeDecision(

            source_track=source.track_id,
            target_track=target.track_id,

            time_gap=0.0,

            distance=float("inf"),

            spatial_matches=0,

            compatible=False,

            reason="TARGET_STARTS_BEFORE_SOURCE",
        )

    time_gap = max(
        0.0,
        target.first_time - source.last_time,
    )

    # Si están demasiado separados, no unir.
    if time_gap > MAX_TIME_GAP_SECONDS:

        return MergeDecision(

            source_track=source.track_id,
            target_track=target.track_id,

            time_gap=time_gap,

            distance=float("inf"),

            spatial_matches=0,

            compatible=False,

            reason="TIME_GAP_TOO_LARGE",
        )

    # --------------------------------------------------------
    # Caso 1:
    # no hay solapamiento
    # --------------------------------------------------------

    if source.last_time < target.first_time:

        spatial_distance = distance(

            source.last_center,

            target.first_center,

        )

        compatible = (
            spatial_distance
            <= MAX_DISTANCE_PIXELS
        )

        reason = (
            "TEMPORAL_AND_SPATIAL_OK"
            if compatible
            else "DISTANCE_TOO_LARGE"
        )

        return MergeDecision(

            source_track=source.track_id,
            target_track=target.track_id,

            time_gap=time_gap,

            distance=spatial_distance,

            spatial_matches=1,

            compatible=compatible,

            reason=reason,
        )

    # --------------------------------------------------------
    # Caso 2:
    # los tracks se solapan
    # --------------------------------------------------------

    distances: list[float] = []

    source_detections = source.detections

    target_detections = target.detections

    for source_detection in source_detections:

        source_time = float(
            source_detection.get(
                "timestamp_seconds",
                0.0,
            )
        )

        source_center = center_from_detection(
            source_detection
        )

        closest_distance = None

        for target_detection in target_detections:

            target_time = float(
                target_detection.get(
                    "timestamp_seconds",
                    0.0,
                )
            )

            time_difference = abs(
                source_time - target_time
            )

            if (
                time_difference
                > MAX_MATCH_TIME_SECONDS
            ):
                continue

            target_center = center_from_detection(
                target_detection
            )

            current_distance = distance(
                source_center,
                target_center,
            )

            if (
                closest_distance is None
                or current_distance
                < closest_distance
            ):

                closest_distance = (
                    current_distance
                )

        if closest_distance is not None:

            distances.append(
                closest_distance
            )

    if not distances:

        return MergeDecision(

            source_track=source.track_id,
            target_track=target.track_id,

            time_gap=time_gap,

            distance=float("inf"),

            spatial_matches=0,

            compatible=False,

            reason="NO_TEMPORAL_MATCH",
        )

    best_distance = min(
        distances
    )

    compatible = (
        best_distance
        <= MAX_DISTANCE_PIXELS
        and
        len(distances)
        >= MIN_SPATIAL_MATCHES
    )

    if compatible:

        reason = (
            "OVERLAP_SPATIAL_MATCH"
        )

    else:

        reason = (
            "OVERLAP_DISTANCE_TOO_LARGE"
        )

    return MergeDecision(

        source_track=source.track_id,
        target_track=target.track_id,

        time_gap=time_gap,

        distance=best_distance,

        spatial_matches=len(
            distances
        ),

        compatible=compatible,

        reason=reason,
    )


# ============================================================
# UNION FIND
# ============================================================


class UnionFind:

    def __init__(
        self,
        values: list[int],
    ):

        self.parent = {
            value: value
            for value in values
        }

    def find(
        self,
        value: int,
    ) -> int:

        parent = self.parent[value]

        if parent != value:

            self.parent[value] = self.find(
                parent
            )

        return self.parent[value]

    def union(
        self,
        first: int,
        second: int,
    ) -> None:

        root_first = self.find(
            first
        )

        root_second = self.find(
            second
        )

        if root_first == root_second:
            return

        self.parent[root_second] = root_first

    def groups(self) -> dict[int, list[int]]:

        result: dict[int, list[int]] = {}

        for value in self.parent:

            root = self.find(
                value
            )

            result.setdefault(
                root,
                [],
            ).append(value)

        return result


# ============================================================
# MERGE ENGINE
# ============================================================


def build_merge_decisions(
    candidates: dict[int, TrackInfo],
) -> list[MergeDecision]:

    tracks = sorted(
        candidates.values(),
        key=lambda track: (
            track.first_time,
            track.track_id,
        ),
    )

    decisions: list[MergeDecision] = []

    for source in tracks:

        possible_targets = [

            target

            for target in tracks

            if target.track_id
            != source.track_id

            and target.first_time
            >= source.first_time

        ]

        # ----------------------------------------------------
        # Solo evaluamos candidatos cercanos temporalmente.
        # ----------------------------------------------------

        possible_targets = [

            target

            for target in possible_targets

            if (
                target.first_time
                - source.last_time
            )
            <= MAX_TIME_GAP_SECONDS

        ]

        for target in possible_targets:

            decision = compare_tracks(
                source,
                target,
            )

            decisions.append(
                decision
            )

    return decisions


def merge_candidate_tracks(
    candidates: dict[int, TrackInfo],
    decisions: list[MergeDecision],
) -> UnionFind:

    union_find = UnionFind(
        list(candidates.keys())
    )

    # --------------------------------------------------------
    # Primero ordenar las decisiones por calidad espacial.
    # --------------------------------------------------------

    compatible_decisions = [

        decision

        for decision in decisions

        if decision.compatible

    ]

    compatible_decisions.sort(
        key=lambda decision: (
            decision.distance,
            decision.time_gap,
        )
    )

    # --------------------------------------------------------
    # Unimos únicamente relaciones compatibles.
    # --------------------------------------------------------

    for decision in compatible_decisions:

        union_find.union(

            decision.source_track,

            decision.target_track,

        )

    return union_find


# ============================================================
# TIMELINE
# ============================================================


def build_timeline(
    candidates: dict[int, TrackInfo],
    union_find: UnionFind,
) -> list[dict]:

    groups = union_find.groups()

    timeline: list[dict] = []

    for root, track_ids in groups.items():

        del root

        group_detections: list[dict] = []

        for track_id in track_ids:

            track = candidates[track_id]

            for detection in track.detections:

                timestamp = float(
                    detection.get(
                        "timestamp_seconds",
                        0.0,
                    )
                )

                group_detections.append(

                    {

                        "frame_number": int(
                            detection.get(
                                "frame_number",
                                0,
                            )
                        ),

                        "timestamp_seconds": (
                            timestamp
                        ),

                        "track_id": int(
                            track_id
                        ),

                        "bbox": detection.get(
                            "bbox"
                        ),

                        "center": list(
                            center_from_detection(
                                detection
                            )
                        ),

                        "confidence": float(
                            detection.get(
                                "confidence",
                                0.0,
                            )
                        ),

                        "jersey_number": (
                            detection.get(
                                "jersey_number"
                            )
                        ),

                        "jersey_confidence": float(
                            detection.get(
                                "jersey_confidence",
                                0.0,
                            )
                        ),

                    }

                )

        group_detections.sort(
            key=lambda detection: (
                detection[
                    "timestamp_seconds"
                ],

                detection[
                    "frame_number"
                ],

                detection[
                    "track_id"
                ],
            )
        )

        timeline.extend(
            group_detections
        )

    # --------------------------------------------------------
    # Eliminar duplicados exactos.
    # --------------------------------------------------------

    unique: list[dict] = []

    seen = set()

    for detection in timeline:

        key = (

            detection[
                "frame_number"
            ],

            detection[
                "track_id"
            ],

        )

        if key in seen:
            continue

        seen.add(key)

        unique.append(
            detection
        )

    unique.sort(
        key=lambda detection: (
            detection[
                "timestamp_seconds"
            ],

            detection[
                "frame_number"
            ],
        )
    )

    return unique


# ============================================================
# INFORMACIÓN DE GRUPOS
# ============================================================


def build_group_summary(
    candidates: dict[int, TrackInfo],
    union_find: UnionFind,
) -> list[dict]:

    groups = union_find.groups()

    result = []

    ordered_groups = sorted(

        groups.values(),

        key=lambda ids: min(
            candidates[
                track_id
            ].first_time
            for track_id in ids
        ),

    )

    for index, track_ids in enumerate(
        ordered_groups,
        start=1,
    ):

        tracks = [

            candidates[
                track_id
            ]

            for track_id in track_ids

        ]

        tracks.sort(
            key=lambda track: (
                track.first_time,
                track.track_id,
            )
        )

        result.append(

            {

                "group_id": index,

                "track_ids": [

                    track.track_id

                    for track in tracks

                ],

                "first_time": min(
                    track.first_time
                    for track in tracks
                ),

                "last_time": max(
                    track.last_time
                    for track in tracks
                ),

                "detections": sum(
                    track.detection_count
                    for track in tracks
                ),

                "ocr_hits": sum(
                    track.ocr_hits
                    for track in tracks
                ),

            }

        )

    return result


# ============================================================
# DEBUG / CONSOLA
# ============================================================


def print_candidates(
    candidates: dict[int, TrackInfo],
) -> None:

    print()
    print("=" * 70)
    print(
        f"TRACKS CANDIDATOS PARA EL DORSAL "
        f"{TARGET_JERSEY}"
    )
    print("=" * 70)

    ordered = sorted(

        candidates.values(),

        key=lambda track: (
            track.first_time,
            track.track_id,
        ),

    )

    for track in ordered:

        print(
            f"Track {track.track_id}"
        )

        print(
            f"  OCR30.............. "
            f"{track.ocr_hits}"
        )

        print(
            f"  Detecciones........ "
            f"{track.detection_count}"
        )

        print(
            f"  Tiempo............. "
            f"{track.first_time:.2f}s - "
            f"{track.last_time:.2f}s"
        )

        print(
            f"  Frames............. "
            f"{track.first_frame} - "
            f"{track.last_frame}"
        )

        print(
            f"  Centro inicial..... "
            f"({track.first_center[0]:.1f}, "
            f"{track.first_center[1]:.1f})"
        )

        print(
            f"  Centro final....... "
            f"({track.last_center[0]:.1f}, "
            f"{track.last_center[1]:.1f})"
        )

        print(
            f"  OCR confianza...... "
            f"{track.best_ocr_confidence:.2f}"
        )

        print("-" * 70)


def print_decisions(
    decisions: list[MergeDecision],
) -> None:

    print()
    print("=" * 70)
    print("DECISIONES DE UNION")
    print("=" * 70)

    if not decisions:

        print(
            "No se encontraron pares de tracks "
            "para evaluar."
        )

        return

    ordered = sorted(

        decisions,

        key=lambda decision: (
            decision.source_track,
            decision.target_track,
        ),

    )

    for decision in ordered:

        result = (
            "UNIR"
            if decision.compatible
            else "DESCARTAR"
        )

        print(
            f"{decision.source_track}"
            f" -> "
            f"{decision.target_track}"
        )

        print(
            f"  Tiempo............. "
            f"{decision.time_gap:.2f}s"
        )

        if math.isfinite(
            decision.distance
        ):

            print(
                f"  Distancia.......... "
                f"{decision.distance:.1f}px"
            )

        else:

            print(
                "  Distancia.......... "
                "N/A"
            )

        print(
            f"  Matches espaciales. "
            f"{decision.spatial_matches}"
        )

        print(
            f"  Resultado.......... "
            f"{result}"
        )

        print(
            f"  Motivo............. "
            f"{decision.reason}"
        )

        print("-" * 70)


def print_groups(
    candidates: dict[int, TrackInfo],
    union_find: UnionFind,
) -> None:

    groups = union_find.groups()

    ordered_groups = sorted(

        groups.values(),

        key=lambda ids: min(
            candidates[
                track_id
            ].first_time
            for track_id in ids
        ),

    )

    print()
    print("=" * 70)
    print("GRUPOS DEL JUGADOR #30")
    print("=" * 70)

    for index, track_ids in enumerate(
        ordered_groups,
        start=1,
    ):

        ordered_tracks = sorted(

            track_ids,

            key=lambda track_id: (
                candidates[
                    track_id
                ].first_time,
                track_id,
            ),

        )

        print(
            f"Grupo {index}: "
            f"{ordered_tracks}"
        )


# ============================================================
# RESULTADO
# ============================================================


def build_result(
    data: dict,
    candidates: dict[int, TrackInfo],
    decisions: list[MergeDecision],
    union_find: UnionFind,
    timeline: list[dict],
) -> dict:

    groups = build_group_summary(
        candidates,
        union_find,
    )

    first_time = None
    last_time = None

    if timeline:

        first_time = timeline[0][
            "timestamp_seconds"
        ]

        last_time = timeline[-1][
            "timestamp_seconds"
        ]

    return {

        "player": {

            "jersey_number": TARGET_JERSEY,

            "name": "Sebas",

        },

        "video": data.get(
            "video",
            {},
        ),

        "configuration": {

            "max_time_gap_seconds":
                MAX_TIME_GAP_SECONDS,

            "max_distance_pixels":
                MAX_DISTANCE_PIXELS,

            "max_match_time_seconds":
                MAX_MATCH_TIME_SECONDS,

        },

        "candidate_tracks": [

            {

                "track_id":
                    track.track_id,

                "detections":
                    track.detection_count,

                "ocr_hits":
                    track.ocr_hits,

                "ocr_confidence":
                    track.best_ocr_confidence,

                "first_frame":
                    track.first_frame,

                "last_frame":
                    track.last_frame,

                "first_time":
                    track.first_time,

                "last_time":
                    track.last_time,

                "first_center":
                    list(
                        track.first_center
                    ),

                "last_center":
                    list(
                        track.last_center
                    ),

            }

            for track in sorted(

                candidates.values(),

                key=lambda track: (
                    track.first_time,
                    track.track_id,
                ),

            )

        ],

        "merge_decisions": [

            {

                "source_track":
                    decision.source_track,

                "target_track":
                    decision.target_track,

                "time_gap_seconds":
                    decision.time_gap,

                "distance_pixels":
                    (
                        decision.distance
                        if math.isfinite(
                            decision.distance
                        )
                        else None
                    ),

                "spatial_matches":
                    decision.spatial_matches,

                "compatible":
                    decision.compatible,

                "reason":
                    decision.reason,

            }

            for decision in decisions

        ],

        "groups": groups,

        "timeline": timeline,

        "summary": {

            "candidate_tracks":
                len(candidates),

            "groups":
                len(groups),

            "timeline_detections":
                len(timeline),

            "first_time":
                first_time,

            "last_time":
                last_time,

        },

    }


# ============================================================
# MAIN
# ============================================================


def main() -> None:

    print()
    print("=" * 70)
    print("PLAYERMIND - TRACK MERGER v1.0")
    print("=" * 70)

    # --------------------------------------------------------
    # Cargar vision_output.json
    # --------------------------------------------------------

    data = load_json(
        INPUT_FILE
    )

    print(
        f"Entrada : {INPUT_FILE}"
    )

    # --------------------------------------------------------
    # Construir tracks
    # --------------------------------------------------------

    all_tracks = build_track_info(
        data
    )

    print(
        f"Tracks totales encontrados : "
        f"{len(all_tracks)}"
    )

    # --------------------------------------------------------
    # Encontrar candidatos del dorsal 30
    # --------------------------------------------------------

    candidates = find_candidate_tracks(
        all_tracks
    )

    if not candidates:

        raise RuntimeError(
            f"No se encontraron tracks "
            f"con OCR del dorsal "
            f"#{TARGET_JERSEY}."
        )

    print(
        f"Tracks candidatos #30       : "
        f"{len(candidates)}"
    )

    # --------------------------------------------------------
    # Mostrar candidatos
    # --------------------------------------------------------

    print_candidates(
        candidates
    )

    # --------------------------------------------------------
    # Comparar tracks
    # --------------------------------------------------------

    decisions = build_merge_decisions(
        candidates
    )

    print_decisions(
        decisions
    )

    # --------------------------------------------------------
    # Unir
    # --------------------------------------------------------

    union_find = merge_candidate_tracks(
        candidates,
        decisions,
    )

    print_groups(
        candidates,
        union_find,
    )

    # --------------------------------------------------------
    # Construir timeline
    # --------------------------------------------------------

    timeline = build_timeline(
        candidates,
        union_find,
    )

    # --------------------------------------------------------
    # Resultado
    # --------------------------------------------------------

    result = build_result(

        data=data,

        candidates=candidates,

        decisions=decisions,

        union_find=union_find,

        timeline=timeline,

    )

    save_json(
        OUTPUT_FILE,
        result,
    )

    # --------------------------------------------------------
    # Resumen
    # --------------------------------------------------------

    print()
    print("=" * 70)
    print("RESULTADO")
    print("=" * 70)

    print(
        f"Jugador................. "
        f"#{TARGET_JERSEY}"
    )

    print(
        f"Tracks candidatos....... "
        f"{len(candidates)}"
    )

    print(
        f"Grupos resultantes...... "
        f"{len(result['groups'])}"
    )

    print(
        f"Detecciones timeline.... "
        f"{len(timeline)}"
    )

    if timeline:

        print(
            f"Primera aparición....... "
            f"{timeline[0]['timestamp_seconds']:.2f}s"
        )

        print(
            f"Última aparición........ "
            f"{timeline[-1]['timestamp_seconds']:.2f}s"
        )

    print()
    print(
        f"Archivo generado: "
        f"{OUTPUT_FILE}"
    )

    print("=" * 70)


if __name__ == "__main__":

    main()