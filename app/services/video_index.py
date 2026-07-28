import json
from pathlib import Path

from app.models.downloaded_video import DownloadedVideo


class VideoIndex:

    def __init__(self, videos_folder: str = "videos"):

        folder = Path(videos_folder)
        folder.mkdir(parents=True, exist_ok=True)

        self.index_file = folder / "index.json"

        if not self.index_file.exists():
            self.save({})

    # ---------------------------------------------------------
    # Archivo
    # ---------------------------------------------------------

    def load(self) -> dict:

        with open(self.index_file, "r", encoding="utf-8") as file:
            return json.load(file)

    def save(self, data: dict) -> None:

        with open(self.index_file, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

    # ---------------------------------------------------------
    # Operaciones
    # ---------------------------------------------------------

    def get(self, video_id: str) -> DownloadedVideo | None:

        data = self.load()

        cached = data.get(video_id)

        if cached is None:
            return None

        return DownloadedVideo(
            video_id=video_id,
            url="",
            title=cached["title"],
            file_path=Path("videos") / cached["file_name"],
            width=cached["width"],
            height=cached["height"],
            fps=cached["fps"],
            duration_seconds=cached["duration_seconds"],
            size_mb=cached["size_mb"],
        )

    def put(self, video: DownloadedVideo) -> None:

        data = self.load()

        data[video.video_id] = {

            "title": video.title,

            "file_name": video.file_path.name,

            "width": video.width,

            "height": video.height,

            "fps": video.fps,

            "duration_seconds": video.duration_seconds,

            "size_mb": video.size_mb

        }

        self.save(data)

    def contains(self, video_id: str) -> bool:

        return self.get(video_id) is not None

    def remove(self, video_id: str) -> None:

        data = self.load()

        if video_id in data:
            del data[video_id]
            self.save(data)

    def clear(self) -> None:

        self.save({})