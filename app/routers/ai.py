from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User
from app.models.ai_models import AIAnalysisJob, AIHumanReview, AIModelUsage, LLMProviderConfiguration
from app.models.enums import LLMProviderType
from app.schemas.ai_schemas import (
    EvidenceAnalysisRequest, AIAnalysisResponse, AIHumanReviewCreate,
    AIHumanReviewResponse, RAGRetrievalRequest, RAGChunkResponse
)
from app.services.evidence_analysis_service import MultimodalEvidenceAnalysisService
from app.services.vector_service import VectorStoreAdapter
from app.services.audit_service import AuditService
from app.models.entities import utcnow

router = APIRouter(prefix="/ai", tags=["AI Orchestration & Evidence Intelligence"])

@router.post("/evidence-analysis", response_model=AIAnalysisResponse)
def analyze_evidence(data: EvidenceAnalysisRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        job = MultimodalEvidenceAnalysisService.analyze_evidence_artifact(
            db=db,
            organization_id=current_user.organization_id,
            evidence_id=data.evidence_id,
            user_id=current_user.id,
            provider_type=data.provider_type or LLMProviderType.MOCK
        )
        return job
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/evidence-analysis/{analysis_id}", response_model=AIAnalysisResponse)
def get_evidence_analysis(analysis_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(AIAnalysisJob).filter(
        AIAnalysisJob.id == analysis_id,
        AIAnalysisJob.organization_id == current_user.organization_id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found")
    return job

@router.post("/evidence-analysis/{analysis_id}/review", response_model=AIHumanReviewResponse)
def review_ai_analysis(
    analysis_id: str,
    data: AIHumanReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    job = db.query(AIAnalysisJob).filter(
        AIAnalysisJob.id == analysis_id,
        AIAnalysisJob.organization_id == current_user.organization_id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="AI analysis record not found")

    review = AIHumanReview(
        analysis_job_id=job.id,
        reviewer_id=current_user.id,
        decision=data.decision,
        reviewer_comments=data.reviewer_comments,
        reviewed_at=utcnow()
    )
    db.add(review)
    db.flush()

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="REVIEW_AI_EVIDENCE_ANALYSIS",
        record_type="AI_HUMAN_REVIEW",
        record_id=review.id,
        new_state={"decision": data.decision.value, "analysis_id": analysis_id}
    )
    db.commit()
    db.refresh(review)
    return review

@router.post("/retrieval", response_model=List[RAGChunkResponse])
def rag_retrieval(data: RAGRetrievalRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    chunks = VectorStoreAdapter.search_similar_chunks(
        db=db,
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        query=data.query,
        top_k=data.top_k
    )
    return chunks

@router.get("/models")
def get_supported_models():
    return {
        "providers": [p.value for p in LLMProviderType],
        "default_provider": LLMProviderType.MOCK.value,
        "supported_models": [
            "gemini-2.0-flash",
            "gemini-1.5-pro",
            "gpt-4o",
            "claude-3-5-sonnet-20241022",
            "standard-validator-v1"
        ]
    }

@router.get("/usage")
def get_ai_usage(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    usages = db.query(AIModelUsage).filter(AIModelUsage.organization_id == current_user.organization_id).all()
    total_tokens = sum(u.total_tokens for u in usages)
    return {
        "total_operations": len(usages),
        "total_tokens": total_tokens,
        "recent_calls": len(usages[-10:])
    }
