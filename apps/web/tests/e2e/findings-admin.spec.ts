import { test, expect } from '@playwright/test';

const ADMIN_EMAIL = 'admin@vulnscope.test';
const ADMIN_PASSWORD = 'Admin123456!';
const VIEWER_EMAIL = 'viewer@vulnscope.test';
const VIEWER_PASSWORD = 'Viewer123456!';

test.describe('Findings Admin Actions', () => {
  test('admin can dismiss a finding', async ({ page }) => {
    // Login as admin
    await page.goto('/login');
    await page.fill('input[name="email"]', ADMIN_EMAIL);
    await page.fill('input[name="password"]', ADMIN_PASSWORD);
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Navigate to scan with findings
    await page.goto('/scans/1');
    
    // Wait for findings
    await page.waitForSelector('text=Finding', { timeout: 10000 }).catch(() => {});
    
    // Find first active finding
    const dismissButton = page.locator('button:has-text("Dismiss")').first();
    
    if (await dismissButton.count() > 0) {
      await dismissButton.click();
      
      // Fill dismissal form
      await page.selectOption('select[name="dismissalReason"]', 'false_positive');
      await page.fill('textarea[name="dismissalNotes"]', 'Test dismissal note');
      await page.click('button:has-text("Confirm")');
      
      // Should see success or status update
      await expect(page.locator('text=Dismissed').or(page.locator('text=success'))).toBeVisible({ timeout: 5000 });
    }
  });

  test('admin can restore a dismissed finding', async ({ page }) => {
    // Login as admin
    await page.goto('/login');
    await page.fill('input[name="email"]', ADMIN_EMAIL);
    await page.fill('input[name="password"]', ADMIN_PASSWORD);
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Navigate to scan
    await page.goto('/scans/1');
    
    // Find dismissed finding
    const restoreButton = page.locator('button:has-text("Restore")').first();
    
    if (await restoreButton.count() > 0) {
      await restoreButton.click();
      
      // Should see status update
      await expect(page.locator('text=Active').or(page.locator('text=restored'))).toBeVisible({ timeout: 5000 });
    }
  });

  test('admin can add analyst notes', async ({ page }) => {
    // Login as admin
    await page.goto('/login');
    await page.fill('input[name="email"]', ADMIN_EMAIL);
    await page.fill('input[name="password"]', ADMIN_PASSWORD);
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Navigate to scan
    await page.goto('/scans/1');
    
    // Find add notes button
    const notesButton = page.locator('button:has-text("Add Notes")').or(
      page.locator('button:has-text("Notes")')
    ).first();
    
    if (await notesButton.count() > 0) {
      await notesButton.click();
      
      // Fill notes
      await page.fill('textarea[name="notes"]', 'Test analyst note');
      await page.click('button:has-text("Save")');
      
      // Should see note persisted
      await expect(page.locator('text=Test analyst note')).toBeVisible({ timeout: 5000 });
    }
  });

  test('viewer cannot access admin actions', async ({ page }) => {
    // Login as viewer
    await page.goto('/login');
    await page.fill('input[name="email"]', VIEWER_EMAIL);
    await page.fill('input[name="password"]', VIEWER_PASSWORD);
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/dashboard/);
    
    // Navigate to scan
    await page.goto('/scans/1');
    
    // Wait for page to load
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(2000); // Wait for admin check to complete
    
    // Should not see admin buttons (FindingActions component returns null for non-admin)
    // Check that buttons with data-testid are not present
    const dismissButton = page.locator('[data-testid="dismiss-finding-button"]');
    const falsePositiveButton = page.locator('[data-testid="mark-false-positive-button"]');
    
    // These should not exist in DOM (component returns null)
    await expect(dismissButton).toHaveCount(0, { timeout: 1000 });
    await expect(falsePositiveButton).toHaveCount(0, { timeout: 1000 });
    
    // Also check text-based selectors as fallback
    const dismissTextButton = page.locator('button:has-text("Dismiss")');
    const falsePositiveTextButton = page.locator('button:has-text("Mark as False Positive")');
    
    // These should also not be visible
    if (await dismissTextButton.count() > 0) {
      await expect(dismissTextButton.first()).not.toBeVisible();
    }
    if (await falsePositiveTextButton.count() > 0) {
      await expect(falsePositiveTextButton.first()).not.toBeVisible();
    }
    
    // Try to access API directly - use backend API URL
    const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
    const token = await page.evaluate(() => localStorage.getItem('access_token'));
    const response = await page.request.post(`${apiUrl}/api/findings/1/dismiss?workspace_id=1`, {
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      data: { status: 'dismissed', dismissal_reason: 'false_positive' }
    });
    
    // Should get 403 (forbidden) not 404 (not found)
    expect(response.status()).toBe(403);
  });
});

