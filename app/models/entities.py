import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, ForeignKey, DateTime, Enum, JSON, Table, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import (
    RoleName, ProgramStatus, ProjectStatus, AssetStatus, ProtocolStatus,
    ExecutionStatus, StepVerdict, DeviationStatus, DeviationSeverity, ApprovalStatus, ExportJobStatus
)

def utcnow():
    return datetime.now(timezone.utc)

def generate_uuid():
    return str(uuid.uuid4())

# Many-to-many helper table for Users and Roles
user_roles = Table(
    "user_roles",
    Base.metadata,
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("role_id", String(36), ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

# Many-to-many helper table for Program and Sites
program_sites = Table(
    "program_sites",
    Base.metadata,
    Column("program_id", String(36), ForeignKey("programs.id", ondelete="CASCADE"), primary_key=True),
    Column("site_id", String(36), ForeignKey("sites.id", ondelete="CASCADE"), primary_key=True),
)

# Many-to-many helper table for Project and Assets
project_assets = Table(
    "project_assets",
    Base.metadata,
    Column("project_id", String(36), ForeignKey("projects.id", ondelete="CASCADE"), primary_key=True),
    Column("asset_id", String(36), ForeignKey("assets.id", ondelete="CASCADE"), primary_key=True),
)

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False, unique=True, index=True)
    slug = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    sites = relationship("Site", back_populates="organization", cascade="all, delete-orphan")
    programs = relationship("Program", back_populates="organization", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="organization", cascade="all, delete-orphan")
    assets = relationship("Asset", back_populates="organization", cascade="all, delete-orphan")
    packages = relationship("ValidationPackage", back_populates="organization", cascade="all, delete-orphan")
    audit_events = relationship("AuditEvent", back_populates="organization", cascade="all, delete-orphan")

class Role(Base):
    __tablename__ = "roles"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(String(255), nullable=True)
    permissions = Column(JSON, default=list) # List of permission keys
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    users = relationship("User", secondary=user_roles, back_populates="roles")

class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    title = Column(String(100), nullable=True)
    department = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("organization_id", "email", name="uq_user_org_email"),
    )

    organization = relationship("Organization", back_populates="users")
    roles = relationship("Role", secondary=user_roles, back_populates="users")
    project_memberships = relationship("ProjectMember", back_populates="user", cascade="all, delete-orphan")

class Site(Base):
    __tablename__ = "sites"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), nullable=False)
    location = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_site_org_code"),
    )

    organization = relationship("Organization", back_populates="sites")
    programs = relationship("Program", secondary=program_sites, back_populates="sites")
    projects = relationship("Project", back_populates="site")

class Program(Base):
    __tablename__ = "programs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    scope = Column(Text, nullable=True)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(ProgramStatus), default=ProgramStatus.DRAFT, nullable=False)
    start_date = Column(DateTime(timezone=True), nullable=True)
    target_completion_date = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_program_org_code"),
    )

    organization = relationship("Organization", back_populates="programs")
    sites = relationship("Site", secondary=program_sites, back_populates="programs")
    projects = relationship("Project", back_populates="program", cascade="all, delete-orphan")
    owner = relationship("User", foreign_keys=[owner_id])

class Project(Base):
    __tablename__ = "projects"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    program_id = Column(String(36), ForeignKey("programs.id", ondelete="CASCADE"), nullable=False, index=True)
    site_id = Column(String(36), ForeignKey("sites.id", ondelete="SET NULL"), nullable=True, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    scope = Column(Text, nullable=True)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(ProjectStatus), default=ProjectStatus.DRAFT, nullable=False)
    start_date = Column(DateTime(timezone=True), nullable=True)
    target_completion_date = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_project_org_code"),
    )

    organization = relationship("Organization", back_populates="projects")
    program = relationship("Program", back_populates="projects")
    site = relationship("Site", back_populates="projects")
    owner = relationship("User", foreign_keys=[owner_id])
    members = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")
    assets = relationship("Asset", secondary=project_assets, back_populates="projects")
    protocols = relationship("Protocol", back_populates="project", cascade="all, delete-orphan")
    data_capture_templates = relationship("DataCaptureTemplate", back_populates="project", cascade="all, delete-orphan")
    deviations = relationship("Deviation", back_populates="project", cascade="all, delete-orphan")
    approvals = relationship("ApprovalWorkflow", back_populates="project", cascade="all, delete-orphan")

class ProjectMember(Base):
    __tablename__ = "project_members"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_name = Column(String(100), nullable=False)
    assigned_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    assigned_by = Column(String(36), nullable=True)

    __table_args__ = (
        UniqueConstraint("project_id", "user_id", "role_name", name="uq_proj_user_role"),
    )

    project = relationship("Project", back_populates="members")
    user = relationship("User", back_populates="project_memberships")

