import io
import zipfile
import json
import hashlib
from typing import Optional
from sqlalchemy.orm import Session
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from app.models.entities import (
    Project, ExecutionRun, EvidenceArtifact, Deviation, ApprovalWorkflow, AuditEvent, ExportJob, ExportJobStatus, utcnow
)
from app.services.storage_service import get_storage_service

class ExportService:
    @staticmethod
    def generate_pdf_report(db: Session, project_id: str, user_id: str, organization_id: str) -> ExportJob:
        project = db.query(Project).filter(Project.id == project_id, Project.organization_id == organization_id).first()
        if not project:
            raise ValueError("Project not found")

        buffer = io.BytesIO()
        p = canvas.Canvas(buffer, pagesize=letter)
        p.setFont("Helvetica-Bold", 16)
        p.drawString(50, 750, f"GenQuantaa - Validation Execution Report")
        p.setFont("Helvetica", 10)
        p.drawString(50, 730, f"Project: {project.name} ({project.code})")
        p.drawString(50, 715, f"Status: {project.status.value}")
        p.drawString(50, 700, f"Generated At: {utcnow().isoformat()} by User ID {user_id}")

        y = 660
        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, "Execution Summary:")
        y -= 20
        p.setFont("Helvetica", 9)
        runs = db.query(ExecutionRun).filter(ExecutionRun.project_id == project_id).all()
        for run in runs:
            p.drawString(60, y, f"Execution {run.id[:8]} | Status: {run.status.value} | Attempt: {run.current_attempt}")
            y -= 15
            if y < 100:
                p.showPage()
                y = 750

        # Deviations
        y -= 10
        p.setFont("Helvetica-Bold", 12)
        p.drawString(50, y, "Deviations:")
        y -= 20
        p.setFont("Helvetica", 9)
        deviations = db.query(Deviation).filter(Deviation.project_id == project_id).all()
        for dev in deviations:
            p.drawString(60, y, f"[{dev.deviation_number}] {dev.title} | Severity: {dev.severity.value} | Status: {dev.status.value}")
            y -= 15
            if y < 100:
                p.showPage()
                y = 750

        p.save()
        pdf_bytes = buffer.getvalue()
        sha256 = hashlib.sha256(pdf_bytes).hexdigest()
        file_name = f"Project_Report_{project.code}_{int(utcnow().timestamp())}.pdf"
        storage_key = f"exports/{organization_id}/{file_name}"

        storage = get_storage_service()
        storage.save_file(pdf_bytes, storage_key)

        job = ExportJob(
            organization_id=organization_id,
            project_id=project_id,
            export_type="PDF",
            status=ExportJobStatus.COMPLETED,
            file_path=storage_key,
            file_name=file_name,
            file_size=len(pdf_bytes),
            sha256_hash=sha256,
            created_by=user_id,
            completed_at=utcnow()
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job

    @staticmethod
    def generate_evidence_zip(db: Session, project_id: str, user_id: str, organization_id: str) -> ExportJob:
        project = db.query(Project).filter(Project.id == project_id, Project.organization_id == organization_id).first()
        if not project:
            raise ValueError("Project not found")

        artifacts = db.query(EvidenceArtifact).filter(
            EvidenceArtifact.project_id == project_id,
            EvidenceArtifact.organization_id == organization_id
        ).all()

        storage = get_storage_service()
        zip_buffer = io.BytesIO()
        manifest = {
            "project_id": project_id,
            "project_code": project.code,
            "generated_at": utcnow().isoformat(),
            "generated_by": user_id,
            "evidence_count": len(artifacts),
            "files": []
        }

        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for art in artifacts:
                try:
                    file_bytes = storage.get_file(art.storage_key)
                    archive_path = f"executions/{art.execution_id}/step_{art.step_id}/{art.original_filename}"
                    zip_file.writestr(archive_path, file_bytes)
                    manifest["files"].append({
                        "id": art.id,
                        "execution_id": art.execution_id,
                        "step_id": art.step_id,
                        "filename": art.original_filename,
                        "archive_path": archive_path,
                        "sha256_hash": art.sha256_hash,
                        "file_size": art.file_size,
                        "uploaded_at": art.uploaded_at.isoformat()
                    })
                except Exception:
                    pass
            # Add manifest
            zip_file.writestr("manifest.json", json.dumps(manifest, indent=2))

        zip_bytes = zip_buffer.getvalue()
        sha256 = hashlib.sha256(zip_bytes).hexdigest()
        file_name = f"Evidence_Archive_{project.code}_{int(utcnow().timestamp())}.zip"
        storage_key = f"exports/{organization_id}/{file_name}"

        storage.save_file(zip_bytes, storage_key)

        job = ExportJob(
            organization_id=organization_id,
            project_id=project_id,
            export_type="ZIP",
            status=ExportJobStatus.COMPLETED,
            file_path=storage_key,
            file_name=file_name,
            file_size=len(zip_bytes),
            sha256_hash=sha256,
            created_by=user_id,
            completed_at=utcnow()
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        return job
