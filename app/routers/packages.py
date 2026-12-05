from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import ValidationPackage, PackageVersion, CloneOperation, User, Project
from app.schemas.all_schemas import (
    PackageCreate, PackagePublish, PackageCloneRequest, PackageResponse, CloneOperationResponse, ProjectResponse
)
from app.services.cloning_service import CloningService
from app.services.audit_service import AuditService

router = APIRouter(prefix="/packages", tags=["Golden Package & Project Cloning"])

@router.post("", response_model=PackageResponse)
def create_package(data: PackageCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = db.query(ValidationPackage).filter(
        ValidationPackage.organization_id == current_user.organization_id,
        ValidationPackage.code == data.code
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Package code already exists")

    package = ValidationPackage(
        organization_id=current_user.organization_id,
        source_project_id=data.source_project_id,
        name=data.name,
        code=data.code,
        description=data.description,
        is_global=data.is_global,
        created_by=current_user.id
    )
    db.add(package)
    db.commit()
    db.refresh(package)

    # If source project provided, take initial snapshot
    if data.source_project_id:
        CloningService.snapshot_project_to_package(db, data.source_project_id, package.id, current_user.id)
        package.is_published = True
        db.commit()
        db.refresh(package)

    return package

@router.get("", response_model=List[PackageResponse])
def get_packages(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(ValidationPackage).filter(ValidationPackage.organization_id == current_user.organization_id).all()

@router.get("/{package_id}", response_model=PackageResponse)
def get_package(package_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    pkg = db.query(ValidationPackage).filter(
        ValidationPackage.id == package_id,
        ValidationPackage.organization_id == current_user.organization_id
    ).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="Validation package not found")
    return pkg

@router.post("/{package_id}/publish", response_model=PackageResponse)
def publish_package(package_id: str, data: PackagePublish, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    pkg = db.query(ValidationPackage).filter(
        ValidationPackage.id == package_id,
        ValidationPackage.organization_id == current_user.organization_id
    ).first()
    if not pkg:
        raise HTTPException(status_code=404, detail="Package not found")

    if not pkg.source_project_id:
        raise HTTPException(status_code=400, detail="Cannot snapshot package without source project")

    CloningService.snapshot_project_to_package(db, pkg.source_project_id, pkg.id, current_user.id)
    pkg.is_published = True
    db.commit()
    db.refresh(pkg)
    return pkg

@router.post("/{package_id}/clone", response_model=ProjectResponse)
def clone_package(package_id: str, data: PackageCloneRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        new_project = CloningService.clone_package_to_project(
            db=db,
            package_id=package_id,
            target_program_id=data.target_program_id,
            new_project_code=data.new_project_code,
            new_project_name=data.new_project_name,
            target_site_id=data.target_site_id,
            user_id=current_user.id,
            organization_id=current_user.organization_id,
            clone_type=data.clone_type
        )
        return new_project
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/history/{project_id}", response_model=List[CloneOperationResponse])
def get_clone_history(project_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(CloneOperation).filter(
        CloneOperation.target_project_id == project_id,
        CloneOperation.organization_id == current_user.organization_id
    ).all()
