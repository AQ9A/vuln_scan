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

