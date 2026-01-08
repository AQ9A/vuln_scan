from fastapi import APIRouter, Depends, HTTPException, status, Response
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Scan, Finding, FindingSeverity, FindingConfidence, FindingStatus, Workspace
from app.schemas import ReportRequest
from app.dependencies import require_workspace_role
from app.models import UserRole
from app.utils.reporting import generate_executive_summary, group_findings_by_owasp, calculate_risk_score
from datetime import datetime
import json

router = APIRouter()


@router.get("/{scan_id}/html")
async def generate_html_report(
    scan_id: int,
    workspace_id: int,
    workspace: Workspace = Depends(require_workspace_role(UserRole.VIEWER)),
    db: Session = Depends(get_db)
):
    """Generate HTML report for scan."""
    scan = db.query(Scan).filter(
        Scan.id == scan_id,
        Scan.workspace_id == workspace_id
    ).first()
    
    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )
    
    # Get only active findings (exclude dismissed/false positive)
    findings = db.query(Finding).filter(
        Finding.scan_id == scan_id,
        Finding.status == FindingStatus.ACTIVE.value
    ).order_by(
        Finding.severity.desc(),
        Finding.created_at.desc()
    ).all()
    
    # Generate executive summary
    exec_summary = generate_executive_summary(scan, findings)
    
    # Calculate risk score
    risk_metrics = calculate_risk_score(findings, scan.asset_criticality.value if scan.asset_criticality else "medium")
    risk_score = risk_metrics["executive_risk_score"]
    
    # Group findings by severity
    findings_by_severity = {}
    for severity in FindingSeverity:
        findings_by_severity[severity.value] = [
            f for f in findings if f.severity == severity
        ]
    
    # Group by OWASP Top 10
    owasp_groups = group_findings_by_owasp(findings)
    
    # Filter to confirmed findings for executive summary
    confirmed_findings = [f for f in findings if f.confidence == FindingConfidence.CONFIRMED]
    
    # Generate HTML
    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VulnScope Report - {scan.target_url}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: #0a0a0a;
            color: #e0e0e0;
            line-height: 1.6;
            padding: 2rem;
        }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 12px;
            margin-bottom: 2rem;
        }}
        .header h1 {{ color: white; margin-bottom: 0.5rem; }}
        .header p {{ color: rgba(255,255,255,0.9); }}
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }}
        .stat-card {{
            background: #1a1a1a;
            padding: 1.5rem;
            border-radius: 8px;
            border: 1px solid #2a2a2a;
        }}
        .stat-card h3 {{ color: #888; font-size: 0.9rem; margin-bottom: 0.5rem; }}
        .stat-card .value {{ font-size: 2rem; font-weight: bold; }}
        .risk-score {{
            font-size: 3rem;
            color: {'#ef4444' if risk_score >= 70 else '#f59e0b' if risk_score >= 40 else '#10b981'};
        }}
        .findings-section {{ margin-top: 2rem; }}
        .severity-group {{ margin-bottom: 2rem; }}
        .severity-header {{
            padding: 1rem;
            border-radius: 8px;
            margin-bottom: 1rem;
            font-weight: bold;
        }}
        .severity-critical {{ background: #7f1d1d; color: #fca5a5; }}
        .severity-high {{ background: #7c2d12; color: #fdba74; }}
        .severity-medium {{ background: #78350f; color: #fcd34d; }}
        .severity-low {{ background: #1e3a2f; color: #86efac; }}
        .severity-info {{ background: #1e293b; color: #cbd5e1; }}
        .finding-card {{
            background: #1a1a1a;
            border: 1px solid #2a2a2a;
            border-radius: 8px;
            padding: 1.5rem;
            margin-bottom: 1rem;
        }}
        .finding-title {{ font-size: 1.2rem; margin-bottom: 0.5rem; }}
        .finding-meta {{
            display: flex;
            gap: 1rem;
            color: #888;
            font-size: 0.9rem;
            margin-bottom: 1rem;
        }}
        .evidence {{
            background: #0a0a0a;
            padding: 1rem;
            border-radius: 4px;
            margin-top: 1rem;
            font-family: 'Courier New', monospace;
            font-size: 0.85rem;
            overflow-x: auto;
        }}
        .evidence pre {{ white-space: pre-wrap; word-wrap: break-word; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>VulnScope Security Report</h1>
            <p>Target: {scan.target_url}</p>
            <p>Scan Intent: {exec_summary['scan_intent'].replace('_', ' ').title()}</p>
            <p>Environment: {exec_summary['target_environment'].title()}</p>
            <p>Asset Criticality: {exec_summary['asset_criticality'].replace('_', ' ').title()}</p>
            <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}</p>
        </div>
        
        <!-- Executive Summary -->
        <div class="executive-summary" style="background: #1a1a1a; padding: 2rem; border-radius: 12px; margin-bottom: 2rem; border: 2px solid #667eea;">
            <h2 style="font-size: 1.8rem; margin-bottom: 1rem; color: #667eea;">Executive Summary</h2>
            <p style="font-size: 1.1rem; margin-bottom: 1.5rem; color: #e0e0e0;">{exec_summary['business_impact_summary']}</p>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-top: 1.5rem;">
                <div>
                    <div style="color: #888; font-size: 0.9rem;">Executive Risk Score</div>
                    <div style="font-size: 2.5rem; font-weight: bold; color: {'#ef4444' if risk_score >= 70 else '#f59e0b' if risk_score >= 40 else '#10b981'};">{risk_score}</div>
                </div>
                <div>
                    <div style="color: #888; font-size: 0.9rem;">Confirmed Findings</div>
                    <div style="font-size: 2.5rem; font-weight: bold;">{exec_summary['confirmed_findings']}</div>
                </div>
                <div>
                    <div style="color: #888; font-size: 0.9rem;">Tentative Findings</div>
                    <div style="font-size: 2.5rem; font-weight: bold; color: #888;">{exec_summary['tentative_findings']}</div>
                </div>
            </div>
        </div>
        
        <!-- OWASP Top 10 Compliance Mapping -->
        {f'''
        <div style="background: #1a1a1a; padding: 1.5rem; border-radius: 8px; margin-bottom: 2rem;">
            <h3 style="margin-bottom: 1rem;">OWASP Top 10 2021 Mapping</h3>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 0.5rem;">
        ''' + ''.join([f'''
                <div style="padding: 0.75rem; background: #0a0a0a; border-radius: 4px;">
                    <strong>{cat}</strong>: {count} findings
                </div>
        ''' for cat, count in exec_summary['owasp_categories'].items()]) + '''
            </div>
        </div>
        ''' if exec_summary['owasp_categories'] else ''}
        
        <div class="summary">
            <div class="stat-card">
                <h3>Risk Score</h3>
                <div class="value risk-score">{risk_score}</div>
            </div>
            <div class="stat-card">
                <h3>Total Findings</h3>
                <div class="value">{len(findings)}</div>
            </div>
            <div class="stat-card">
                <h3>Confirmed</h3>
                <div class="value">{exec_summary['confirmed_findings']}</div>
            </div>
            <div class="stat-card">
                <h3>Critical</h3>
                <div class="value">{len(findings_by_severity.get('critical', []))}</div>
            </div>
            <div class="stat-card">
                <h3>High</h3>
                <div class="value">{len(findings_by_severity.get('high', []))}</div>
            </div>
        </div>
        
        <div class="findings-section">
"""
    
    for severity in [FindingSeverity.CRITICAL, FindingSeverity.HIGH, FindingSeverity.MEDIUM, FindingSeverity.LOW, FindingSeverity.INFO]:
        severity_findings = findings_by_severity.get(severity.value, [])
        if not severity_findings:
            continue
        
        html += f"""
            <div class="severity-group">
                <div class="severity-header severity-{severity.value}">
                    {severity.value.upper()} ({len(severity_findings)})
                </div>
"""
        
        # Only show confirmed findings in executive summary section
        # (Technical section below shows all)
        confirmed_severity_findings = [f for f in severity_findings if f.confidence == FindingConfidence.CONFIRMED]
        
        for finding in confirmed_severity_findings:
            html += f"""
                <div class="finding-card">
                    <div class="finding-title">{finding.title}</div>
                    <div class="finding-meta">
                        <span>Module: {finding.module_name}</span>
                        <span>Confidence: {finding.confidence.value} ({finding.confidence_score or 'N/A'}/100)</span>
                        <span>URL: {finding.affected_url}</span>
                        {f'<span>OWASP: {finding.owasp_top10_category}</span>' if finding.owasp_top10_category else ''}
                    </div>
                    <p><strong>Description:</strong> {finding.description}</p>
                    {f'<p><strong>Impact:</strong> {finding.impact}</p>' if finding.impact else ''}
                    {f'<p><strong>Remediation:</strong> {finding.remediation}</p>' if finding.remediation else ''}
                    <div class="evidence">
                        <strong>Evidence:</strong>
                        <pre>{json.dumps(finding.evidence, indent=2)}</pre>
                    </div>
                </div>
"""
        
        html += "</div>"
    
    # Technical Section - All findings
    html += """
        <div style="margin-top: 3rem; padding-top: 2rem; border-top: 2px solid #2a2a2a;">
            <h2 style="font-size: 1.8rem; margin-bottom: 1rem;">Technical Findings (All Confidence Levels)</h2>
    """
    
    for severity in [FindingSeverity.CRITICAL, FindingSeverity.HIGH, FindingSeverity.MEDIUM, FindingSeverity.LOW, FindingSeverity.INFO]:
        severity_findings = findings_by_severity.get(severity.value, [])
        if not severity_findings:
            continue
        
        html += f"""
            <div class="severity-group">
                <div class="severity-header severity-{severity.value}">
                    {severity.value.upper()} ({len(severity_findings)})
                </div>
        """
        
        for finding in severity_findings:
            confidence_badge = f'<span style="padding: 0.25rem 0.5rem; border-radius: 4px; font-size: 0.8rem; background: {"#10b981" if finding.confidence == FindingConfidence.CONFIRMED else "#f59e0b" if finding.confidence == FindingConfidence.FIRM else "#888"}; color: white;">{finding.confidence.value.upper()}</span>'
            
            html += f"""
                <div class="finding-card">
                    <div class="finding-title">{finding.title} {confidence_badge}</div>
                    <div class="finding-meta">
                        <span>Module: {finding.module_name}</span>
                        <span>Confidence Score: {finding.confidence_score or 'N/A'}/100</span>
                        <span>URL: {finding.affected_url}</span>
                        {f'<span>OWASP Top 10: {finding.owasp_top10_category}</span>' if finding.owasp_top10_category else ''}
                        {f'<span>OWASP ASVS: {finding.owasp_asvs_category}</span>' if finding.owasp_asvs_category else ''}
                    </div>
                    <p><strong>Description:</strong> {finding.description}</p>
                    {f'<p><strong>Impact:</strong> {finding.impact}</p>' if finding.impact else ''}
                    {f'<p><strong>Remediation:</strong> {finding.remediation}</p>' if finding.remediation else ''}
                    <div class="evidence">
                        <strong>Evidence:</strong>
                        <pre>{json.dumps(finding.evidence, indent=2)}</pre>
                    </div>
                </div>
            """
        
        html += "</div>"
    
    html += """
        </div>
    </div>
</body>
</html>
"""
    
    return Response(content=html, media_type="text/html")

