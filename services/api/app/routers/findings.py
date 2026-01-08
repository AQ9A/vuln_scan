from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.database import get_db
from app.models import Finding, Scan, FindingSeverity, FindingConfidence, Workspace, FindingStatus
from app.schemas import FindingResponse
from app.dependencies import get_current_user, require_workspace_role
from app.models import UserRole

router = APIRouter()


@router.get("", response_model=list[FindingResponse])
async def list_findings(
    workspace_id: int,
    scan_id: int = Query(None),
    severity: FindingSeverity = Query(None),
    module: str = Query(None),
    search: str = Query(None),
    status: FindingStatus = Query(None),
    include_dismissed: bool = Query(False, description="Include dismissed/false positive findings"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """List findings with filters. By default, only shows active findings."""
    # Build query
    query = db.query(Finding).join(Scan).filter(
        Scan.workspace_id == workspace_id
    )
    
    # Filter by status
    if status:
        query = query.filter(Finding.status == status.value)
    elif not include_dismissed:
        # Default: only active findings
        query = query.filter(Finding.status == FindingStatus.ACTIVE.value)
    
    if scan_id:
        query = query.filter(Finding.scan_id == scan_id)
    
    if severity:
        query = query.filter(Finding.severity == severity)
    
    if module:
        query = query.filter(Finding.module_name == module)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Finding.title.ilike(search_term),
                Finding.description.ilike(search_term),
                Finding.affected_url.ilike(search_term)
            )
        )
    
    findings = query.order_by(
        Finding.severity.desc(),
        Finding.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return findings


@router.get("/{finding_id}", response_model=FindingResponse)
async def get_finding(
    finding_id: int,
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """Get finding details."""
    finding = db.query(Finding).join(Scan).filter(
        Finding.id == finding_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found"
        )
    
    return finding


@router.get("/stats/summary")
async def get_findings_stats(
    workspace_id: int,
    scan_id: int = Query(None),
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """Get findings statistics."""
    query = db.query(Finding).join(Scan).filter(
        Scan.workspace_id == workspace_id
    )
    
    if scan_id:
        query = query.filter(Finding.scan_id == scan_id)
    
    total = query.count()
    
    stats = {
        "total": total,
        "by_severity": {},
        "by_module": {},
        "by_confidence": {}
    }
    
    for severity in FindingSeverity:
        count = query.filter(Finding.severity == severity).count()
        stats["by_severity"][severity.value] = count
    
    # By module
    modules = db.query(Finding.module_name, db.func.count(Finding.id)).join(Scan).filter(
        Scan.workspace_id == workspace_id
    )
    if scan_id:
        modules = modules.filter(Finding.scan_id == scan_id)
    modules = modules.group_by(Finding.module_name).all()
    
    stats["by_module"] = {module: count for module, count in modules}
    
    # By confidence
    for confidence in FindingConfidence:
        count = query.filter(Finding.confidence == confidence).count()
        stats["by_confidence"][confidence.value] = count
    
    return stats

