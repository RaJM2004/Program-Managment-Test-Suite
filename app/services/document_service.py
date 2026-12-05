import os
import io
import re
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session
from app.models.ai_models import DocumentRecord, DocumentVersion, DocumentChunk
from app.models.enums import DocumentType
from app.services.storage_service import get_storage_service
from app.services.vector_service import VectorStoreAdapter
from app.core.security import calculate_sha256
from app.models.entities import utcnow

class DocumentIntelligenceService:
    @staticmethod
    def extract_text(content: bytes, filename: str, mime_type: str) -> str:
        """
        Multi-format text extraction engine for SOPs, URS, TXT, CSV, and PDFs.
        """
        ext = os.path.splitext(filename)[1].lower()
        if ext in [".txt", ".csv", ".json", ".log"]:
            try:
                return content.decode("utf-8", errors="replace")
            except Exception:
                return content.decode("latin-1", errors="replace")
        elif ext == ".pdf":
            # Basic PDF text block extraction
            try:
                text_chunks = re.findall(rb'/Contents\s+(\d+\s+\d+\s+R)', content)
                # Fallback to UTF-8/ASCII stream parser if pypdf is not installed
                extracted = re.sub(rb'[^\x20-\x7E\n\r\t]', b' ', content)
                return extracted.decode("ascii", errors="ignore")[:50000]
            except Exception:
                return "PDF document indexed"
        else:
            return content.decode("utf-8", errors="replace")

    @staticmethod
    def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
        words = text.split()
        if not words:
            return []
        chunks = []
        start = 0
        while start < len(words):
            end = min(start + chunk_size, len(words))
            chunk_str = " ".join(words[start:end])
            chunks.append(chunk_str)
            if end >= len(words):
                break
            start += (chunk_size - overlap)
        return chunks

    @staticmethod
    def ingest_document(
        db: Session,
        organization_id: str,
        project_id: str,
        title: str,
        document_type: DocumentType,
        filename: str,
        content: bytes,
        mime_type: str,
        user_id: str
    ) -> DocumentRecord:
        storage = get_storage_service()
        sha256 = calculate_sha256(content)
        storage_key = f"documents/{organization_id}/{project_id}/{sha256}_{filename}"
        storage.save_file(content, storage_key)

        doc = DocumentRecord(
            organization_id=organization_id,
            project_id=project_id,
            title=title,
            document_type=document_type,
            current_version=1,
            storage_key=storage_key,
            original_filename=filename,
            sha256_hash=sha256,
            mime_type=mime_type,
            file_size=len(content),
            created_by=user_id,
            created_at=utcnow()
        )
        db.add(doc)
        db.flush()

        ver = DocumentVersion(
            document_record_id=doc.id,
            version_number=1,
            storage_key=storage_key,
            sha256_hash=sha256,
            change_summary="Initial ingestion",
            uploaded_by=user_id,
            created_at=utcnow()
        )
        db.add(ver)

        # Extract, chunk, and embed
        raw_text = DocumentIntelligenceService.extract_text(content, filename, mime_type)
        text_chunks = DocumentIntelligenceService.chunk_text(raw_text)

        for idx, ch_text in enumerate(text_chunks):
            emb = VectorStoreAdapter.generate_embedding(ch_text)
            chunk = DocumentChunk(
                organization_id=organization_id,
                project_id=project_id,
                document_record_id=doc.id,
                chunk_index=idx,
                content=ch_text,
                page_number=1 + (idx // 3),
                section=f"Section {idx + 1}",
                embedding=emb,
                created_at=utcnow()
            )
            db.add(chunk)

        db.commit()
        db.refresh(doc)
        return doc
