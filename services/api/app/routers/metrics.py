"""
Enterprise metrics and analytics endpoints.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models import Workspace, Scan, Finding, FindingStatus, FindingConfidence, ScanStatus
from app.dependencies import require_workspace_role, UserRole

router = APIRouter()


@router.get("/workspace/{workspace_id}/metrics")
async def get_workspace_metrics(
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """
    Get enterprise readiness metrics for a workspace.
    Suitable for investor decks and executive reporting.
    """
    # Get all scans in workspace
    scans = db.query(Scan).filter(Scan.workspace_id == workspace_id).all()
    
    # Get all findings
    findings = db.query(Finding).join(Scan).filter(
        Scan.workspace_id == workspace_id
    ).all()
    
    # Calculate metrics
    total_scans = len(scans)
    completed_scans = len([s for s in scans if s.status == ScanStatus.COMPLETED])
    failed_scans = len([s for s in scans if s.status == ScanStatus.FAILED])
    
    # Scan reliability score
    reliability_score = (completed_scans / total_scans * 100) if total_scans > 0 else 0
    
    # Average scan duration
    completed_with_duration = [s for s in scans if s.status == ScanStatus.COMPLETED and s.started_at and s.completed_at]
    if completed_with_duration:
        durations = [(s.completed_at - s.started_at).total_seconds() for s in completed_with_duration]
        avg_duration_seconds = sum(durations) / len(durations)
        avg_duration_minutes = avg_duration_seconds / 60
    else:
        avg_duration_minutes = 0
    
    # Findings metrics
    total_findings = len(findings)
    active_findings = len([f for f in findings if f.status == FindingStatus.ACTIVE.value])
    dismissed_findings = len([f for f in findings if f.status == FindingStatus.DISMISSED.value])
    false_positive_findings = len([f for f in findings if f.status == FindingStatus.FALSE_POSITIVE.value])
    
    # False positive rate
    fp_rate = (false_positive_findings / total_findings * 100) if total_findings > 0 else 0
    
    # Confidence distribution
    confirmed_count = len([f for f in findings if f.confidence == FindingConfidence.CONFIRMED and f.status == FindingStatus.ACTIVE.value])
    firm_count = len([f for f in findings if f.confidence == FindingConfidence.FIRM and f.status == FindingStatus.ACTIVE.value])
    tentative_count = len([f for f in findings if f.confidence == FindingConfidence.TENTATIVE and f.status == FindingStatus.ACTIVE.value])
    
    # Evidence completeness
    findings_with_evidence = len([f for f in findings if f.evidence and len(f.evidence) > 0])
    evidence_completeness = (findings_with_evidence / total_findings * 100) if total_findings > 0 else 0
    
    return {
        "scan_metrics": {
            "total_scans": total_scans,
            "completed_scans": completed_scans,
            "failed_scans": failed_scans,
            "reliability_score": round(reliability_score, 2),
            "average_duration_minutes": round(avg_duration_minutes, 2)
        },
        "finding_metrics": {
            "total_findings": total_findings,
            "active_findings": active_findings,
            "dismissed_findings": dismissed_findings,
            "false_positive_findings": false_positive_findings,
            "false_positive_rate": round(fp_rate, 2),
            "evidence_completeness_ratio": round(evidence_completeness, 2)
        },
        "confidence_distribution": {
            "confirmed": confirmed_count,
            "firm": firm_count,
            "tentative": tentative_count
        },
        "enterprise_readiness": {
            "scan_reliability": "high" if reliability_score >= 95 else "medium" if reliability_score >= 80 else "low",
            "false_positive_rate": "low" if fp_rate < 10 else "medium" if fp_rate < 25 else "high",
            "evidence_completeness": "high" if evidence_completeness >= 95 else "medium" if evidence_completeness >= 80 else "low"
        }
    }


@router.get("/workspace/{workspace_id}/metrics/anonymized")
async def get_anonymized_metrics(
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """
    Get anonymized aggregate metrics suitable for investor decks.
    No sensitive information included.
    """
    metrics = await get_workspace_metrics(workspace_id, workspace, db)
    
    # Return only aggregate numbers, no sensitive details
    return {
        "total_scans": metrics["scan_metrics"]["total_scans"],
        "scan_reliability_score": metrics["scan_metrics"]["reliability_score"],
        "average_scan_duration_minutes": metrics["scan_metrics"]["average_duration_minutes"],
        "total_findings": metrics["finding_metrics"]["total_findings"],
        "false_positive_rate": metrics["finding_metrics"]["false_positive_rate"],
        "evidence_completeness": metrics["finding_metrics"]["evidence_completeness_ratio"],
        "confidence_distribution": metrics["confidence_distribution"]
    }

