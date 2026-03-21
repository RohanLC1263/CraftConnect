import asyncio
from app.agents.customization_interview_agent import CustomizationInterviewAgent

async def main():
    agent = CustomizationInterviewAgent()
    try:
        res = await agent.initialize_session("en")
        print("Success:", res)
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
