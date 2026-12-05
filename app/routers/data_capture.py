from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.entities import (
    DataCaptureTemplate, DataCaptureSubmission, DataCaptureRow, User, Project
)
from app.schemas.all_schemas import (
    DataCaptureTemplateCreate, DataCaptureTemplateResponse,
    DataCaptureSubmissionCreate, DataCaptureSubmissionResponse
)

router = APIRouter(prefix="/data-capture", tags=["Data Capture Engine"])

@router.post("/templates", response_model=DataCaptureTemplateResponse)
def create_template(data: DataCaptureTemplateCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tmpl = DataCaptureTemplate(
        organization_id=current_user.organization_id,
        project_id=data.project_id,
        name=data.name,
        description=data.description,
        schema_definition=data.schema_definition,
        created_by=current_user.id
    )
    db.add(tmpl)
    db.commit()
    db.refresh(tmpl)
    return tmpl

@router.get("/templates", response_model=List[DataCaptureTemplateResponse])
def get_templates(project_id: str = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(DataCaptureTemplate).filter(DataCaptureTemplate.organization_id == current_user.organization_id)
    if project_id:
        query = query.filter(DataCaptureTemplate.project_id == project_id)
    return query.all()

@router.post("/submissions", response_model=DataCaptureSubmissionResponse)
def submit_data_capture(data: DataCaptureSubmissionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tmpl = db.query(DataCaptureTemplate).filter(
        DataCaptureTemplate.id == data.template_id,
        DataCaptureTemplate.organization_id == current_user.organization_id
    ).first()
    if not tmpl:
        raise HTTPException(status_code=404, detail="Template not found")

    sub = DataCaptureSubmission(
        template_id=data.template_id,
        execution_id=data.execution_id,
        step_id=data.step_id,
        submitted_by=current_user.id
    )
    db.add(sub)
    db.flush()

    # Validate and insert rows against schema
    for idx, row_dict in enumerate(data.rows):
        r = DataCaptureRow(
            submission_id=sub.id,
            row_index=idx,
            data=row_dict
        )
        db.add(r)

    db.commit()
    db.refresh(sub)
    return DataCaptureSubmissionResponse(
        id=sub.id,
        template_id=sub.template_id,
        execution_id=sub.execution_id,
        step_id=sub.step_id,
        submitted_by=sub.submitted_by,
        created_at=sub.created_at,
        rows=[r.data for r in sub.rows]
    )

@router.get("/submissions/{submission_id}", response_model=DataCaptureSubmissionResponse)
def get_submission(submission_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    sub = db.query(DataCaptureSubmission).filter(DataCaptureSubmission.id == submission_id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="Submission not found")
    return DataCaptureSubmissionResponse(
        id=sub.id,
        template_id=sub.template_id,
        execution_id=sub.execution_id,
        step_id=sub.step_id,
        submitted_by=sub.submitted_by,
        created_at=sub.created_at,
        rows=[r.data for r in sub.rows]
    )
