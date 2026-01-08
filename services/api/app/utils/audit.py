"""
Audit Logging Utility - Logs all user actions for compliance and accountability.
"""
from sqlalchemy.orm import Session
from app.models import AuditLog, User
from typing import Optional, Dict, Any
from datetime import datetime


def log_action(
    db: Session,
    workspace_id: int,
    user_id: int,
    action: str,
    entity_type: str,
    entity_id: int,
    scan_id: Optional[int] = None,
    finding_id: Optional[int] = None,
    details: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None
):
    """
    Create an audit log entry.
    
    Args:
        db: Database session
        workspace_id: Workspace ID
        user_id: User ID performing the action
        action: Action name (e.g., "finding_dismissed", "scan_created")
        entity_type: Type of entity ("scan", "finding", "workspace")
        entity_id: ID of the entity
        scan_id: Optional scan ID
        finding_id: Optional finding ID
        details: Optional additional details (JSON)
        ip_address: Optional IP address
        user_agent: Optional user agent
    """
    audit_log = AuditLog(
        workspace_id=workspace_id,
        scan_id=scan_id,
        finding_id=finding_id,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
        ip_address=ip_address,
        user_agent=user_agent,
        created_at=datetime.utcnow()
    )
    db.add(audit_log)
    db.commit()
    return audit_log

