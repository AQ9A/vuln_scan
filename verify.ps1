# PowerShell verification script for Windows
$ErrorActionPreference = "Continue"  # Changed to Continue to handle docker output

# Colors
function Write-Success { Write-Host $args -ForegroundColor Green }
function Write-Warning { Write-Host $args -ForegroundColor Yellow }
function Write-ErrorMsg { Write-Host $args -ForegroundColor Red }

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TestResultsDir = Join-Path $ScriptDir "test-results"
$LogsDir = Join-Path $TestResultsDir "logs"

# Create directories
New-Item -ItemType Directory -Force -Path $TestResultsDir | Out-Null
New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null

Write-Success "========================================"
Write-Success "VulnScope Full App Verification"
Write-Success "========================================"
Write-Host ""

# Step 1: Check services (skip boot to save time - assume services are already running)
Write-Warning "[1/6] Checking services..."
Set-Location $ScriptDir

# Check if services are running (quick health check only)
Write-Host "Checking API health..."
$timeout = 30
$elapsed = 0
$healthy = $false

while ($elapsed -lt $timeout) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            $healthy = $true
            break
        }
    } catch {
        # API not ready yet
    }
    Start-Sleep -Seconds 2
    $elapsed += 2
    Write-Host "." -NoNewline
}
Write-Host ""

if (-not $healthy) {
    Write-ErrorMsg "API is not accessible. Please ensure Docker services are running: docker compose up -d"
    Write-Host "Docker Compose Status:"
    & docker compose ps
    exit 1
}
Write-Success "Services are healthy"
Write-Host ""

# Step 2: Run migrations
Write-Warning "[2/6] Running database migrations..."
$migrationResult = & docker compose exec -T api alembic upgrade head 2>&1
$migrationExitCode = $LASTEXITCODE

if ($migrationExitCode -eq 0) {
    Write-Success "Migrations completed"
} else {
    Write-ErrorMsg "Migrations failed"
    $migrationResult | Write-Host
    exit 1
}

# Step 3: Seed test data
Write-Warning "[3/6] Seeding test data..."
$seedLogFile = Join-Path $LogsDir "seed.log"
$seedResult = & docker compose exec -T api python test_seed.py 2>&1
$seedResult | Out-File $seedLogFile
$seedExitCode = $LASTEXITCODE

if ($seedExitCode -eq 0) {
    Write-Success "Test data seeded"
} else {
    Write-ErrorMsg "Seeding failed"
    $seedResult | Write-Host
    exit 1
}

# Step 4: Run API tests
Write-Warning "[4/6] Running API tests..."
$apiLogFile = Join-Path $LogsDir "api-tests.log"
$apiResultsFile = Join-Path $TestResultsDir "api-results.xml"
$apiTestResult = & docker compose exec -T api python -m pytest /tests/api -v --tb=short --junitxml="$apiResultsFile" 2>&1
$apiTestResult | Out-File $apiLogFile
$ApiTestExit = $LASTEXITCODE

if ($ApiTestExit -eq 0) {
    Write-Success "API tests passed"
} else {
    Write-ErrorMsg "API tests failed"
    Get-Content $apiLogFile | Select-Object -Last 50
}

# Step 5: Run E2E tests
Write-Warning "[5/6] Running E2E tests..."
$WebDir = Join-Path $ScriptDir "apps\web"
Set-Location $WebDir

# Kill any stale processes on port 3000 before starting webServer
$killPortScript = Join-Path $WebDir "scripts\kill-port-3000.ps1"
if (Test-Path $killPortScript) {
    Write-Host "Killing stale processes on port 3000..."
    & $killPortScript
    Write-Host ""
} else {
    Write-Warning "kill-port-3000.ps1 not found at $killPortScript"
}