class Asset(Base):
    __tablename__ = "assets"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    site_id = Column(String(36), ForeignKey("sites.id", ondelete="SET NULL"), nullable=True, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False) # e.g. Equipment, Software, Instrument
    manufacturer = Column(String(255), nullable=True)
    model_number = Column(String(100), nullable=True)
    serial_number = Column(String(100), nullable=True)
    installation_location = Column(String(255), nullable=True)
    software_version = Column(String(50), nullable=True)
    firmware_version = Column(String(50), nullable=True)
    status = Column(Enum(AssetStatus), default=AssetStatus.COMMISSIONED, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_asset_org_code"),
    )

    organization = relationship("Organization", back_populates="assets")
    projects = relationship("Project", secondary=project_assets, back_populates="assets")
    versions = relationship("AssetVersion", back_populates="asset", cascade="all, delete-orphan")

class AssetVersion(Base):
    __tablename__ = "asset_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    asset_id = Column(String(36), ForeignKey("assets.id", ondelete="CASCADE"), nullable=False, index=True)
    version_tag = Column(String(50), nullable=False)
    change_summary = Column(Text, nullable=False)
    software_version = Column(String(50), nullable=True)
    firmware_version = Column(String(50), nullable=True)
    changed_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    asset = relationship("Asset", back_populates="versions")

class ValidationPackage(Base):
    __tablename__ = "validation_packages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    source_project_id = Column(String(36), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(255), nullable=False)
    code = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    is_published = Column(Boolean, default=False, nullable=False)
    is_global = Column(Boolean, default=False, nullable=False)
    package_metadata = Column(JSON, default=dict) # snapshot of package config
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    organization = relationship("Organization", back_populates="packages")
    versions = relationship("PackageVersion", back_populates="package", cascade="all, delete-orphan")
    clone_operations = relationship("CloneOperation", back_populates="package")

class PackageVersion(Base):
    __tablename__ = "package_versions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    package_id = Column(String(36), ForeignKey("validation_packages.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, default=1, nullable=False)
    structure_snapshot = Column(JSON, nullable=False) # Full JSON structure of protocols, suites, test cases, steps, capture templates
    release_notes = Column(Text, nullable=True)
    published_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    package = relationship("ValidationPackage", back_populates="versions")

class CloneOperation(Base):
    __tablename__ = "clone_operations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    package_id = Column(String(36), ForeignKey("validation_packages.id", ondelete="CASCADE"), nullable=False, index=True)
    package_version_id = Column(String(36), nullable=True)
    target_project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    clone_type = Column(String(50), default="STANDARD", nullable=False) # STANDARD, WITH_DATA_CAPTURE, GLOBAL
    status = Column(String(50), default="COMPLETED", nullable=False) # PENDING, IN_PROGRESS, COMPLETED, FAILED
    error_message = Column(Text, nullable=True)
    initiated_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    package = relationship("ValidationPackage", back_populates="clone_operations")
    mappings = relationship("CloneMapping", back_populates="clone_operation", cascade="all, delete-orphan")

class CloneMapping(Base):
    __tablename__ = "clone_mappings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    clone_operation_id = Column(String(36), ForeignKey("clone_operations.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False) # protocol, test_suite, test_case, test_step, template
    source_entity_id = Column(String(36), nullable=False)
    target_entity_id = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    clone_operation = relationship("CloneOperation", back_populates="mappings")

class Protocol(Base):
    __tablename__ = "protocols"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    current_revision_number = Column(Integer, default=1, nullable=False)
    status = Column(Enum(ProtocolStatus), default=ProtocolStatus.DRAFT, nullable=False)
    pre_approval_required = Column(Boolean, default=True, nullable=False)
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    project = relationship("Project", back_populates="protocols")
    revisions = relationship("ProtocolRevision", back_populates="protocol", cascade="all, delete-orphan")
    test_suites = relationship("TestSuite", back_populates="protocol", cascade="all, delete-orphan")
    execution_runs = relationship("ExecutionRun", back_populates="protocol")

