# GenQuantaa – Program Management & Test Evidence Suite
## Backend Architecture, API Development & GxP Validation Suite

GenQuantaa is a high-integrity, GxP-compliant backend architecture designed for life-science, biotech, and pharmaceutical computerized system validation (CSV/CSA), inspired by Valkit.ai.

---

### Architecture Overview

- **Framework**: FastAPI (Python 3.12+)
- **ORM & Models**: SQLAlchemy 2.0 (UUID keys, strict UTC timestamps, audit relationships)
- **Database**: PostgreSQL (Production) / SQLite (Local testing & self-contained CI)
- **Authentication**: JWT Bearer token authentication + RBAC with 8 regulatory roles
- **Cloning Engine**: Idempotent Golden Package snapshotting and deep cloning (new IDs, structure preservation, execution/evidence reset)
- **Storage**: Abstract storage provider (`LocalStorageAdapter` for dev/test, `AzureBlobStorageAdapter` for cloud deployment)
- **Exports**: Program/Project execution reports (PDF with ReportLab) & Evidence ZIP archives with SHA-256 manifests.
- **Requirements & Traceability**: Bidirectional linking across Requirements, Risks, Test Cases, Executions, and Evidence, with real-time coverage gap analysis.
- **Document Intelligence & RAG**: SOP and URS ingestion, chunking, normalized vector embeddings, and semantic similarity search.
- **Multimodal Evidence AI**: Multi-provider LLM abstraction (OpenAI, Gemini, Claude, Mock) analyzing test logs, screenshots, and readings with human acceptance review and token usage tracking.

---

### Key Capabilities

1. **Multi-Tenancy & Tenant Isolation**: Strict organization-level scoping across all endpoints and queries.
2. **Sequential Test Execution Engine**: Enforces step dependencies, mandatory step completion, and step-level verdicts (`PASS`, `FAIL`, `NOT_APPLICABLE`).
3. **Mandatory Evidence Integrity**: Rejects test step submission if required evidence is missing. Validates SHA-256 hashes against stored artifacts.
4. **Deviation & Retest Handling**: Failed steps generate unique deviations (`DEV-YYYYMMDD-XXXX`), record root causes, corrective actions, and multi-attempt retests without overwriting original failure history.
5. **Separation of Duties (GxP)**: Protocol pre-execution approval and execution review workflows prevent authors/executors from approving their own records.
6. **Immutable Audit Trail**: Regulated audit events capturing actor identity, action, record type, old/new states, and UTC timestamps.

---

### Quick Start Commands

#### 1. Setup Virtual Environment & Install Dependencies
```bash
python -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate
pip install -r requirements.txt
```

#### 2. Run the Application
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive Swagger API documentation will be available at:
`http://localhost:8000/api/v1/docs`

#### 3. Execute Automated Backend Tests
```bash
# Run all tests
python -m pytest -v

# Run with test coverage report
python -m pytest --cov=app --cov-report=term-missing
```

#### 4. Run with Docker Compose
```bash
docker-compose up --build
```
