"""
Generate Question Audio Files
Pre-generates TTS audio for all interview questions in Hindi and Kannada.
This eliminates runtime TTS latency during the interview.
"""
import asyncio
import logging
import os
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from app.database.interview_db import get_all_questions
from app.agents.conversation_agent import ConversationAgent

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Audio output directory
AUDIO_DIR = Path("audio/questions")

# Voice mapping for TTS
VOICE_MAP = {
    "hi": "hi-IN-SwaraNeural",
    "kn": "kn-IN-GaganNeural"
}


async def generate_audio_for_question(question: dict, language: str, lang_code: str):
    """
    Generate TTS audio for a single question.
    
    Args:
        question: Question dictionary from database
        language: Language name ('Hindi' or 'Kannada')
        lang_code: Language code ('hi' or 'kn')
    """
    question_id = question['id']
    text_key = f"{language.lower()}_text"
    text = question[text_key]
    
    # Output filename: {lang_code}_{question_id}.mp3
    filename = f"{lang_code}_{question_id}.mp3"
    output_path = AUDIO_DIR / filename
    
    # Skip if already exists
    if output_path.exists():
        logger.info(f"✓ Audio already exists: {filename}")
        return True
    
    logger.info(f"Generating: {filename}")
    logger.info(f"  Text: {text[:50]}...")
    
    try:
        # Use edge-tts directly (same as ConversationAgent)
        import edge_tts
        
        voice = VOICE_MAP[lang_code]
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(output_path))
        
        # Verify file was created and has content
        if output_path.exists() and output_path.stat().st_size > 0:
            logger.info(f"✓ Successfully generated: {filename} ({output_path.stat().st_size} bytes)")
            return True
        else:
            logger.error(f"✗ File created but empty: {filename}")
            return False
            
    except Exception as e:
        logger.error(f"✗ Failed to generate {filename}: {e}")
        
        # Try gTTS fallback
        try:
            logger.info(f"  Trying gTTS fallback for {filename}...")
            from gtts import gTTS
            tts = gTTS(text=text, lang=lang_code)
            tts.save(str(output_path))
            
            if output_path.exists() and output_path.stat().st_size > 0:
                logger.info(f"✓ gTTS fallback successful: {filename}")
                return True
        except Exception as e_fallback:
            logger.error(f"✗ gTTS fallback also failed: {e_fallback}")
        
        return False


async def main():
    """Main function to generate all question audio files."""
    logger.info("=" * 70)
    logger.info("Interview Question Audio Generation")
    logger.info("=" * 70)
    
    # Create audio directory
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Audio directory: {AUDIO_DIR.absolute()}")
    
    # Get all questions from database
    questions = get_all_questions()
    
    if not questions:
        logger.error("No questions found in database!")
        return
    
    logger.info(f"Found {len(questions)} questions in database")
    
    # Languages to generate
    languages = [
        ('hindi', 'hi'),
        ('kannada', 'kn')
    ]
    
    total_files = len(questions) * len(languages)
    success_count = 0
    
    logger.info(f"Generating {total_files} audio files ({len(questions)} questions × {len(languages)} languages)")
    logger.info("-" * 70)
    
    # Generate audio for each question in each language
    for question in questions:
        logger.info(f"\nQuestion {question['order_index'] + 1}: {question['id']}")
        logger.info(f"  Category: {question['category']}")
        
        for lang_name, lang_code in languages:
            success = await generate_audio_for_question(question, lang_name, lang_code)
            if success:
                success_count += 1
    
    logger.info("=" * 70)
    logger.info(f"Generation Complete: {success_count}/{total_files} files successful")
    logger.info("=" * 70)
    
    # List all generated files
    audio_files = sorted(AUDIO_DIR.glob("*.mp3"))
    logger.info(f"\nGenerated audio files ({len(audio_files)}):")
    for audio_file in audio_files:
        size_kb = audio_file.stat().st_size / 1024
        logger.info(f"  ✓ {audio_file.name} ({size_kb:.1f} KB)")
    
    if success_count == total_files:
        logger.info("\n🎉 All audio files generated successfully!")
    else:
        logger.warning(f"\n⚠️  {total_files - success_count} files failed to generate")


if __name__ == "__main__":
    asyncio.run(main())
