from app.services.highlight_generator import HighlightGenerator

generator = HighlightGenerator()

video = generator.generate_highlights(
    clips_folder="clips/Torneo Nacional U17A. Kanteranos Vs Fortaleza/Positivo",
    output_name="Highlights_Positivos.mp4",
)

print()
print("Video generado:")
print(video)