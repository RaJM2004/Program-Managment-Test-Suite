from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import Project, TestCase, User
from app.models.ai_models import Requirement, Risk
from app.schemas.ai_schemas import (
    RequirementCreate, RequirementResponse, RiskCreate, RiskResponse,
    TraceabilityLinkCreate, TraceabilityMatrixItem
)

router = APIRouter(tags=["Requirements & Traceability Engine"])

@router.post("/requirements", response_model=RequirementResponse)
def create_requirement(data: RequirementCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == data.project_id, Project.organization_id == current_user.organization_id).first()
    if not proj:
        raise HTTPException(status_code=400, detail="Invalid project or cross-organization reference")

    req = Requirement(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        code=data.code,
        title=data.title,
        description=data.description,
        category=data.category,
        acceptance_criteria=data.acceptance_criteria,
        created_by=current_user.id
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req

@router.get("/requirements", response_model=List[RequirementResponse])
def get_requirements(project_id: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(Requirement).filter(Requirement.organization_id == current_user.organization_id)
    if project_id:
        q = q.filter(Requirement.project_id == project_id)
    return q.all()

@router.post("/risks", response_model=RiskResponse)
def create_risk(data: RiskCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    risk = Risk(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        code=data.code,
        title=data.title,
        failure_mode=data.failure_mode,
        severity=data.severity,
        likelihood=data.likelihood,
        mitigation_strategy=data.mitigation_strategy
    )
    if data.requirement_ids:
        reqs = db.query(Requirement).filter(
            Requirement.id.in_(data.requirement_ids),
            Requirement.organization_id == current_user.organization_id
        ).all()
        risk.requirements.extend(reqs)

    db.add(risk)
    db.commit()
    db.refresh(risk)
    return risk

@router.post("/traceability/links")
def link_requirement_to_test(data: TraceabilityLinkCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    req = db.query(Requirement).filter(Requirement.id == data.requirement_id, Requirement.organization_id == current_user.organization_id).first()
    tc = db.query(TestCase).filter(TestCase.id == data.test_case_id).first()
    if not req or not tc:
        raise HTTPException(status_code=404, detail="Requirement or Test Case not found")

    if tc not in req.test_cases:
        req.test_cases.append(tc)
        db.commit()
    return {"message": "Traceability link established"}

@router.get("/projects/{project_id}/traceability-matrix", response_model=List[TraceabilityMatrixItem])
def get_traceability_matrix(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    reqs = db.query(Requirement).filter(
        Requirement.project_id == project_id,
        Requirement.organization_id == current_user.organization_id
    ).all()

    matrix = []
    for r in reqs:
        matrix.append(TraceabilityMatrixItem(
            requirement_code=r.code,
            requirement_title=r.title,
            category=r.category.value,
            risks=[risk.code for risk in r.risks],
            test_cases=[tc.code for tc in r.test_cases],
            is_verified=(len(r.test_cases) > 0)
        ))
    return matrix

@router.get("/projects/{project_id}/coverage-gaps")
def get_coverage_gaps(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    reqs = db.query(Requirement).filter(
        Requirement.project_id == project_id,
        Requirement.organization_id == current_user.organization_id
    ).all()

    uncovered = [r.code for r in reqs if len(r.test_cases) == 0]
    total = len(reqs)
    covered = total - len(uncovered)
    coverage_pct = (covered / total * 100.0) if total > 0 else 100.0

    return {
        "project_id": project_id,
        "total_requirements": total,
        "covered_requirements": covered,
        "coverage_percentage": round(coverage_pct, 2),
        "uncovered_requirements": uncovered
    }