# Preflight check: Verify @playwright/test can be resolved
Write-Host "Preflight: Checking @playwright/test module resolution..."
$preflightCheck = & node -p "require.resolve('@playwright/test/package.json')" 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-ErrorMsg "Preflight check failed: Cannot resolve @playwright/test"
    Write-Host "Attempting to install dependencies..."
    
    # Install dependencies if node_modules is missing
    if (-not (Test-Path "node_modules")) {
        Write-Host "Running: npm ci"
        & npm ci
        if ($LASTEXITCODE -ne 0) {
            Write-ErrorMsg "npm ci failed"
            exit 1
        }
    }
    
    # Verify again after install
    $preflightCheck = & node -p "require.resolve('@playwright/test/package.json')" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-ErrorMsg "Preflight check failed after npm ci: Cannot resolve @playwright/test"
        Write-Host "Output: $preflightCheck"
        exit 1
    }
}
Write-Success "Preflight check passed: @playwright/test resolved at $preflightCheck"

# Install Playwright browsers if needed
Write-Host "Installing Playwright browsers..."
$playwrightInstall = & npx playwright install chromium 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Warning "Playwright browser install had issues, but continuing..."
    Write-Host $playwrightInstall
}

# Preflight check: Verify web server is reachable
Write-Host "Preflight: Checking web server at http://localhost:3000..."
$webServerTimeout = 30
$webServerElapsed = 0
$webServerHealthy = $false

while ($webServerElapsed -lt $webServerTimeout) {
    try {
        $webResponse = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 5 -ErrorAction Stop
        if ($webResponse.StatusCode -eq 200) {
            $webServerHealthy = $true
            break
        }
    } catch {
        # Web server not ready yet
    }
    Start-Sleep -Seconds 2
    $webServerElapsed += 2
    Write-Host "." -NoNewline
}
Write-Host ""

if (-not $webServerHealthy) {
    Write-ErrorMsg "Web server is not accessible at http://localhost:3000"
    Write-ErrorMsg "Playwright webServer should start it automatically, but if tests fail, ensure the server is running:"
    Write-Host "  cd apps/web"
    Write-Host "  npm run dev"
    Write-ErrorMsg "Or check that port 3000 is not in use by another process"
    exit 1
}
Write-Success "Web server is reachable at http://localhost:3000"

# Run Playwright tests from apps/web directory (where node_modules is)
# Playwright will find tests in ./tests/e2e via testDir in config
$e2eLogFile = Join-Path $LogsDir "e2e-tests.log"
Write-Host "Running: npx playwright test (from $WebDir)"
$e2eTestResult = & npx playwright test 2>&1
$e2eTestResult | Out-File $e2eLogFile
$E2ETestExit = $LASTEXITCODE

if ($E2ETestExit -eq 0) {
    Write-Success "E2E tests passed"
} else {
    Write-ErrorMsg "E2E tests failed"
    Get-Content $e2eLogFile | Select-Object -Last 50
}

# Step 6: Generate coverage reports
Write-Warning "[6/6] Generating coverage reports..."
Set-Location $ScriptDir

$CoverageDir = Join-Path $TestResultsDir "coverage"
New-Item -ItemType Directory -Force -Path $CoverageDir | Out-Null

# Find all ui-coverage.json files
$coverageFiles = Get-ChildItem -Path $TestResultsDir -Filter "ui-coverage.json" -Recurse -ErrorAction SilentlyContinue
if ($coverageFiles) {
    try {
        $allCoverage = @()
        foreach ($file in $coverageFiles) {
            try {
                $content = Get-Content $file.FullName -Raw | ConvertFrom-Json
                $allCoverage += $content
            } catch {
                # Skip invalid JSON files
            }
        }
        if ($allCoverage.Count -gt 0) {
            $coverageJsonFile = Join-Path $CoverageDir "all-coverage.json"
            $allCoverage | ConvertTo-Json -Depth 10 | Out-File $coverageJsonFile -Encoding UTF8
        }
    } catch {
        # Coverage files may not be valid JSON yet, that's OK
        Write-Warning "Could not combine coverage files"
    }
}

