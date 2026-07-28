from __future__ import annotations
import json
from pathlib import Path
import cv2

INPUT_FILE = Path("output/target_player.json")
OUTPUT_FILE = Path("output/target_player_tracking.json")

def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def distance(c1,c2):
    return ((c1[0]-c2[0])**2+(c1[1]-c2[1])**2)**0.5

def main():
    data=load_json(INPUT_FILE)
    video=data["video"]
    anchors=data["player_detections"]
    first=anchors[0]
    last=anchors[-1]
    start_frame=first["video_frame"]
    end_frame=last["video_frame"]
    cap=cv2.VideoCapture(video["path"])
    if not cap.isOpened():
        raise RuntimeError("Cannot open video")
    cap.set(cv2.CAP_PROP_POS_FRAMES,start_frame)
    target_track=None
    tracking=[]
    current=start_frame
    while current<=end_frame:
        ok,frame=cap.read()
        if not ok:
            break
        detections=[]  # TODO: replace with PlayerDetector.detect(frame)
        if current==start_frame:
            anchor_center=tuple(first["center"])
            best=None
            best_dist=1e12
            for det in detections:
                d=distance(anchor_center,det.center)
                if d<best_dist:
                    best=det
                    best_dist=d
            if best is not None:
                target_track=best.track_id
        if target_track is not None:
            for det in detections:
                if det.track_id==target_track:
                    tracking.append({
                        "video_frame":current,
                        "bbox":list(det.bbox),
                        "center":list(det.center),
                        "confidence":float(det.confidence),
                        "track_id":int(det.track_id)
                    })
                    break
        current+=1
    cap.release()
    save_json(OUTPUT_FILE,{
        "video":video,
        "target_track_id":target_track,
        "frames_processed":end_frame-start_frame+1,
        "frames_found":len(tracking),
        "tracking":tracking
    })
    print("Done")

if __name__=="__main__":
    main()
