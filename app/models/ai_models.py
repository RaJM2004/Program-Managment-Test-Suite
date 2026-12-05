from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, ForeignKey, DateTime, Enum, JSON, Table, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.entities import utcnow, generate_uuid
from app.models.enums import (
    RequirementCategory, RiskLevel, DocumentType, AIAssessmentCategory,
    AIHumanDecision, LLMProviderType
)

# Many-to-many relationship between Requirements and Risks
requirement_risks = Table(
    "requirement_risks",
    Base.metadata,
    Column("requirement_id", String(36), ForeignKey("requirements.id", ondelete="CASCADE"), primary_key=True),
    Column("risk_id", String(36), ForeignKey("risks.id", ondelete="CASCADE"), primary_key=True),
)

# Many-to-many relationship between Risks and Test Cases
risk_test_cases = Table(
    "risk_test_cases",
    Base.metadata,
    Column("risk_id", String(36), ForeignKey("risks.id", ondelete="CASCADE"), primary_key=True),
    Column("test_case_id", String(36), ForeignKey("test_cases.id", ondelete="CASCADE"), primary_key=True),
)

# Direct link between Requirements and Test Cases
requirement_test_cases = Table(
    "requirement_test_cases",
    Base.metadata,
    Column("requirement_id", String(36), ForeignKey("requirements.id", ondelete="CASCADE"), primary_key=True),
    Column("test_case_id", String(36), ForeignKey("test_cases.id", ondelete="CASCADE"), primary_key=True),
)

class Requirement(Base):
    __tablename__ = "requirements"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(Enum(RequirementCategory), default=RequirementCategory.FUNCTIONAL_SPEC, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    acceptance_criteria = Column(Text, nullable=True)
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("organization_id", "project_id", "code", "version", name="uq_req_org_proj_code_ver"),
    )

    risks = relationship("Risk", secondary=requirement_risks, back_populates="requirements")
    test_cases = relationship("TestCase", secondary=requirement_test_cases)

class Risk(Base):
    __tablename__ = "risks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    failure_mode = Column(Text, nullable=False)
    severity = Column(Enum(RiskLevel), default=RiskLevel.MEDIUM, nullable=False)
    likelihood = Column(Enum(RiskLevel), default=RiskLevel.MEDIUM, nullable=False)
    mitigation_strategy = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    requirements = relationship("Requirement", secondary=requirement_risks, back_populates="risks")
    test_cases = relationship("TestCase", secondary=risk_test_cases)

class DocumentRecord(Base):
    __tablename__ = "document_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    document_type = Column(Enum(DocumentType), default=DocumentType.SOP, nullable=False)
    current_version = Column(Integer, default=1, nullable=False)
    storage_key = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    versions = relationship("DocumentVersion", back_populates="document_record", cascade="all, delete-orphan")
    chunks = relationship("DocumentChunk", back_populates="document_record", cascade="all, delete-orphan")

class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    document_record_id = Column(String(36), ForeignKey("document_records.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    storage_key = Column(String(500), nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    change_summary = Column(Text, nullable=True)
    uploaded_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document_record = relationship("DocumentRecord", back_populates="versions")

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    document_record_id = Column(String(36), ForeignKey("document_records.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    page_number = Column(Integer, nullable=True)
    section = Column(String(255), nullable=True)
    embedding = Column(JSON, nullable=True) # Normalized vector float array
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    document_record = relationship("DocumentRecord", back_populates="chunks")

class LLMProviderConfiguration(Base):
    __tablename__ = "llm_provider_configurations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_name = Column(Enum(LLMProviderType), default=LLMProviderType.MOCK, nullable=False)
    model_name = Column(String(100), default="gemini-2.0-flash", nullable=False)
    api_key_masked = Column(String(50), nullable=True)
    api_endpoint = Column(String(255), nullable=True)
    temperature = Column(Float, default=0.0, nullable=False)
    max_tokens = Column(Integer, default=2048, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

class AIAnalysisJob(Base):
    __tablename__ = "ai_analysis_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    evidence_id = Column(String(36), ForeignKey("evidence_artifacts.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(String(36), ForeignKey("execution_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_id = Column(String(36), ForeignKey("test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    
    assessment_category = Column(Enum(AIAssessmentCategory), default=AIAssessmentCategory.HUMAN_REVIEW_REQUIRED, nullable=False)
    extracted_text = Column(Text, nullable=True)
    observed_values = Column(JSON, default=dict)
    expected_values = Column(JSON, default=dict)
    discrepancies = Column(JSON, default=list) # List of identified mismatch strings
    confidence_score = Column(Float, default=0.0, nullable=False)
    ai_explanation = Column(Text, nullable=False)
    provider_name = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    prompt_version = Column(String(50), default="v1.0", nullable=False)
    source_references = Column(JSON, default=list) # [{document_id, chunk_id, title, page_number}]

    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    human_reviews = relationship("AIHumanReview", back_populates="analysis_job", cascade="all, delete-orphan")

class AIHumanReview(Base):
    __tablename__ = "ai_human_reviews"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    analysis_job_id = Column(String(36), ForeignKey("ai_analysis_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decision = Column(Enum(AIHumanDecision), nullable=False)
    reviewer_comments = Column(Text, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    analysis_job = relationship("AIAnalysisJob", back_populates="human_reviews")

class AIModelUsage(Base):
    __tablename__ = "ai_model_usage"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), nullable=True)
    operation_type = Column(String(100), nullable=False) # EVIDENCE_ANALYSIS, RAG_RETRIEVAL, CHUNK_EMBEDDING
    provider_name = Column(String(50), nullable=False)
    model_name = Column(String(100), nullable=False)
    prompt_tokens = Column(Integer, default=0, nullable=False)
    completion_tokens = Column(Integer, default=0, nullable=False)
    total_tokens = Column(Integer, default=0, nullable=False)
    latency_ms = Column(Float, default=0.0, nullable=False)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False)
