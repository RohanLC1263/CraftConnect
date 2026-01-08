# scripts/test_content_generator.py
import asyncio
from app.api.content_generator import ContentGenerator

async def run():
    cg = ContentGenerator()
    sample_vision = {"craft_type":"Terracotta pot","region":"Rajasthan","materials":["clay"],"techniques":["wheel throwing"],"unique_features":["hand-carved rim"]}
    sample_auth = {"score": 75}
    out = await cg.generate_content(sample_vision, sample_auth)
    print("Story words:", len(out["story"].split()))
    print("Market words:", len(out["description"].split()))
    print(out["title"])
    print(out["seo_keywords"])

asyncio.run(run())
