import { test, expect } from '@playwright/test';
import { loginAsAdmin } from './helpers/auth';

test.describe('Workspace Management', () => {
  test('should create a new workspace', async ({ page }) => {
    // Authenticate first
    await loginAsAdmin(page);
    
    await page.goto('/workspaces');
    await page.waitForLoadState('networkidle');
    
    // Click create workspace button - prefer data-testid, fallback to text
    const createButton = page.locator('[data-testid="create-workspace-button"]').or(
      page.locator('button:has-text("Create Workspace")')
    );
    await expect(createButton.first()).toBeVisible({ timeout: 10000 });
    await createButton.first().click();
    await page.waitForTimeout(500); // Wait for modal
    
    // Fill form
    const workspaceName = `Test Workspace ${Date.now()}`;
    await page.fill('input[name="name"]', workspaceName);
    await page.fill('textarea[name="description"]', 'Test workspace description');
    await page.click('button[type="submit"]');
    
    // Should see new workspace in list
    await expect(page.locator(`text=${workspaceName}`)).toBeVisible({ timeout: 10000 });
  });

  test('should add scope rule to workspace', async ({ page }) => {
    // Authenticate first
    await loginAsAdmin(page);
    
    await page.goto('/workspaces');
    await page.waitForLoadState('networkidle');
    
    // Click on first workspace
    const workspaceLink = page.locator('a[href*="/workspaces/"]').first();
    if (await workspaceLink.count() > 0) {
      await workspaceLink.click();
      await page.waitForLoadState('networkidle');
    } else {
      // Create workspace first
      const createButton = page.locator('[data-testid="create-workspace-button"]').or(
        page.locator('button:has-text("Create Workspace")')
      );
      await expect(createButton.first()).toBeVisible({ timeout: 10000 });
      await createButton.first().click();
      await page.waitForTimeout(500);
      await page.fill('input[name="name"]', `Test Workspace ${Date.now()}`);
      await page.click('button[type="submit"]');
      await page.waitForURL(/\/workspaces\/\d+/, { timeout: 10000 });
    }
    
    // Add scope rule
    await page.click('button:has-text("Add Scope Rule")');
    await page.waitForTimeout(500); // Wait for modal
    await page.fill('input[name="domain"]', '*.localtest.me');
    await page.click('button[type="submit"]');
    
    // Should see scope rule in list
    await expect(page.locator('text=*.localtest.me').first()).toBeVisible({ timeout: 10000 });
  });

  test('should block scan outside scope', async ({ page }) => {
    // Authenticate first
    await loginAsAdmin(page);
    
    await page.goto('/scans/new');
    
    // Try to scan unauthorized target
    await page.fill('input[name="targetUrl"]', 'http://unauthorized.example.com');
    
    // Fill required metadata
    await page.selectOption('select[name="scanIntent"]', 'internal_security_audit');
    await page.selectOption('select[name="targetEnvironment"]', 'staging');
    await page.selectOption('select[name="assetCriticality"]', 'medium');
    await page.check('input[name="legalAcknowledged"]');
    await page.check('input[name="authorizationConfirmed"]');
    
    // Select modules
    await page.check('input[value="http_tls"]');
    
    await page.click('button[type="submit"]');
    
    // Should show scope error
    await expect(page.locator('text=not in workspace scope')).toBeVisible({ timeout: 5000 });
  });
});

