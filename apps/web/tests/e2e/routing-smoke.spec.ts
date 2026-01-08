import { test, expect } from '@playwright/test';

/**
 * Routing smoke test to verify Next.js App Router routes are accessible
 * This helps diagnose 404 issues during E2E runs
 */
test.describe('Routing Smoke Tests', () => {
  test('home page should load (200)', async ({ page }) => {
    const response = await page.goto('/');
    expect(response?.status()).toBe(200);
    
    // Check for visible text on home page
    await expect(page.locator('text=/VulnScope|Vulnerability Scanning/i').first()).toBeVisible({ timeout: 5000 });
  });

  test('metrics route should not return 404', async ({ page }) => {
    const response = await page.goto('/metrics', { waitUntil: 'domcontentloaded' });
    const status = response?.status();
    
    if (status === 404) {
      // Print first 500 chars of page content for debugging
      const content = await page.content();
      const preview = content.substring(0, 500);
      console.error('Metrics route returned 404. Page content preview:');
      console.error(preview);
      console.error('...');
    }
    
    expect(status).not.toBe(404);
  });

  test('workspaces route should not return 404', async ({ page }) => {
    const response = await page.goto('/workspaces', { waitUntil: 'domcontentloaded' });
    const status = response?.status();
    
    if (status === 404) {
      // Print first 500 chars of page content for debugging
      const content = await page.content();
      const preview = content.substring(0, 500);
      console.error('Workspaces route returned 404. Page content preview:');
      console.error(preview);
      console.error('...');
    }
    
    expect(status).not.toBe(404);
  });
});
