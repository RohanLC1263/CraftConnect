
import logging
import sys
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("--- DEBUG IMPORT START ---")

try:
    print("Attempting to import ImageQualityAgent...")
    from app.agents.image_quality_agent import ImageQualityAgent
    print("SUCCESS: ImageQualityAgent imported")
    agent = ImageQualityAgent(logger)
    print("SUCCESS: ImageQualityAgent initialized")
except Exception as e:
    print(f"FAILURE: ImageQualityAgent: {e}")

try:
    print("Attempting to import ArtisanTrustProfileAgent...")
    from app.agents.artisan_trust_profile_agent import ArtisanTrustProfileAgent
    print("SUCCESS: ArtisanTrustProfileAgent imported")
    agent = ArtisanTrustProfileAgent(logger)
    print("SUCCESS: ArtisanTrustProfileAgent initialized")
except Exception as e:
    print(f"FAILURE: ArtisanTrustProfileAgent: {e}")

try:
    print("Attempting to import ListingContentAssistant...")
    from app.agents.listing_content_assistant import ListingContentAssistant
    print("SUCCESS: ListingContentAssistant imported")
    agent = ListingContentAssistant(logger)
    print("SUCCESS: ListingContentAssistant initialized")
except Exception as e:
    print(f"FAILURE: ListingContentAssistant: {e}")

print("--- DEBUG IMPORT END ---")
