"""Dry test: 1 artform (PICHWAI), 2 images only."""
from dotenv import load_dotenv
load_dotenv()

import sys
sys.path.insert(0, ".")

# Monkey-patch the constants before importing qa_agent
import scripts.qa.qa_agent as qa

qa.IMAGES_PER_ARTFORM = 2
qa.ARTFORMS = {"PICHWAI": qa.ARTFORMS["PICHWAI"]}

import asyncio
asyncio.run(qa.main())
