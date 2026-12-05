import enum

class RoleName(str, enum.Enum):
    ORG_ADMIN = "Organization Admin"
    PROGRAM_MANAGER = "Program Manager"
    PROJECT_MANAGER = "Project Manager"
    TEST_AUTHOR = "Test Author"
    TEST_EXECUTOR = "Test Executor"
    INDEPENDENT_REVIEWER = "Independent Reviewer"
    QA_APPROVER = "QA Approver"
    AUDITOR = "Auditor"

class ProgramStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    ON_HOLD = "ON_HOLD"
    COMPLETED = "COMPLETED"
    ARCHIVED = "ARCHIVED"

class ProjectStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    INITIATED = "INITIATED"
    PLANNED = "PLANNED"
    READY_FOR_EXECUTION = "READY_FOR_EXECUTION"
    IN_PROGRESS = "IN_PROGRESS"
    UNDER_REVIEW = "UNDER_REVIEW"
    COMPLETED = "COMPLETED"
    ON_HOLD = "ON_HOLD"
    CANCELLED = "CANCELLED"
    ARCHIVED = "ARCHIVED"

class AssetStatus(str, enum.Enum):
    COMMISSIONED = "COMMISSIONED"
    IN_VALIDATION = "IN_VALIDATION"
    QUALIFIED = "QUALIFIED"
    DECOMMISSIONED = "DECOMMISSIONED"
    MAINTENANCE = "MAINTENANCE"

class ProtocolStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    OBSOLETE = "OBSOLETE"

class ExecutionStatus(str, enum.Enum):
    NOT_STARTED = "NOT_STARTED"
    ASSIGNED = "ASSIGNED"
    IN_PROGRESS = "IN_PROGRESS"
    PAUSED = "PAUSED"
    SUBMITTED = "SUBMITTED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CLOSED = "CLOSED"

class StepVerdict(str, enum.Enum):
    NOT_EXECUTED = "NOT_EXECUTED"
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    ABANDONED = "ABANDONED"

class DeviationStatus(str, enum.Enum):
    OPEN = "OPEN"
    INVESTIGATING = "INVESTIGATING"
    CORRECTIVE_ACTION_PENDING = "CORRECTIVE_ACTION_PENDING"
    RETEST_PENDING = "RETEST_PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    CLOSED = "CLOSED"

class DeviationSeverity(str, enum.Enum):
    MINOR = "MINOR"
    MAJOR = "MAJOR"
    CRITICAL = "CRITICAL"

class ApprovalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CORRECTION_REQUESTED = "CORRECTION_REQUESTED"

class ExportJobStatus(str, enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class RequirementCategory(str, enum.Enum):
    USER_REQUIREMENT = "USER_REQUIREMENT"
    FUNCTIONAL_SPEC = "FUNCTIONAL_SPEC"
    REGULATORY = "REGULATORY"
    SECURITY = "SECURITY"
    SAFETY = "SAFETY"

class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class DocumentType(str, enum.Enum):
    SOP = "SOP"
    URS = "URS"
    FS = "FS"
    TS = "TS"
    PROTOCOL = "PROTOCOL"
    MANUAL = "MANUAL"
    VALIDATION_PLAN = "VALIDATION_PLAN"
    OTHER = "OTHER"

class AIAssessmentCategory(str, enum.Enum):
    MATCH = "MATCH"
    POTENTIAL_MISMATCH = "POTENTIAL_MISMATCH"
    MISSING_INFORMATION = "MISSING_INFORMATION"
    UNREADABLE_EVIDENCE = "UNREADABLE_EVIDENCE"
    INSUFFICIENT_CONTEXT = "INSUFFICIENT_CONTEXT"
    HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"

class AIHumanDecision(str, enum.Enum):
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CORRECTION_REQUESTED = "CORRECTION_REQUESTED"

class LLMProviderType(str, enum.Enum):
    OPENAI = "OPENAI"
    GEMINI = "GEMINI"
    CLAUDE = "CLAUDE"
    AZURE_OPENAI = "AZURE_OPENAI"
    MOCK = "MOCK"

