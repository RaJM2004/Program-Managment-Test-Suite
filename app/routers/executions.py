from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import (
    ExecutionRun, ExecutionStep, Protocol, ProtocolRevision, TestStep, User, EvidenceArtifact
)
from app.models.enums import ExecutionStatus, StepVerdict, ProtocolStatus
from app.schemas.all_schemas import (
    ExecutionRunCreate, ExecutionRunResponse, StepSubmit, ExecutionStepResponse
)
from app.services.audit_service import AuditService
from app.models.entities import utcnow

router = APIRouter(prefix="/executions", tags=["Test Execution Engine"])

@router.post("", response_model=ExecutionRunResponse)
def create_execution_run(data: ExecutionRunCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proto = db.query(Protocol).filter(Protocol.id == data.protocol_id, Protocol.organization_id == current_user.organization_id).first()
    if not proto:
        raise HTTPException(status_code=400, detail="Invalid protocol")

    # GxP Check: If pre_approval_required is True, protocol must be in APPROVED status
    if proto.pre_approval_required and proto.status != ProtocolStatus.APPROVED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot execute against an unapproved protocol revision when pre-approval is required"
        )

    latest_rev = db.query(ProtocolRevision).filter(
        ProtocolRevision.protocol_id == proto.id
    ).order_by(ProtocolRevision.revision_number.desc()).first()

    run = ExecutionRun(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        protocol_id=proto.id,
        protocol_revision_id=latest_rev.id if latest_rev else "rev-1",
        status=ExecutionStatus.NOT_STARTED,
        assigned_executor_id=data.assigned_executor_id or current_user.id
    )
    db.add(run)
    db.flush()

    # Pre-populate execution steps from protocol
    for suite in proto.test_suites:
        for tc in suite.test_cases:
            for step in tc.test_steps:
                exec_step = ExecutionStep(
                    execution_run_id=run.id,
                    test_step_id=step.id,
                    attempt_number=1,
                    verdict=StepVerdict.NOT_EXECUTED,
                    is_latest_attempt=True
                )
                db.add(exec_step)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CREATE_EXECUTION_RUN",
        record_type="EXECUTION_RUN",
        record_id=run.id
    )
    db.commit()
    db.refresh(run)
    return run

@router.get("", response_model=List[ExecutionRunResponse])
def get_executions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(ExecutionRun).filter(ExecutionRun.organization_id == current_user.organization_id).all()

