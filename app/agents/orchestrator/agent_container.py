
from typing import Optional, Dict, Any

class AgentContainer:
    """
    Dependency Injection Container for Agents.
    Holds references to all initialized agents.
    """
    
    def __init__(
        self,
        classifier_agent,
        rag_agent,
        story_agent,
        packager_agent,
        auth_validator_agent,
        image_quality_agent=None,
        artisan_trust_agent=None,
        listing_assistant=None,
        marketplace_agent=None,
        market_agent=None,
        visual_grounding_agent=None
    ):
        self.classifier = classifier_agent
        self.rag = rag_agent
        self.story = story_agent
        self.packager = packager_agent
        self.auth_validator = auth_validator_agent
        
        self.image_quality = image_quality_agent
        self.artisan_trust = artisan_trust_agent
        self.listing_assistant = listing_assistant
        self.marketplace = marketplace_agent
        self.market = market_agent
        self.visual_grounding = visual_grounding_agent
        
    def validate_dependencies(self):
        """Ensure critical agents are present."""
        missing = []
        if not self.classifier: missing.append("CraftClassifierAgent")
        if not self.rag: missing.append("RAGRetrieverAgent")
        if not self.story: missing.append("StoryGenerationAgent")
        
        if missing:
            raise ValueError(f"Missing required agents: {', '.join(missing)}")
            
    def get_all_agents(self) -> Dict[str, Any]:
        return {
            "classifier": self.classifier,
            "rag": self.rag,
            "story": self.story,
            "packager": self.packager,
            "auth_validator": self.auth_validator,
            "image_quality": self.image_quality,
            "artisan_trust": self.artisan_trust,
            "listing_assistant": self.listing_assistant,
            "marketplace": self.marketplace,
            "market": self.market,
            "visual_grounding": self.visual_grounding
        }
