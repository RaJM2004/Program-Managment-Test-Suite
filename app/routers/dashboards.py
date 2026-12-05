from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import (
    Program, Project, ExecutionRun, ExecutionStep, TestStep, Protocol, Deviation, ApprovalWorkflow, User
)
from app.models.enums import ProjectStatus, StepVerdict, DeviationStatus, ApprovalStatus
from app.schemas.all_schemas import ProgramDashboard, ProjectDashboard

router = APIRouter(tags=["Dashboard & Metrics"])

@router.get("/programs/{program_id}/dashboard", response_model=ProgramDashboard)
def get_program_dashboard(program_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    prog = db.query(Program).filter(Program.id == program_id, Program.organization_id == current_user.organization_id).first()
    if not prog:
        raise HTTPException(status_code=404, detail="Program not found")

    projects = db.query(Project).filter(Project.program_id == program_id).all()
    project_ids = [p.id for p in projects]

    total_projects = len(projects)
    active_projects = sum(1 for p in projects if p.status in [ProjectStatus.INITIATED, ProjectStatus.PLANNED, ProjectStatus.READY_FOR_EXECUTION, ProjectStatus.IN_PROGRESS])
    completed_projects = sum(1 for p in projects if p.status == ProjectStatus.COMPLETED)
    on_hold_projects = sum(1 for p in projects if p.status == ProjectStatus.ON_HOLD)

    runs = db.query(ExecutionRun).filter(ExecutionRun.project_id.in_(project_ids)).all() if project_ids else []
    run_ids = [r.id for r in runs]

    pass_count = 0
    fail_count = 0
    if run_ids:
        pass_count = db.query(ExecutionStep).filter(ExecutionStep.execution_run_id.in_(run_ids), ExecutionStep.verdict == StepVerdict.PASS).count()
        fail_count = db.query(ExecutionStep).filter(ExecutionStep.execution_run_id.in_(run_ids), ExecutionStep.verdict == StepVerdict.FAIL).count()

    pending_approvals = db.query(ApprovalWorkflow).filter(ApprovalWorkflow.project_id.in_(project_ids), ApprovalWorkflow.status == ApprovalStatus.PENDING).count() if project_ids else 0
    open_deviations = db.query(Deviation).filter(Deviation.project_id.in_(project_ids), Deviation.status != DeviationStatus.CLOSED).count() if project_ids else 0

    return ProgramDashboard(
        program_id=program_id,
        total_projects=total_projects,
        active_projects=active_projects,
        completed_projects=completed_projects,
        on_hold_projects=on_hold_projects,
        total_executions=len(runs),
        pass_count=pass_count,
        fail_count=fail_count,
        pending_approvals=pending_approvals,
        open_deviations=open_deviations
    )

@router.get("/projects/{project_id}/dashboard", response_model=ProjectDashboard)
def get_project_dashboard(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    project = db.query(Project).filter(Project.id == project_id, Project.organization_id == current_user.organization_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    protocols = db.query(Protocol).filter(Protocol.project_id == project_id).all()
    proto_ids = [p.id for p in protocols]

    total_steps = 0
    for p in protocols:
        for s in p.test_suites:
            for tc in s.test_cases:
                total_steps += len(tc.test_steps)

    runs = db.query(ExecutionRun).filter(ExecutionRun.project_id == project_id).all()
    run_ids = [r.id for r in runs]

    executed_steps = 0
    passed_steps = 0
    failed_steps = 0
    if run_ids:
        passed_steps = db.query(ExecutionStep).filter(ExecutionStep.execution_run_id.in_(run_ids), ExecutionStep.verdict == StepVerdict.PASS).count()
        failed_steps = db.query(ExecutionStep).filter(ExecutionStep.execution_run_id.in_(run_ids), ExecutionStep.verdict == StepVerdict.FAIL).count()
        executed_steps = passed_steps + failed_steps

    pending_steps = max(0, total_steps - executed_steps)
    open_deviations = db.query(Deviation).filter(Deviation.project_id == project_id, Deviation.status != DeviationStatus.CLOSED).count()
    pending_reviews = db.query(ApprovalWorkflow).filter(ApprovalWorkflow.project_id == project_id, ApprovalWorkflow.status == ApprovalStatus.PENDING).count()

    return ProjectDashboard(
        project_id=project_id,
        total_protocols=len(protocols),
        total_test_cases=sum(len(s.test_cases) for p in protocols for s in p.test_suites),
        total_test_steps=total_steps,
        executed_steps=executed_steps,
        passed_steps=passed_steps,
        failed_steps=failed_steps,
        pending_steps=pending_steps,
        evidence_completeness_ratio=1.0 if executed_steps > 0 else 0.0,
        open_deviations=open_deviations,
        pending_reviews=pending_reviews
    )
