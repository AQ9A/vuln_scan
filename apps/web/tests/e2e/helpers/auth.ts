import { Page, expect } from '@playwright/test';

const ADMIN_EMAIL = 'admin@vulnscope.test';
const ADMIN_PASSWORD = 'Admin123456!';

/**
 * Login as admin user with comprehensive diagnostics
 * @param page Playwright page instance
 */
export async function loginAsAdmin(page: Page): Promise<void> {
  await page.goto('/login');
  await expect(page).toHaveURL(/\/login/);
  
  // Wait for the form to be ready
  await page.waitForSelector('form', { state: 'visible' });
  await page.waitForTimeout(500); // Wait for React hydration
  
  // Capture login response for diagnostics
  let loginResponse: any = null;
  let loginResponseBody: any = null;
  
  page.on('response', async (response) => {
    if (response.url().includes('/api/auth/login') && response.request().method() === 'POST') {
      loginResponse = response;
      try {
        loginResponseBody = await response.json();
      } catch {
        loginResponseBody = await response.text().catch(() => '');
      }
    }
  });
  
  // Use reliable selectors (input[type="email"], input[type="password"])
  await page.locator('input[type="email"]').fill(ADMIN_EMAIL);
  await page.locator('input[type="password"]').fill(ADMIN_PASSWORD);
  
  // Click submit
  await page.locator('button[type="submit"]').click();
  
  // Wait for either success (URL includes /dashboard) or error (error message visible)
  try {
    await page.waitForURL(/\/dashboard/, { timeout: 15000 });
    await expect(page).toHaveURL(/\/dashboard/);
    // Login succeeded
    return;
  } catch (urlError) {
    // URL didn't change to /dashboard - check for error
    await page.waitForTimeout(2000); // Wait for error to appear
    
    const finalUrl = page.url();
    
    // Capture visible error text - try multiple selectors
    let errorText = '';
    try {
      // Try data-testid first
      errorText = await page.locator('[data-testid="auth-error"]').textContent({ timeout: 1000 }) || '';
    } catch {}
    
    if (!errorText) {
      // Try role="alert"
      try {
        errorText = await page.locator('[role="alert"]').textContent({ timeout: 1000 }) || '';
      } catch {}
    }
    
    if (!errorText) {
      // Try text matching error patterns
      try {
        const errorLocator = page.locator('text=/invalid|incorrect|error|failed/i');
        if (await errorLocator.count() > 0) {
          errorText = await errorLocator.first().textContent() || '';
        }
      } catch {}
    }
    
    // Capture screenshot for debugging
    const screenshot = await page.screenshot({ fullPage: true }).catch(() => null);
    
    // Build error message
    const status = loginResponse?.status() || 'unknown';
    const bodyStr = loginResponseBody ? JSON.stringify(loginResponseBody) : 'no response body';
    
    const errorMsg = `Login failed: status=${status}, message=${errorText || 'no error message'}, url=${finalUrl}, response=${bodyStr}`;
    
    console.error('Login failure details:');
    console.error(`  Final URL: ${finalUrl}`);
    console.error(`  Response status: ${status}`);
    console.error(`  Response body: ${bodyStr}`);
    console.error(`  Visible error: ${errorText || '(none)'}`);
    
    if (screenshot) {
      // Attach screenshot path to error (Playwright will handle it)
      console.error('  Screenshot captured');
    }
    
    throw new Error(errorMsg);
  }
}
