from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import Program, Project, Site, User
from app.models.enums import ProgramStatus
from app.schemas.all_schemas import ProgramCreate, ProgramUpdate, ProgramResponse, ProjectResponse
from app.services.audit_service import AuditService

router = APIRouter(prefix="/programs", tags=["Program Management"])

@router.post("", response_model=ProgramResponse)
def create_program(data: ProgramCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = db.query(Program).filter(Program.organization_id == current_user.organization_id, Program.code == data.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Program code already exists in this organization")

    prog = Program(
        organization_id=current_user.organization_id,
        code=data.code,
        name=data.name,
        description=data.description,
        scope=data.scope,
        owner_id=data.owner_id or current_user.id,
        status=ProgramStatus.DRAFT,
        start_date=data.start_date,
        target_completion_date=data.target_completion_date,
        created_by=current_user.id
    )
    if data.site_ids:
        sites = db.query(Site).filter(Site.id.in_(data.site_ids), Site.organization_id == current_user.organization_id).all()
        prog.sites.extend(sites)

    db.add(prog)
    db.commit()
    db.refresh(prog)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CREATE_PROGRAM",
        record_type="PROGRAM",
        record_id=prog.id,
        new_state={"code": prog.code, "name": prog.name}
    )
    db.commit()

    return ProgramResponse(
        id=prog.id,
        organization_id=prog.organization_id,
        code=prog.code,
        name=prog.name,
        description=prog.description,
        scope=prog.scope,
        owner_id=prog.owner_id,
        status=prog.status,
        start_date=prog.start_date,
        target_completion_date=prog.target_completion_date,
        site_ids=[s.id for s in prog.sites],
        created_at=prog.created_at,
        updated_at=prog.updated_at
    )

@router.get("", response_model=List[ProgramResponse])
def get_programs(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    progs = db.query(Program).filter(Program.organization_id == current_user.organization_id).all()
    res = []
    for p in progs:
        res.append(ProgramResponse(
            id=p.id,
            organization_id=p.organization_id,
            code=p.code,
            name=p.name,
            description=p.description,
            scope=p.scope,
            owner_id=p.owner_id,
            status=p.status,
            start_date=p.start_date,
            target_completion_date=p.target_completion_date,
            site_ids=[s.id for s in p.sites],
            created_at=p.created_at,
            updated_at=p.updated_at
        ))
    return res

@router.get("/{program_id}", response_model=ProgramResponse)
def get_program(program_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Program).filter(Program.id == program_id, Program.organization_id == current_user.organization_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Program not found")
    return ProgramResponse(
        id=p.id,
        organization_id=p.organization_id,
        code=p.code,
        name=p.name,
        description=p.description,
        scope=p.scope,
        owner_id=p.owner_id,
        status=p.status,
        start_date=p.start_date,
        target_completion_date=p.target_completion_date,
        site_ids=[s.id for s in p.sites],
        created_at=p.created_at,
        updated_at=p.updated_at
    )

@router.patch("/{program_id}", response_model=ProgramResponse)
def update_program(program_id: str, data: ProgramUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Program).filter(Program.id == program_id, Program.organization_id == current_user.organization_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Program not found")

    old_state = {"status": p.status.value, "name": p.name}
    for field, val in data.model_dump(exclude_unset=True).items():
        if field == "site_ids":
            sites = db.query(Site).filter(Site.id.in_(val), Site.organization_id == current_user.organization_id).all()
            p.sites = sites
        else:
            setattr(p, field, val)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="UPDATE_PROGRAM",
        record_type="PROGRAM",
        record_id=p.id,
        previous_state=old_state,
        new_state={"status": p.status.value, "name": p.name}
    )
    db.commit()
    db.refresh(p)
    return ProgramResponse(
        id=p.id,
        organization_id=p.organization_id,
        code=p.code,
        name=p.name,
        description=p.description,
        scope=p.scope,
        owner_id=p.owner_id,
        status=p.status,
        start_date=p.start_date,
        target_completion_date=p.target_completion_date,
        site_ids=[s.id for s in p.sites],
        created_at=p.created_at,
        updated_at=p.updated_at
    )

@router.post("/{program_id}/archive", response_model=ProgramResponse)
def archive_program(program_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = db.query(Program).filter(Program.id == program_id, Program.organization_id == current_user.organization_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Program not found")
    p.status = ProgramStatus.ARCHIVED
    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="ARCHIVE_PROGRAM",
        record_type="PROGRAM",
        record_id=p.id
    )
    db.commit()
    db.refresh(p)
    return ProgramResponse(
        id=p.id,
        organization_id=p.organization_id,
        code=p.code,
        name=p.name,
        description=p.description,
        scope=p.scope,
        owner_id=p.owner_id,
        status=p.status,
        start_date=p.start_date,
        target_completion_date=p.target_completion_date,
        site_ids=[s.id for s in p.sites],
        created_at=p.created_at,
        updated_at=p.updated_at
    )

@router.get("/{program_id}/projects", response_model=List[ProjectResponse])
def get_program_projects(program_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    projects = db.query(Project).filter(Project.program_id == program_id, Project.organization_id == current_user.organization_id).all()
    return projects