class ProtocolRevision(Base):
    __tablename__ = "protocol_revisions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    protocol_id = Column(String(36), ForeignKey("protocols.id", ondelete="CASCADE"), nullable=False, index=True)
    revision_number = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    change_reason = Column(Text, nullable=True)
    status = Column(Enum(ProtocolStatus), default=ProtocolStatus.DRAFT, nullable=False)
    approved_by = Column(String(36), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    protocol = relationship("Protocol", back_populates="revisions")

class TestSuite(Base):
    __tablename__ = "test_suites"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    protocol_id = Column(String(36), ForeignKey("protocols.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    sequence_order = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    protocol = relationship("Protocol", back_populates="test_suites")
    test_cases = relationship("TestCase", back_populates="test_suite", cascade="all, delete-orphan")

class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    test_suite_id = Column(String(36), ForeignKey("test_suites.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    objective = Column(Text, nullable=True)
    sequence_order = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    test_suite = relationship("TestSuite", back_populates="test_cases")
    test_steps = relationship("TestStep", back_populates="test_case", cascade="all, delete-orphan")

class TestStep(Base):
    __tablename__ = "test_steps"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    test_case_id = Column(String(36), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False, index=True)
    sequence_number = Column(Integer, nullable=False)
    instruction = Column(Text, nullable=False)
    expected_result = Column(Text, nullable=False)
    acceptance_criteria = Column(Text, nullable=True)
    is_mandatory = Column(Boolean, default=True, nullable=False)
    requires_evidence = Column(Boolean, default=False, nullable=False)
    required_evidence_types = Column(JSON, default=list) # e.g. ["SCREENSHOT", "LOG", "REPORT"]
    expected_inputs = Column(JSON, default=list)
    step_dependencies = Column(JSON, default=list) # List of preceding step sequence numbers
    data_capture_template_id = Column(String(36), ForeignKey("data_capture_templates.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    test_case = relationship("TestCase", back_populates="test_steps")
    execution_steps = relationship("ExecutionStep", back_populates="test_step")

class DataCaptureTemplate(Base):
    __tablename__ = "data_capture_templates"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    schema_definition = Column(JSON, nullable=False) # Column definitions: [{name, type, unit, min, max, precision, required, options}]
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    project = relationship("Project", back_populates="data_capture_templates")
    submissions = relationship("DataCaptureSubmission", back_populates="template", cascade="all, delete-orphan")

class DataCaptureSubmission(Base):
    __tablename__ = "data_capture_submissions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    template_id = Column(String(36), ForeignKey("data_capture_templates.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(String(36), ForeignKey("execution_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_id = Column(String(36), ForeignKey("test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    submitted_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    template = relationship("DataCaptureTemplate", back_populates="submissions")
    rows = relationship("DataCaptureRow", back_populates="submission", cascade="all, delete-orphan")

class DataCaptureRow(Base):
    __tablename__ = "data_capture_rows"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    submission_id = Column(String(36), ForeignKey("data_capture_submissions.id", ondelete="CASCADE"), nullable=False, index=True)
    row_index = Column(Integer, nullable=False)
    data = Column(JSON, nullable=False) # Key-value map conforming to template schema

    submission = relationship("DataCaptureSubmission", back_populates="rows")

class ExecutionRun(Base):
    __tablename__ = "execution_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    protocol_id = Column(String(36), ForeignKey("protocols.id", ondelete="CASCADE"), nullable=False, index=True)
    protocol_revision_id = Column(String(36), nullable=False)
    status = Column(Enum(ExecutionStatus), default=ExecutionStatus.NOT_STARTED, nullable=False)
    assigned_executor_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    current_attempt = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    protocol = relationship("Protocol", back_populates="execution_runs")
    assigned_executor = relationship("User", foreign_keys=[assigned_executor_id])
    execution_steps = relationship("ExecutionStep", back_populates="execution_run", cascade="all, delete-orphan")
    evidence_artifacts = relationship("EvidenceArtifact", back_populates="execution_run", cascade="all, delete-orphan")
    deviations = relationship("Deviation", back_populates="execution_run")

class ExecutionStep(Base):
    __tablename__ = "execution_steps"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    execution_run_id = Column(String(36), ForeignKey("execution_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    test_step_id = Column(String(36), ForeignKey("test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number = Column(Integer, default=1, nullable=False)
    verdict = Column(Enum(StepVerdict), default=StepVerdict.NOT_EXECUTED, nullable=False)
    actual_result = Column(Text, nullable=True)
    comments = Column(Text, nullable=True)
    executed_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    executed_at = Column(DateTime(timezone=True), nullable=True)
    is_latest_attempt = Column(Boolean, default=True, nullable=False)

    execution_run = relationship("ExecutionRun", back_populates="execution_steps")
    test_step = relationship("TestStep", back_populates="execution_steps")
    executor = relationship("User", foreign_keys=[executed_by])

class EvidenceArtifact(Base):
    __tablename__ = "evidence_artifacts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(String(36), ForeignKey("execution_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_id = Column(String(36), ForeignKey("test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    original_filename = Column(String(255), nullable=False)
    storage_key = Column(String(500), nullable=False)
    sha256_hash = Column(String(64), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)
    evidence_category = Column(String(50), default="SCREENSHOT", nullable=False)
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    execution_run = relationship("ExecutionRun", back_populates="evidence_artifacts")

class Deviation(Base):
    __tablename__ = "deviations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    execution_id = Column(String(36), ForeignKey("execution_runs.id", ondelete="CASCADE"), nullable=False, index=True)
    step_id = Column(String(36), ForeignKey("test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    deviation_number = Column(String(50), nullable=False, unique=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(Enum(DeviationSeverity), default=DeviationSeverity.MAJOR, nullable=False)
    status = Column(Enum(DeviationStatus), default=DeviationStatus.OPEN, nullable=False)
    assigned_investigator_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    capa_reference = Column(String(100), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    closed_by = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    project = relationship("Project", back_populates="deviations")
    execution_run = relationship("ExecutionRun", back_populates="deviations")
    investigator = relationship("User", foreign_keys=[assigned_investigator_id])
    investigations = relationship("DeviationInvestigation", back_populates="deviation", cascade="all, delete-orphan")
    corrective_actions = relationship("CorrectiveAction", back_populates="deviation", cascade="all, delete-orphan")
    retests = relationship("RetestRecord", back_populates="deviation", cascade="all, delete-orphan")

class DeviationInvestigation(Base):
    __tablename__ = "deviation_investigations"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    deviation_id = Column(String(36), ForeignKey("deviations.id", ondelete="CASCADE"), nullable=False, index=True)
    root_cause = Column(Text, nullable=False)
    impact_assessment = Column(Text, nullable=False)
    investigated_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    deviation = relationship("Deviation", back_populates="investigations")

class CorrectiveAction(Base):
    __tablename__ = "corrective_actions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    deviation_id = Column(String(36), ForeignKey("deviations.id", ondelete="CASCADE"), nullable=False, index=True)
    action_description = Column(Text, nullable=False)
    assigned_to = Column(String(36), nullable=False)
    target_date = Column(DateTime(timezone=True), nullable=True)
    is_completed = Column(Boolean, default=False, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    deviation = relationship("Deviation", back_populates="corrective_actions")

class RetestRecord(Base):
    __tablename__ = "retest_records"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    deviation_id = Column(String(36), ForeignKey("deviations.id", ondelete="CASCADE"), nullable=False, index=True)
    step_id = Column(String(36), ForeignKey("test_steps.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number = Column(Integer, nullable=False)
    retest_verdict = Column(Enum(StepVerdict), default=StepVerdict.NOT_EXECUTED, nullable=False)
    actual_result = Column(Text, nullable=True)
    executed_by = Column(String(36), nullable=False)
    executed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    deviation = relationship("Deviation", back_populates="retests")

class ApprovalWorkflow(Base):
    __tablename__ = "approval_workflows"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False) # PROTOCOL, EXECUTION, DEVIATION
    entity_id = Column(String(36), nullable=False, index=True)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False)
    submitted_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    project = relationship("Project", back_populates="approvals")
    tasks = relationship("ApprovalTask", back_populates="workflow", cascade="all, delete-orphan")

class ApprovalTask(Base):
    __tablename__ = "approval_tasks"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workflow_id = Column(String(36), ForeignKey("approval_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_role = Column(String(100), nullable=False) # e.g. QA_APPROVER, INDEPENDENT_REVIEWER
    assigned_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False)
    decision_reason = Column(Text, nullable=True)
    decided_by = Column(String(36), nullable=True)
    decided_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    workflow = relationship("ApprovalWorkflow", back_populates="tasks")

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(String(36), nullable=True, index=True)
    action = Column(String(100), nullable=False, index=True)
    record_type = Column(String(100), nullable=False, index=True)
    record_id = Column(String(36), nullable=False, index=True)
    previous_state = Column(JSON, nullable=True)
    new_state = Column(JSON, nullable=True)
    reason = Column(Text, nullable=True)
    correlation_id = Column(String(64), nullable=True)
    timestamp = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    organization = relationship("Organization", back_populates="audit_events")

class ExportJob(Base):
    __tablename__ = "export_jobs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    organization_id = Column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    project_id = Column(String(36), nullable=True)
    export_type = Column(String(50), nullable=False) # PDF, ZIP, AUDIT_CSV
    status = Column(Enum(ExportJobStatus), default=ExportJobStatus.PENDING, nullable=False)
    file_path = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    file_size = Column(Integer, nullable=True)
    sha256_hash = Column(String(64), nullable=True)
    error_message = Column(Text, nullable=True)
    created_by = Column(String(36), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
