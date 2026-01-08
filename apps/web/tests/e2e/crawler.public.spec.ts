import { test, expect, Page, BrowserContext } from '@playwright/test';
import { UICrawler } from './crawler/crawler';
import { CrawlerPolicy } from './crawler/policies';
import { SelectorStrategy } from './crawler/selectors';
import { CoverageRecorder } from './crawler/recorder';
import * as path from 'path';

test.describe('Public UI Crawl', () => {
  let page: Page;
  let context: BrowserContext;
  let crawler: UICrawler;
  let recorder: CoverageRecorder;

  test.beforeEach(async ({ browser }) => {
    context = await browser.newContext();
    page = await context.newPage();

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
    const outputDir = path.join(process.cwd(), 'test-results', 'crawler-public');
    recorder = new CoverageRecorder(outputDir);
    crawler = new UICrawler(page, context, policy, selector, recorder);
  });

  test.afterEach(async () => {
    await context.close();
  });

  test('crawl public routes', async () => {
    test.setTimeout(45000); // 45s timeout
    const startRoute = '/';
    const state = await crawler.crawl(startRoute);
    
    // Generate reports
    const report = await recorder.generateReports();

    // Assertions
    expect(report.routes.discovered).toBeGreaterThan(0);
    expect(report.routes.failed).toBe(0);
    expect(report.elements.discovered).toBeGreaterThan(0);
    
    // Coverage calculation: tested / (discovered - skipped) * 100
    // Skipped elements (risky/duplicate) should not penalize coverage
    const testableElements = Math.max(1, report.elements.discovered - report.elements.skipped);
    const coverage = (report.elements.tested / testableElements) * 100;
    expect(coverage).toBeGreaterThanOrEqual(80);
  });
});

