from pathlib import Path
import json

PROJECT_ROOT = Path(__file__).resolve().parent.parent

JSON_FILE = PROJECT_ROOT / "workspace" / "detections.json"

with open(JSON_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

persons = 0
balls = 0
frames_with_ball = 0

person_per_frame = []

for frame in data:

    p = 0
    b = 0

    for det in frame["detections"]:

        if det["class_name"] == "person":
            p += 1

        elif det["class_name"] == "sports ball":
            b += 1

    person_per_frame.append(p)

    persons += p
    balls += b

    if b > 0:
        frames_with_ball += 1

print("=" * 50)

print(f"Frames analizados      : {len(data)}")
print(f"Total personas         : {persons}")
print(f"Promedio por frame     : {persons / len(data):.2f}")
print(f"Máximo personas/frame  : {max(person_per_frame)}")
print(f"Mínimo personas/frame  : {min(person_per_frame)}")

print()

print(f"Balones detectados     : {balls}")
print(f"Frames con balón       : {frames_with_ball}")

print("=" * 50)

# Mostrar ejemplo del primer frame
print("\nPrimer registro del JSON:\n")

print(json.dumps(data[0], indent=4))