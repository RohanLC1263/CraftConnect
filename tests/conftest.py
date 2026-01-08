"""
Pytest fixtures for CraftConnect agent tests.

Provides reusable test data, mocks, and temporary directories.
"""

import pytest
import tempfile
import shutil
import json
from pathlib import Path
from typing import Dict, Any
from unittest.mock import Mock, MagicMock
from PIL import Image
import io

from app.agents.base_agent import RetryPolicy
from app.agents.schemas import get_current_timestamp


@pytest.fixture
def temp_mission_dir():
    """Create temporary mission directory for test artifacts."""
    temp_dir = tempfile.mkdtemp(prefix="test_mission_")
    yield Path(temp_dir)
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def fast_retry_policy():
    """Retry policy with faster delays for testing."""
    return RetryPolicy(
        max_attempts=3,
        base_delay_ms=10,  # 10ms instead of 2000ms
        exponential_backoff=True,
        transient_errors=["timeout", "rate_limit", "network_error", "api_unavailable"]
    )


@pytest.fixture
def synthetic_image():
    """Create synthetic PIL Image for testing."""
    img = Image.new('RGB', (800, 600), color='red')
    return img


@pytest.fixture
def synthetic_image_bytes():
    """Create synthetic image as bytes."""
    img = Image.new('RGB', (800, 600), color='blue')
    img_bytes = io.BytesIO()
    img.save(img_bytes, format='JPEG')
    img_bytes.seek(0)
    return img_bytes.getvalue()


@pytest.fixture
def synthetic_vision_output():
    """Synthetic VisionOutput for testing."""
    return {
        "image_id": "test_img_001",
        "predictions": [
            {"label": "pottery", "confidence": 0.92},
            {"label": "ceramic", "confidence": 0.85},
            {"label": "handcrafted", "confidence": 0.78}
        ],
        "materials": [
            {"material": "clay", "confidence": 0.88},
            {"material": "terracotta", "confidence": 0.75}
        ],
        "techniques": [
            {"technique": "wheel_throwing", "confidence": 0.82}
        ],
        "region_candidates": [
            {"region": "Rajasthan", "confidence": 0.90},
            {"region": "Gujarat", "confidence": 0.65}
        ],
        "attention_overlay_uri": None,
        "low_confidence": False,
        "warning": None,
        "agent_version": "v1.0",
        "created_at": get_current_timestamp()
    }


@pytest.fixture
def synthetic_rag_retrieval():
    """Synthetic RAGRetrieval for testing."""
    return {
        "query_id": "query_001",
        "image_id": "test_img_001",
        "retrievals": [
            {
                "source_id": "heritage_001",
                "text_snippet": "Rajasthani pottery is known for its vibrant colors and intricate designs.",
                "similarity": 0.89,
                "url": "https://example.com/rajasthan-pottery"
            },
            {
                "source_id": "heritage_002",
                "text_snippet": "Traditional clay pottery techniques have been passed down for generations.",
                "similarity": 0.76,
                "url": None
            }
        ],
        "k": 5,
        "no_matches": False,
        "suggested_expansion_keywords": [],
        "created_at": get_current_timestamp(),
        "agent_version": "v1.0"
    }


@pytest.fixture
def synthetic_story_claims():
    """Synthetic StoryClaims for testing."""
    return {
        "story_id": "story_001",
        "image_id": "test_img_001",
        "claims": [
            {
                "claim_id": "claim_001",
                "text": "This pottery is from Rajasthan",
                "source_ids": ["heritage_001"],
                "confidence": 0.89
            },
            {
                "claim_id": "claim_002",
                "text": "Made using traditional wheel throwing technique",
                "source_ids": ["heritage_002"],
                "confidence": 0.76
            }
        ],
        "agent_version": "v1.0",
        "created_at": get_current_timestamp()
    }


@pytest.fixture
def synthetic_heritage_story():
    """Synthetic heritage story text."""
    return """# Rajasthani Pottery Heritage

This beautiful piece of pottery represents the rich heritage of Rajasthan. 
Crafted using traditional wheel throwing techniques, this ceramic work showcases 
the skill and artistry passed down through generations of artisans.

The vibrant colors and intricate designs are characteristic of Rajasthani pottery, 
which has been a cornerstone of the region's cultural identity for centuries.
"""


@pytest.fixture
def synthetic_pricing_recommendation():
    """Synthetic PricingRecommendation for testing."""
    return {
        "image_id": "test_img_001",
        "quality_level": "intermediate",
        "market_median": 2500.0,
        "recommended_price": 2800.0,
        "price_range": [2200.0, 3500.0],
        "currency": "INR",
        "target_markets": ["domestic", "online"],
        "market_refs": ["etsy_pottery_001", "amazon_handmade_002"],
        "high_variance": False,
        "variance_justification": None,
        "agent_version": "v1.0",
        "created_at": get_current_timestamp()
    }


@pytest.fixture
def mock_artifact_manager(temp_mission_dir):
    """Mock artifact manager that uses temp directory."""
    mock = MagicMock()
    
    def save_artifact(mission_id, agent_name, artifact_name, data, validate=True):
        mission_dir = temp_mission_dir / mission_id / agent_name
        mission_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = mission_dir / artifact_name
        
        if isinstance(data, (dict, list)):
            with open(artifact_path, 'w') as f:
                json.dump(data, f, indent=2)
        else:
            with open(artifact_path, 'w') as f:
                f.write(str(data))
        
        return artifact_path
    
    def save_text_artifact(mission_id, agent_name, filename, content):
        mission_dir = temp_mission_dir / mission_id / agent_name
        mission_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = mission_dir / filename
        
        with open(artifact_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return artifact_path
    
    def save_binary_artifact(mission_id, agent_name, filename, data):
        mission_dir = temp_mission_dir / mission_id / agent_name
        mission_dir.mkdir(parents=True, exist_ok=True)
        artifact_path = mission_dir / filename
        
        with open(artifact_path, 'wb') as f:
            f.write(data)
        
        return artifact_path
    
    mock.save_artifact = save_artifact
    mock.save_text_artifact = save_text_artifact
    mock.save_binary_artifact = save_binary_artifact
    
    return mock


@pytest.fixture
def mock_telemetry():
    """Mock telemetry tracker."""
    mock = MagicMock()
    mock.track_agent_run = MagicMock()
    return mock


@pytest.fixture
def test_mission_id():
    """Standard test mission ID."""
    return "test_mission_001"


@pytest.fixture
def test_image_id():
    """Standard test image ID."""
    return "test_img_001"
