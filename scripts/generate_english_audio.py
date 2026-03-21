import asyncio
from pathlib import Path
from app.services.tts_service import TTSService

questions = {
    "subject_matter": "What is shown in this artwork? Who or what is the main subject?",
    "technique_time": "How did you make this? How long did it take?",
    "inspiration": "What inspired you to create this particular piece?",
    "materials_used": "What materials did you use? Any special or traditional ones?",
    "unique_quality": "What makes this piece special or different from others?"
}

async def main():
    tts = TTSService()
    for qid, text in questions.items():
        output = Path(f"audio/questions/en_{qid}.mp3")
        await tts.generate_audio(
            text=text,
            output_path=output,
            language="en"
        )
        print(f"Generated: {output}")

if __name__ == "__main__":
    asyncio.run(main())
