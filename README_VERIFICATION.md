# VulnScope Verification System

This document describes the automated verification system for VulnScope.

## Overview

The verification system provides end-to-end testing of the entire VulnScope platform, ensuring all critical flows work correctly before deployment.

## Quick Start

### Linux/macOS
```bash
./verify.sh
```

### Windows
```powershell
.\verify.ps1
```

## What Gets Tested

### 1. Boot & Migrations
- Docker Compose services start correctly
- Database migrations apply cleanly
- Test data is seeded

### 2. Authentication & Authorization
- User registration
- Login/logout
- Token refresh
- RBAC enforcement (viewer vs admin)

### 3. Workspace & Scope
- Workspace creation
- Scope rule management
- Scope validation (blocks unauthorized scans)

### 4. Scan Creation
- All required metadata fields validated
- Legal disclaimer and authorization required
- Scan creation and execution

### 5. Findings Management
- Findings display with confidence badges
- Admin actions (dismiss, restore, false positive, notes)
- RBAC enforcement

### 6. Reports
- HTML report export
- Executive summary excludes dismissed findings
- OWASP mappings displayed

### 7. Metrics
- Metrics dashboard loads
- No console errors

## Test Structure

```
tests/
├── e2e/              # Playwright E2E tests
│   ├── auth.spec.ts
│   ├── workspace.spec.ts
│   ├── scan.spec.ts
│   ├── findings-admin.spec.ts
│   ├── reports.spec.ts
│   └── metrics.spec.ts
└── api/              # Pytest API tests
    ├── test_health.py
    ├── test_auth.py
    ├── test_rbac.py
    └── test_scope_validation.py
```

## Test Data

The verification system uses deterministic test data:

- **Admin User**: `admin@vulnscope.test` / `Admin123456!`
- **Viewer User**: `viewer@vulnscope.test` / `Viewer123456!`
- **Test Workspace**: "Test Workspace" with scope rules for `test-target` and `*.localtest.me`

## Test Target Service

A controlled test target service (`test-target`) is included in docker-compose for deterministic vulnerability testing. It exposes:

- Missing security headers
- Permissive CORS
- Reflection endpoints
- Verbose errors
- Directory listing simulation

This is NOT mock data - it's a real HTTP service that produces real findings.

## Results

After running verification, results are available in:

- `test-results/logs/` - Test execution logs
- `test-results/playwright/` - Playwright screenshots, videos, and HTML reports
- `test-results/api-results.xml` - Pytest JUnit XML results

## Continuous Integration

The verification system is designed to run in CI/CD pipelines. Example GitHub Actions workflow:

```yaml
name: Verify
on: [push, pull_request]
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Run verification
        run: ./verify.sh
```

## Troubleshooting

### Services won't start
- Check Docker is running
- Check ports 3000, 8000, 5432, 6379, 8080 are available
- Review `test-results/logs/docker-compose.log`

### Tests fail
- Review test logs in `test-results/logs/`
- Check Playwright HTML report for screenshots/videos
- Ensure test data was seeded correctly

### Database issues
- Run migrations manually: `docker compose exec api alembic upgrade head`
- Reseed test data: `docker compose exec api python test_seed.py`

## Manual Testing

For manual testing, use the test credentials:

1. Login as admin: `admin@vulnscope.test` / `Admin123456!`
2. Create a scan targeting: `http://test-target:8080`
3. Verify findings appear with confidence badges
4. Test admin actions (dismiss, restore, notes)

## Next Steps

- [ ] Add PDF export tests (when implemented)
- [ ] Add performance benchmarks
- [ ] Add load testing
- [ ] Add security testing (OWASP ZAP integration)

