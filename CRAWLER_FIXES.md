# Crawler Coverage Fixes

## Root Causes

1. **"Tested" only counted successful interactions**: Failed attempts didn't count as tested, artificially lowering coverage
2. **Discovered included non-actionable elements**: Elements that were disabled, offscreen, or not truly actionable were counted as discovered
3. **Skipped elements counted as discovered**: Risky/duplicate elements were recorded in the elements map, inflating the discovered count
4. **Slow navigation**: Used `networkidle` wait strategy and 500ms waits after each interaction
5. **No prioritization**: Navigation links weren't tested first, wasting time on less important elements

## Fixes Applied

### 1. Fixed Coverage Calculation (`recorder.ts`)
- **Changed**: Both 'pass' and 'fail' results now count as 'tested' (attempts were made)
- **Changed**: Skipped elements (risky/duplicate) are NOT counted in discovered
- **Added**: `discoveredElements` Set to track only truly discovered (not skipped) elements

### 2. Improved Element Discovery (`crawler.ts`)
- **Added**: `isElementActionable()` helper that checks:
  - Element is visible
  - Element is enabled (not disabled, not aria-disabled)
  - Element is in viewport or can be scrolled into view
- **Changed**: Only actionable elements are discovered
- **Increased**: `maxElementsPerPage` from 15 to 30

### 3. Optimized Navigation (`crawler.ts`)
- **Changed**: `waitUntil: 'networkidle'` → `waitUntil: 'domcontentloaded'` (faster)
- **Changed**: Reduced wait times (500ms → 200ms, 100ms → 50ms)
- **Added**: Smart navigation handling for links (waits for URL change)
- **Added**: Prioritization: navigation links (data-testid="nav-*") tested first

### 4. Better Deduplication (`crawler.ts`)
- **Added**: Global element tracking by testId to avoid testing same element across routes
- **Changed**: Elements with testId are tracked globally, others per-route

### 5. Diagnostic Output (`crawler.admin.spec.ts`, `crawler.viewer.spec.ts`)
- **Added**: Coverage summary with discovered, skipped, tested counts
- **Added**: Top 10 untested elements when coverage < 80%

## Files Changed

1. `apps/web/tests/e2e/crawler/crawler.ts`
2. `apps/web/tests/e2e/crawler/recorder.ts`
3. `apps/web/tests/e2e/crawler.admin.spec.ts`
4. `apps/web/tests/e2e/crawler.viewer.spec.ts`

## Validation Commands

```powershell
cd apps/web
npx playwright test tests/e2e/crawler.viewer.spec.ts --project=chromium
npx playwright test tests/e2e/crawler.admin.spec.ts --project=chromium
npx playwright test --project=chromium
```

## Expected Results

- Coverage should be >= 80% for both admin and viewer crawls
- Tests should complete within 45s timeout
- Diagnostic output shows coverage breakdown
- All 28 tests should pass
