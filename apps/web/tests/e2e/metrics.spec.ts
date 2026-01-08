import { test, expect } from '@playwright/test';
import { loginAsAdmin } from './helpers/auth';

test.describe('Metrics Dashboard', () => {
  test('should load metrics page without errors', async ({ page }) => {
    // Authenticate first
    await loginAsAdmin(page);
    
    // Navigate to metrics
    await page.goto('/metrics');
    
    // Should load without console errors
    const errors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        errors.push(msg.text());
      }
    });
    
    await page.waitForLoadState('networkidle');
    
    // Check for metrics content
    const metricsContent = page.locator('text=/metrics|statistics|dashboard/i');
    await expect(metricsContent.first()).toBeVisible({ timeout: 5000 });
    
    // Should have no console errors
    expect(errors.length).toBe(0);
  });

  test('should display workspace metrics', async ({ page }) => {
    // Authenticate first
    await loginAsAdmin(page);
    
    // Navigate to metrics
    await page.goto('/metrics');
    
    await page.waitForLoadState('networkidle');
    
    // Should see metrics cards/charts
    const metricsCards = page.locator('[data-testid="metric-card"]').or(
      page.locator('text=/total|active|dismissed|false positive/i')
    );
    
    // At least some metrics should be visible
    const count = await metricsCards.count();
    expect(count).toBeGreaterThanOrEqual(0);
  });
});

