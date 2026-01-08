"""
Content Discovery Scanner - Safe path enumeration.
"""
import httpx
from typing import List, Dict, Any
from app.scanners.base import ScannerBase
from app.models import FindingSeverity, FindingConfidence
from app.utils.confidence import calculate_confidence_score, map_to_owasp_top10, map_to_owasp_asvs


# Curated path list (max 200 paths)
COMMON_PATHS = [
    # Admin panels
    "/admin", "/administrator", "/wp-admin", "/admin/login",
    "/admin/dashboard", "/admin/panel",
    
    # Login endpoints
    "/login", "/signin", "/auth/login", "/user/login",
    "/account/login", "/portal/login",
    
    # API endpoints
    "/api", "/api/v1", "/api/v2", "/rest/api", "/graphql",
    "/api/docs", "/api/swagger", "/swagger.json", "/swagger.yaml",
    
    # Upload endpoints
    "/upload", "/uploads", "/file/upload", "/upload.php",
    
    # Configuration files
    "/.env", "/config.json", "/config.php", "/.git/config",
    "/web.config", "/.htaccess",
    
    # Backup files
    "/backup", "/backups", "/backup.sql", "/backup.tar.gz",
    
    # Common directories
    "/assets", "/static", "/public", "/files", "/documents",
    "/images", "/img", "/css", "/js",
    
    # Documentation
    "/docs", "/documentation", "/readme", "/README.md",
    
    # Test/Dev endpoints
    "/test", "/dev", "/staging", "/demo",
    
    # Other common paths
    "/.git", "/.svn", "/.DS_Store", "/phpinfo.php",
    "/server-status", "/server-info",
]


class ContentDiscoveryScanner(ScannerBase):
    """Safely discovers accessible paths and endpoints."""
    
    async def scan(self) -> List[Dict[str, Any]]:
        """Perform content discovery."""
        findings = []
        
        # Limit to 200 paths max
        paths_to_check = COMMON_PATHS[:200]
        
        for path in paths_to_check:
            if not self.check_limits():
                break
            
            from urllib.parse import urljoin
            url = urljoin(self.target_url, path)
            result = await self.safe_request("GET", str(url))
            
            if result:
                response, evidence = result
                
                # Only report interesting responses
                if response.status_code == 200:
                    # Determine category
                    category = self._categorize_path(path)
                    severity = FindingSeverity.INFO
                    
                    if category in ["admin", "api", "config"]:
                        severity = FindingSeverity.LOW
                    
                    # Calculate confidence
                    confidence_score, confidence_level = calculate_confidence_score(evidence)
                    
                    findings.append({
                        "title": f"Accessible Path Discovered: {path}",
                        "severity": severity,
                        "confidence": confidence_level,
                        "confidence_score": confidence_score,
                        "description": f"Path {path} is accessible and returns status {response.status_code}.",
                        "impact": f"Exposed {category} endpoint may reveal information or functionality.",
                        "remediation": "Review if this endpoint should be publicly accessible.",
                        "affected_url": str(url),
                        "module_name": "ContentDiscoveryScanner",
                        "evidence": evidence,
                        "owasp_top10_category": map_to_owasp_top10(f"Accessible Path Discovered: {path}", f"Path {path} is accessible", "ContentDiscoveryScanner"),
                        "owasp_asvs_category": map_to_owasp_asvs(f"Accessible Path Discovered: {path}", f"Path {path} is accessible")
                    })
                elif response.status_code == 403:
                    # Forbidden - endpoint exists but protected
                    findings.append({
                        "title": f"Protected Endpoint Detected: {path}",
                        "severity": FindingSeverity.INFO,
                        "confidence": FindingConfidence.FIRM,
                        "description": f"Path {path} exists but returns 403 Forbidden.",
                        "impact": "Endpoint exists but access is restricted.",
                        "remediation": "Verify access controls are properly configured.",
                        "affected_url": str(url),
                        "module_name": "ContentDiscoveryScanner",
                        "evidence": evidence
                    })
        
        return findings
    
    def _categorize_path(self, path: str) -> str:
        """Categorize discovered path."""
        path_lower = path.lower()
        
        if "admin" in path_lower:
            return "admin"
        elif "api" in path_lower or "graphql" in path_lower:
            return "api"
        elif "login" in path_lower or "auth" in path_lower:
            return "auth"
        elif "upload" in path_lower or "file" in path_lower:
            return "upload"
        elif "config" in path_lower or ".env" in path_lower:
            return "config"
        elif "backup" in path_lower:
            return "backup"
        else:
            return "other"

