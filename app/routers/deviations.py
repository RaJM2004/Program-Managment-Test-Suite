import random
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import (
    Deviation, DeviationInvestigation, CorrectiveAction, RetestRecord, User, ExecutionStep
)
from app.models.enums import DeviationStatus, StepVerdict
from app.schemas.all_schemas import (
    DeviationCreate, DeviationResponse, DeviationInvestigationCreate,
    CorrectiveActionCreate, RetestRecordCreate, DeviationCloseRequest
)
from app.services.audit_service import AuditService
from app.models.entities import utcnow

router = APIRouter(prefix="/deviations", tags=["Deviation & Issue Management"])

@router.post("", response_model=DeviationResponse)
def create_deviation(data: DeviationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Unique deviation number: DEV-YYYYMMDD-XXXX
    dev_num = f"DEV-{int(utcnow().timestamp())}-{random.randint(100, 999)}"

    dev = Deviation(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        execution_id=data.execution_id,
        step_id=data.step_id,
        deviation_number=dev_num,
        title=data.title,
        description=data.description,
        severity=data.severity,
        status=DeviationStatus.OPEN,
        assigned_investigator_id=current_user.id
    )
    db.add(dev)
    db.commit()
    db.refresh(dev)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CREATE_DEVIATION",
        record_type="DEVIATION",
        record_id=dev.id,
        new_state={"deviation_number": dev.deviation_number}
    )
    db.commit()
    return dev

@router.get("", response_model=List[DeviationResponse])
def get_deviations(project_id: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(Deviation).filter(Deviation.organization_id == current_user.organization_id)
    if project_id:
        q = q.filter(Deviation.project_id == project_id)
    return q.all()

@router.get("/{deviation_id}", response_model=DeviationResponse)
def get_deviation(deviation_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    dev = db.query(Deviation).filter(Deviation.id == deviation_id, Deviation.organization_id == current_user.organization_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Deviation not found")
    return dev

@router.post("/{deviation_id}/investigations")
def add_investigation(deviation_id: str, data: DeviationInvestigationCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    dev = db.query(Deviation).filter(Deviation.id == deviation_id, Deviation.organization_id == current_user.organization_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Deviation not found")

    inv = DeviationInvestigation(
        deviation_id=dev.id,
        root_cause=data.root_cause,
        impact_assessment=data.impact_assessment,
        investigated_by=current_user.id
    )
    dev.status = DeviationStatus.INVESTIGATING
    db.add(inv)
    db.commit()
    return {"message": "Investigation added successfully", "investigation_id": inv.id}

@router.post("/{deviation_id}/corrective-actions")
def add_corrective_action(deviation_id: str, data: CorrectiveActionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    dev = db.query(Deviation).filter(Deviation.id == deviation_id, Deviation.organization_id == current_user.organization_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Deviation not found")

    ca = CorrectiveAction(
        deviation_id=dev.id,
        action_description=data.action_description,
        assigned_to=data.assigned_to,
        target_date=data.target_date
    )
    dev.status = DeviationStatus.CORRECTIVE_ACTION_PENDING
    db.add(ca)
    db.commit()
    return {"message": "Corrective action logged", "corrective_action_id": ca.id}

@router.post("/{deviation_id}/retests")
def initiate_retest(deviation_id: str, data: RetestRecordCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    dev = db.query(Deviation).filter(Deviation.id == deviation_id, Deviation.organization_id == current_user.organization_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Deviation not found")

    count = db.query(RetestRecord).filter(RetestRecord.deviation_id == dev.id).count()

    retest = RetestRecord(
        deviation_id=dev.id,
        step_id=data.step_id,
        attempt_number=count + 1,
        retest_verdict=data.verdict,
        actual_result=data.actual_result,
        executed_by=current_user.id
    )
    dev.status = DeviationStatus.UNDER_REVIEW
    db.add(retest)

    # Note: Retest passes do NOT automatically close the deviation (GxP rule)
    db.commit()
    return {"message": "Retest executed and preserved", "retest_id": retest.id}

@router.post("/{deviation_id}/close", response_model=DeviationResponse)
def close_deviation(deviation_id: str, data: DeviationCloseRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    dev = db.query(Deviation).filter(Deviation.id == deviation_id, Deviation.organization_id == current_user.organization_id).first()
    if not dev:
        raise HTTPException(status_code=404, detail="Deviation not found")

    dev.status = DeviationStatus.CLOSED
    dev.closed_at = utcnow()
    dev.closed_by = current_user.id

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CLOSE_DEVIATION",
        record_type="DEVIATION",
        record_id=dev.id,
        reason=data.closure_reason
    )
    db.commit()
    db.refresh(dev)
    return dev
