from pathlib import Path

from app.services.video_inspector import VideoInspector
from app.services.analysis_planner import AnalysisPlanner
from app.services.frame_extractor import FrameExtractor


class AnalysisSession:
    """
    Orquesta el análisis completo de un partido.
    """

    def __init__(self):

        self.video_path = None
        self.player = None

        self.metadata = None
        self.plan = None
        self.frames = None

    def load_video(self, video_path):

        self.video_path = Path(video_path)

    def register_player(self, player):

        self.player = player

    def run(self):

        print("▶ Iniciando análisis...")
        print(f"Video   : {self.video_path}")
        print(f"Jugador : {self.player.name}")

        #
        # ---------------------------------------------------------
        # Paso 1 - Inspeccionar video
        # ---------------------------------------------------------
        #

        print("\n[1/3] Inspeccionando video...")

        inspector = VideoInspector()

        self.metadata = inspector.inspect(self.video_path)

        print(self.metadata)

        #
        # ---------------------------------------------------------
        # Paso 2 - Crear plan de análisis
        # ---------------------------------------------------------
        #

        print("\n[2/3] Generando plan de análisis...")

        planner = AnalysisPlanner()

        self.plan = planner.create(self.metadata)

        print(self.plan)

        #
        # ---------------------------------------------------------
        # Paso 3 - Extraer frames
        # ---------------------------------------------------------
        #

        print("\n[3/3] Extrayendo frames...")

        extractor = FrameExtractor()

        self.frames = extractor.extract(
            self.video_path,
            self.plan
        )

        print()
        print("Extracción finalizada")
        print(f"Frames extraídos : {self.frames.total_frames}")
        print(f"Carpeta          : {self.frames.folder}")

    def print_summary(self):

        print()
        print("=" * 60)
        print("RESUMEN")
        print("=" * 60)

        print(f"Video............. {self.video_path.name}")
        print(f"Jugador........... {self.player.name}")
        print(f"Número............ {self.player.jersey_number}")

        if self.metadata:

            print(f"Duración.......... {self.metadata.duration_minutes} minutos")
            print(f"Resolución........ {self.metadata.resolution}")
            print(f"FPS............... {self.metadata.fps}")
            print(f"Frames............ {self.metadata.total_frames:,}")

        if self.plan:

            print(f"Workspace......... {self.plan.workspace}")
            print(f"Frames Folder..... {self.plan.frames_folder}")
            print(f"Intervalo......... {self.plan.frame_interval_seconds} s")

        if self.frames:

            print(f"Frames extraídos.. {self.frames.total_frames}")

        print("=" * 60)

    def close(self):

        print("Sesión finalizada.")