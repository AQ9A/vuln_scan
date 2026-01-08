"""
Base scanner class with common utilities.
"""
import httpx
import time
import asyncio
from typing import Dict, Optional, Tuple
from datetime import datetime
from app.utils.security import redact_secrets, detect_waf_block, is_private_ip, resolve_hostname


class ScannerBase:
    """Base class for all scanners."""
    
    def __init__(self, target_url: str, config: dict = None):
        self.target_url = target_url
        self.config = config or {}
        self.max_requests = self.config.get("max_total_requests", 1000)
        self.max_runtime = self.config.get("max_runtime_seconds", 3600)
        self.rate_limit_delay = self.config.get("rate_limit_delay", 0.5)
        self.request_count = 0
        self.start_time = time.time()
        self.waf_detected = False
        
        # HTTP client with timeout
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=False,
            verify=True
        )
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    def check_limits(self) -> bool:
        """Check if scan limits are exceeded."""
        if self.request_count >= self.max_requests:
            return False
        if time.time() - self.start_time >= self.max_runtime:
            return False
        return True
    
    async def safe_request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> Optional[Tuple[httpx.Response, Dict]]:
        """
        Make a safe HTTP request with evidence collection.
        Returns (response, evidence_dict) or None if blocked/error.
        """
        if not self.check_limits():
            return None
        
        # DNS rebinding protection
        from urllib.parse import urlparse
        parsed = urlparse(url)
        hostname = parsed.hostname
        
        if hostname:
            primary_ip, _ = resolve_hostname(hostname)
            if primary_ip and is_private_ip(primary_ip):
                # Re-check before connection (DNS rebinding protection)
                current_ip, _ = resolve_hostname(hostname)
                if current_ip != primary_ip:
                    return None  # DNS rebinding detected
        
        start_time = time.time()
        self.request_count += 1
        
        try:
            response = await self.client.request(method, url, **kwargs)
            timing_ms = (time.time() - start_time) * 1000
            
            # Check for WAF blocking
            if detect_waf_block(
                response.status_code,
                dict(response.headers),
                response.text[:1000] if hasattr(response, 'text') else ""
            ):
                self.waf_detected = True
                # Apply exponential backoff
                await asyncio.sleep(min(2 ** self.request_count, 60))
            
            # Collect evidence
            evidence = {
                "request_method": method,
                "request_url": url,
                "request_headers": redact_secrets(dict(kwargs.get("headers", {}))),
                "response_status": response.status_code,
                "response_headers": redact_secrets(dict(response.headers)),
                "response_body_snippet": self._truncate_body(response.text if hasattr(response, 'text') else ""),
                "timing_ms": round(timing_ms, 2),
                "module_name": self.__class__.__name__,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Rate limiting
            await asyncio.sleep(self.rate_limit_delay)
            
            return (response, evidence)
        
        except Exception as e:
            # Network errors, timeouts, etc.
            return None
    
    def _truncate_body(self, body: str, max_bytes: int = 5000) -> Optional[str]:
        """Truncate response body to max_bytes."""
        if not body:
            return None
        if len(body.encode('utf-8')) <= max_bytes:
            return body
        # Truncate to max_bytes, preserving UTF-8
        encoded = body.encode('utf-8')[:max_bytes]
        return encoded.decode('utf-8', errors='ignore') + "... [truncated]"
    
    async def scan(self) -> list:
        """Override in subclasses. Returns list of findings."""
        raise NotImplementedError

