from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import (
    Protocol, ProtocolRevision, TestSuite, TestCase, TestStep, User, Project
)
from app.models.enums import ProtocolStatus
from app.schemas.all_schemas import (
    ProtocolCreate, ProtocolRevisionCreate, ProtocolResponse,
    TestSuiteCreate, TestCaseCreate, TestStepCreate, TestStepResponse
)
from app.services.audit_service import AuditService

router = APIRouter(tags=["Test Protocol & Test Management"])

@router.post("/protocols", response_model=ProtocolResponse)
def create_protocol(data: ProtocolCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == data.project_id, Project.organization_id == current_user.organization_id).first()
    if not project:
        raise HTTPException(status_code=400, detail="Invalid project")

    proto = Protocol(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        code=data.code,
        title=data.title,
        description=data.description,
        pre_approval_required=data.pre_approval_required,
        status=ProtocolStatus.DRAFT,
        created_by=current_user.id
    )
    db.add(proto)
    db.flush()

    rev = ProtocolRevision(
        protocol_id=proto.id,
        revision_number=1,
        title=proto.title,
        description=proto.description,
        change_reason="Initial creation",
        status=ProtocolStatus.DRAFT,
        created_by=current_user.id
    )
    db.add(rev)
    db.commit()
    db.refresh(proto)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CREATE_PROTOCOL",
        record_type="PROTOCOL",
        record_id=proto.id
    )
    db.commit()
    return proto

@router.get("/protocols", response_model=List[ProtocolResponse])
def get_protocols(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Protocol).filter(Protocol.organization_id == current_user.organization_id).all()

@router.get("/protocols/{protocol_id}", response_model=ProtocolResponse)
def get_protocol(protocol_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proto = db.query(Protocol).filter(Protocol.id == protocol_id, Protocol.organization_id == current_user.organization_id).first()
    if not proto:
        raise HTTPException(status_code=404, detail="Protocol not found")
    return proto

@router.post("/protocols/{protocol_id}/revisions", response_model=ProtocolResponse)
def create_protocol_revision(protocol_id: str, data: ProtocolRevisionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proto = db.query(Protocol).filter(Protocol.id == protocol_id, Protocol.organization_id == current_user.organization_id).first()
    if not proto:
        raise HTTPException(status_code=404, detail="Protocol not found")

    proto.current_revision_number += 1
    proto.status = ProtocolStatus.DRAFT

    rev = ProtocolRevision(
        protocol_id=proto.id,
        revision_number=proto.current_revision_number,
        title=proto.title,
        change_reason=data.change_reason,
        status=ProtocolStatus.DRAFT,
        created_by=current_user.id
    )
    db.add(rev)
    db.commit()
    db.refresh(proto)
    return proto

@router.post("/test-suites")
def create_test_suite(data: TestSuiteCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    suite = TestSuite(
        protocol_id=data.protocol_id,
        name=data.name,
        description=data.description,
        sequence_order=data.sequence_order
    )
    db.add(suite)
    db.commit()
    db.refresh(suite)
    return {"id": suite.id, "protocol_id": suite.protocol_id, "name": suite.name}

@router.post("/test-cases")
def create_test_case(data: TestCaseCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tc = TestCase(
        test_suite_id=data.test_suite_id,
        code=data.code,
        title=data.title,
        objective=data.objective,
        sequence_order=data.sequence_order
    )
    db.add(tc)
    db.commit()
    db.refresh(tc)
    return {"id": tc.id, "code": tc.code, "title": tc.title}

@router.post("/test-steps", response_model=TestStepResponse)
def create_test_step(data: TestStepCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    step = TestStep(
        test_case_id=data.test_case_id,
        sequence_number=data.sequence_number,
        instruction=data.instruction,
        expected_result=data.expected_result,
        acceptance_criteria=data.acceptance_criteria,
        is_mandatory=data.is_mandatory,
        requires_evidence=data.requires_evidence,
        required_evidence_types=data.required_evidence_types,
        expected_inputs=data.expected_inputs,
        step_dependencies=data.step_dependencies,
        data_capture_template_id=data.data_capture_template_id
    )
    db.add(step)
    db.commit()
    db.refresh(step)
    return step

@router.get("/protocols/{protocol_id}/steps", response_model=List[TestStepResponse])
def get_protocol_steps(protocol_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proto = db.query(Protocol).filter(Protocol.id == protocol_id, Protocol.organization_id == current_user.organization_id).first()
    if not proto:
        raise HTTPException(status_code=404, detail="Protocol not found")

    steps = []
    for suite in proto.test_suites:
        for tc in suite.test_cases:
            steps.extend(tc.test_steps)
    steps.sort(key=lambda s: s.sequence_number)
    return steps
