from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import ExportJob, User
from app.schemas.all_schemas import ExportJobCreate, ExportJobResponse
from app.services.export_service import ExportService
from app.services.storage_service import get_storage_service

router = APIRouter(prefix="/exports", tags=["Export & Reporting Service"])

@router.post("", response_model=ExportJobResponse)
def create_export(data: ExportJobCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not data.project_id:
        raise HTTPException(status_code=400, detail="Project ID is required for export generation")

    if data.export_type.upper() == "PDF":
        job = ExportService.generate_pdf_report(
            db=db,
            project_id=data.project_id,
            user_id=current_user.id,
            organization_id=current_user.organization_id
        )
        return job
    elif data.export_type.upper() == "ZIP":
        job = ExportService.generate_evidence_zip(
            db=db,
            project_id=data.project_id,
            user_id=current_user.id,
            organization_id=current_user.organization_id
        )
        return job
    else:
        raise HTTPException(status_code=400, detail=f"Unsupported export type: {data.export_type}")

@router.get("/{export_id}", response_model=ExportJobResponse)
def get_export_job(export_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(ExportJob).filter(
        ExportJob.id == export_id,
        ExportJob.organization_id == current_user.organization_id
    ).first()
    if not job:
        raise HTTPException(status_code=404, detail="Export job not found or unauthorized")
    return job

@router.get("/{export_id}/download")
def download_export(export_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    job = db.query(ExportJob).filter(
        ExportJob.id == export_id,
        ExportJob.organization_id == current_user.organization_id
    ).first()
    if not job or not job.file_path:
        raise HTTPException(status_code=404, detail="Export file not found or unauthorized")

    storage = get_storage_service()
    content = storage.get_file(job.file_path)
    media_type = "application/pdf" if job.export_type == "PDF" else "application/zip"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{job.file_name}"'}
    )
