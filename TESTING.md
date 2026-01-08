# Playwright E2E Testing Guide

This guide provides instructions for running Playwright E2E tests on Windows and Linux.

## Prerequisites

- Node.js (v18 or higher)
- npm
- Docker and Docker Compose (for full verification)

## Quick Start

### Windows

From the repository root:

```powershell
.\verify.ps1
```

Or manually from `apps/web`:

```powershell
cd apps/web
npm ci
npx playwright install
npx playwright test --list
npx playwright test
```

### Linux

From the repository root:

```bash
./verify.sh
```

Or manually from `apps/web`:

```bash
cd apps/web
npm ci
npx playwright install --with-deps
npx playwright test --list
npx playwright test
```

## Manual Test Execution

### Step 1: Navigate to apps/web

All Playwright commands must be run from `apps/web` directory where the dependencies are installed:

```powershell
# Windows
cd apps\web

# Linux
cd apps/web
```

### Step 2: Install Dependencies

```bash
npm ci
```

### Step 3: Install Playwright Browsers

```bash
# Windows
npx playwright install

# Linux (includes system dependencies)
npx playwright install --with-deps
```

### Step 4: Verify Module Resolution

Before running tests, verify that `@playwright/test` can be resolved:

```bash
node -p "require.resolve('@playwright/test/package.json')"
```

This should output a path to the installed package. If it fails, run `npm ci` again.

### Step 5: List Tests

```bash
npx playwright test --list
```

### Step 6: Run Tests

```bash
npx playwright test
```

## Test Configuration

- **Test Directory**: Tests are located at `apps/web/tests/e2e/`
- **Config File**: `apps/web/playwright.config.ts`
- **Output Directory**: `apps/web/test-results/`
- **HTML Report**: `apps/web/playwright-report/index.html`
- **Base URL**: `http://localhost:3000`

## Troubleshooting

### "Cannot find module '@playwright/test'"

**Cause**: Module resolution issue or dependencies not installed.

**Solution**:
1. Ensure you are in `apps/web` directory
2. Run `npm ci` to install dependencies
3. Verify with: `node -p "require.resolve('@playwright/test/package.json')"`
4. If still failing, delete `node_modules` and `package-lock.json`, then run `npm ci` again

### Tests not found

**Cause**: Running from wrong directory or incorrect testDir configuration.

**Solution**:
1. Always run Playwright commands from `apps/web` directory
2. Verify `apps/web/playwright.config.ts` has `testDir: './tests/e2e'`

### Browser installation fails

**Cause**: Missing system dependencies (Linux) or permissions issue.

**Solution**:
- **Linux**: Use `npx playwright install --with-deps` to install system dependencies
- **Windows**: Run PowerShell as Administrator if permission errors occur

### TypeScript errors in test files

**Cause**: Incorrect TypeScript configuration or path aliases.

**Solution**:
1. Ensure `apps/web/tests/e2e/tsconfig.json` extends `../../tsconfig.json`
2. Do NOT add manual path aliases for `@playwright/test` - it resolves via Node module resolution
3. Verify `apps/web/tsconfig.json` does not have `@playwright/test` in paths

## Architecture Notes

- **Single Source of Truth**: `apps/web` is the only location where Playwright dependencies are installed
- **No NODE_PATH Hacks**: All module resolution uses standard Node.js resolution
- **No Path Aliases**: `@playwright/test` resolves via standard `node_modules` lookup
- **Test Location**: Tests are located at `apps/web/tests/e2e/` to ensure proper module resolution

## Verification Scripts

The `verify.ps1` (Windows) and `verify.sh` (Linux) scripts:

1. Check service health
2. Run database migrations
3. Seed test data
4. Run API tests
5. **Run E2E tests** (with preflight checks)
6. Generate coverage reports

The E2E test phase includes:
- Preflight check for `@playwright/test` resolution
- Automatic dependency installation if needed
- Browser installation
- Test execution from `apps/web` directory
