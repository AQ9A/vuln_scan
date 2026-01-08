"""
Confidence Engine - Calculates confidence scores for findings based on multiple signals.
"""
from typing import Dict, List, Any, Tuple
import hashlib
import statistics
from app.models import FindingConfidence


def calculate_confidence_score(evidence: Dict[str, Any], verification_attempts: List[Dict] = None) -> Tuple[int, FindingConfidence]:
    """
    Calculate confidence score (0-100) and confidence level based on evidence signals.
    
    Signals evaluated:
    - Number of successful verification attempts
    - Consistency of response across retries
    - Stability of response body hash
    - HTTP status consistency
    - Header consistency
    - Timing variance
    
    Returns: (confidence_score: int, confidence_level: FindingConfidence)
    """
    score = 0
    max_score = 100
    
    # Base score from evidence quality
    if not evidence:
        return (0, FindingConfidence.TENTATIVE)
    
    # Signal 1: Response status consistency (20 points)
    status = evidence.get("response_status")
    if status:
        if verification_attempts:
            statuses = [e.get("response_status") for e in verification_attempts if e.get("response_status")]
            if len(set(statuses)) == 1 and statuses[0] == status:
                score += 20  # Perfect consistency
            elif len(set(statuses)) <= 2:
                score += 10  # Mostly consistent
        else:
            score += 15  # Single observation
    
    # Signal 2: Response body stability (25 points)
    body_snippet = evidence.get("response_body_snippet", "")
    if body_snippet:
        body_hash = hashlib.md5(body_snippet.encode()).hexdigest()
        if verification_attempts:
            body_hashes = []
            for attempt in verification_attempts:
                attempt_body = attempt.get("response_body_snippet", "")
                if attempt_body:
                    body_hashes.append(hashlib.md5(attempt_body.encode()).hexdigest())
            
            if body_hashes:
                if len(set(body_hashes)) == 1:
                    score += 25  # Perfect stability
                elif len(set(body_hashes)) <= 2:
                    score += 15  # Mostly stable
                else:
                    score += 5  # Some variance
        else:
            score += 10  # Single observation
    
    # Signal 3: Header consistency (15 points)
    headers = evidence.get("response_headers", {})
    if headers:
        if verification_attempts:
            header_keys_sets = [set(e.get("response_headers", {}).keys()) for e in verification_attempts if e.get("response_headers")]
            if header_keys_sets:
                common_headers = set.intersection(*header_keys_sets) if header_keys_sets else set()
                if len(common_headers) >= len(headers) * 0.8:
                    score += 15  # High consistency
                elif len(common_headers) >= len(headers) * 0.5:
                    score += 8  # Moderate consistency
        else:
            score += 8  # Single observation
    
    # Signal 4: Timing consistency (10 points)
    timing = evidence.get("timing_ms")
    if timing and verification_attempts:
        timings = [e.get("timing_ms") for e in verification_attempts if e.get("timing_ms")]
        if timings:
            if len(timings) > 1:
                variance = statistics.stdev(timings) if len(timings) > 1 else 0
                mean_timing = statistics.mean(timings)
                if variance < mean_timing * 0.2:  # Low variance
                    score += 10
                elif variance < mean_timing * 0.5:
                    score += 5
    
    # Signal 5: Number of verification attempts (20 points)
    if verification_attempts:
        attempt_count = len(verification_attempts)
        if attempt_count >= 3:
            score += 20  # Multiple verifications
        elif attempt_count == 2:
            score += 12
        else:
            score += 6
    else:
        score += 5  # Single observation
    
    # Signal 6: Evidence completeness (10 points)
    required_fields = ["request_method", "request_url", "response_status", "response_headers"]
    completeness = sum(1 for field in required_fields if evidence.get(field)) / len(required_fields)
    score += int(10 * completeness)
    
    # Cap at 100
    score = min(score, 100)
    
    # Determine confidence level
    if score >= 80:
        confidence_level = FindingConfidence.CONFIRMED
    elif score >= 50:
        confidence_level = FindingConfidence.FIRM
    else:
        confidence_level = FindingConfidence.TENTATIVE
    
    return (score, confidence_level)


def map_to_owasp_top10(finding_title: str, description: str, module_name: str) -> str:
    """
    Map finding to OWASP Top 10 2021 category.
    Returns category code like "A01:2021-Broken Access Control"
    """
    title_lower = finding_title.lower()
    desc_lower = description.lower()
    
    # A01:2021 - Broken Access Control
    if any(term in title_lower or term in desc_lower for term in [
        "cors", "access control", "unauthorized", "permission", "authorization"
    ]):
        return "A01:2021-Broken Access Control"
    
    # A02:2021 - Cryptographic Failures
    if any(term in title_lower or term in desc_lower for term in [
        "tls", "ssl", "certificate", "encryption", "cipher", "https"
    ]):
        return "A02:2021-Cryptographic Failures"
    
    # A03:2021 - Injection
    if any(term in title_lower or term in desc_lower for term in [
        "injection", "xss", "sql", "reflected input"
    ]):
        return "A03:2021-Injection"
    
    # A04:2021 - Insecure Design
    if any(term in title_lower or term in desc_lower for term in [
        "misconfiguration", "design", "architecture"
    ]):
        return "A04:2021-Insecure Design"
    
    # A05:2021 - Security Misconfiguration
    if any(term in title_lower or term in desc_lower for term in [
        "misconfiguration", "configuration", "directory listing", "verbose error"
    ]):
        return "A05:2021-Security Misconfiguration"
    
    # A06:2021 - Vulnerable and Outdated Components
    if any(term in title_lower or term in desc_lower for term in [
        "version", "outdated", "component"
    ]):
        return "A06:2021-Vulnerable and Outdated Components"
    
    # A07:2021 - Identification and Authentication Failures
    if any(term in title_lower or term in desc_lower for term in [
        "authentication", "login", "session", "password"
    ]):
        return "A07:2021-Identification and Authentication Failures"
    
    # Default
    return "A05:2021-Security Misconfiguration"  # Most common catch-all


def map_to_owasp_asvs(finding_title: str, description: str) -> str:
    """
    Map finding to OWASP ASVS category.
    Returns category like "V4.1.1"
    """
    title_lower = finding_title.lower()
    desc_lower = description.lower()
    
    # V4 - Authentication
    if any(term in title_lower or term in desc_lower for term in ["authentication", "login", "auth"]):
        return "V4.1.1"
    
    # V5 - Session Management
    if any(term in title_lower or term in desc_lower for term in ["session", "cookie"]):
        return "V5.1.1"
    
    # V7 - Error Handling
    if any(term in title_lower or term in desc_lower for term in ["error", "verbose", "exception"]):
        return "V7.1.1"
    
    # V8 - Data Protection
    if any(term in title_lower or term in desc_lower for term in ["tls", "ssl", "encryption"]):
        return "V8.1.1"
    
    # V9 - Communications
    if any(term in title_lower or term in desc_lower for term in ["cors", "communication", "header"]):
        return "V9.1.1"
    
    # Default
    return "V1.1.1"  # Architecture

