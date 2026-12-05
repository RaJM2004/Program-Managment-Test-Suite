from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import (
    ApprovalWorkflow, ApprovalTask, User, ExecutionRun, Protocol, Deviation
)
from app.models.enums import ApprovalStatus, ExecutionStatus, ProtocolStatus
from app.schemas.all_schemas import (
    ApprovalWorkflowCreate, ApprovalDecisionRequest, ApprovalWorkflowResponse, ApprovalTaskResponse
)
from app.services.audit_service import AuditService
from app.models.entities import utcnow

router = APIRouter(prefix="/approvals", tags=["Review & Approval"])

@router.post("", response_model=ApprovalWorkflowResponse)
def create_approval_workflow(data: ApprovalWorkflowCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    wf = ApprovalWorkflow(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        entity_type=data.entity_type,
        entity_id=data.entity_id,
        status=ApprovalStatus.PENDING,
        submitted_by=current_user.id
    )
    db.add(wf)
    db.flush()

    task = ApprovalTask(
        workflow_id=wf.id,
        assigned_role=data.assigned_role,
        assigned_user_id=data.assigned_user_id,
        status=ApprovalStatus.PENDING
    )
    db.add(task)
    db.commit()
    db.refresh(wf)
    return wf

@router.get("", response_model=List[ApprovalWorkflowResponse])
def get_approvals(project_id: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(ApprovalWorkflow).filter(ApprovalWorkflow.organization_id == current_user.organization_id)
    if project_id:
        q = q.filter(ApprovalWorkflow.project_id == project_id)
    return q.all()

@router.get("/{approval_id}", response_model=ApprovalWorkflowResponse)
def get_approval(approval_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    wf = db.query(ApprovalWorkflow).filter(ApprovalWorkflow.id == approval_id, ApprovalWorkflow.organization_id == current_user.organization_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="Approval workflow not found")
    return wf

@router.post("/{approval_id}/decision", response_model=ApprovalWorkflowResponse)
def submit_approval_decision(
    approval_id: str, data: ApprovalDecisionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    wf = db.query(ApprovalWorkflow).filter(ApprovalWorkflow.id == approval_id, ApprovalWorkflow.organization_id == current_user.organization_id).first()
    if not wf:
        raise HTTPException(status_code=404, detail="Approval workflow not found")

    # Separation of duties: Submitter cannot approve their own submission
    if wf.submitted_by == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Separation of duties violation: Submitter cannot approve their own item"
        )

    task = db.query(ApprovalTask).filter(ApprovalTask.workflow_id == wf.id, ApprovalTask.status == ApprovalStatus.PENDING).first()
    if not task:
        raise HTTPException(status_code=400, detail="No pending approval tasks for this workflow")

    task.status = data.decision
    task.decision_reason = data.decision_reason
    task.decided_by = current_user.id
    task.decided_at = utcnow()

    wf.status = data.decision

    # Update associated entity status
    if wf.entity_type == "PROTOCOL" and data.decision == ApprovalStatus.APPROVED:
        proto = db.query(Protocol).filter(Protocol.id == wf.entity_id).first()
        if proto:
            proto.status = ProtocolStatus.APPROVED
    elif wf.entity_type == "EXECUTION" and data.decision == ApprovalStatus.APPROVED:
        exec_run = db.query(ExecutionRun).filter(ExecutionRun.id == wf.entity_id).first()
        if exec_run:
            exec_run.status = ExecutionStatus.APPROVED

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="APPROVAL_DECISION",
        record_type="APPROVAL_WORKFLOW",
        record_id=wf.id,
        new_state={"decision": data.decision.value, "reason": data.decision_reason}
    )
    db.commit()
    db.refresh(wf)
    return wf
