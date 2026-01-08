# VulnScope

A production-grade vulnerability scanning platform with real, evidence-based findings. Built for authorized security testing only.

## ⚠️ Security Notice

**This tool is for authorized security testing only.** Users must confirm they own or have explicit permission to test targets. Unauthorized scanning is illegal and unethical.

See [SECURITY.md](./SECURITY.md) for detailed security policies.

## Features

- **Real Vulnerability Scanning**: No mock data - all findings include verifiable evidence
- **Evidence-Based Results**: Every finding includes raw request/response metadata and artifacts
- **Workspace-Based Scoping**: Strict domain/CIDR whitelisting per workspace
- **Security Hardening**: SSRF protection, rate limiting, WAF detection, secret redaction
- **Multiple Scan Modules**:
  - HTTP & TLS Analyzer
  - Content Discovery (Safe)
  - Web Misconfiguration Heuristics
  - Network Awareness (Optional)
- **Premium UI/UX**: Modern dark-mode interface with real-time progress
- **Professional Reporting**: HTML/PDF export with executive summaries

## Tech Stack

- **Frontend**: Next.js 14, TypeScript, TailwindCSS, shadcn/ui, Framer Motion
- **Backend**: FastAPI, SQLAlchemy 2.0, Alembic
- **Jobs**: Celery + Redis
- **Database**: PostgreSQL
- **Infrastructure**: Docker, docker-compose

## Verification

VulnScope includes an **exhaustive automated verification system** that tests every page, every button, every link, and every form validation automatically.

### Run Verification

**Linux/macOS:**
```bash
./verify.sh
```

**Windows:**
```powershell
.\verify.ps1
```

### What Gets Tested

The verification system includes:
- **UI Crawler**: Automatically discovers and tests all interactive elements
- **Route Coverage**: Tests all accessible routes (public, viewer, admin)
- **Action Coverage**: Clicks every button, link, and form element
- **Form Validation**: Tests all required fields and validation rules
- **RBAC Enforcement**: Verifies role-based access control
- **Console/Network Error Gates**: Fails on unexpected errors
- **Coverage Reports**: Generates detailed HTML and JSON reports

### Coverage Requirements

- **Routes**: 100% of accessible routes must load
- **Elements**: ≥95% of safe interactive elements tested
- **Forms**: 100% validation coverage
- **RBAC**: 100% role boundary enforcement

### Test Credentials

- **Admin**: `admin@vulnscope.test` / `Admin123456!`
- **Viewer**: `viewer@vulnscope.test` / `Viewer123456!`

See [VERIFICATION_SUMMARY.md](./VERIFICATION_SUMMARY.md) and [README_VERIFICATION.md](./README_VERIFICATION.md) for detailed documentation.

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Git

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd test
```

2. Start all services:
```bash
docker compose up --build
```

3. Access the application:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Default Credentials

After first startup, a demo workspace is created. Check the seed script for default credentials.

## Project Structure

```
.
├── apps/
│   └── web/              # Next.js frontend
├── services/
│   ├── api/              # FastAPI backend
│   └── worker/           # Celery worker
├── infra/                # Docker configs, DB init
└── docker-compose.yml
```

## Development

### Backend Development

```bash
cd services/api
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Development

```bash
cd apps/web
npm install
npm run dev
```

### Database Migrations

```bash
cd services/api
alembic upgrade head
alembic revision --autogenerate -m "description"
```

## Usage

1. **Create Account**: Register a new user account
2. **Create Workspace**: Set up a workspace with scope rules
3. **Define Scope**: Add allowed domains/CIDRs (e.g., `*.example.com`, `10.0.0.0/8`)
4. **Start Scan**: Enter target URL, select modules, start scan
5. **Review Findings**: Browse findings with evidence, filter by severity
6. **Export Report**: Generate professional HTML/PDF reports

## Security Features

- **SSRF Protection**: Blocks private IP ranges by default
- **DNS Rebinding Protection**: Resolves and pins IPs before connection
- **Rate Limiting**: Per-scan and global request budgets
- **WAF Detection**: Identifies blocking behavior and applies backoff
- **Secret Redaction**: Automatically redacts sensitive headers/cookies
- **URL Normalization**: Deduplicates targets and prevents scanning abuse

## License

See LICENSE file for details.

## Contributing

This is a security tool. All contributions must prioritize safety and accuracy over features.
