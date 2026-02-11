"""
Output Validator for Story Generation

5-step validation pipeline:
1. Length validation
2. Forbidden pattern detection
3. Named entity validation
4. Citation validation
5. Confidence alignment verification
"""

import re
import logging
from typing import List, Tuple, Dict, Any, Optional

from app.agents.schemas import Retrieval, DownstreamInstructions

logger = logging.getLogger(__name__)


class OutputValidator:
    """
    Validates LLM output to prevent hallucination and ensure quality
    """
    
    # Forbidden patterns (regex)
    FORBIDDEN_PATTERNS = [
        (r'\b\d{4}\b', "specific_year"),  # Specific years like 1543
        (r'\b(invented|discovered|created|founded) in \d{4}\b', "invention_date"),
        (r'\b(Mr\.|Mrs\.|Ms\.|Dr\.)\s+[A-Z][a-z]+', "named_person"),
        (r'\b(cures|treats|heals|prevents)\b', "health_claim"),
        (r'\bINR\s*\d+', "specific_price"),
        (r'\b(guaranteed|proven|scientifically proven)\b', "absolute_claim"),
        (r'\b\$\d+', "dollar_price"),
        (r'\b(always|never|all|none|every)\b', "absolute_quantifier")
    ]
    
    # Hedging words (for confidence alignment)
    HEDGING_WORDS = [
        "may", "might", "could", "possibly", "perhaps", "likely",
        "believed", "thought", "traditionally", "often", "typically",
        "commonly", "generally", "usually", "according to", "appears to"
    ]
    
    def __init__(self):
        logger.info("OutputValidator initialized")
    
    def validate_length(
        self,
        text: str,
        expected_length: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate output length
        
        Args:
            text: Generated text
            expected_length: "short", "medium", or "long"
        
        Returns:
            (is_valid, error_message)
        """
        word_count = len(text.split())
        
        bounds = {
            "short": (40, 90),
            "medium": (50, 200),
            "long": (220, 350)
        }
        
        min_words, max_words = bounds.get(expected_length, (90, 180))
        
        if word_count < min_words:
            return False, f"Output too short: {word_count} words (min: {min_words})"
        elif word_count > max_words:
            return False, f"Output too long: {word_count} words (max: {max_words})"
        else:
            return True, None
    
    def detect_forbidden_patterns(
        self,
        text: str,
        retrievals: List[Retrieval]
    ) -> List[Tuple[str, str]]:
        """
        Detect forbidden patterns in text that are not in retrievals
        
        Args:
            text: Generated text
            retrievals: Source retrievals
        
        Returns:
            List of (pattern_match, pattern_type) tuples
        """
        # Combine all retrieval text
        retrieval_text = " ".join([r.text_snippet for r in retrievals])
        
        violations = []
        
        for pattern, pattern_type in self.FORBIDDEN_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            
            for match in matches:
                # Check if this match appears in retrievals
                if match.lower() not in retrieval_text.lower():
                    violations.append((match, pattern_type))
        
        return violations
    
    def validate_entities(
        self,
        text: str,
        retrievals: List[Retrieval]
    ) -> Tuple[bool, List[str]]:
        """
        Validate that named entities in text appear in retrievals
        
        Issue 29: Use regex sentence splitting for better accuracy
        
        Args:
            text: Generated text
            retrievals: Source retrievals
        
        Returns:
            (is_valid, ungrounded_entities)
        """
        # Combine all retrieval text
        retrieval_text = " ".join([r.text_snippet for r in retrievals])
        
        # Issue 29: Use regex to split into sentences
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Allowlist for structured tokens / transition words that are not real entities
        non_entity_tokens = {"URL", "Further", "Additional", "SOURCE", "Note", "Important"}
        common_words = {"The", "This", "These", "Those", "It", "Its", "In", "On", "At", "For", "With", "From", "To", "Of", "And", "Or", "But", "By", "As", "If", "Then", "When", "Where", "Here", "There"}
        
        entities = []
        for sentence in sentences:
            words = sentence.split()
            for i, word in enumerate(words):
                # Skip first word of sentence (capitalized due to sentence start)
                if i == 0:
                    continue
                
                # Check if capitalized and not common word
                if len(word) > 2 and word[0].isupper():
                    # Remove punctuation
                    clean_word = re.sub(r'[^\w]', '', word)
                    if clean_word and clean_word not in common_words and clean_word not in non_entity_tokens:
                        entities.append(clean_word)
        
        # Check if entities appear in retrievals
        ungrounded_entities = []
        for entity in entities:
            if entity.lower() not in retrieval_text.lower():
                ungrounded_entities.append(entity)
        
        is_valid = len(ungrounded_entities) == 0
        return is_valid, ungrounded_entities
    
    def extract_citations(self, text: str) -> List[str]:
        """
        Extract [SOURCE_ID] citations from text
        
        Args:
            text: Generated text
        
        Returns:
            List of source IDs
        """
        # Pattern: [SOURCE_ID] or [SOURCE: SOURCE_ID]
        pattern = r'\[(?:SOURCE:\s*)?([A-Z0-9_\-]+)\]'
        matches = re.findall(pattern, text)
        return matches
    
    def validate_citations(
        self,
        text: str,
        retrievals: List[Retrieval]
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that citations are present and valid
        
        Args:
            text: Generated text
            retrievals: Source retrievals
        
        Returns:
            (is_valid, error_message)
        """
        # Extract citations from text
        cited_sources = self.extract_citations(text)
        
        if not cited_sources:
            return False, "No citations found in output"
        
        # Get valid source IDs from retrievals
        valid_source_ids = {r.source_id for r in retrievals}
        
        # Check if all cited sources are valid
        invalid_citations = [s for s in cited_sources if s not in valid_source_ids]
        
        if invalid_citations:
            return False, f"Invalid citations: {invalid_citations}"
        
        # Check if every paragraph has at least one citation
        paragraphs = text.split('\n\n')
        for i, para in enumerate(paragraphs):
            if len(para.strip()) > 20:  # Ignore very short paragraphs
                para_citations = self.extract_citations(para)
                if not para_citations:
                    return False, f"Paragraph {i+1} missing citation"
        
        return True, None
    
    def count_hedging_words(self, text: str) -> int:
        """Count hedging words in text"""
        text_lower = text.lower()
        count = sum(1 for word in self.HEDGING_WORDS if word in text_lower)
        return count
    
    def validate_confidence_alignment(
        self,
        text: str,
        downstream_instructions: DownstreamInstructions,
        decision_type: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate that output confidence aligns with instructions
        
        Args:
            text: Generated text
            downstream_instructions: Instructions from RAG retrieval
            decision_type: Decision type from classifier
        
        Returns:
            (is_valid, error_message)
        """
        confidence_level = downstream_instructions.confidence_level
        hedging_required = downstream_instructions.hedging_required
        
        # Count hedging words
        hedging_count = self.count_hedging_words(text)
        word_count = len(text.split())
        hedging_ratio = hedging_count / word_count if word_count > 0 else 0
        
        # Check LOW confidence requirements
        if confidence_level == "LOW":
            if hedging_count < 2:
                return False, f"LOW confidence requires ≥2 hedging words (found: {hedging_count})"
            
            # Check for disclaimer
            if "limited" not in text.lower() and "note:" not in text.lower():
                return False, "LOW confidence requires disclaimer"
        
        # Check MEDIUM confidence
        elif confidence_level == "MEDIUM":
            if hedging_required and hedging_count < 1:
                return False, f"Hedging required but not found (found: {hedging_count})"
        
        # Check for REQUIRE_USER_CONFIRMATION disclaimer
        if decision_type == "REQUIRE_USER_CONFIRMATION":
            if "confirmation" not in text.lower() and "verify" not in text.lower():
                return False, "REQUIRE_USER_CONFIRMATION requires disclaimer"
        
        return True, None
    
    def run_full_validation(
        self,
        text: str,
        retrievals: List[Retrieval],
        downstream_instructions: DownstreamInstructions,
        expected_length: str = "medium",
        decision_type: str = "AUTO_ACCEPT"
    ) -> Tuple[bool, List[str]]:
        """
        Run complete validation pipeline
        
        Args:
            text: Generated text
            retrievals: Source retrievals
            downstream_instructions: Instructions from RAG
            expected_length: Expected output length
            decision_type: Decision type from classifier
        
        Returns:
            (is_valid, error_messages)
        """
        errors = []
        
        # Step 1: Length validation
        is_valid, error = self.validate_length(text, expected_length)
        if not is_valid:
            errors.append(f"Length: {error}")
        
        # Step 2: Forbidden patterns
        violations = self.detect_forbidden_patterns(text, retrievals)
        if violations:
            for match, pattern_type in violations[:3]:  # Limit to 3
                errors.append(f"Forbidden pattern ({pattern_type}): {match}")
        
        # Step 3: Named entities
        is_valid, ungrounded = self.validate_entities(text, retrievals)
        if not is_valid and ungrounded:
            errors.append(f"Ungrounded entities: {ungrounded[:3]}")
        
        # Step 4: Citations
        is_valid, error = self.validate_citations(text, retrievals)
        if not is_valid:
            errors.append(f"Citations: {error}")
        
        # Step 5: Confidence alignment
        is_valid, error = self.validate_confidence_alignment(
            text, downstream_instructions, decision_type
        )
        if not is_valid:
            errors.append(f"Confidence: {error}")
        
        # Overall validation
        is_valid = len(errors) == 0
        
        if is_valid:
            logger.info("Validation passed")
        else:
            logger.warning(f"Validation failed: {errors}")
        
        return is_valid, errors