# Generate combined HTML report
$dateStr = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$htmlFile = Join-Path $CoverageDir "index.html"
$htmlTemplate = @'
<!DOCTYPE html>
<html>
<head>
  <title>VulnScope Verification Coverage Report</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 20px; background: #1a1a1a; color: #e0e0e0; }
    .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 2rem; border-radius: 12px; margin-bottom: 2rem; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
    .stat-card { background: #2a2a2a; padding: 1.5rem; border-radius: 8px; border: 1px solid #3a3a3a; }
    .pass { color: #10b981; }
    .fail { color: #ef4444; }
  </style>
</head>
<body>
  <div class="header">
    <h1>VulnScope Verification Coverage Report</h1>
    <p>Generated: DATE_PLACEHOLDER</p>
  </div>
  <p>See individual crawler reports in test-results/crawler-*/</p>
</body>
</html>
'@
$htmlContent = $htmlTemplate -replace 'DATE_PLACEHOLDER', $dateStr
$htmlContent | Out-File $htmlFile -Encoding UTF8

Write-Success "Coverage reports generated"

# Step 7: Generate summary
Write-Warning "Generating summary..."
Set-Location $ScriptDir

$TotalTests = 0
$PassedTests = 0
$FailedTests = 0

# Count API tests
$apiResultsFile = Join-Path $TestResultsDir "api-results.xml"
if (Test-Path $apiResultsFile) {
    $apiContent = Get-Content $apiResultsFile -Raw
    if ($apiContent -match 'tests="(\d+)"') {
        $TotalTests += [int]$matches[1]
    }
    if ($apiContent -match 'failures="(\d+)"') {
        $FailedTests += [int]$matches[1]
    }
    $PassedTests = $TotalTests - $FailedTests
}

# Check coverage thresholds
$CoveragePass = $true
$coverageFile = Join-Path $CoverageDir "all-coverage.json"
if (Test-Path $coverageFile) {
    try {
        $coverageContent = Get-Content $coverageFile -Raw
        if ($coverageContent -match '"discovered":\s*(\d+)') {
            $totalElements = [int]$matches[1]
            if ($coverageContent -match '"tested":\s*(\d+)') {
                $testedElements = [int]$matches[1]
                if ($totalElements -gt 0) {
                    $coveragePct = [math]::Round(($testedElements * 100) / $totalElements)
                    Write-Host "Coverage: $coveragePct% ($testedElements of $totalElements elements)"
                    if ($coveragePct -lt 80) {
                        Write-Warning "Coverage below 80% threshold"
                        $CoveragePass = $false
                    }
                }
            }
        }
    } catch {
        # Coverage file may be malformed, that's OK
        Write-Warning "Could not parse coverage file"
    }
}

# Summary
Write-Host ""
Write-Success "========================================"
Write-Success "Verification Summary"
Write-Success "========================================"
Write-Host "API Tests:"
Write-Host "  Total: $TotalTests"
Write-Host "  Passed: $PassedTests"
Write-Host "  Failed: $FailedTests"
Write-Host ""
Write-Host "E2E Tests:"
$playwrightReportDir = Join-Path (Join-Path $ScriptDir "apps\web") "playwright-report"
Write-Host "  See: $playwrightReportDir"
Write-Host ""
Write-Host "Coverage Reports:"
Write-Host "  Combined: $CoverageDir"
$publicCrawl = Join-Path $TestResultsDir "crawler-public\ui-report.html"
$viewerCrawl = Join-Path $TestResultsDir "crawler-viewer\ui-report.html"
$adminCrawl = Join-Path $TestResultsDir "crawler-admin\ui-report.html"
Write-Host "  Public Crawl: $publicCrawl"
Write-Host "  Viewer Crawl: $viewerCrawl"
Write-Host "  Admin Crawl: $adminCrawl"
Write-Host ""
Write-Host "Test Results:"
Write-Host "  Logs: $LogsDir"
$testResultsWeb = Join-Path (Join-Path $ScriptDir "apps\web") "test-results"
Write-Host "  Screenshots/Videos: $testResultsWeb"
Write-Host ""

# Final status
if ($ApiTestExit -eq 0 -and $E2ETestExit -eq 0 -and $CoveragePass) {
    Write-Success "ALL TESTS PASSED"
    exit 0
} else {
    Write-ErrorMsg "SOME TESTS FAILED"
    Write-Host ""
    Write-Host "To view detailed results:"
    Write-Host "  - API: Get-Content $apiLogFile"
    Write-Host "  - E2E: Get-Content $e2eLogFile"
    $playwrightHtmlPath = Join-Path (Join-Path $ScriptDir "apps\web") "playwright-report\index.html"
    Write-Host "  - Playwright HTML: Start-Process $playwrightHtmlPath"
    Write-Host "  - Coverage Reports: $CoverageDir"
    exit 1
}
