"""
API endpoints for finding dismissal and false positive management.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Finding, Scan, FindingStatus, DismissalReason, User
from app.schemas import FindingDismissalRequest, FindingRestoreRequest, FindingResponse
from app.dependencies import get_current_user, require_workspace_role
from app.models import UserRole, Workspace
from app.utils.audit import log_action
from datetime import datetime

router = APIRouter()


@router.post("/{finding_id}/dismiss", response_model=FindingResponse)
async def dismiss_finding(
    finding_id: int,
    dismissal_data: FindingDismissalRequest,
    workspace_id: int = Query(..., description="Workspace ID"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
    request: Request = None
):
    """
    Dismiss a finding or mark as false positive.
    Requires ADMIN role or higher.
    Note: The workspace dependency already ensures user has access and admin role.
    If finding doesn't exist, return 403 (not 404) to avoid revealing resource existence.
    """
    finding = db.query(Finding).join(Scan).filter(
        Finding.id == finding_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not finding:
        # Return 403 instead of 404 - user has workspace access but finding doesn't exist
        # This prevents information leakage about finding existence
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    if finding.status != FindingStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Finding is already {finding.status}"
        )
    
    # Update finding
    finding.status = dismissal_data.status.value
    finding.dismissal_reason = dismissal_data.dismissal_reason.value if dismissal_data.dismissal_reason else None
    finding.dismissal_notes = dismissal_data.dismissal_notes
    finding.analyst_notes = dismissal_data.analyst_notes
    finding.dismissed_at = datetime.utcnow()
    finding.dismissed_by = current_user.id
    
    db.commit()
    db.refresh(finding)
    
    # Audit log
    log_action(
        db=db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        action="finding_dismissed",
        entity_type="finding",
        entity_id=finding_id,
        scan_id=finding.scan_id,
        finding_id=finding_id,
        details={
            "status": dismissal_data.status.value,
            "reason": dismissal_data.dismissal_reason.value,
            "notes": dismissal_data.dismissal_notes
        },
        ip_address=request.client.host if request else None,
        user_agent=request.headers.get("user-agent") if request else None
    )
    
    return finding


@router.post("/{finding_id}/restore", response_model=FindingResponse)
async def restore_finding(
    finding_id: int,
    restore_data: FindingRestoreRequest,
    workspace_id: int = Query(..., description="Workspace ID"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
    request: Request = None
):
    """
    Restore a dismissed finding to active status.
    Requires ADMIN role or higher.
    """
    finding = db.query(Finding).join(Scan).filter(
        Finding.id == finding_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not finding:
        # Return 403 instead of 404 for consistency
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    if finding.status == FindingStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Finding is already active"
        )
    
    # Restore finding
    old_status = finding.status
    finding.status = FindingStatus.ACTIVE.value
    finding.analyst_notes = restore_data.analyst_notes
    # Clear dismissal fields but keep history
    # (dismissed_at, dismissed_by, dismissal_reason remain for audit trail)
    
    db.commit()
    db.refresh(finding)
    
    # Audit log
    log_action(
        db=db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        action="finding_restored",
        entity_type="finding",
        entity_id=finding_id,
        scan_id=finding.scan_id,
        finding_id=finding_id,
        details={
            "previous_status": old_status,
            "notes": restore_data.analyst_notes
        },
        ip_address=request.client.host if request else None,
        user_agent=request.headers.get("user-agent") if request else None
    )
    
    return finding


@router.patch("/{finding_id}/notes", response_model=FindingResponse)
async def update_finding_notes(
    finding_id: int,
    workspace_id: int = Query(..., description="Workspace ID"),
    notes: str = Query(..., description="Analyst notes"),
    current_user: User = Depends(get_current_user),
    workspace: Workspace = Depends(require_workspace_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
    request: Request = None
):
    """
    Update analyst notes for a finding.
    Requires ADMIN role or higher.
    """
    finding = db.query(Finding).join(Scan).filter(
        Finding.id == finding_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not finding:
        # Return 403 instead of 404 for consistency
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    finding.analyst_notes = notes
    db.commit()
    db.refresh(finding)
    
    # Audit log
    log_action(
        db=db,
        workspace_id=workspace_id,
        user_id=current_user.id,
        action="finding_notes_updated",
        entity_type="finding",
        entity_id=finding_id,
        scan_id=finding.scan_id,
        finding_id=finding_id,
        details={"notes": notes},
        ip_address=request.client.host if request else None,
        user_agent=request.headers.get("user-agent") if request else None
    )
    
    return finding

