"""
Executive-grade report generation utilities.
"""
from typing import List, Dict, Any
from app.models import Finding, FindingSeverity, FindingConfidence, FindingStatus, Scan
from collections import defaultdict


def calculate_risk_score(findings: List[Finding], asset_criticality: str = "medium") -> Dict[str, Any]:
    """
    Calculate comprehensive risk score considering:
    - Finding severity
    - Confidence level
    - Asset criticality
    - Only confirmed findings for executive summary
    """
    # Criticality multipliers
    criticality_multipliers = {
        "low": 0.7,
        "medium": 1.0,
        "high": 1.3,
        "mission_critical": 1.6
    }
    
    multiplier = criticality_multipliers.get(asset_criticality, 1.0)
    
    # Base severity scores
    severity_scores = {
        FindingSeverity.CRITICAL: 10,
        FindingSeverity.HIGH: 7,
        FindingSeverity.MEDIUM: 4,
        FindingSeverity.LOW: 2,
        FindingSeverity.INFO: 1
    }
    
    # Confidence multipliers
    confidence_multipliers = {
        FindingConfidence.CONFIRMED: 1.0,
        FindingConfidence.FIRM: 0.8,
        FindingConfidence.TENTATIVE: 0.5
    }
    
    # Calculate for all findings
    total_score = 0
    max_possible = 0
    
    # Calculate for confirmed findings only (executive summary)
    confirmed_score = 0
    confirmed_max = 0
    
    for finding in findings:
        if finding.status != FindingStatus.ACTIVE.value:
            continue  # Skip dismissed/false positive
        
        base_score = severity_scores.get(finding.severity, 0)
        conf_mult = confidence_multipliers.get(finding.confidence, 0.5)
        weighted_score = base_score * conf_mult * multiplier
        
        total_score += weighted_score
        max_possible += 10 * multiplier  # Max possible per finding
        
        # Confirmed findings only
        if finding.confidence == FindingConfidence.CONFIRMED:
            confirmed_score += weighted_score
            confirmed_max += 10 * multiplier
    
    # Calculate percentages
    overall_risk = min(100, int((total_score / max_possible) * 100)) if max_possible > 0 else 0
    executive_risk = min(100, int((confirmed_score / confirmed_max) * 100)) if confirmed_max > 0 else 0
    
    return {
        "overall_risk_score": overall_risk,
        "executive_risk_score": executive_risk,
        "asset_criticality": asset_criticality,
        "multiplier_applied": multiplier
    }


def group_findings_by_owasp(findings: List[Finding]) -> Dict[str, List[Finding]]:
    """Group findings by OWASP Top 10 category."""
    grouped = defaultdict(list)
    
    for finding in findings:
        if finding.status != FindingStatus.ACTIVE:
            continue
        
        category = finding.owasp_top10_category or "A05:2021-Security Misconfiguration"
        grouped[category].append(finding)
    
    return dict(grouped)


def generate_executive_summary(scan: Scan, findings: List[Finding]) -> Dict[str, Any]:
    """
    Generate executive summary with business-focused language.
    """
    # Filter to confirmed findings only
    confirmed_findings = [f for f in findings if f.confidence == FindingConfidence.CONFIRMED and f.status == FindingStatus.ACTIVE.value]
    
    # Calculate risk metrics
    risk_metrics = calculate_risk_score(findings, scan.asset_criticality.value if scan.asset_criticality else "medium")
    
    # Count by severity (confirmed only)
    by_severity = defaultdict(int)
    for finding in confirmed_findings:
        by_severity[finding.severity.value] += 1
    
    # Group by OWASP Top 10
    owasp_groups = group_findings_by_owasp(confirmed_findings)
    
    # Business impact summary
    business_impact = []
    if by_severity.get("critical", 0) > 0:
        business_impact.append(f"{by_severity['critical']} critical vulnerabilities that could lead to complete system compromise")
    if by_severity.get("high", 0) > 0:
        business_impact.append(f"{by_severity['high']} high-severity issues that could result in data breach")
    if by_severity.get("medium", 0) > 0:
        business_impact.append(f"{by_severity['medium']} medium-severity findings that may expose sensitive information")
    
    return {
        "risk_score": risk_metrics["executive_risk_score"],
        "overall_risk_score": risk_metrics["overall_risk_score"],
        "total_findings": len(findings),
        "confirmed_findings": len(confirmed_findings),
        "tentative_findings": len([f for f in findings if f.confidence == FindingConfidence.TENTATIVE and f.status == FindingStatus.ACTIVE.value]),
        "by_severity": dict(by_severity),
        "owasp_categories": {cat: len(fs) for cat, fs in owasp_groups.items()},
        "business_impact_summary": "; ".join(business_impact) if business_impact else "No confirmed critical vulnerabilities detected",
        "scan_intent": scan.scan_intent.value if scan.scan_intent else "internal_security_audit",
        "target_environment": scan.target_environment.value if scan.target_environment else "production",
        "asset_criticality": scan.asset_criticality.value if scan.asset_criticality else "medium"
    }

