import os

import torch
import supervision as sv
from ultralytics import YOLO

from .config import *


class PlayerDetector:

    def __init__(self):

        # -------------------------------------------------
        # Configuración de PyTorch
        # -------------------------------------------------

        cpu_threads = os.cpu_count()

        if cpu_threads is not None:
            torch.set_num_threads(cpu_threads)

        # -------------------------------------------------
        # Cargar modelo
        # -------------------------------------------------

        self.model = YOLO(str(MODEL_PATH))

        # -------------------------------------------------
        # Información del sistema
        # -------------------------------------------------

        print()
        print("=" * 60)
        print("PLAYERMIND DETECTOR")
        print("=" * 60)
        print(f"Torch version        : {torch.__version__}")
        print(f"CPU Threads (OS)     : {os.cpu_count()}")
        print(f"Torch Threads        : {torch.get_num_threads()}")
        print(f"CUDA disponible      : {torch.cuda.is_available()}")

        if torch.cuda.is_available():
            print(f"GPU                  : {torch.cuda.get_device_name(0)}")
        else:
            print("GPU                  : No disponible (CPU Mode)")

        print(f"Modelo               : {MODEL_PATH.name}")
        print("=" * 60)
        print()

    def detect(self, frame):

        result = self.model(
            frame,
            imgsz=YOLO_IMAGE_SIZE,
            verbose=False
        )[0]

        detections = sv.Detections.from_ultralytics(result)

        detections = detections[
            detections.class_id == PERSON_CLASS
        ]

        return detections   