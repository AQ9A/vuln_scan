# VulnScope Exhaustive Verification System

## Overview

VulnScope now includes a comprehensive, exhaustive verification system that tests every page, every button, every link, and every form validation automatically.

## Key Features

### 1. **UI Crawler System**
- **Automated Discovery**: Crawls all routes and discovers all interactive elements
- **Three Crawl Modes**:
  - Public (unauthenticated)
  - Viewer (viewer role)
  - Admin (admin/owner role)
- **Safe Crawling**: Automatically skips risky actions (delete, remove, etc.)
- **Coverage Tracking**: Records what was discovered vs. what was tested

### 2. **Coverage Reports**
- **UI Map**: JSON file listing all discovered routes and elements
- **Coverage Report**: Shows tested vs. skipped vs. failed
- **HTML Reports**: Human-readable coverage summaries
- **Error Tracking**: All console errors and network failures logged

### 3. **Console/Network Error Gates**
- Fails build if unexpected console errors occur
- Fails build if 5xx network errors occur
- Whitelist for known safe warnings

### 4. **Stable Test IDs**
All critical interactive elements have `data-testid` attributes:
- Form inputs
- Buttons
- Links
- Modals
- Export buttons
- Admin actions

### 5. **RBAC Verification**
- Tests that viewers cannot see admin actions
- Tests that viewers get 403 on admin endpoints
- Tests that admins can perform all actions

## Running Verification

### Quick Start
```bash
./verify.sh
```

### What It Does
1. Boots all services (web, api, worker, db, redis, test-target)
2. Runs database migrations
3. Seeds test data (admin, viewer, workspace, scope)
4. Runs API tests (pytest)
5. Runs E2E tests (Playwright)
6. Runs UI crawlers (public, viewer, admin)
7. Generates coverage reports

### Test Credentials
- **Admin**: `admin@vulnscope.test` / `Admin123456!`
- **Viewer**: `viewer@vulnscope.test` / `Viewer123456!`

## Coverage Requirements

### Minimum Coverage Thresholds
- **Routes**: 100% of accessible routes must load without errors
- **Elements**: ≥95% of safe interactive elements must be tested
- **Forms**: 100% of forms must validate correctly
- **RBAC**: 100% of role boundaries must be enforced

### What Gets Tested

#### Routes
- `/` - Landing page
- `/login` - Login page
- `/register` - Registration page
- `/dashboard` - Dashboard
- `/scans/new` - New scan form
- `/scans/[id]` - Scan detail page
- `/scans/[id]/report` - Report preview
- `/workspaces` - Workspace management
- `/metrics` - Metrics dashboard

#### Actions
- All navigation links
- All buttons (submit, cancel, export, etc.)
- All form inputs (validation)
- All dropdowns/selects
- All checkboxes
- All modals/dialogs
- All admin actions (dismiss, restore, notes)

#### Forms
- Login form validation
- Registration form validation
- New scan form (all required fields)
- Finding dismissal form
- Analyst notes form

## Test Results

After running verification, results are in `test-results/`:

```
test-results/
├── logs/                    # Execution logs
├── playwright/              # Playwright HTML report
├── crawler-public/          # Public crawl results
│   ├── ui-map.json
│   ├── ui-coverage.json
│   └── ui-report.html
├── crawler-viewer/          # Viewer crawl results
├── crawler-admin/           # Admin crawl results
└── coverage/                # Combined coverage report
```

## CI/CD Integration

GitHub Actions workflow (`.github/workflows/verify.yml`) runs verification on:
- Push to main/develop
- Pull requests to main/develop

Artifacts uploaded:
- Test results
- Screenshots/videos
- Coverage reports
- Playwright traces

## Fixing Failures

### Common Issues

1. **Console Errors**
   - Check browser console in test results
   - Fix JavaScript errors
   - Whitelist known safe warnings if needed

2. **Network Errors (5xx)**
   - Check API logs
   - Fix backend errors
   - Ensure services are healthy

3. **RBAC Failures**
   - Verify API enforces permissions
   - Check frontend hides admin actions for viewers
   - Test with both viewer and admin accounts

4. **Form Validation Failures**
   - Ensure all required fields are validated
   - Check error messages are clear
   - Verify submit is disabled when invalid

5. **Coverage Too Low**
   - Add more test IDs to interactive elements
   - Ensure crawler can discover all routes
   - Check for navigation issues

## Manual Testing

For manual verification:
1. Login as admin: `admin@vulnscope.test` / `Admin123456!`
2. Test all flows manually
3. Check browser console for errors
4. Verify RBAC (login as viewer, confirm admin actions hidden)

## Next Steps

- [ ] Add visual regression testing
- [ ] Add performance benchmarks
- [ ] Add accessibility testing
- [ ] Add load testing
- [ ] Add security testing (OWASP ZAP)

