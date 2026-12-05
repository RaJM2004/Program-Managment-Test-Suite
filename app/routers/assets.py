from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import Asset, AssetVersion, User
from app.schemas.all_schemas import (
    AssetCreate, AssetUpdate, AssetResponse, AssetVersionCreate, AssetVersionResponse
)
from app.services.audit_service import AuditService

router = APIRouter(prefix="/assets", tags=["Asset & Equipment Management"])

@router.post("", response_model=AssetResponse)
def create_asset(data: AssetCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = db.query(Asset).filter(Asset.organization_id == current_user.organization_id, Asset.code == data.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Asset code already exists in this organization")

    asset = Asset(
        organization_id=current_user.organization_id,
        site_id=data.site_id,
        code=data.code,
        name=data.name,
        category=data.category,
        manufacturer=data.manufacturer,
        model_number=data.model_number,
        serial_number=data.serial_number,
        installation_location=data.installation_location,
        software_version=data.software_version,
        firmware_version=data.firmware_version,
        status=data.status
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="CREATE_ASSET",
        record_type="ASSET",
        record_id=asset.id,
        new_state={"code": asset.code, "name": asset.name}
    )
    db.commit()
    return asset

@router.get("", response_model=List[AssetResponse])
def get_assets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Asset).filter(Asset.organization_id == current_user.organization_id).all()

@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(asset_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.organization_id == current_user.organization_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset

@router.patch("/{asset_id}", response_model=AssetResponse)
def update_asset(asset_id: str, data: AssetUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.organization_id == current_user.organization_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(asset, field, val)

    db.commit()
    db.refresh(asset)
    return asset

@router.post("/{asset_id}/versions", response_model=AssetVersionResponse)
def create_asset_version(asset_id: str, data: AssetVersionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.organization_id == current_user.organization_id).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    ver = AssetVersion(
        asset_id=asset.id,
        version_tag=data.version_tag,
        change_summary=data.change_summary,
        software_version=data.software_version or asset.software_version,
        firmware_version=data.firmware_version or asset.firmware_version,
        changed_by=current_user.id
    )
    db.add(ver)
    db.commit()
    db.refresh(ver)
    return ver

@router.get("/{asset_id}/versions", response_model=List[AssetVersionResponse])
def get_asset_versions(asset_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(AssetVersion).filter(AssetVersion.asset_id == asset_id).order_by(AssetVersion.created_at.desc()).all()
