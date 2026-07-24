from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class AnalysisPlan:

    analysis_type: str

    frame_interval_seconds: float

    start_second: float = 0.0

    end_second: float | None = None

    max_frames: int = 999999

    ai_model: str = ""

    estimated_time_minutes: float = 0

    estimated_cost_usd: float = 0

    workspace: Path | None = None

    frames_folder: Path | None = None

    def __str__(self) -> str:

        end = (
            f"{self.end_second} s"
            if self.end_second is not None
            else "Fin del video"
        )

        return (
            "\n"
            "=====================================\n"
            " PLAYERMIND - ANALYSIS PLAN\n"
            "=====================================\n"
            f"Tipo análisis : {self.analysis_type}\n"
            f"Inicio        : {self.start_second} s\n"
            f"Fin           : {end}\n"
            f"Intervalo     : {self.frame_interval_seconds} s\n"
            f"Máx. Frames   : {self.max_frames}\n"
            f"Modelo IA     : {self.ai_model}\n"
            f"Tiempo Est.   : {self.estimated_time_minutes:.1f} min\n"
            f"Costo Est.    : USD {self.estimated_cost_usd:.2f}\n"
            f"Workspace     : {self.workspace}\n"
            f"Frames        : {self.frames_folder}\n"
            "====================================="
        )