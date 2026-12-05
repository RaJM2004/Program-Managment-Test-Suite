from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from app.models.enums import LLMProviderType, AIAssessmentCategory

class LLMProviderAdapter(ABC):
    @abstractmethod
    def analyze_evidence(
        self,
        expected_result: str,
        acceptance_criteria: Optional[str],
        extracted_content: str,
        related_context: List[str]
    ) -> Dict[str, Any]:
        """
        Analyzes multimodal evidence against test criteria.
        Returns structured analysis with assessment category, discrepancies, confidence, and explanation.
        """
        pass

class MockLLMProvider(LLMProviderAdapter):
    """
    High-fidelity deterministic LLM adapter for automated testing, offline verification,
    and fallback validation without external network dependencies.
    """
    def analyze_evidence(
        self,
        expected_result: str,
        acceptance_criteria: Optional[str],
        extracted_content: str,
        related_context: List[str]
    ) -> Dict[str, Any]:
        extracted_lower = extracted_content.lower()
        expected_lower = expected_result.lower()

        # Check for unreadable/empty
        if not extracted_content.strip() or "unreadable" in extracted_lower or "corrupt" in extracted_lower:
            return {
                "assessment": AIAssessmentCategory.UNREADABLE_EVIDENCE.value,
                "confidence": 0.3,
                "discrepancies": ["Evidence is illegible, corrupted, or blank"],
                "explanation": "Extracted text contains insufficient identifiable data."
            }

        # Check for explicit failure markers
        if "fail" in extracted_lower or "error" in extracted_lower or "mismatch" in extracted_lower:
            return {
                "assessment": AIAssessmentCategory.POTENTIAL_MISMATCH.value,
                "confidence": 0.95,
                "discrepancies": ["Observed error keyword or discrepancy in extracted evidence."],
                "explanation": f"Evidence content specifies a failure or error diverging from expected: '{expected_result}'."
            }

        # Check for matches
        tokens = [w for w in expected_lower.split() if len(w) > 3]
        matches = [t for t in tokens if t in extracted_lower]
        match_ratio = len(matches) / max(1, len(tokens))

        if match_ratio >= 0.5:
            return {
                "assessment": AIAssessmentCategory.MATCH.value,
                "confidence": 0.92,
                "discrepancies": [],
                "explanation": f"Evidence content matches {int(match_ratio*100)}% of the key criteria specified in expected result."
            }
        else:
            return {
                "assessment": AIAssessmentCategory.HUMAN_REVIEW_REQUIRED.value,
                "confidence": 0.70,
                "discrepancies": ["Partial content overlap; human verification needed."],
                "explanation": "Observed evidence does not clearly confirm all acceptance parameters."
            }

def get_llm_provider(provider_type: LLMProviderType = LLMProviderType.MOCK) -> LLMProviderAdapter:
    # Providers (OpenAI, Gemini, Claude, Azure) plug into this unified interface
    return MockLLMProvider()
