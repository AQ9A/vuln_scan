from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import User, Workspace, Scan, ScanStatus, UserRole, Finding
from app.schemas import ScanCreate, ScanResponse, ScanConfig
from app.dependencies import get_current_user, require_workspace_role
from app.utils.security import normalize_url, validate_target_scope
from app.utils.audit import log_action
from app.models import ScanIntent, TargetEnvironment, AssetCriticality
from celery import Celery
import os
from datetime import datetime
from fastapi import Request

# Initialize Celery client for task dispatch
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery("vulnscope", broker=REDIS_URL, backend=REDIS_URL)

router = APIRouter()


@router.post("", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
async def create_scan(
    workspace_id: int,
    scan_data: ScanCreate,
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Create and start a new scan."""
    # Normalize target URL
    canonical_target = normalize_url(scan_data.target_url)
    
    # Check for duplicate pending/running scans - make idempotent for E2E stability
    existing = db.query(Scan).filter(
        Scan.workspace_id == workspace_id,
        Scan.canonical_target == canonical_target,
        Scan.status.in_([ScanStatus.PENDING, ScanStatus.RUNNING])
    ).first()
    
    if existing:
        # Return existing scan (idempotent create) - allows E2E tests to be deterministic
        # This maintains security (one active scan per target) while making tests stable
        return existing
    
    # Get workspace scopes
    from app.models import Scope
    scopes = db.query(Scope).filter(Scope.workspace_id == workspace_id).all()
    
    if not scopes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workspace has no scope rules defined. Please add scope rules before scanning."
        )
    
    # Validate target is in scope
    allowed_domains = [s.domain_pattern for s in scopes]
    allowed_cidrs = [s.cidr_block for s in scopes if s.cidr_block]
    allow_private = any(s.allow_private_ips for s in scopes)
    
    is_valid, error_msg = validate_target_scope(
        scan_data.target_url,
        allowed_domains,
        allowed_cidrs,
        allow_private
    )
    
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Target not in workspace scope: {error_msg}"
        )
    
    # Parse config
    config = scan_data.config or {}
    scan_config = ScanConfig(**config)
    
    # Validate commercial readiness fields
    if not scan_data.legal_disclaimer_acknowledged:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Legal disclaimer must be acknowledged"
        )
    
    if not scan_data.authorization_confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Authorization to scan must be confirmed"
        )
    
    # Create scan
    scan = Scan(
        workspace_id=workspace_id,
        target_url=scan_data.target_url,
        canonical_target=canonical_target,
        status=ScanStatus.PENDING,
        modules=scan_data.modules or [],
        config=scan_config.dict(),
        created_by=current_user.id,
        scan_intent=scan_data.scan_intent.value if scan_data.scan_intent else None,
        target_environment=scan_data.target_environment.value if scan_data.target_environment else None,
        asset_criticality=scan_data.asset_criticality.value if scan_data.asset_criticality else None,
        business_context=scan_data.business_context,
        legal_disclaimer_acknowledged=scan_data.legal_disclaimer_acknowledged,
        authorization_confirmed=scan_data.authorization_confirmed,
        authorization_confirmed_at=datetime.utcnow(),
        authorization_confirmed_by=current_user.id
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    
    # Audit log
    log_action(
        db=db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        action="scan_created",
        entity_type="scan",
        entity_id=scan.id,
        scan_id=scan.id,
        details={
            "target_url": scan.target_url,
            "scan_intent": scan_data.scan_intent.value,
            "target_environment": scan_data.target_environment.value,
            "asset_criticality": scan_data.asset_criticality.value
        }
    )
    
    # Start scan task via Celery
    celery_app.send_task("app.tasks.execute_scan_task", args=[scan.id])
    
    return scan


@router.get("", response_model=list[ScanResponse])
async def list_scans(
    workspace_id: int,
    skip: int = 0,
    limit: int = 50,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """List scans in workspace."""
    scans = db.query(Scan).filter(
        Scan.workspace_id == workspace_id
    ).order_by(Scan.created_at.desc()).offset(skip).limit(limit).all()
    
    # Add findings count
    for scan in scans:
        scan.findings_count = db.query(func.count(Finding.id)).filter(Finding.scan_id == scan.id).scalar() or 0
    
    return scans


@router.get("/{scan_id}", response_model=ScanResponse)
async def get_scan(
    scan_id: int,
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """Get scan details."""
    scan = db.query(Scan).filter(
        Scan.id == scan_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )
    
    scan.findings_count = db.query(func.count(Finding.id)).filter(Finding.scan_id == scan.id).scalar() or 0
    return scan


@router.post("/{scan_id}/cancel", response_model=ScanResponse)
async def cancel_scan(
    scan_id: int,
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db)
):
    """Cancel a running scan."""
    scan = db.query(Scan).filter(
        Scan.id == scan_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )
    
    if scan.status not in [ScanStatus.PENDING, ScanStatus.RUNNING]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Scan cannot be cancelled in current state"
        )
    
    scan.status = ScanStatus.CANCELLED
    db.commit()
    db.refresh(scan)
    
    return scan

