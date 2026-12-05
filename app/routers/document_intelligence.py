from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import User, Project
from app.models.ai_models import DocumentRecord
from app.models.enums import DocumentType
from app.schemas.ai_schemas import DocumentResponse
from app.services.document_service import DocumentIntelligenceService

router = APIRouter(prefix="/documents", tags=["Document Intelligence Engine"])

@router.post("/ingest", response_model=DocumentResponse)
async def ingest_document(
    project_id: str = Form(...),
    title: str = Form(...),
    document_type: DocumentType = Form(DocumentType.SOP),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    proj = db.query(Project).filter(Project.id == project_id, Project.organization_id == current_user.organization_id).first()
    if not proj:
        raise HTTPException(status_code=400, detail="Project not found or unauthorized")

    content = await file.read()
    mime = file.content_type or "application/octet-stream"

    doc = DocumentIntelligenceService.ingest_document(
        db=db,
        organization_id=current_user.organization_id,
        project_id=project_id,
        title=title,
        document_type=document_type,
        filename=file.filename,
        content=content,
        mime_type=mime,
        user_id=current_user.id
    )
    return doc

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(document_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = db.query(DocumentRecord).filter(
        DocumentRecord.id == document_id,
        DocumentRecord.organization_id == current_user.organization_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or unauthorized")
    return doc
