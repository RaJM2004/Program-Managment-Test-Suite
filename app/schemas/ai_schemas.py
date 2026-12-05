from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.enums import (
    RequirementCategory, RiskLevel, DocumentType, AIAssessmentCategory,
    AIHumanDecision, LLMProviderType
)

class RequirementCreate(BaseModel):
    project_id: str
    code: str
    title: str
    description: str
    category: RequirementCategory = RequirementCategory.FUNCTIONAL_SPEC
    acceptance_criteria: Optional[str] = None

class RequirementResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    code: str
    title: str
    description: str
    category: RequirementCategory
    version: int
    acceptance_criteria: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class RiskCreate(BaseModel):
    project_id: str
    code: str
    title: str
    failure_mode: str
    severity: RiskLevel = RiskLevel.MEDIUM
    likelihood: RiskLevel = RiskLevel.MEDIUM
    mitigation_strategy: Optional[str] = None
    requirement_ids: List[str] = []

class RiskResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    code: str
    title: str
    failure_mode: str
    severity: RiskLevel
    likelihood: RiskLevel
    mitigation_strategy: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class TraceabilityLinkCreate(BaseModel):
    requirement_id: str
    test_case_id: str

class TraceabilityMatrixItem(BaseModel):
    requirement_code: str
    requirement_title: str
    category: str
    risks: List[str]
    test_cases: List[str]
    is_verified: bool

class DocumentResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    title: str
    document_type: DocumentType
    current_version: int
    original_filename: str
    sha256_hash: str
    file_size: int
    created_at: datetime

    class Config:
        from_attributes = True

class RAGRetrievalRequest(BaseModel):
    project_id: str
    query: str
    top_k: int = 5

class RAGChunkResponse(BaseModel):
    chunk_id: str
    document_id: str
    content: str
    page_number: Optional[int]
    section: Optional[str]
    similarity: float

class EvidenceAnalysisRequest(BaseModel):
    evidence_id: str
    provider_type: Optional[LLMProviderType] = LLMProviderType.MOCK

class AIAnalysisResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    evidence_id: str
    execution_id: str
    step_id: str
    assessment_category: AIAssessmentCategory
    confidence_score: float
    discrepancies: List[str]
    ai_explanation: str
    provider_name: str
    model_name: str
    prompt_version: str
    source_references: List[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True

class AIHumanReviewCreate(BaseModel):
    decision: AIHumanDecision
    reviewer_comments: str

class AIHumanReviewResponse(BaseModel):
    id: str
    analysis_job_id: str
    reviewer_id: Optional[str]
    decision: AIHumanDecision
    reviewer_comments: str
    reviewed_at: datetime

    class Config:
        from_attributes = True
