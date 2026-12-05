import time
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.models.entities import EvidenceArtifact, ExecutionStep, ExecutionRun, TestStep
from app.models.ai_models import AIAnalysisJob, AIModelUsage, DocumentChunk
from app.models.enums import AIAssessmentCategory, LLMProviderType
from app.services.storage_service import get_storage_service
from app.services.vector_service import VectorStoreAdapter
from app.services.llm_service import get_llm_provider
from app.services.audit_service import AuditService
from app.models.entities import utcnow

class MultimodalEvidenceAnalysisService:
    @staticmethod
    def analyze_evidence_artifact(
        db: Session,
        organization_id: str,
        evidence_id: str,
        user_id: str,
        provider_type: LLMProviderType = LLMProviderType.MOCK
    ) -> AIAnalysisJob:
        start_time = time.time()
        evidence = db.query(EvidenceArtifact).filter(
            EvidenceArtifact.id == evidence_id,
            EvidenceArtifact.organization_id == organization_id
        ).first()
        if not evidence:
            raise ValueError("Evidence artifact not found or unauthorized")

        test_step = db.query(TestStep).filter(TestStep.id == evidence.step_id).first()
        if not test_step:
            raise ValueError("Associated test step not found")

        # 1. Retrieve file content
        storage = get_storage_service()
        file_bytes = storage.get_file(evidence.storage_key)

        # 2. Extract evidence text / simulated OCR
        extracted_content = ""
        try:
            extracted_content = file_bytes.decode("utf-8", errors="replace")
        except Exception:
            extracted_content = f"Binary image evidence: {evidence.original_filename} (size {evidence.file_size} bytes)"

        # 3. RAG Retrieval of related validation documents & URS
        search_query = f"{test_step.instruction} {test_step.expected_result}"
        similar_chunks = VectorStoreAdapter.search_similar_chunks(
            db=db,
            organization_id=organization_id,
            project_id=evidence.project_id,
            query=search_query,
            top_k=3
        )
        context_texts = [c["content"] for c in similar_chunks]
        source_refs = [{
            "chunk_id": c["chunk_id"],
            "document_id": c["document_id"],
            "section": c["section"],
            "page_number": c["page_number"]
        } for c in similar_chunks]

        # 4. LLM Analysis
        provider = get_llm_provider(provider_type)
        analysis_result = provider.analyze_evidence(
            expected_result=test_step.expected_result,
            acceptance_criteria=test_step.acceptance_criteria,
            extracted_content=extracted_content,
            related_context=context_texts
        )

        latency = (time.time() - start_time) * 1000

        # 5. Create AI Analysis Job Record
        category = AIAssessmentCategory(analysis_result["assessment"])
        job = AIAnalysisJob(
            organization_id=organization_id,
            project_id=evidence.project_id,
            evidence_id=evidence.id,
            execution_id=evidence.execution_id,
            step_id=evidence.step_id,
            assessment_category=category,
            extracted_text=extracted_content[:2000],
            observed_values={"extracted_snippet": extracted_content[:300]},
            expected_values={
                "instruction": test_step.instruction,
                "expected_result": test_step.expected_result,
                "acceptance_criteria": test_step.acceptance_criteria
            },
            discrepancies=analysis_result["discrepancies"],
            confidence_score=analysis_result["confidence"],
            ai_explanation=analysis_result["explanation"],
            provider_name=provider_type.value,
            model_name="gemini-2.0-flash" if provider_type == LLMProviderType.GEMINI else "standard-validator-v1",
            prompt_version="v2.1",
            source_references=source_refs,
            created_by=user_id,
            created_at=utcnow()
        )
        db.add(job)
        db.flush()

        # 6. Record Usage and Regulated Audit Event
        usage = AIModelUsage(
            organization_id=organization_id,
            user_id=user_id,
            operation_type="EVIDENCE_ANALYSIS",
            provider_name=job.provider_name,
            model_name=job.model_name,
            prompt_tokens=len(extracted_content) // 4 + 150,
            completion_tokens=len(job.ai_explanation) // 4 + 50,
            total_tokens=(len(extracted_content) + len(job.ai_explanation)) // 4 + 200,
            latency_ms=latency,
            timestamp=utcnow()
        )
        db.add(usage)

        AuditService.record_event(
            db=db,
            organization_id=organization_id,
            actor_id=user_id,
            action="AI_EVIDENCE_ANALYSIS",
            record_type="AI_ANALYSIS_JOB",
            record_id=job.id,
            new_state={
                "category": category.value,
                "confidence": job.confidence_score,
                "evidence_id": evidence.id
            }
        )

        db.commit()
        db.refresh(job)
        return job
