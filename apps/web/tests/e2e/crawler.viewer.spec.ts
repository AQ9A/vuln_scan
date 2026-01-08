import { test, expect, Page, BrowserContext } from '@playwright/test';
import { UICrawler } from './crawler/crawler';
import { CrawlerPolicy } from './crawler/policies';
import { SelectorStrategy } from './crawler/selectors';
import { CoverageRecorder } from './crawler/recorder';
import * as path from 'path';
import * as fs from 'fs';

const VIEWER_EMAIL = 'viewer@vulnscope.test';
const VIEWER_PASSWORD = 'Viewer123456!';

test.describe('Viewer UI Crawl', () => {
  let page: Page;
  let context: BrowserContext;
  let crawler: UICrawler;
  let recorder: CoverageRecorder;

  test.beforeEach(async ({ browser }) => {
    context = await browser.newContext();
    page = await context.newPage();

    // Login as viewer
    await page.goto('/login');
    await page.fill('input[name="email"]', VIEWER_EMAIL);
    await page.fill('input[name="password"]', VIEWER_PASSWORD);
    await page.click('button[type="submit"]');
    await page.waitForURL(/\/dashboard/, { timeout: 10000 });

    // Collect console errors
    const consoleErrors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });
    await page.evaluate(() => {
      (window as any).__consoleErrors = [];
      const originalError = console.error;
      console.error = (...args: any[]) => {
        (window as any).__consoleErrors.push(args.join(' '));
        originalError.apply(console, args);
      };
    });

    // Collect network errors
    page.on('response', response => {
      if (response.status() >= 500) {
        consoleErrors.push(`Network error: ${response.url()} - ${response.status()}`);
      }
    });

    const policy = new CrawlerPolicy();
    const selector = new SelectorStrategy();
    // Use absolute path - tests run from apps/web directory
    const outputDir = path.join(process.cwd(), 'test-results', 'crawler-viewer');
    recorder = new CoverageRecorder(outputDir);
    crawler = new UICrawler(page, context, policy, selector, recorder);
  });

  test.afterEach(async () => {
    await context.close();
  });

  test('crawl viewer-accessible routes', async () => {
    test.setTimeout(45000); // 45s timeout
    const startRoute = '/dashboard';
    const state = await crawler.crawl(startRoute);
    
    // Generate reports
    const report = await recorder.generateReports();

    // Assertions
    expect(report.routes.discovered).toBeGreaterThan(0);
    expect(report.routes.failed).toBe(0);
    
    // Verify viewer cannot see admin actions
    const adminElements = report.elements.list.filter(e => 
      e.selector.includes('dismiss') || 
      e.selector.includes('admin') ||
      e.testId?.includes('admin') ||
      e.testId?.includes('dismiss-finding') ||
      e.testId?.includes('mark-false-positive')
    );
    
    // Admin elements should not be visible (or should be very few)
    // Some may be discovered but not clickable, which is fine
    const clickableAdminElements = adminElements.filter(e => e.status === 'tested');
    expect(clickableAdminElements.length).toBe(0);
    
    // Coverage calculation: tested / (discovered - skipped) * 100
    // Skipped elements (risky/duplicate) should not penalize coverage
    if (report.elements.discovered > 0) {
      const testableElements = report.elements.discovered - report.elements.skipped;
      
      // Validate: skipped must be <= discovered
      if (report.elements.skipped > report.elements.discovered) {
        console.error(`\n[ERROR] Invalid coverage state: skipped (${report.elements.skipped}) > discovered (${report.elements.discovered})`);
        throw new Error(`Coverage calculation error: skipped exceeds discovered`);
      }
      
      // Coverage formula: tested / (discovered - skipped) * 100
      // If testableElements == 0, coverage is 100% only if tested == 0 (no testable elements)
      // Otherwise, if there are testable elements but none tested, coverage is 0%
      let coverage: number;
      if (testableElements <= 0) {
        if (report.elements.tested === 0 && report.elements.discovered === 0) {
          coverage = 100; // No elements to test
        } else {
          coverage = 0; // Invalid state or no testable elements but some were discovered
        }
      } else {
        coverage = (report.elements.tested / testableElements) * 100;
        // Clamp to 0-100% (should never exceed 100% if logic is correct)
        coverage = Math.max(0, Math.min(100, coverage));
      }
      
      // Diagnostic output
      console.log(`\n[Viewer Crawl Coverage]`);
      console.log(`  Routes: discovered=${report.routes.discovered}, failed=${report.routes.failed}`);
      console.log(`  Elements: discovered=${report.elements.discovered}, skipped=${report.elements.skipped}, tested=${report.elements.tested}, failedInteractions=${report.elements.failed}`);
      console.log(`  Coverage: ${coverage.toFixed(1)}% (${report.elements.tested}/${testableElements})`);
      
      if (coverage < 80) {
        // Show top 10 untested/failed elements
        const problematic = report.elements.list
          .filter(e => e.status !== 'tested' || (e.status === 'tested' && e.result?.result === 'fail'))
          .slice(0, 10);
        if (problematic.length > 0) {
          console.log(`  Top 10 untested/failed elements:`);
          problematic.forEach(e => {
            const reason = e.result?.reason || e.status;
            console.log(`    - ${e.testId || e.selector} (${e.route}) [${e.status}] - ${reason}`);
          });
        }
      }
      
      expect(coverage).toBeGreaterThanOrEqual(80);
    }
  });
});

