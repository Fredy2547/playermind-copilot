from app.models.match_event import MatchEvent
from app.services.video_clipper import VideoClipper


clipper = VideoClipper()

events = [

    MatchEvent(
        minute=8,
        second=40,
        cat="Positivo",
        event="Salida",
    ),

    MatchEvent(
        minute=15,
        second=21,
        cat="Positivo",
        event="Pase",
    ),

    MatchEvent(
        minute=30,
        second=28,
        cat="Positivo",
        event="Pase",
    ),

    MatchEvent(
        minute=31,
        second=22,
        cat="Positivo",
        event="Recuperación",
    ),
     MatchEvent(
        minute=43,
        second=2,
        cat="Positivo",
        event="Salida",
    ),

]

clips = clipper.extract_clips(
    video_path="videos/Torneo Nacional U17A. Kanteranos Vs Fortaleza.mp4",
    events=events,
)

print()

print("Clips generados:")

for clip in clips:
    print(clip)