@router.get("/{execution_id}", response_model=ExecutionRunResponse)
def get_execution(execution_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    run = db.query(ExecutionRun).filter(ExecutionRun.id == execution_id, ExecutionRun.organization_id == current_user.organization_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Execution not found")
    return run

@router.post("/{execution_id}/start", response_model=ExecutionRunResponse)
def start_execution(execution_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    run = db.query(ExecutionRun).filter(ExecutionRun.id == execution_id, ExecutionRun.organization_id == current_user.organization_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Execution not found")
    if run.status in [ExecutionStatus.CLOSED, ExecutionStatus.APPROVED]:
        raise HTTPException(status_code=400, detail="Cannot start a closed or approved execution")

    run.status = ExecutionStatus.IN_PROGRESS
    if not run.started_at:
        run.started_at = utcnow()

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="START_EXECUTION",
        record_type="EXECUTION_RUN",
        record_id=run.id
    )
    db.commit()
    db.refresh(run)
    return run

@router.post("/{execution_id}/pause", response_model=ExecutionRunResponse)
def pause_execution(execution_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    run = db.query(ExecutionRun).filter(ExecutionRun.id == execution_id, ExecutionRun.organization_id == current_user.organization_id).first()
    if not run or run.status != ExecutionStatus.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="Execution cannot be paused in current state")
    run.status = ExecutionStatus.PAUSED
    db.commit()
    db.refresh(run)
    return run

@router.post("/{execution_id}/resume", response_model=ExecutionRunResponse)
def resume_execution(execution_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    run = db.query(ExecutionRun).filter(ExecutionRun.id == execution_id, ExecutionRun.organization_id == current_user.organization_id).first()
    if not run or run.status != ExecutionStatus.PAUSED:
        raise HTTPException(status_code=400, detail="Execution is not paused")
    run.status = ExecutionStatus.IN_PROGRESS
    db.commit()
    db.refresh(run)
    return run

@router.get("/{execution_id}/steps", response_model=List[ExecutionStepResponse])
def get_execution_steps(execution_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(ExecutionStep).filter(ExecutionStep.execution_run_id == execution_id).all()

@router.post("/{execution_id}/steps/{step_id}/submit", response_model=ExecutionStepResponse)
def submit_execution_step(
    execution_id: str, step_id: str, data: StepSubmit, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    run = db.query(ExecutionRun).filter(ExecutionRun.id == execution_id, ExecutionRun.organization_id == current_user.organization_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Execution run not found")
    if run.status in [ExecutionStatus.CLOSED, ExecutionStatus.APPROVED]:
        raise HTTPException(status_code=400, detail="Execution is completed or closed; results cannot be submitted")

    # Find step definition
    test_step = db.query(TestStep).filter(TestStep.id == step_id).first()
    if not test_step:
        raise HTTPException(status_code=404, detail="Test step not found")

    # Sequential enforcement check: preceding mandatory steps must be executed
    if test_step.step_dependencies:
        # Check dependencies
        for dep_seq in test_step.step_dependencies:
            dep_step = db.query(TestStep).filter(
                TestStep.test_case_id == test_step.test_case_id,
                TestStep.sequence_number == dep_seq
            ).first()
            if dep_step:
                dep_exec = db.query(ExecutionStep).filter(
                    ExecutionStep.execution_run_id == run.id,
                    ExecutionStep.test_step_id == dep_step.id,
                    ExecutionStep.verdict.in_([StepVerdict.PASS, StepVerdict.FAIL, StepVerdict.NOT_APPLICABLE])
                ).first()
                if not dep_exec:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Sequential dependency violation: Step {dep_seq} must be executed first"
                    )

    # Mandatory evidence enforcement
    if test_step.requires_evidence and data.verdict != StepVerdict.NOT_APPLICABLE:
        evidence_count = db.query(EvidenceArtifact).filter(
            EvidenceArtifact.execution_id == run.id,
            EvidenceArtifact.step_id == step_id
        ).count()
        if evidence_count == 0:
            raise HTTPException(
                status_code=400,
                detail="Mandatory evidence violation: Evidence must be uploaded before submitting this step"
            )

    exec_step = db.query(ExecutionStep).filter(
        ExecutionStep.execution_run_id == run.id,
        ExecutionStep.test_step_id == step_id,
        ExecutionStep.is_latest_attempt == True
    ).first()

    if not exec_step:
        exec_step = ExecutionStep(
            execution_run_id=run.id,
            test_step_id=step_id,
            attempt_number=1,
            is_latest_attempt=True
        )
        db.add(exec_step)

    exec_step.verdict = data.verdict
    exec_step.actual_result = data.actual_result
    exec_step.comments = data.comments
    exec_step.executed_by = current_user.id
    exec_step.executed_at = utcnow()

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="SUBMIT_STEP_VERDICT",
        record_type="EXECUTION_STEP",
        record_id=exec_step.id,
        new_state={"verdict": data.verdict.value, "step_id": step_id}
    )
    db.commit()
    db.refresh(exec_step)
    return exec_step

@router.post("/{execution_id}/submit-review", response_model=ExecutionRunResponse)
def submit_execution_for_review(execution_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    run = db.query(ExecutionRun).filter(ExecutionRun.id == execution_id, ExecutionRun.organization_id == current_user.organization_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Execution not found")

    # Check that all mandatory steps have been executed
    pending_mandatory = db.query(ExecutionStep).join(TestStep).filter(
        ExecutionStep.execution_run_id == run.id,
        TestStep.is_mandatory == True,
        ExecutionStep.verdict == StepVerdict.NOT_EXECUTED
    ).first()

    if pending_mandatory:
        raise HTTPException(
            status_code=400,
            detail="Cannot submit execution for review: Mandatory steps remain unexecuted"
        )

    run.status = ExecutionStatus.SUBMITTED
    run.completed_at = utcnow()

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="SUBMIT_EXECUTION_REVIEW",
        record_type="EXECUTION_RUN",
        record_id=run.id
    )
    db.commit()
    db.refresh(run)
    return run
