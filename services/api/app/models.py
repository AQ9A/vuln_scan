from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, JSON, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class UserRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    VIEWER = "viewer"


class ScanStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FindingSeverity(str, enum.Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class FindingConfidence(str, enum.Enum):
    TENTATIVE = "tentative"
    FIRM = "firm"
    CONFIRMED = "confirmed"


class ScanIntent(str, enum.Enum):
    INTERNAL_AUDIT = "internal_security_audit"
    COMPLIANCE_ASSESSMENT = "compliance_assessment"
    BUG_BOUNTY_PREP = "bug_bounty_preparation"


class TargetEnvironment(str, enum.Enum):
    PRODUCTION = "production"
    STAGING = "staging"
    DEVELOPMENT = "development"


class AssetCriticality(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    MISSION_CRITICAL = "mission_critical"


class FindingStatus(str, enum.Enum):
    ACTIVE = "active"
    DISMISSED = "dismissed"
    FALSE_POSITIVE = "false_positive"


class DismissalReason(str, enum.Enum):
    NOT_APPLICABLE = "not_applicable"
    ACCEPTABLE_RISK = "acceptable_risk"
    FALSE_POSITIVE = "false_positive"
    MITIGATED = "mitigated"
    OTHER = "other"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    workspace_memberships = relationship("WorkspaceMember", back_populates="user")


class Workspace(Base):
    __tablename__ = "workspaces"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    members = relationship("WorkspaceMember", back_populates="workspace")
    scopes = relationship("Scope", back_populates="workspace", cascade="all, delete-orphan")
    scans = relationship("Scan", back_populates="workspace", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="workspace")


class WorkspaceMember(Base):
    __tablename__ = "workspace_members"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.VIEWER)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workspace = relationship("Workspace", back_populates="members")
    user = relationship("User", back_populates="workspace_memberships")


class Scope(Base):
    __tablename__ = "scopes"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    domain_pattern = Column(String, nullable=False)  # e.g., *.example.com, example.com
    cidr_block = Column(String)  # Optional CIDR block
    allow_private_ips = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workspace = relationship("Workspace", back_populates="scopes")


class Scan(Base):
    __tablename__ = "scans"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    target_url = Column(String, nullable=False)
    canonical_target = Column(String, nullable=False, index=True)  # Normalized for dedup
    status = Column(SQLEnum(ScanStatus), default=ScanStatus.PENDING)
    modules = Column(JSON)  # List of enabled modules
    config = Column(JSON)  # Scan configuration (rate limits, etc.)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Commercial readiness fields
    scan_intent = Column(String)  # Internal audit, compliance, bug bounty prep (stored as string value)
    target_environment = Column(String)  # Production, staging, dev (stored as string value)
    asset_criticality = Column(String)  # Low, medium, high, mission-critical (stored as string value)
    business_context = Column(Text)  # Optional business context notes
    legal_disclaimer_acknowledged = Column(Boolean, default=False)
    authorization_confirmed = Column(Boolean, default=False)
    authorization_confirmed_at = Column(DateTime(timezone=True))
    authorization_confirmed_by = Column(Integer, ForeignKey("users.id"))

    workspace = relationship("Workspace", back_populates="scans")
    findings = relationship("Finding", back_populates="scan", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="scan", cascade="all, delete-orphan")


class Finding(Base):
    __tablename__ = "findings"

    id = Column(Integer, primary_key=True, index=True)
    scan_id = Column(Integer, ForeignKey("scans.id"), nullable=False)
    title = Column(String, nullable=False)
    severity = Column(SQLEnum(FindingSeverity), nullable=False)
    confidence = Column(SQLEnum(FindingConfidence), nullable=False)
    confidence_score = Column(Integer)  # 0-100 confidence score
    description = Column(Text, nullable=False)
    impact = Column(Text)
    remediation = Column(Text)
    references = Column(JSON)  # List of URLs
    affected_url = Column(String, nullable=False)
    module_name = Column(String, nullable=False)
    evidence = Column(JSON, nullable=False)  # Evidence object
    artifact_path = Column(String)  # Path to stored artifact
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # False positive control fields
    status = Column(String, default=FindingStatus.ACTIVE.value)  # Stored as string value
    analyst_notes = Column(Text)
    dismissed_at = Column(DateTime(timezone=True))
    dismissed_by = Column(Integer, ForeignKey("users.id"))
    dismissal_reason = Column(String)  # Stored as string value
    dismissal_notes = Column(Text)
    
    # Compliance mapping
    owasp_top10_category = Column(String)  # e.g., "A01:2021-Broken Access Control"
    owasp_asvs_category = Column(String)  # e.g., "V4.1.1"

    scan = relationship("Scan", back_populates="findings")
    audit_logs = relationship("AuditLog", back_populates="finding", cascade="all, delete-orphan")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    scan_id = Column(Integer, ForeignKey("scans.id"), nullable=True)
    finding_id = Column(Integer, ForeignKey("findings.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String, nullable=False)  # e.g., "finding_dismissed", "scan_created"
    entity_type = Column(String, nullable=False)  # "scan", "finding", "workspace"
    entity_id = Column(Integer, nullable=False)
    details = Column(JSON)  # Additional action details
    ip_address = Column(String)
    user_agent = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workspace = relationship("Workspace", back_populates="audit_logs")
    scan = relationship("Scan", back_populates="audit_logs")
    finding = relationship("Finding", back_populates="audit_logs")
    user = relationship("User")

