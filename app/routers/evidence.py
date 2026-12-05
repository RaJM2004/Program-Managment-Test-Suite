import os
import hashlib
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Response, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.config import settings
from app.models.entities import EvidenceArtifact, ExecutionRun, TestStep, User
from app.schemas.all_schemas import EvidenceArtifactResponse
from app.services.storage_service import get_storage_service
from app.services.audit_service import AuditService

router = APIRouter(prefix="/evidence", tags=["Evidence Management"])

ALLOWED_MIME_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "text/csv": ".csv",
    "text/plain": ".txt",
    "application/zip": ".zip"
}

@router.post("/upload", response_model=EvidenceArtifactResponse)
async def upload_evidence(
    project_id: str = Form(...),
    execution_id: str = Form(...),
    step_id: str = Form(...),
    category: str = Form("SCREENSHOT"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    content = await file.read()
    file_size = len(content)

    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds maximum permitted limit (50MB)")

    # MIME-type and extension check
    mime = file.content_type or "application/octet-stream"
    ext = os.path.splitext(file.filename)[1].lower()
    allowed_exts = [".png", ".jpg", ".jpeg", ".pdf", ".docx", ".xlsx", ".csv", ".txt", ".zip", ".log"]
    if ext not in allowed_exts:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    # SHA-256 calculation
    sha256 = hashlib.sha256(content).hexdigest()

    # Save to storage
    storage = get_storage_service()
    storage_key = f"evidence/{current_user.organization_id}/{project_id}/{execution_id}/{step_id}/{sha256}_{file.filename}"
    storage.save_file(content, storage_key)

    art = EvidenceArtifact(
        organization_id=current_user.organization_id,
        project_id=project_id,
        execution_id=execution_id,
        step_id=step_id,
        original_filename=file.filename,
        storage_key=storage_key,
        sha256_hash=sha256,
        mime_type=mime,
        file_size=file_size,
        evidence_category=category,
        uploaded_by=current_user.id
    )
    db.add(art)
    db.commit()
    db.refresh(art)

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="UPLOAD_EVIDENCE",
        record_type="EVIDENCE",
        record_id=art.id,
        new_state={"filename": art.original_filename, "sha256": art.sha256_hash}
    )
    db.commit()
    return art

@router.get("/{evidence_id}", response_model=EvidenceArtifactResponse)
def get_evidence(evidence_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    art = db.query(EvidenceArtifact).filter(
        EvidenceArtifact.id == evidence_id,
        EvidenceArtifact.organization_id == current_user.organization_id
    ).first()
    if not art:
        raise HTTPException(status_code=404, detail="Evidence not found or unauthorized")
    return art

@router.get("/{evidence_id}/download")
def download_evidence(evidence_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    art = db.query(EvidenceArtifact).filter(
        EvidenceArtifact.id == evidence_id,
        EvidenceArtifact.organization_id == current_user.organization_id
    ).first()
    if not art:
        raise HTTPException(status_code=404, detail="Evidence not found or unauthorized")

    storage = get_storage_service()
    try:
        content = storage.get_file(art.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file missing")

    AuditService.record_event(
        db=db,
        organization_id=current_user.organization_id,
        actor_id=current_user.id,
        action="DOWNLOAD_EVIDENCE",
        record_type="EVIDENCE",
        record_id=art.id
    )
    db.commit()

    return Response(
        content=content,
        media_type=art.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{art.original_filename}"'}
    )

@router.post("/{evidence_id}/verify-integrity")
def verify_integrity(evidence_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    art = db.query(EvidenceArtifact).filter(
        EvidenceArtifact.id == evidence_id,
        EvidenceArtifact.organization_id == current_user.organization_id
    ).first()
    if not art:
        raise HTTPException(status_code=404, detail="Evidence not found")

    storage = get_storage_service()
    content = storage.get_file(art.storage_key)
    current_hash = hashlib.sha256(content).hexdigest()

    is_intact = (current_hash == art.sha256_hash)
    return {
        "evidence_id": art.id,
        "is_intact": is_intact,
        "original_hash": art.sha256_hash,
        "calculated_hash": current_hash
    }
