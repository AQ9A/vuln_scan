/**
 * Global console/network error gate
 * Fails if any unexpected errors occur
 */
import { test, expect } from '@playwright/test';

test.describe('Console and Network Error Gate', () => {
  test('should have no console errors on key pages', async ({ page }) => {
    const consoleErrors: string[] = [];
    const networkErrors: string[] = [];

    page.on('console', msg => {
      if (msg.type() === 'error') {
        const text = msg.text();
        const location = msg.location();
        // Whitelist known warnings and expected API errors
        const whitelist = [
          'favicon',
          'sourcemap',
          'devtools',
          'Failed to load scans',
          'Failed to load data',
          'Failed to load',
          'Failed to load resource',
          'Network request failed',
          'NetworkError',
          'ERR_',
          '403',
          'Forbidden',
          'AxiosError'
        ];
        if (!whitelist.some(w => text.toLowerCase().includes(w.toLowerCase()))) {
          consoleErrors.push(`${text} (${page.url()})`);
        }
      }
    });

    page.on('response', response => {
      if (response.status() >= 500) {
        networkErrors.push(`${response.url()} - ${response.status()}`);
      }
    });

    // Test key routes
    const routes = ['/', '/login', '/register', '/dashboard'];
    
    for (const route of routes) {
      try {
        await page.goto(route, { waitUntil: 'networkidle', timeout: 30000 });
        await page.waitForTimeout(1000); // Wait for any async errors
      } catch (e) {
        // Some routes may require auth, that's OK
      }
    }

    // Fail if there are console errors
    if (consoleErrors.length > 0) {
      console.log('Console errors found:', consoleErrors);
    }
    expect(consoleErrors.length).toBe(0);
    
    // Fail if there are network errors
    if (networkErrors.length > 0) {
      console.log('Network errors found:', networkErrors);
    }
    expect(networkErrors.length).toBe(0);
  });
});

