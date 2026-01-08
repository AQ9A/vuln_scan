#!/bin/bash
set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEST_RESULTS_DIR="$SCRIPT_DIR/test-results"
LOGS_DIR="$SCRIPT_DIR/test-results/logs"

# Create test results directory
mkdir -p "$TEST_RESULTS_DIR"
mkdir -p "$LOGS_DIR"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}VulnScope Full App Verification${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""

# Step 1: Boot services
echo -e "${YELLOW}[1/6] Booting services...${NC}"
cd "$SCRIPT_DIR"
docker compose down -v 2>/dev/null || true
docker compose up --build -d

# Wait for services to be healthy
echo "Waiting for services to be healthy..."
timeout=120
elapsed=0
while [ $elapsed -lt $timeout ]; do
    if docker compose ps | grep -q "healthy"; then
        # Check API health
        if curl -f http://localhost:8000/health >/dev/null 2>&1; then
            echo -e "${GREEN}✓ Services are healthy${NC}"
            break
        fi
    fi
    sleep 2
    elapsed=$((elapsed + 2))
done

if [ $elapsed -ge $timeout ]; then
    echo -e "${RED}✗ Services failed to become healthy${NC}"
    docker compose logs > "$LOGS_DIR/docker-compose.log"
    exit 1
fi

# Step 2: Run migrations
echo -e "${YELLOW}[2/6] Running database migrations...${NC}"
docker compose exec -T api alembic upgrade head
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Migrations completed${NC}"
else
    echo -e "${RED}✗ Migrations failed${NC}"
    exit 1
fi

# Step 3: Seed test data
echo -e "${YELLOW}[3/7] Seeding test data...${NC}"
docker compose exec -T api python test_seed.py > "$LOGS_DIR/seed.log" 2>&1
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Test data seeded${NC}"
else
    echo -e "${RED}✗ Seeding failed${NC}"
    cat "$LOGS_DIR/seed.log"
    exit 1
fi

# Step 4: Run API tests
echo -e "${YELLOW}[4/7] Running API tests...${NC}"
docker compose exec -T api python -m pytest /tests/api -v --tb=short \
    --junitxml="$TEST_RESULTS_DIR/api-results.xml" \
    > "$LOGS_DIR/api-tests.log" 2>&1
API_TEST_EXIT=$?

if [ $API_TEST_EXIT -eq 0 ]; then
    echo -e "${GREEN}✓ API tests passed${NC}"
else
    echo -e "${RED}✗ API tests failed${NC}"
    cat "$LOGS_DIR/api-tests.log"
fi

# Step 5: Run E2E tests
echo -e "${YELLOW}[5/7] Running E2E tests...${NC}"
cd "$SCRIPT_DIR/apps/web"

# Preflight check: Verify @playwright/test can be resolved
echo "Preflight: Checking @playwright/test module resolution..."
if ! node -p "require.resolve('@playwright/test/package.json')" >/dev/null 2>&1; then
    echo -e "${RED}Preflight check failed: Cannot resolve @playwright/test${NC}"
    echo "Attempting to install dependencies..."
    
    # Install dependencies if node_modules is missing
    if [ ! -d "node_modules" ]; then
        echo "Running: npm ci"
        npm ci
        if [ $? -ne 0 ]; then
            echo -e "${RED}npm ci failed${NC}"
            exit 1
        fi
    fi
    
    # Verify again after install
    if ! node -p "require.resolve('@playwright/test/package.json')" >/dev/null 2>&1; then
        echo -e "${RED}Preflight check failed after npm ci: Cannot resolve @playwright/test${NC}"
        exit 1
    fi
fi
PLAYWRIGHT_PATH=$(node -p "require.resolve('@playwright/test/package.json')")
echo -e "${GREEN}✓ Preflight check passed: @playwright/test resolved at $PLAYWRIGHT_PATH${NC}"

# Install Playwright browsers if needed
echo "Installing Playwright browsers..."
npx playwright install --with-deps chromium >/dev/null 2>&1 || {
    echo -e "${YELLOW}Warning: Playwright browser install had issues, but continuing...${NC}"
}

# Run Playwright tests (including crawlers)
echo "Running: npx playwright test (from $(pwd))"
npx playwright test > "$LOGS_DIR/e2e-tests.log" 2>&1
E2E_TEST_EXIT=$?

if [ $E2E_TEST_EXIT -eq 0 ]; then
    echo -e "${GREEN}✓ E2E tests passed${NC}"
else
    echo -e "${RED}✗ E2E tests failed${NC}"
    cat "$LOGS_DIR/e2e-tests.log"
fi

# Step 6: Generate coverage reports
echo -e "${YELLOW}[6/7] Generating coverage reports...${NC}"
cd "$SCRIPT_DIR"

# Combine crawler reports
COVERAGE_DIR="$TEST_RESULTS_DIR/coverage"
mkdir -p "$COVERAGE_DIR"

# Find all ui-coverage.json files
find "$TEST_RESULTS_DIR" -name "ui-coverage.json" -exec cat {} \; > "$COVERAGE_DIR/all-coverage.json" 2>/dev/null || true

# Generate combined HTML report
cat > "$COVERAGE_DIR/index.html" << 'EOF'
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
    <p>Generated: $(date)</p>
  </div>
  <p>See individual crawler reports in test-results/crawler-*/</p>
</body>
</html>
EOF

echo -e "${GREEN}✓ Coverage reports generated${NC}"

# Step 7: Generate summary
echo -e "${YELLOW}[7/7] Generating summary...${NC}"
cd "$SCRIPT_DIR"

TOTAL_TESTS=0
PASSED_TESTS=0
FAILED_TESTS=0

# Count API tests
if [ -f "$TEST_RESULTS_DIR/api-results.xml" ]; then
    API_TOTAL=$(grep -o 'tests="[0-9]*"' "$TEST_RESULTS_DIR/api-results.xml" | head -1 | grep -o '[0-9]*' || echo "0")
    API_FAILED=$(grep -o 'failures="[0-9]*"' "$TEST_RESULTS_DIR/api-results.xml" | head -1 | grep -o '[0-9]*' || echo "0")
    API_PASSED=$((API_TOTAL - API_FAILED))
    TOTAL_TESTS=$((TOTAL_TESTS + API_TOTAL))
    PASSED_TESTS=$((PASSED_TESTS + API_PASSED))
    FAILED_TESTS=$((FAILED_TESTS + API_FAILED))
fi

# Summary
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Verification Summary${NC}"
echo -e "${GREEN}========================================${NC}"
echo "API Tests:"
echo "  Total: $API_TOTAL"
echo "  Passed: $API_PASSED"
echo "  Failed: $API_FAILED"
echo ""
echo "E2E Tests:"
echo "  See: $TEST_RESULTS_DIR/playwright"
echo ""
echo "Coverage Reports:"
echo "  Combined: $TEST_RESULTS_DIR/coverage"
echo "  Public Crawl: $TEST_RESULTS_DIR/crawler-public/ui-report.html"
echo "  Viewer Crawl: $TEST_RESULTS_DIR/crawler-viewer/ui-report.html"
echo "  Admin Crawl: $TEST_RESULTS_DIR/crawler-admin/ui-report.html"
echo ""
echo "Test Results:"
echo "  Logs: $LOGS_DIR"
echo "  Screenshots/Videos: $TEST_RESULTS_DIR/playwright"
echo ""

# Final status
if [ $API_TEST_EXIT -eq 0 ] && [ $E2E_TEST_EXIT -eq 0 ]; then
    echo -e "${GREEN}✓ ALL TESTS PASSED${NC}"
    exit 0
else
    echo -e "${RED}✗ SOME TESTS FAILED${NC}"
    echo ""
    echo "To view detailed results:"
    echo "  - API: cat $LOGS_DIR/api-tests.log"
    echo "  - E2E: cat $LOGS_DIR/e2e-tests.log"
    echo "  - Playwright HTML: open $TEST_RESULTS_DIR/playwright/playwright-report/index.html"
    exit 1
fi

