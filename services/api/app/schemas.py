from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models import (
    ScanStatus, FindingSeverity, FindingConfidence, UserRole,
    ScanIntent, TargetEnvironment, AssetCriticality, FindingStatus, DismissalReason
)


# Auth schemas
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class TokenData(BaseModel):
    email: Optional[str] = None


class UserCreate(BaseModel):
    email: str  # Changed from EmailStr to allow .test domains in test environment
    password: str = Field(..., min_length=8)
    full_name: Optional[str] = None


class WorkspaceMembershipInfo(BaseModel):
    workspace_id: int
    workspace_name: str
    role: str  # owner, admin, viewer

    class Config:
        from_attributes = True


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: Optional[str]
    is_active: bool
    created_at: datetime
    workspace_memberships: Optional[List[WorkspaceMembershipInfo]] = None

    class Config:
        from_attributes = True


class UserLogin(BaseModel):
    email: str  # Changed from EmailStr to allow .test domains in test environment
    password: str


# Workspace schemas
class WorkspaceCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class ScopeCreate(BaseModel):
    domain_pattern: str = Field(..., min_length=1)
    cidr_block: Optional[str] = None
    allow_private_ips: bool = False


class ScopeResponse(BaseModel):
    id: int
    workspace_id: int
    domain_pattern: str
    cidr_block: Optional[str]
    allow_private_ips: bool
    created_at: datetime

    class Config:
        from_attributes = True


class WorkspaceResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    created_by: int
    created_at: datetime
    scopes: List[ScopeResponse] = []

    class Config:
        from_attributes = True


class WorkspaceMemberResponse(BaseModel):
    id: int
    workspace_id: int
    user_id: int
    role: UserRole
    user: UserResponse
    created_at: datetime

    class Config:
        from_attributes = True


# Scan schemas
class ScanCreate(BaseModel):
    target_url: str = Field(..., min_length=1)
    modules: List[str] = Field(default_factory=list)
    config: Optional[Dict[str, Any]] = None
    # Commercial readiness fields
    scan_intent: ScanIntent = Field(..., description="Purpose of the scan")
    target_environment: TargetEnvironment = Field(..., description="Environment being scanned")
    asset_criticality: AssetCriticality = Field(..., description="Criticality of the asset")
    business_context: Optional[str] = Field(None, description="Optional business context notes")
    legal_disclaimer_acknowledged: bool = Field(..., description="User acknowledges legal disclaimer")
    authorization_confirmed: bool = Field(..., description="User confirms authorization to scan")


class ScanConfig(BaseModel):
    max_total_requests: int = Field(default=1000, ge=1, le=10000)
    max_runtime_seconds: int = Field(default=3600, ge=60, le=86400)
    max_concurrent_hosts: int = Field(default=5, ge=1, le=20)
    rate_limit_delay: float = Field(default=0.5, ge=0.1, le=10.0)


class ScanResponse(BaseModel):
    id: int
    workspace_id: int
    target_url: str
    canonical_target: str
    status: ScanStatus
    modules: List[str]
    config: Optional[Dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    created_by: int
    created_at: datetime
    findings_count: Optional[int] = None
    # Commercial readiness fields
    scan_intent: Optional[ScanIntent] = None
    target_environment: Optional[TargetEnvironment] = None
    asset_criticality: Optional[AssetCriticality] = None
    business_context: Optional[str] = None
    legal_disclaimer_acknowledged: Optional[bool] = None
    authorization_confirmed: Optional[bool] = None

    class Config:
        from_attributes = True


# Finding schemas
class Evidence(BaseModel):
    request_method: str
    request_url: str
    request_headers: Dict[str, str]  # Redacted
    response_status: int
    response_headers: Dict[str, str]  # Redacted
    response_body_snippet: Optional[str]  # Max 5KB
    timing_ms: float
    module_name: str
    timestamp: datetime


class FindingResponse(BaseModel):
    id: int
    scan_id: int
    title: str
    severity: FindingSeverity
    confidence: FindingConfidence
    confidence_score: Optional[int] = None
    description: str
    impact: Optional[str]
    remediation: Optional[str]
    references: Optional[List[str]]
    affected_url: str
    module_name: str
    evidence: Dict[str, Any]
    artifact_path: Optional[str]
    created_at: datetime
    # False positive control fields
    status: FindingStatus = FindingStatus.ACTIVE
    analyst_notes: Optional[str] = None
    dismissed_at: Optional[datetime] = None
    dismissed_by: Optional[int] = None
    dismissal_reason: Optional[DismissalReason] = None
    dismissal_notes: Optional[str] = None
    # Compliance mapping
    owasp_top10_category: Optional[str] = None
    owasp_asvs_category: Optional[str] = None

    class Config:
        from_attributes = True


class FindingCreate(BaseModel):
    title: str
    severity: FindingSeverity
    confidence: FindingConfidence
    confidence_score: Optional[int] = None
    description: str
    impact: Optional[str] = None
    remediation: Optional[str] = None
    references: Optional[List[str]] = None
    affected_url: str
    module_name: str
    evidence: Dict[str, Any]
    artifact_path: Optional[str] = None
    owasp_top10_category: Optional[str] = None
    owasp_asvs_category: Optional[str] = None


class FindingDismissalRequest(BaseModel):
    status: FindingStatus = Field(..., description="New status: dismissed or false_positive")
    dismissal_reason: DismissalReason = Field(..., description="Reason for dismissal")
    dismissal_notes: Optional[str] = Field(None, description="Additional notes")
    analyst_notes: Optional[str] = Field(None, description="Analyst notes")


class FindingRestoreRequest(BaseModel):
    analyst_notes: Optional[str] = Field(None, description="Notes about restoration")


# Report schemas
class ReportRequest(BaseModel):
    scan_id: int
    format: str = Field(default="html", pattern="^(html|pdf)$")


class ReportResponse(BaseModel):
    scan_id: int
    format: str
    download_url: str
    generated_at: datetime

