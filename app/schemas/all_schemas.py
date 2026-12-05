from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.enums import (
    RoleName, ProgramStatus, ProjectStatus, AssetStatus, ProtocolStatus,
    ExecutionStatus, StepVerdict, DeviationStatus, DeviationSeverity, ApprovalStatus, ExportJobStatus
)

# Auth & User Schemas
class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    organization_id: str
    roles: List[str]

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    title: Optional[str] = None
    department: Optional[str] = None
    role_names: List[str] = [RoleName.TEST_EXECUTOR.value]

class UserResponse(BaseModel):
    id: str
    organization_id: str
    email: EmailStr
    full_name: str
    title: Optional[str] = None
    department: Optional[str] = None
    is_active: bool
    roles: List[str]
    created_at: datetime

    class Config:
        from_attributes = True

class OrganizationCreate(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    admin_email: EmailStr
    admin_password: str
    admin_name: str

class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# Site Schemas
class SiteCreate(BaseModel):
    name: str
    code: str
    location: Optional[str] = None
    description: Optional[str] = None

class SiteResponse(BaseModel):
    id: str
    organization_id: str
    name: str
    code: str
    location: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# Program Schemas
class ProgramCreate(BaseModel):
    code: str
    name: str
    description: Optional[str] = None
    scope: Optional[str] = None
    owner_id: Optional[str] = None
    start_date: Optional[datetime] = None
    target_completion_date: Optional[datetime] = None
    site_ids: List[str] = []

class ProgramUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    scope: Optional[str] = None
    owner_id: Optional[str] = None
    status: Optional[ProgramStatus] = None
    start_date: Optional[datetime] = None
    target_completion_date: Optional[datetime] = None
    site_ids: Optional[List[str]] = None

class ProgramResponse(BaseModel):
    id: str
    organization_id: str
    code: str
    name: str
    description: Optional[str] = None
    scope: Optional[str] = None
    owner_id: Optional[str] = None
    status: ProgramStatus
    start_date: Optional[datetime] = None
    target_completion_date: Optional[datetime] = None
    site_ids: List[str] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Project Schemas
class ProjectCreate(BaseModel):
    program_id: str
    code: str
    name: str
    description: Optional[str] = None
    scope: Optional[str] = None
    site_id: Optional[str] = None
    owner_id: Optional[str] = None
    start_date: Optional[datetime] = None
    target_completion_date: Optional[datetime] = None
    asset_ids: List[str] = []

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    scope: Optional[str] = None
    site_id: Optional[str] = None
    owner_id: Optional[str] = None
    status: Optional[ProjectStatus] = None
    start_date: Optional[datetime] = None
    target_completion_date: Optional[datetime] = None

class ProjectResponse(BaseModel):
    id: str
    organization_id: str
    program_id: str
    site_id: Optional[str] = None
    code: str
    name: str
    description: Optional[str] = None
    scope: Optional[str] = None
    owner_id: Optional[str] = None
    status: ProjectStatus
    start_date: Optional[datetime] = None
    target_completion_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Project Member Schemas
class ProjectMemberAdd(BaseModel):
    user_id: str
    role_name: str

class ProjectMemberResponse(BaseModel):
    id: str
    project_id: str
    user_id: str
    role_name: str
    assigned_at: datetime

    class Config:
        from_attributes = True

# Asset Schemas
class AssetCreate(BaseModel):
    site_id: Optional[str] = None
    code: str
    name: str
    category: str
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    serial_number: Optional[str] = None
    installation_location: Optional[str] = None
    software_version: Optional[str] = None
    firmware_version: Optional[str] = None
    status: Optional[AssetStatus] = AssetStatus.COMMISSIONED

class AssetUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    site_id: Optional[str] = None
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    serial_number: Optional[str] = None
    installation_location: Optional[str] = None
    software_version: Optional[str] = None
    firmware_version: Optional[str] = None
    status: Optional[AssetStatus] = None

class AssetVersionCreate(BaseModel):
    version_tag: str
    change_summary: str
    software_version: Optional[str] = None
    firmware_version: Optional[str] = None

class AssetVersionResponse(BaseModel):
    id: str
    asset_id: str
    version_tag: str
    change_summary: str
    software_version: Optional[str] = None
    firmware_version: Optional[str] = None
    changed_by: str
    created_at: datetime

    class Config:
        from_attributes = True

class AssetResponse(BaseModel):
    id: str
    organization_id: str
    site_id: Optional[str] = None
    code: str
    name: str
    category: str
    manufacturer: Optional[str] = None
    model_number: Optional[str] = None
    serial_number: Optional[str] = None
    installation_location: Optional[str] = None
    software_version: Optional[str] = None
    firmware_version: Optional[str] = None
    status: AssetStatus
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Golden Package & Cloning Schemas
class PackageCreate(BaseModel):
    source_project_id: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None
    is_global: bool = False

class PackagePublish(BaseModel):
    release_notes: Optional[str] = None

class PackageCloneRequest(BaseModel):
    target_program_id: str
    new_project_code: str
    new_project_name: str
    target_site_id: Optional[str] = None
    target_asset_ids: List[str] = []
    clone_type: str = "STANDARD" # "STANDARD" or "WITH_DATA_CAPTURE" or "GLOBAL"

class CloneOperationResponse(BaseModel):
    id: str
    organization_id: str
    package_id: str
    package_version_id: Optional[str] = None
    target_project_id: str
    clone_type: str
    status: str
    initiated_by: str
    created_at: datetime

    class Config:
        from_attributes = True

class PackageResponse(BaseModel):
    id: str
    organization_id: str
    source_project_id: Optional[str] = None
    name: str
    code: str
    description: Optional[str] = None
    is_published: bool
    is_global: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Protocol & Test Structure Schemas
class ProtocolCreate(BaseModel):
    project_id: str
    code: str
    title: str
    description: Optional[str] = None
    pre_approval_required: bool = True

class ProtocolRevisionCreate(BaseModel):
    change_reason: str

class TestSuiteCreate(BaseModel):
    protocol_id: str
    name: str
    description: Optional[str] = None
    sequence_order: int = 1

class TestCaseCreate(BaseModel):
    test_suite_id: str
    code: str
    title: str
    objective: Optional[str] = None
    sequence_order: int = 1

class TestStepCreate(BaseModel):
    test_case_id: str
    sequence_number: int
    instruction: str
    expected_result: str
    acceptance_criteria: Optional[str] = None
    is_mandatory: bool = True
    requires_evidence: bool = False
    required_evidence_types: List[str] = []
    expected_inputs: List[Dict[str, Any]] = []
    step_dependencies: List[int] = []
    data_capture_template_id: Optional[str] = None

class TestStepResponse(BaseModel):
    id: str
    test_case_id: str
    sequence_number: int
    instruction: str
    expected_result: str
    acceptance_criteria: Optional[str] = None
    is_mandatory: bool
    requires_evidence: bool
    required_evidence_types: List[str] = []
    expected_inputs: List[Dict[str, Any]] = []
    step_dependencies: List[int] = []
    data_capture_template_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ProtocolResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    code: str
    title: str
    description: Optional[str] = None
    current_revision_number: int
    status: ProtocolStatus
    pre_approval_required: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Test Execution Engine Schemas
class ExecutionRunCreate(BaseModel):
    project_id: str
    protocol_id: str
    assigned_executor_id: Optional[str] = None

class StepSubmit(BaseModel):
    verdict: StepVerdict
    actual_result: Optional[str] = None
    comments: Optional[str] = None

class ExecutionStepResponse(BaseModel):
    id: str
    execution_run_id: str
    test_step_id: str
    attempt_number: int
    verdict: StepVerdict
    actual_result: Optional[str] = None
    comments: Optional[str] = None
    executed_by: Optional[str] = None
    executed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ExecutionRunResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    protocol_id: str
    protocol_revision_id: str
    status: ExecutionStatus
    assigned_executor_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_attempt: int
    created_at: datetime

    class Config:
        from_attributes = True

# Data Capture Engine Schemas
class DataCaptureTemplateCreate(BaseModel):
    project_id: str
    name: str
    description: Optional[str] = None
    schema_definition: List[Dict[str, Any]] # [{name, type, unit, min, max, precision, required}]

class DataCaptureTemplateResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    name: str
    description: Optional[str] = None
    schema_definition: List[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True

class DataCaptureSubmissionCreate(BaseModel):
    template_id: str
    execution_id: str
    step_id: str
    rows: List[Dict[str, Any]]

class DataCaptureSubmissionResponse(BaseModel):
    id: str
    template_id: str
    execution_id: str
    step_id: str
    submitted_by: str
    created_at: datetime
    rows: List[Dict[str, Any]] = []

    class Config:
        from_attributes = True

# Evidence Schemas
class EvidenceArtifactResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    execution_id: str
    step_id: str
    original_filename: str
    storage_key: str
    sha256_hash: str
    mime_type: str
    file_size: int
    evidence_category: str
    uploaded_by: Optional[str] = None
    uploaded_at: datetime

    class Config:
        from_attributes = True

# Deviation Schemas
class DeviationCreate(BaseModel):
    project_id: str
    execution_id: str
    step_id: str
    title: str
    description: str
    severity: DeviationSeverity = DeviationSeverity.MAJOR

class DeviationInvestigationCreate(BaseModel):
    root_cause: str
    impact_assessment: str

class CorrectiveActionCreate(BaseModel):
    action_description: str
    assigned_to: str
    target_date: Optional[datetime] = None

class RetestRecordCreate(BaseModel):
    step_id: str
    actual_result: str
    verdict: StepVerdict

class DeviationCloseRequest(BaseModel):
    closure_reason: str

class DeviationResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    execution_id: str
    step_id: str
    deviation_number: str
    title: str
    description: str
    severity: DeviationSeverity
    status: DeviationStatus
    assigned_investigator_id: Optional[str] = None
    capa_reference: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# Approval Schemas
class ApprovalWorkflowCreate(BaseModel):
    project_id: str
    entity_type: str # PROTOCOL, EXECUTION, DEVIATION
    entity_id: str
    assigned_role: str = RoleName.QA_APPROVER.value
    assigned_user_id: Optional[str] = None

class ApprovalDecisionRequest(BaseModel):
    decision: ApprovalStatus # APPROVED, REJECTED, CORRECTION_REQUESTED
    decision_reason: str

class ApprovalTaskResponse(BaseModel):
    id: str
    workflow_id: str
    assigned_role: str
    assigned_user_id: Optional[str] = None
    status: ApprovalStatus
    decision_reason: Optional[str] = None
    decided_by: Optional[str] = None
    decided_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ApprovalWorkflowResponse(BaseModel):
    id: str
    organization_id: str
    project_id: str
    entity_type: str
    entity_id: str
    status: ApprovalStatus
    submitted_by: str
    created_at: datetime
    tasks: List[ApprovalTaskResponse] = []

    class Config:
        from_attributes = True

# Audit Schemas
class AuditEventResponse(BaseModel):
    id: str
    organization_id: str
    actor_id: Optional[str] = None
    action: str
    record_type: str
    record_id: str
    previous_state: Optional[Dict[str, Any]] = None
    new_state: Optional[Dict[str, Any]] = None
    reason: Optional[str] = None
    correlation_id: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True

# Dashboard & Metrics Schemas
class ProgramDashboard(BaseModel):
    program_id: str
    total_projects: int
    active_projects: int
    completed_projects: int
    on_hold_projects: int
    total_executions: int
    pass_count: int
    fail_count: int
    pending_approvals: int
    open_deviations: int

class ProjectDashboard(BaseModel):
    project_id: str
    total_protocols: int
    total_test_cases: int
    total_test_steps: int
    executed_steps: int
    passed_steps: int
    failed_steps: int
    pending_steps: int
    evidence_completeness_ratio: float
    open_deviations: int
    pending_reviews: int

# Export Schemas
class ExportJobCreate(BaseModel):
    project_id: Optional[str] = None
    export_type: str # "PDF", "ZIP", "AUDIT_CSV"

class ExportJobResponse(BaseModel):
    id: str
    organization_id: str
    project_id: Optional[str] = None
    export_type: str
    status: ExportJobStatus
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    sha256_hash: Optional[str] = None
    error_message: Optional[str] = None
    created_by: str
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
