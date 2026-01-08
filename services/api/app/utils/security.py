"""
Security utilities for SSRF protection, URL normalization, and safe scanning.
"""
import ipaddress
import re
from urllib.parse import urlparse, urlunparse, urljoin
import dns.resolver
from typing import Optional, Tuple, List
import ipaddress


# Private IP ranges to block
PRIVATE_IPV4_RANGES = [
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
    ipaddress.IPv4Network("127.0.0.0/8"),
    ipaddress.IPv4Network("169.254.0.0/16"),
]

PRIVATE_IPV6_RANGES = [
    ipaddress.IPv6Network("::1/128"),
    ipaddress.IPv6Network("fc00::/7"),
    ipaddress.IPv6Network("fe80::/10"),
]

# Cloud metadata endpoints
METADATA_ENDPOINTS = [
    "169.254.169.254",  # AWS, GCP, Azure
    "fd00:ec2::254",    # AWS IPv6
]


def is_private_ip(ip: str) -> bool:
    """Check if an IP address is private/local/metadata."""
    try:
        ip_obj = ipaddress.ip_address(ip)
        
        # Check IPv4 private ranges
        if isinstance(ip_obj, ipaddress.IPv4Address):
            for network in PRIVATE_IPV4_RANGES:
                if ip_obj in network:
                    return True
            if ip in METADATA_ENDPOINTS:
                return True
        
        # Check IPv6 private ranges
        elif isinstance(ip_obj, ipaddress.IPv6Address):
            for network in PRIVATE_IPV6_RANGES:
                if ip_obj in network:
                    return True
            if ip in METADATA_ENDPOINTS:
                return True
        
        return False
    except ValueError:
        return False


def resolve_hostname(hostname: str) -> Tuple[Optional[str], List[str]]:
    """
    Resolve hostname to IP addresses.
    Returns (primary_ip, all_ips)
    """
    try:
        answers = dns.resolver.resolve(hostname, 'A')
        ips = [str(rdata) for rdata in answers]
        return (ips[0] if ips else None, ips)
    except Exception:
        try:
            # Try AAAA (IPv6)
            answers = dns.resolver.resolve(hostname, 'AAAA')
            ips = [str(rdata) for rdata in answers]
            return (ips[0] if ips else None, ips)
        except Exception:
            return (None, [])


def normalize_url(url: str) -> str:
    """
    Normalize URL for deduplication:
    - Lowercase hostname
    - Remove default ports
    - Normalize scheme
    - Remove trailing slashes (except root)
    """
    try:
        parsed = urlparse(url)
        
        # Normalize scheme
        scheme = parsed.scheme.lower() or "http"
        if scheme not in ["http", "https"]:
            scheme = "http"
        
        # Normalize hostname
        hostname = parsed.hostname.lower() if parsed.hostname else ""
        
        # Remove default ports
        port = parsed.port
        if port:
            if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
                port = None
        
        # Normalize path (remove trailing slash except root)
        path = parsed.path.rstrip("/") or "/"
        
        # Reconstruct URL
        netloc = hostname
        if port:
            netloc = f"{hostname}:{port}"
        
        normalized = urlunparse((
            scheme,
            netloc,
            path,
            parsed.params,
            parsed.query,
            ""  # Remove fragment
        ))
        
        return normalized
    except Exception:
        return url.lower()


def validate_target_scope(
    target_url: str,
    allowed_domains: List[str],
    allowed_cidrs: List[str],
    allow_private_ips: bool = False
) -> Tuple[bool, Optional[str]]:
    """
    Validate that target URL is within workspace scope.
    Returns (is_valid, error_message)
    """
    try:
        parsed = urlparse(target_url)
        hostname = parsed.hostname
        
        if not hostname:
            return (False, "Invalid URL: no hostname")
        
        # Resolve hostname to IP
        primary_ip, all_ips = resolve_hostname(hostname)
        
        if not primary_ip:
            return (False, f"Could not resolve hostname: {hostname}")
        
        # Check for private IPs
        if is_private_ip(primary_ip):
            if not allow_private_ips:
                return (False, f"Private IP address blocked: {primary_ip}")
            # If private IPs are allowed, still need to check scope
        
        # Check domain patterns
        hostname_lower = hostname.lower()
        domain_match = False
        
        for pattern in allowed_domains:
            pattern_lower = pattern.lower()
            
            # Exact match
            if hostname_lower == pattern_lower:
                domain_match = True
                break
            
            # Wildcard match (e.g., *.example.com)
            if pattern_lower.startswith("*."):
                domain_suffix = pattern_lower[2:]
                if hostname_lower == domain_suffix or hostname_lower.endswith("." + domain_suffix):
                    domain_match = True
                    break
        
        # Check CIDR blocks
        cidr_match = False
        if allowed_cidrs:
            for cidr_str in allowed_cidrs:
                try:
                    cidr_network = ipaddress.ip_network(cidr_str, strict=False)
                    for ip_str in all_ips:
                        if ipaddress.ip_address(ip_str) in cidr_network:
                            cidr_match = True
                            break
                    if cidr_match:
                        break
                except ValueError:
                    continue
        
        if not (domain_match or cidr_match):
            return (False, f"Target {hostname} not in workspace scope")
        
        return (True, None)
    
    except Exception as e:
        return (False, f"Validation error: {str(e)}")


def redact_secrets(headers: dict) -> dict:
    """
    Redact sensitive headers and cookies.
    """
    redacted = {}
    sensitive_keys = [
        "authorization",
        "cookie",
        "x-api-key",
        "x-auth-token",
        "api-key",
        "access-token",
        "secret",
    ]
    
    for key, value in headers.items():
        key_lower = key.lower()
        if any(sensitive in key_lower for sensitive in sensitive_keys):
            redacted[key] = "[REDACTED]"
        else:
            redacted[key] = value
    
    return redacted


def detect_waf_block(response_status: int, response_headers: dict, response_body: str) -> bool:
    """
    Detect if response indicates WAF/rate-limit blocking.
    """
    # Check status codes
    if response_status in [403, 429]:
        return True
    
    # Check WAF headers
    waf_headers = [
        "cf-ray",  # Cloudflare
        "x-sucuri-id",
        "x-waf-event",
        "server",  # Some WAFs identify in Server header
    ]
    
    for header in waf_headers:
        if header.lower() in [k.lower() for k in response_headers.keys()]:
            return True
    
    # Check body signatures
    waf_signatures = [
        "cloudflare",
        "sucuri",
        "incapsula",
        "akamai",
        "rate limit",
        "access denied",
        "blocked",
    ]
    
    body_lower = (response_body or "").lower()[:1000]  # Check first 1KB
    if any(sig in body_lower for sig in waf_signatures):
        return True
    
    return False

