"""
HTTP & TLS Analyzer - Real security header, TLS, and configuration analysis.
"""
import ssl
import socket
import httpx
from typing import List, Dict, Any
from datetime import datetime
from app.scanners.base import ScannerBase
from app.models import FindingSeverity, FindingConfidence
from app.utils.confidence import calculate_confidence_score, map_to_owasp_top10, map_to_owasp_asvs


class HTTPTLSScanner(ScannerBase):
    """Scans HTTP/TLS configuration, security headers, and certificates."""
    
    async def scan(self) -> List[Dict[str, Any]]:
        """Perform HTTP/TLS analysis."""
        findings = []
        
        # Analyze main target
        result = await self.safe_request("GET", self.target_url)
        if not result:
            return findings
        
        response, evidence = result
        
        # Check security headers
        headers_findings = self._analyze_security_headers(response, evidence)
        findings.extend(headers_findings)
        
        # Analyze TLS
        tls_findings = await self._analyze_tls()
        findings.extend(tls_findings)
        
        # Check special files
        special_files = await self._check_special_files()
        findings.extend(special_files)
        
        # Analyze redirect chain
        redirect_findings = await self._analyze_redirects()
        findings.extend(redirect_findings)
        
        return findings
    
    def _analyze_security_headers(self, response: httpx.Response, evidence: Dict) -> List[Dict]:
        """Analyze security headers."""
        findings = []
        headers = dict(response.headers)
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        # Required security headers
        required_headers = {
            "strict-transport-security": {
                "name": "Strict-Transport-Security",
                "severity": FindingSeverity.HIGH,
                "description": "HSTS header missing. Allows protocol downgrade attacks."
            },
            "x-content-type-options": {
                "name": "X-Content-Type-Options",
                "severity": FindingSeverity.MEDIUM,
                "description": "X-Content-Type-Options header missing. May allow MIME type sniffing."
            },
            "x-frame-options": {
                "name": "X-Frame-Options",
                "severity": FindingSeverity.MEDIUM,
                "description": "X-Frame-Options header missing. May allow clickjacking attacks."
            },
            "content-security-policy": {
                "name": "Content-Security-Policy",
                "severity": FindingSeverity.MEDIUM,
                "description": "Content-Security-Policy header missing. Reduces XSS protection."
            }
        }
        
        for header_key, info in required_headers.items():
            if header_key not in headers_lower:
                # Calculate confidence
                confidence_score, confidence_level = calculate_confidence_score(evidence)
                
                finding = {
                    "title": f"Missing Security Header: {info['name']}",
                    "severity": info["severity"],
                    "confidence": confidence_level,
                    "confidence_score": confidence_score,
                    "description": info["description"],
                    "impact": "Security headers help prevent common web vulnerabilities.",
                    "remediation": f"Add {info['name']} header to all responses.",
                    "affected_url": self.target_url,
                    "module_name": "HTTPTLSScanner",
                    "evidence": evidence,
                    "owasp_top10_category": map_to_owasp_top10(f"Missing Security Header: {info['name']}", info["description"], "HTTPTLSScanner"),
                    "owasp_asvs_category": map_to_owasp_asvs(f"Missing Security Header: {info['name']}", info["description"])
                }
                findings.append(finding)
        
        # Check HSTS max-age
        if "strict-transport-security" in headers_lower:
            hsts_value = headers_lower["strict-transport-security"]
            if "max-age=0" in hsts_value.lower():
                findings.append({
                    "title": "HSTS Disabled via max-age=0",
                    "severity": FindingSeverity.MEDIUM,
                    "confidence": FindingConfidence.FIRM,
                    "description": "HSTS header is present but disabled with max-age=0.",
                    "impact": "HSTS protection is effectively disabled.",
                    "remediation": "Set max-age to at least 31536000 (1 year).",
                    "affected_url": self.target_url,
                    "module_name": "HTTPTLSScanner",
                    "evidence": evidence
                })
        
        return findings
    
    async def _analyze_tls(self) -> List[Dict]:
        """Analyze TLS configuration."""
        findings = []
        
        try:
            from urllib.parse import urlparse
            parsed = urlparse(self.target_url)
            hostname = parsed.hostname
            port = parsed.port or (443 if parsed.scheme == "https" else 80)
            
            if port == 80:
                return findings  # No TLS on HTTP
            
            # Get TLS certificate
            context = ssl.create_default_context()
            with socket.create_connection((hostname, port), timeout=5) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    cipher = ssock.cipher()
                    protocol = ssock.version()
                    
                    # Check certificate expiry
                    from email.utils import parsedate_to_datetime
                    not_after_str = cert['notAfter']
                    not_after = parsedate_to_datetime(not_after_str)
                    days_until_expiry = (not_after.replace(tzinfo=None) - datetime.utcnow()).days
                    
                    if days_until_expiry < 30:
                        severity = FindingSeverity.HIGH if days_until_expiry < 7 else FindingSeverity.MEDIUM
                        findings.append({
                            "title": f"TLS Certificate Expiring Soon ({days_until_expiry} days)",
                            "severity": severity,
                            "confidence": FindingConfidence.CONFIRMED,
                            "description": f"TLS certificate expires in {days_until_expiry} days.",
                            "impact": "Certificate expiry will cause service disruption.",
                            "remediation": "Renew TLS certificate before expiry.",
                            "affected_url": self.target_url,
                            "module_name": "HTTPTLSScanner",
                            "evidence": {
                                "protocol": protocol,
                                "cipher": cipher,
                                "certificate_cn": cert.get('subject', []),
                                "certificate_expiry": cert['notAfter'],
                                "days_until_expiry": days_until_expiry,
                                "timestamp": datetime.utcnow().isoformat()
                            }
                        })
                    
                    # Check TLS version
                    if protocol in ["TLSv1", "TLSv1.1"]:
                        findings.append({
                            "title": f"Deprecated TLS Version: {protocol}",
                            "severity": FindingSeverity.HIGH,
                            "confidence": FindingConfidence.CONFIRMED,
                            "description": f"Server uses deprecated TLS version {protocol}.",
                            "impact": "Deprecated TLS versions have known vulnerabilities.",
                            "remediation": "Upgrade to TLS 1.2 or higher.",
                            "affected_url": self.target_url,
                            "module_name": "HTTPTLSScanner",
                            "evidence": {
                                "protocol": protocol,
                                "cipher": cipher,
                                "timestamp": datetime.utcnow().isoformat()
                            }
                        })
        
        except Exception as e:
            # TLS analysis failed - not a finding, just skip
            pass
        
        return findings
    
    async def _check_special_files(self) -> List[Dict]:
        """Check for robots.txt, security.txt, sitemap.xml."""
        findings = []
        special_files = [
            ("/robots.txt", "robots.txt"),
            ("/.well-known/security.txt", "security.txt"),
            ("/sitemap.xml", "sitemap.xml"),
        ]
        
        for path, name in special_files:
            if not self.check_limits():
                break
            
            from urllib.parse import urljoin
            url = urljoin(self.target_url, path)
            result = await self.safe_request("GET", str(url))
            
            if result:
                response, evidence = result
                if response.status_code == 200:
                    # File exists - this is informational
                    findings.append({
                        "title": f"{name} is publicly accessible",
                        "severity": FindingSeverity.INFO,
                        "confidence": FindingConfidence.CONFIRMED,
                        "description": f"{name} file is accessible and may reveal information.",
                        "impact": "May expose directory structure or security contact info.",
                        "remediation": "Review {name} content for sensitive information.",
                        "affected_url": str(url),
                        "module_name": "HTTPTLSScanner",
                        "evidence": evidence
                    })
        
        return findings
    
    async def _analyze_redirects(self) -> List[Dict]:
        """Analyze redirect chain (max 5 redirects)."""
        findings = []
        redirect_chain = []
        current_url = self.target_url
        max_redirects = 5
        
        for _ in range(max_redirects):
            if not self.check_limits():
                break
            
            result = await self.safe_request("GET", current_url)
            if not result:
                break
            
            response, evidence = result
            
            if response.status_code in [301, 302, 303, 307, 308]:
                location = response.headers.get("Location")
                if location:
                    redirect_chain.append({
                        "from": current_url,
                        "to": location,
                        "status": response.status_code
                    })
                    # Resolve relative URLs
                    from urllib.parse import urljoin
                    current_url = urljoin(current_url, location)
                else:
                    break
            else:
                break
        
        if len(redirect_chain) > 3:
            findings.append({
                "title": "Long Redirect Chain Detected",
                "severity": FindingSeverity.LOW,
                "confidence": FindingConfidence.FIRM,
                "description": f"Redirect chain contains {len(redirect_chain)} redirects.",
                "impact": "Long redirect chains can impact performance and user experience.",
                "remediation": "Simplify redirect chain to reduce hops.",
                "affected_url": self.target_url,
                "module_name": "HTTPTLSScanner",
                "evidence": {
                    "redirect_chain": redirect_chain,
                    "chain_length": len(redirect_chain),
                    "timestamp": datetime.utcnow().isoformat()
                }
            })
        
        return findings

