import time


class TrackerEvaluator:

    def __init__(self):

        self.frames = 0
        self.total_detections = 0
        self.tracks = {}

        self.yolo_time = 0.0
        self.filter_time = 0.0
        self.tracker_time = 0.0

        self._timer = None

    # -------------------------------------------------
    # Cronómetro
    # -------------------------------------------------

    def start_timer(self):
        self._timer = time.perf_counter()

    def stop_yolo(self):
        self.yolo_time += time.perf_counter() - self._timer

    def stop_filter(self):
        self.filter_time += time.perf_counter() - self._timer

    def stop_tracker(self):
        self.tracker_time += time.perf_counter() - self._timer

    # -------------------------------------------------
    # Estadísticas
    # -------------------------------------------------

    def update(self, detections):

        self.frames += 1
        self.total_detections += len(detections)

        if detections.tracker_id is None:
            return

        for tracker_id in detections.tracker_id:

            tracker_id = int(tracker_id)

            if tracker_id not in self.tracks:
                self.tracks[tracker_id] = 0

            self.tracks[tracker_id] += 1

    # -------------------------------------------------
    # Reporte
    # -------------------------------------------------

    def print_report(self, total_time):

        track_lengths = list(self.tracks.values())

        print()
        print("=" * 60)
        print("PLAYERMIND TRACKER")
        print("=" * 60)

        print(f"Frames analizados              : {self.frames}")

        if self.frames:

            print(
                f"Detecciones promedio/frame     : "
                f"{self.total_detections / self.frames:.2f}"
            )

        print(f"Tracks únicos                  : {len(self.tracks)}")

        if track_lengths:

            print(
                f"Duración promedio de track     : "
                f"{sum(track_lengths)/len(track_lengths):.1f}"
            )

            print(
                f"Track más largo                : "
                f"{max(track_lengths)}"
            )

            print(
                f"Track más corto                : "
                f"{min(track_lengths)}"
            )

            print(
                f"Tracks menores a 10 frames     : "
                f"{sum(1 for x in track_lengths if x < 10)}"
            )

        print()
        print("=" * 60)
        print("PLAYERMIND PERFORMANCE")
        print("=" * 60)

        print(f"YOLO.................... {self.yolo_time:8.2f} s")
        print(f"Player Filter........... {self.filter_time:8.2f} s")
        print(f"ByteTrack............... {self.tracker_time:8.2f} s")

        print("-" * 60)

        print(f"Tiempo total............ {total_time:8.2f} s")

        if self.frames:

            print(f"FPS reales.............. {self.frames / total_time:8.2f}")

            print(
                f"Tiempo por frame........ "
                f"{1000 * total_time / self.frames:8.2f} ms"
            )

        print("=" * 60)