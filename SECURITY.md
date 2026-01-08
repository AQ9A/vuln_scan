# Security Policy

## Authorized Use Only

**VulnScope is designed exclusively for authorized security testing.**

### Legal Requirements

1. **Explicit Authorization Required**: Users must confirm they own or have written permission to test each target
2. **Workspace Scoping**: All scans are restricted to explicitly whitelisted domains/CIDRs
3. **No Unauthorized Scanning**: Scanning targets without authorization is:
   - Illegal in most jurisdictions
   - Unethical
   - Prohibited by this platform

### User Responsibilities

- Only scan targets you own or have explicit written permission to test
- Maintain accurate workspace scope definitions
- Report security issues responsibly
- Do not use this tool for malicious purposes

### Platform Protections

- **Scope Validation**: All scan targets are validated against workspace scope before execution
- **Private IP Blocking**: Private, loopback, and metadata IPs are blocked by default
- **DNS Rebinding Protection**: Prevents SSRF attacks via DNS rebinding
- **Rate Limiting**: Prevents abuse and respects target resources
- **WAF Detection**: Identifies blocking behavior and stops scanning

## Security Features

### SSRF Protection

The platform blocks access to:
- RFC 1918 private IPs (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16)
- Loopback addresses (127.0.0.0/8, ::1)
- Link-local addresses (169.254.0.0/16, fe80::/10)
- Cloud metadata endpoints
- Private IPs can only be scanned if explicitly whitelisted in workspace scope

### Safe Scanning Practices

- **No Exploitation**: Detection and verification only
- **No Destructive Payloads**: Read-only operations
- **No Data Modification**: No POST/PUT/DELETE operations that modify data
- **No Brute Force**: Respects rate limits and resources
- **Heuristic Validation**: Uses safe markers and patterns

### Evidence Requirements

Every finding must include:
- Raw request metadata (method, URL, headers - redacted)
- Raw response metadata (status, headers - redacted)
- Response body snippet (max 5KB)
- Timing information
- Stored artifact reference

No evidence = no finding.

## Reporting Security Issues

If you discover a security vulnerability in VulnScope itself, please report it responsibly:

1. Do not open a public issue
2. Contact the maintainers privately
3. Provide detailed information about the vulnerability
4. Allow time for remediation before disclosure

## Compliance

This tool is designed to help security professionals conduct authorized testing. Users are responsible for:

- Compliance with local laws and regulations
- Obtaining proper authorization
- Following responsible disclosure practices
- Respecting target systems and resources

## Disclaimer

VulnScope is provided "as is" without warranty. Users are solely responsible for ensuring their use complies with applicable laws and regulations. The developers assume no liability for misuse of this tool.
