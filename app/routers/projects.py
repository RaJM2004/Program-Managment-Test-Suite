from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import Project, Program, Site, User, ProjectMember, Asset, AuditEvent
from app.models.enums import ProjectStatus
from app.schemas.all_schemas import (
    ProjectCreate, ProjectUpdate, ProjectResponse, ProjectMemberAdd, ProjectMemberResponse,
    AuditEventResponse
)
from app.services.audit_service import AuditService

router = APIRouter(prefix="/projects", tags=["Project Management"])

@router.post("", response_model=ProjectResponse)
def create_project(data: ProjectCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    program = db.query(Program).filter(Program.id == data.program_id, Program.organization_id == current_user.organization_id).first()
    if not program:
        raise HTTPException(status_code=400, detail="Invalid program: not found or cross-organization")

    existing = db.query(Project).filter(Project.organization_id == current_user.organization_id, Project.code == data.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Project code already exists in this organization")

    proj = Project(
        organization_id=current_user.organization_id,
        program_id=data.program_id,
        site_id=data.site_id,
        code=data.code,
        name=data.name,
        description=data.description,
        scope=data.scope,
        owner_id=data.owner_id or current_user.id,
        status=ProjectStatus.INITIATED,
        start_date=data.start_date,
        target_completion_date=data.target_completion_date,
        created_by=current_user.id
    )
    if data.asset_ids:
        assets = db.query(Asset).filter(Asset.id.in_(data.asset_ids), Asset.organization_id == current_user.organization_id).all()
        proj.assets.extend(assets)

    db.add(proj)
    db.commit()
    db.refresh(proj)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CREATE_PROJECT",
        record_type="PROJECT",
        record_id=proj.id,
        new_state={"code": proj.code, "name": proj.name}
    )
    db.commit()

    return proj

@router.get("", response_model=List[ProjectResponse])
def get_projects(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Project).filter(Project.organization_id == current_user.organization_id).all()

@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id, Project.organization_id == current_user.organization_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return proj

@router.patch("/{project_id}", response_model=ProjectResponse)
def update_project(project_id: str, data: ProjectUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id, Project.organization_id == current_user.organization_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    old_state = {"status": proj.status.value, "name": proj.name}
    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(proj, field, val)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="UPDATE_PROJECT",
        record_type="PROJECT",
        record_id=proj.id,
        previous_state=old_state,
        new_state={"status": proj.status.value, "name": proj.name}
    )
    db.commit()
    db.refresh(proj)
    return proj

@router.post("/{project_id}/archive", response_model=ProjectResponse)
def archive_project(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id, Project.organization_id == current_user.organization_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    proj.status = ProjectStatus.ARCHIVED
    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="ARCHIVE_PROJECT",
        record_type="PROJECT",
        record_id=proj.id
    )
    db.commit()
    db.refresh(proj)
    return proj

@router.post("/{project_id}/members", response_model=ProjectMemberResponse)
def add_project_member(project_id: str, data: ProjectMemberAdd, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    proj = db.query(Project).filter(Project.id == project_id, Project.organization_id == current_user.organization_id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")

    user = db.query(User).filter(User.id == data.user_id, User.organization_id == current_user.organization_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found in organization")

    mem = ProjectMember(
        project_id=project_id,
        user_id=data.user_id,
        role_name=data.role_name,
        assigned_by=current_user.id
    )
    db.add(mem)
    db.commit()
    db.refresh(mem)
    return mem

@router.delete("/{project_id}/members/{user_id}")
def remove_project_member(project_id: str, user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    mem = db.query(ProjectMember).filter(ProjectMember.project_id == project_id, ProjectMember.user_id == user_id).first()
    if not mem:
        raise HTTPException(status_code=404, detail="Membership not found")
    db.delete(mem)
    db.commit()
    return {"message": "Member removed successfully"}

@router.get("/{project_id}/members", response_model=List[ProjectMemberResponse])
def get_project_members(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all()

@router.get("/{project_id}/activities", response_model=List[AuditEventResponse])
def get_project_activities(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(AuditEvent).filter(
        AuditEvent.organization_id == current_user.organization_id,
        AuditEvent.record_type == "PROJECT",
        AuditEvent.record_id == project_id
    ).order_by(AuditEvent.timestamp.desc()).all()
