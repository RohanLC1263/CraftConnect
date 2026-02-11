
import asyncio
from app.agents.customization_interview_agent import CustomizationInterviewAgent

async def generate_audio():
    print("Initializing agent...")
    agent = CustomizationInterviewAgent()
    
    print("Generating audio files for all questions...")
    # This method was added in Phase 2 but we need to ensure it runs
    await agent.generate_question_audio_files()
    print("Audio generation complete!")

if __name__ == "__main__":
    asyncio.run(generate_audio())
