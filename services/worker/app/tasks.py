"""
Celery tasks for scan execution.
"""
import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from celery import Task
from app.celery_app import celery_app
from app.database import SessionLocal
# Import models directly from database
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, Column, Integer, String, Text, JSON, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import enum

Base = declarative_base()


class ScanStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Scan(Base):
    __tablename__ = "scans"
    id = Column(Integer, primary_key=True)
    workspace_id = Column(Integer)  # ForeignKey removed for worker - not needed
    target_url = Column(String)
    canonical_target = Column(String)
    status = Column(String)  # Changed from SQLEnum to String to match API changes
    modules = Column(JSON)
    config = Column(JSON)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    created_by = Column(Integer)  # ForeignKey removed for worker - not needed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Commercial readiness fields
    scan_intent = Column(String)
    target_environment = Column(String)
    asset_criticality = Column(String)


class Finding(Base):
    __tablename__ = "findings"
    id = Column(Integer, primary_key=True)
    scan_id = Column(Integer)  # ForeignKey removed for worker - not needed
    title = Column(String)
    severity = Column(String)
    confidence = Column(String)
    confidence_score = Column(Integer)  # Added for commercial readiness
    description = Column(Text)
    impact = Column(Text)
    remediation = Column(Text)
    references = Column(JSON)
    affected_url = Column(String)
    module_name = Column(String)
    evidence = Column(JSON)
    artifact_path = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # False positive control fields
    status = Column(String, default="active")
    analyst_notes = Column(Text)
    dismissed_at = Column(DateTime(timezone=True))
    dismissed_by = Column(Integer)
    dismissal_reason = Column(String)
    dismissal_notes = Column(Text)
    # Compliance mapping
    owasp_top10_category = Column(String)
    owasp_asvs_category = Column(String)
from app.scanners.http_tls import HTTPTLSScanner
from app.scanners.content_discovery import ContentDiscoveryScanner
from app.scanners.misconfig import MisconfigScanner


# Artifacts directory
ARTIFACTS_DIR = Path("/app/artifacts")
ARTIFACTS_DIR.mkdir(exist_ok=True)


# Module mapping
SCANNER_MODULES = {
    "http_tls": HTTPTLSScanner,
    "content_discovery": ContentDiscoveryScanner,
    "misconfig": MisconfigScanner,
}


class ScanTask(Task):
    """Custom task class for scan execution."""
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Handle task failure."""
        scan_id = args[0] if args else None
        if scan_id:
            db = SessionLocal()
            try:
                scan = db.query(Scan).filter(Scan.id == scan_id).first()
                if scan:
                    scan.status = "failed"
                    scan.error_message = str(exc)
                    db.commit()
            finally:
                db.close()


@celery_app.task(bind=True, base=ScanTask)
def execute_scan_task(self, scan_id: int):
    """Execute a scan with selected modules."""
    db = SessionLocal()
    
    try:
        # Get scan
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            return {"error": "Scan not found"}
        
        # Check if cancelled
        if scan.status == "cancelled":
            return {"status": "cancelled"}
        
        # Update status
        scan.status = "running"
        scan.started_at = datetime.utcnow()
        db.commit()
        
        # Run async scan
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            findings = loop.run_until_complete(_run_scan_modules(scan))
            
            # Save findings to database
            for finding_data in findings:
                # Get confidence score and OWASP mapping
                confidence_score = finding_data.get("confidence_score")
                confidence = finding_data.get("confidence", "tentative")
                owasp_top10 = finding_data.get("owasp_top10_category")
                owasp_asvs = finding_data.get("owasp_asvs_category")
                
                finding = Finding(
                    scan_id=scan.id,
                    title=finding_data["title"],
                    severity=finding_data["severity"],
                    confidence=confidence,
                    confidence_score=confidence_score,
                    description=finding_data["description"],
                    impact=finding_data.get("impact"),
                    remediation=finding_data.get("remediation"),
                    references=finding_data.get("references"),
                    affected_url=finding_data["affected_url"],
                    module_name=finding_data["module_name"],
                    evidence=finding_data["evidence"],
                    artifact_path=finding_data.get("artifact_path"),
                    status="active",  # Default status
                    owasp_top10_category=owasp_top10,
                    owasp_asvs_category=owasp_asvs
                )
                db.add(finding)
            
            # Update scan status
            scan.status = "completed"
            scan.completed_at = datetime.utcnow()
            db.commit()
            
            return {
                "status": "completed",
                "findings_count": len(findings)
            }
        
        except Exception as e:
            scan.status = "failed"
            scan.error_message = str(e)
            db.commit()
            raise
        
        finally:
            loop.close()
    
    finally:
        db.close()


async def _run_scan_modules(scan: Scan) -> list:
    """Run all enabled scan modules."""
    all_findings = []
    modules = scan.modules or []
    config = scan.config or {}
    
    # If no modules specified, run all
    if not modules:
        modules = list(SCANNER_MODULES.keys())
    
    for module_name in modules:
        if module_name not in SCANNER_MODULES:
            continue
        
        scanner_class = SCANNER_MODULES[module_name]
        
        try:
            async with scanner_class(scan.target_url, config) as scanner:
                findings = await scanner.scan()
                
                # Save artifacts for findings with evidence
                for finding in findings:
                    # Store artifact
                    artifact_path = _save_artifact(scan.id, finding)
                    if artifact_path:
                        finding["artifact_path"] = artifact_path
                
                all_findings.extend(findings)
        
        except Exception as e:
            # Log error but continue with other modules
            print(f"Error in module {module_name}: {e}")
            continue
    
    return all_findings


def _save_artifact(scan_id: int, finding: dict) -> str:
    """Save finding evidence as artifact file."""
    try:
        artifact_data = {
            "scan_id": scan_id,
            "finding_title": finding["title"],
            "evidence": finding["evidence"],
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Create filename
        filename = f"scan_{scan_id}_{finding['module_name']}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        filepath = ARTIFACTS_DIR / filename
        
        # Save JSON
        with open(filepath, 'w') as f:
            json.dump(artifact_data, f, indent=2)
        
        return str(filepath)
    
    except Exception:
        return None

