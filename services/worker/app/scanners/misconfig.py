"""
Web Misconfiguration Heuristics - Safe detection of common misconfigurations.
"""
import httpx
from typing import List, Dict, Any
from urllib.parse import urlencode, parse_qs
from app.scanners.base import ScannerBase
from app.models import FindingSeverity, FindingConfidence
from app.utils.confidence import calculate_confidence_score, map_to_owasp_top10, map_to_owasp_asvs
import re


class MisconfigScanner(ScannerBase):
    """Detects web misconfigurations using safe heuristics."""
    
    async def scan(self) -> List[Dict[str, Any]]:
        """Perform misconfiguration analysis."""
        findings = []
        
        # Reflected input detection
        reflected = await self._check_reflected_input()
        findings.extend(reflected)
        
        # CORS misconfiguration
        cors = await self._check_cors()
        findings.extend(cors)
        
        # Directory listing
        directory = await self._check_directory_listing()
        findings.extend(directory)
        
        # Verbose errors
        errors = await self._check_verbose_errors()
        findings.extend(errors)
        
        # Version leakage
        versions = await self._check_version_leakage()
        findings.extend(versions)
        
        return findings
    
    async def _check_reflected_input(self) -> List[Dict]:
        """Check for reflected input (XSS potential)."""
        findings = []
        
        # Use harmless marker
        marker = "VULNSCOPE_TEST_12345"
        test_params = {
            "q": marker,
            "search": marker,
            "query": marker,
            "input": marker,
        }
        
        for param_name, param_value in test_params.items():
            if not self.check_limits():
                break
            
            # Test in query string
            test_url = f"{self.target_url}?{param_name}={param_value}"
            result = await self.safe_request("GET", test_url)
            
            if result:
                response, evidence = result
                body = response.text if hasattr(response, 'text') else ""
                
                # Check if marker is reflected
                if marker in body:
                    # Check if it's HTML-encoded (safe) or raw (unsafe)
                    if f"<{marker}" in body or f"{marker}>" in body or f'"{marker}' in body:
                        confidence_score, confidence_level = calculate_confidence_score(evidence)
                        findings.append({
                            "title": f"Reflected Input Detected in Parameter: {param_name}",
                            "severity": FindingSeverity.MEDIUM,
                            "confidence": confidence_level,
                            "confidence_score": confidence_score,
                            "description": f"User input in parameter '{param_name}' is reflected in response without proper encoding.",
                            "impact": "May be vulnerable to Cross-Site Scripting (XSS) if not properly sanitized.",
                            "remediation": "Ensure all user input is properly HTML-encoded before rendering.",
                            "affected_url": test_url,
                            "module_name": "MisconfigScanner",
                            "evidence": evidence,
                            "owasp_top10_category": map_to_owasp_top10("Reflected Input Detected", f"User input in parameter '{param_name}' is reflected", "MisconfigScanner"),
                            "owasp_asvs_category": map_to_owasp_asvs("Reflected Input Detected", f"User input in parameter '{param_name}' is reflected")
                        })
        
        return findings
    
    async def _check_cors(self) -> List[Dict]:
        """Check for CORS misconfiguration."""
        findings = []
        
        # Test CORS with origin header
        test_origin = "https://evil.com"
        headers = {"Origin": test_origin}
        
        result = await self.safe_request("GET", self.target_url, headers=headers)
        if result:
            response, evidence = result
            cors_header = response.headers.get("Access-Control-Allow-Origin", "")
            
            if cors_header == "*":
                confidence_score, confidence_level = calculate_confidence_score(evidence)
                findings.append({
                    "title": "CORS Misconfiguration: Wildcard Origin Allowed",
                    "severity": FindingSeverity.HIGH,
                    "confidence": confidence_level,
                    "confidence_score": confidence_score,
                    "description": "Access-Control-Allow-Origin header is set to '*' allowing any origin.",
                    "impact": "Any website can make requests to this API, enabling CSRF attacks.",
                    "remediation": "Restrict CORS to specific trusted origins.",
                    "affected_url": self.target_url,
                    "module_name": "MisconfigScanner",
                    "evidence": evidence,
                    "owasp_top10_category": map_to_owasp_top10("CORS Misconfiguration", "CORS header allows any origin", "MisconfigScanner"),
                    "owasp_asvs_category": map_to_owasp_asvs("CORS Misconfiguration", "CORS header allows any origin")
                })
            elif test_origin in cors_header:
                confidence_score, confidence_level = calculate_confidence_score(evidence)
                findings.append({
                    "title": "CORS Misconfiguration: Origin Reflection",
                    "severity": FindingSeverity.HIGH,
                    "confidence": confidence_level,
                    "confidence_score": confidence_score,
                    "description": "CORS header reflects the Origin header value without validation.",
                    "impact": "May allow unauthorized origins if validation is insufficient.",
                    "remediation": "Validate and whitelist specific trusted origins only.",
                    "affected_url": self.target_url,
                    "module_name": "MisconfigScanner",
                    "evidence": evidence,
                    "owasp_top10_category": map_to_owasp_top10("CORS Misconfiguration", "CORS header reflects origin", "MisconfigScanner"),
                    "owasp_asvs_category": map_to_owasp_asvs("CORS Misconfiguration", "CORS header reflects origin")
                })
        
        return findings
    
    async def _check_directory_listing(self) -> List[Dict]:
        """Check for directory listing."""
        findings = []
        
        # Test common directory paths
        test_paths = ["/images/", "/files/", "/assets/", "/static/", "/public/"]
        
        for path in test_paths:
            if not self.check_limits():
                break
            
            from urllib.parse import urljoin
            url = urljoin(self.target_url, path)
            result = await self.safe_request("GET", str(url))
            
            if result:
                response, evidence = result
                if response.status_code == 200:
                    body = response.text if hasattr(response, 'text') else ""
                    
                    # Heuristic: directory listing often contains these patterns
                    directory_indicators = [
                        "Index of",
                        "Directory listing",
                        "<title>Index of",
                        "Parent Directory",
                    ]
                    
                    if any(indicator in body for indicator in directory_indicators):
                        confidence_score, confidence_level = calculate_confidence_score(evidence)
                        findings.append({
                            "title": f"Directory Listing Enabled: {path}",
                            "severity": FindingSeverity.MEDIUM,
                            "confidence": confidence_level,
                            "confidence_score": confidence_score,
                            "description": f"Directory listing appears to be enabled at {path}.",
                            "impact": "Directory listing exposes file structure and may reveal sensitive files.",
                            "remediation": "Disable directory listing in web server configuration.",
                            "affected_url": str(url),
                            "module_name": "MisconfigScanner",
                            "evidence": evidence,
                            "owasp_top10_category": map_to_owasp_top10("Directory Listing Enabled", f"Directory listing at {path}", "MisconfigScanner"),
                            "owasp_asvs_category": map_to_owasp_asvs("Directory Listing Enabled", f"Directory listing at {path}")
                        })
        
        return findings
    
    async def _check_verbose_errors(self) -> List[Dict]:
        """Check for verbose error messages."""
        findings = []
        
        # Trigger 404 with unusual path
        test_path = "/VULNSCOPE_NONEXISTENT_12345"
        from urllib.parse import urljoin
        url = urljoin(self.target_url, test_path)
        result = await self.safe_request("GET", str(url))
        
        if result:
            response, evidence = result
            if response.status_code == 404:
                body = response.text if hasattr(response, 'text') else ""
                
                # Check for verbose error patterns
                verbose_patterns = [
                    r"FileNotFoundException",
                    r"SQLException",
                    r"Traceback",
                    r"at \w+\.\w+\(.*\)",
                    r"line \d+",
                    r"stack trace",
                ]
                
                for pattern in verbose_patterns:
                    if re.search(pattern, body, re.IGNORECASE):
                        confidence_score, confidence_level = calculate_confidence_score(evidence)
                        findings.append({
                            "title": "Verbose Error Messages Detected",
                            "severity": FindingSeverity.LOW,
                            "confidence": confidence_level,
                            "confidence_score": confidence_score,
                            "description": "Error responses contain verbose information (stack traces, file paths, etc.).",
                            "impact": "Verbose errors may reveal internal structure, file paths, or technology stack.",
                            "remediation": "Configure custom error pages and disable detailed error messages in production.",
                            "affected_url": str(url),
                            "module_name": "MisconfigScanner",
                            "evidence": evidence,
                            "owasp_top10_category": map_to_owasp_top10("Verbose Error Messages", "Error responses contain verbose information", "MisconfigScanner"),
                            "owasp_asvs_category": map_to_owasp_asvs("Verbose Error Messages", "Error responses contain verbose information")
                        })
                        break
        
        return findings
    
    async def _check_version_leakage(self) -> List[Dict]:
        """Check for version information leakage."""
        findings = []
        
        result = await self.safe_request("GET", self.target_url)
        if result:
            response, evidence = result
            headers = dict(response.headers)
            
            # Check Server header
            server = headers.get("Server", "")
            if server and any(char.isdigit() for char in server):
                # Contains version numbers
                confidence_score, confidence_level = calculate_confidence_score(evidence)
                findings.append({
                    "title": "Version Information in Server Header",
                    "severity": FindingSeverity.INFO,
                    "confidence": confidence_level,
                    "confidence_score": confidence_score,
                    "description": f"Server header contains version information: {server}",
                    "impact": "Version information may help attackers identify known vulnerabilities.",
                    "remediation": "Remove or obfuscate version information from Server header.",
                    "affected_url": self.target_url,
                    "module_name": "MisconfigScanner",
                    "evidence": evidence,
                    "owasp_top10_category": map_to_owasp_top10("Version Information Leakage", f"Server header: {server}", "MisconfigScanner"),
                    "owasp_asvs_category": map_to_owasp_asvs("Version Information Leakage", f"Server header: {server}")
                })
            
            # Check X-Powered-By header
            if "X-Powered-By" in headers:
                confidence_score, confidence_level = calculate_confidence_score(evidence)
                findings.append({
                    "title": "X-Powered-By Header Exposes Technology",
                    "severity": FindingSeverity.INFO,
                    "confidence": confidence_level,
                    "confidence_score": confidence_score,
                    "description": f"X-Powered-By header exposes technology stack: {headers['X-Powered-By']}",
                    "impact": "Technology disclosure may help attackers target specific vulnerabilities.",
                    "remediation": "Remove X-Powered-By header from responses.",
                    "affected_url": self.target_url,
                    "module_name": "MisconfigScanner",
                    "evidence": evidence,
                    "owasp_top10_category": map_to_owasp_top10("Technology Disclosure", f"X-Powered-By: {headers['X-Powered-By']}", "MisconfigScanner"),
                    "owasp_asvs_category": map_to_owasp_asvs("Technology Disclosure", f"X-Powered-By: {headers['X-Powered-By']}")
                })
        
        return findings

