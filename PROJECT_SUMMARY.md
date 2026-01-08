# VulnScope - Project Summary

## Overview

VulnScope is a production-grade vulnerability scanning platform built from scratch with real, evidence-based findings. The platform enforces authorized use only and includes comprehensive security hardening.

## Architecture

### Tech Stack
- **Frontend**: Next.js 14 (App Router), TypeScript, TailwindCSS, Framer Motion, TanStack Query
- **Backend**: FastAPI, SQLAlchemy 2.0, Alembic, Pydantic
- **Jobs**: Celery + Redis
- **Database**: PostgreSQL
- **Infrastructure**: Docker, docker-compose

### Project Structure
```
.
├── apps/
│   └── web/              # Next.js frontend
├── services/
│   ├── api/              # FastAPI backend
│   └── worker/           # Celery worker with scanners
├── infra/                # Docker configs, DB init
└── docker-compose.yml
```

## Key Features

### 1. Real Vulnerability Scanning
- **No Mock Data**: Every finding includes verifiable evidence
- **Evidence-Based**: Raw request/response metadata, timing, artifacts
- **Multiple Modules**:
  - HTTP & TLS Analyzer (security headers, TLS config, certificates)
  - Content Discovery (safe path enumeration)
  - Web Misconfiguration Heuristics (CORS, reflected input, directory listing)

### 2. Security Hardening
- **SSRF Protection**: Blocks private IPs, loopback, metadata endpoints
- **DNS Rebinding Protection**: Resolves and pins IPs before connection
- **Rate Limiting**: Per-scan and global request budgets
- **WAF Detection**: Identifies blocking behavior, applies backoff
- **Secret Redaction**: Automatically redacts sensitive headers/cookies
- **URL Normalization**: Deduplicates targets, prevents abuse

### 3. Workspace-Based Authorization
- **Scope Rules**: Domain patterns (wildcards) and CIDR blocks
- **Private IP Control**: Explicit whitelist required for private IPs
- **RBAC**: Owner/Admin/Viewer roles per workspace
- **Validation**: All targets validated against scope before scanning

### 4. Premium UI/UX
- **Dark Mode First**: Modern glassmorphism design
- **Real-Time Progress**: Live scan status updates
- **Professional Reports**: HTML export with executive summaries
- **Responsive Design**: Works on all devices

## Security Features

### SSRF Protection
- Blocks RFC 1918, loopback, link-local, metadata IPs
- DNS rebinding protection (resolve → pin → re-check)
- Private IPs only allowed if explicitly whitelisted

### Safe Scanning
- Read-only operations (no data modification)
- No destructive payloads
- No brute force
- Heuristic validation with safe markers
- Respects rate limits and WAF behavior

### Evidence Requirements
Every finding must include:
- Raw request metadata (method, URL, headers - redacted)
- Raw response metadata (status, headers - redacted)
- Response body snippet (max 5KB)
- Timing information
- Module name
- Timestamp
- Stored artifact reference

## Database Schema

- **Users**: Authentication and user management
- **Workspaces**: Multi-tenant isolation
- **WorkspaceMembers**: RBAC (Owner/Admin/Viewer)
- **Scopes**: Domain/CIDR whitelisting rules
- **Scans**: Scan execution tracking
- **Findings**: Evidence-based vulnerability findings

## API Endpoints

### Authentication
- `POST /api/auth/register` - User registration
- `POST /api/auth/login` - User login (JWT)
- `GET /api/auth/me` - Current user info

### Workspaces
- `POST /api/workspaces` - Create workspace
- `GET /api/workspaces` - List user workspaces
- `GET /api/workspaces/{id}` - Get workspace
- `POST /api/workspaces/{id}/scopes` - Add scope rule
- `GET /api/workspaces/{id}/scopes` - List scope rules

### Scans
- `POST /api/scans?workspace_id={id}` - Create and start scan
- `GET /api/scans?workspace_id={id}` - List scans
- `GET /api/scans/{id}?workspace_id={id}` - Get scan details
- `POST /api/scans/{id}/cancel?workspace_id={id}` - Cancel scan

### Findings
- `GET /api/findings?workspace_id={id}` - List findings (with filters)
- `GET /api/findings/{id}?workspace_id={id}` - Get finding details
- `GET /api/findings/stats/summary?workspace_id={id}` - Statistics

### Reports
- `GET /api/reports/{scan_id}/html?workspace_id={id}` - HTML report

## Scanning Modules

### HTTP & TLS Analyzer
- Security headers analysis (HSTS, CSP, X-Frame-Options, etc.)
- TLS protocol and cipher analysis
- Certificate expiry detection
- Special files discovery (robots.txt, security.txt, sitemap.xml)
- Redirect chain analysis

### Content Discovery
- Curated path list (max 200 paths)
- Identifies admin panels, login endpoints, APIs, uploads
- No brute forcing
- Respects rate limits

### Web Misconfiguration Heuristics
- Reflected input detection (safe marker)
- CORS misconfiguration detection
- Directory listing detection
- Verbose error detection
- Version leakage detection

## Deployment

### Quick Start
```bash
docker compose up --build
```

Access:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Default Credentials
- Email: `demo@vulnscope.com`
- Password: `demo123456`

## Compliance & Ethics

- **Authorized Use Only**: Users must confirm ownership/permission
- **Workspace Scoping**: All scans restricted to whitelisted domains/CIDRs
- **No Exploitation**: Detection and verification only
- **Safe Practices**: Read-only, heuristic validation
- **Evidence-Based**: No findings without verifiable evidence

## Future Enhancements

Potential additions (not implemented):
- Network awareness module (nmap integration)
- PDF report generation
- Webhook notifications
- API rate limiting per user
- Scan scheduling
- Custom scan modules
- Integration with issue trackers

## License

MIT License - See LICENSE file

## Documentation

- [README.md](./README.md) - Overview and quick start
- [SECURITY.md](./SECURITY.md) - Security policies
- [SETUP.md](./SETUP.md) - Detailed setup guide
- [OpenAPI Docs](http://localhost:8000/docs) - API documentation

## Notes

- All findings are real and evidence-based
- No mock or fake data anywhere
- Platform is production-ready but requires production hardening (secrets, SSL, etc.)
- Designed for authorized security testing only

