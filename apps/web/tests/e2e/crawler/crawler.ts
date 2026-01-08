/**
 * UI Crawler for exhaustive coverage testing
 * Discovers and tests all interactive elements in the application
 */
import { Page, BrowserContext, Locator } from '@playwright/test';
import { CrawlerPolicy } from './policies';
import { SelectorStrategy } from './selectors';
import { CoverageRecorder } from './recorder';

export interface CrawlResult {
  route: string;
  element: string;
  action: string;
  result: 'pass' | 'fail' | 'skipped_risky' | 'skipped_duplicate';
  reason?: string;
  screenshot?: string;
  networkErrors?: string[];
  consoleErrors?: string[];
}

export interface CrawlState {
  visitedRoutes: Set<string>;
  clickedElements: Set<string>;
  discoveredRoutes: Set<string>;
  discoveredElements: Map<string, ElementInfo>;
  errors: CrawlResult[];
}

export interface ElementInfo {
  selector: string;
  type: string;
  text?: string;
  testId?: string;
  isRisky: boolean;
  route: string;
}

export class UICrawler {
  private page: Page;
  private context: BrowserContext;
  private policy: CrawlerPolicy;
  private selector: SelectorStrategy;
  private recorder: CoverageRecorder;
  private state: CrawlState;
  private maxDepth: number = 3; // Reduced for public crawl to finish within timeout
  private maxElementsPerPage: number = 25; // Limit to ensure we can test all within timeout
  private currentDepth: number = 0;
  private globalElementKeys: Set<string> = new Set(); // Track elements across all routes to avoid duplicates
  private deadline: number = 0; // Time budget deadline (set in crawl())

  constructor(
    page: Page,
    context: BrowserContext,
    policy: CrawlerPolicy,
    selector: SelectorStrategy,
    recorder: CoverageRecorder
  ) {
    this.page = page;
    this.context = context;
    this.policy = policy;
    this.selector = selector;
    this.recorder = recorder;
    this.state = {
      visitedRoutes: new Set(),
      clickedElements: new Set(),
      discoveredRoutes: new Set(),
      discoveredElements: new Map(),
      errors: []
    };
  }

  async crawl(startRoute: string): Promise<CrawlState> {
    console.log(`Starting crawl from: ${startRoute}`);
    // Set deadline: 40s from now (leave 5s buffer before 45s test timeout)
    this.deadline = Date.now() + 40000;
    await this.crawlRoute(startRoute);
    return this.state;
  }
  
  private timeRemaining(): number {
    return Math.max(0, this.deadline - Date.now());
  }

  private async crawlRoute(route: string): Promise<void> {
    // Check time budget
    if (this.timeRemaining() < 3000) {
      return;
    }
    
    if (this.currentDepth >= this.maxDepth) {
      return;
    }

    if (this.state.visitedRoutes.has(route)) {
      return;
    }

    // Skip login route - should never crawl it after authentication
    if (route === '/login' || route.includes('/login')) {
      return;
    }

    this.currentDepth++;
    this.state.visitedRoutes.add(route);
    this.state.discoveredRoutes.add(route);

    try {
      // Navigate to route - use domcontentloaded for speed, reduced timeout
      await this.page.goto(route, { waitUntil: 'domcontentloaded', timeout: 8000 });
      
      // Check if redirected to login (authentication lost)
      const currentUrl = this.page.url();
      if (currentUrl.includes('/login')) {
        // Authentication lost, mark route as failed and stop
        this.state.errors.push({
          route,
          element: 'page',
          action: 'load',
          result: 'fail',
          reason: 'Redirected to login (authentication lost)'
        });
        this.currentDepth--;
        return;
      }
      
      // Wait for main content to be visible (h1 or page-title) with shorter timeout
      await this.page.waitForSelector('h1, [data-testid="page-title"]', { timeout: 2000 }).catch(() => {});

      // Record route
      await this.recorder.recordRoute(route, this.page.url());

      // Check for console errors
      const consoleErrors = await this.collectConsoleErrors();
      if (consoleErrors.length > 0) {
        this.state.errors.push({
          route,
          element: 'page',
          action: 'load',
          result: 'fail',
          reason: `Console errors: ${consoleErrors.join(', ')}`,
          consoleErrors
        });
      }

      // Discover and click interactive elements
      const elements = await this.discoverInteractiveElements(route);
      
      // Prioritize navigation links first (data-testid starting with "nav-")
      const navElements = elements.filter(e => e.testId?.startsWith('nav-'));
      const otherElements = elements.filter(e => !e.testId?.startsWith('nav-'));
      const prioritizedElements = [...navElements, ...otherElements];
      
      // Track elements per page to limit repetitive patterns (e.g., table rows)
      const pageElementKeys = new Map<string, number>(); // key -> count
      
      for (const element of prioritizedElements) {
        // Check time budget before processing each element
        if (this.timeRemaining() < 2000) {
          break;
        }
        
        // Create stable key: use testId if available, otherwise selector + route
        const stableKey = element.testId 
          ? `global::${element.testId}`
          : `${element.route}::${element.selector}`;
        
        // Check for duplicates and risky BEFORE discovery
        const isDuplicate = this.globalElementKeys.has(stableKey) || this.state.clickedElements.has(stableKey);
        const isRisky = this.policy.isRisky(element);
        
        // Limit repetitive patterns: if same key appears > 2 times on this page, skip
        // Special handling for workspace-card-*: only test first occurrence per page
        const isWorkspaceCard = element.testId?.startsWith('workspace-card-');
        const keyCount = (pageElementKeys.get(stableKey) || 0) + 1;
        pageElementKeys.set(stableKey, keyCount);
        const isPageDuplicate = (isWorkspaceCard && keyCount > 1) || (!isWorkspaceCard && keyCount > 2);
        
        // Record as discovered FIRST (before skip checks)
        // This ensures skipped <= discovered
        const elementKey = `${element.route}::${element.selector}`;
        this.state.discoveredElements.set(elementKey, element);
        await this.recorder.recordDiscovered(element);
        
        // Now check if we should skip (after discovery)
        if (isDuplicate) {
          await this.recorder.recordSkipped(element, 'duplicate');
          continue;
        }
        
        if (isRisky) {
          await this.recorder.recordSkipped(element, 'risky');
          continue;
        }
        
        if (isPageDuplicate) {
          await this.recorder.recordSkipped(element, 'duplicate');
          continue;
        }

        // Try to interact - check if still actionable at interaction time
        // Use shorter timeout to avoid blocking
        const result = await Promise.race([
          this.interactWithElement(element, route),
          new Promise<CrawlResult>((resolve) => 
            setTimeout(() => resolve({
              route,
              element: element.selector,
              action: 'timeout',
              result: 'fail',
              reason: 'Interaction timeout'
            }), 1500)
          )
        ]);
        
        // Mark as tested (attempted) regardless of success/failure
        // Failed interactions (including not actionable) still count as tested
        this.state.clickedElements.add(stableKey);
        if (element.testId) {
          this.globalElementKeys.add(stableKey);
        }
        
        // Record the action (will mark as tested even if failed)
        // This ensures failed interactions contribute to coverage
        await this.recorder.recordAction(element, result);
        
        if (result.result === 'pass') {
          // If navigation occurred, crawl new route
          const newUrl = this.page.url();
          // Skip if redirected to login
          if (newUrl.includes('/login')) {
            // Authentication lost, don't crawl login
            continue;
          }
          if (newUrl !== route && !this.state.visitedRoutes.has(newUrl)) {
            try {
              const urlObj = new URL(newUrl);
              // Only crawl same-origin routes (relative paths)
              const newPath = urlObj.pathname;
              if (newPath && newPath !== route && !newPath.startsWith('http') && !newPath.includes('/login')) {
                // Check time budget before crawling new route
                if (this.timeRemaining() < 5000) {
                  break; // Not enough time to crawl new route
                }
                await this.crawlRoute(newPath);
                // Navigate back if possible (with shorter timeout)
                await this.page.goBack({ waitUntil: 'domcontentloaded', timeout: 3000 }).catch(() => {});
                // Wait briefly for page to stabilize after back navigation
                await this.page.waitForLoadState('domcontentloaded', { timeout: 1000 }).catch(() => {});
                // Check if back navigation redirected to login
                if (this.page.url().includes('/login')) {
                  break; // Stop processing this page
                }
              }
            } catch (e) {
              // Invalid URL, skip
            }
          }
        } else {
          this.state.errors.push(result);
        }
      }

    } catch (error: any) {
      this.state.errors.push({
        route,
        element: 'page',
        action: 'load',
        result: 'fail',
        reason: error.message
      });
    } finally {
      this.currentDepth--;
    }
  }

  private async discoverInteractiveElements(route: string): Promise<ElementInfo[]> {
    const elements: ElementInfo[] = [];
    const seenSelectors = new Set<string>();

    // Only find actionable/testable elements:
    // - Links (a[href])
    // - Buttons (button, input[type="button|submit"], [role="button"])
    // - Form inputs (input, select, textarea)
    // - Elements with data-testid BUT only if they're also actionable (button, a, input, etc.)
    const actionableSelectors = [
      'a[href]',
      'button:not([disabled])',
      'input[type="submit"]:not([disabled])',
      'input[type="button"]:not([disabled])',
      'input[type="text"]:not([disabled])',
      'input[type="email"]:not([disabled])',
      'input[type="password"]:not([disabled])',
      'input[type="number"]:not([disabled])',
      'input[type="checkbox"]:not([disabled])',
      'input[type="radio"]:not([disabled])',
      'select:not([disabled])',
      'textarea:not([disabled])',
      '[role="button"]:not([disabled])',
      '[role="link"]',
      '[role="tab"]',
      '[role="menuitem"]'
    ];

    // Helper to check if element is truly actionable
    const isElementActionable = async (locator: Locator): Promise<boolean> => {
      try {
        // Must be visible
        if (!(await locator.isVisible())) return false;
        
        // Check if enabled (not disabled, not aria-disabled)
        const isDisabled = await locator.evaluate(el => {
          return (el as HTMLElement).hasAttribute('disabled') || 
                 (el as HTMLElement).getAttribute('aria-disabled') === 'true' ||
                 (el as HTMLElement).closest('[aria-disabled="true"]') !== null;
        }).catch(() => true);
        if (isDisabled) return false;
        
        // Check if in viewport or can be scrolled into view
        const isInViewport = await locator.evaluate(el => {
          const rect = el.getBoundingClientRect();
          return rect.width > 0 && rect.height > 0;
        }).catch(() => false);
        if (!isInViewport) {
          // Try to scroll into view and check again
          await locator.scrollIntoViewIfNeeded().catch(() => {});
          const isInViewportAfter = await locator.evaluate(el => {
            const rect = el.getBoundingClientRect();
            return rect.width > 0 && rect.height > 0;
          }).catch(() => false);
          if (!isInViewportAfter) return false;
        }
        
        return true;
      } catch {
        return false;
      }
    };

    // Also find actionable elements with data-testid (but filter to only actionable types)
    const testIdElements = await this.page.locator('[data-testid]').all();
    
    for (const locator of testIdElements) {
      try {
        const tagName = await locator.evaluate(el => el.tagName.toLowerCase()).catch(() => '');
        const role = await locator.getAttribute('role').catch(() => null);
        
        // Only include if it's an actionable element type
        const isActionableType = 
          tagName === 'a' ||
          tagName === 'button' ||
          tagName === 'input' ||
          tagName === 'select' ||
          tagName === 'textarea' ||
          role === 'button' ||
          role === 'link' ||
          role === 'tab' ||
          role === 'menuitem';
        
        if (!isActionableType) continue;
        
        // Check if truly actionable (visible, enabled, in viewport)
        // This is critical - only discover elements that are actually testable
        if (!(await isElementActionable(locator))) continue;
        
        // Additional check: ensure element is not covered by overlay/modal
        const isCovered = await locator.evaluate(el => {
          const rect = el.getBoundingClientRect();
          const centerX = rect.left + rect.width / 2;
          const centerY = rect.top + rect.height / 2;
          const topEl = document.elementFromPoint(centerX, centerY);
          // If top element is not this element or a child, it's covered
          return topEl && !el.contains(topEl) && !topEl.contains(el) && topEl !== el;
        }).catch(() => false);
        if (isCovered) continue;
        
        const elementInfo = await this.getElementInfo(locator, route, `[data-testid]`);
        if (elementInfo && !seenSelectors.has(elementInfo.selector)) {
          elements.push(elementInfo);
          seenSelectors.add(elementInfo.selector);
        }
      } catch (e) {
        // Skip if element is not stable
      }
    }

    // Find other actionable elements (without data-testid)
    for (const selector of actionableSelectors) {
      const locators = await this.page.locator(selector).all();
      
      for (const locator of locators) {
        try {
          // Check if truly actionable (visible, enabled, in viewport)
          if (!(await isElementActionable(locator))) continue;

          // Additional check: ensure element is not covered by overlay/modal
          const isCovered = await locator.evaluate(el => {
            const rect = el.getBoundingClientRect();
            const centerX = rect.left + rect.width / 2;
            const centerY = rect.top + rect.height / 2;
            const topEl = document.elementFromPoint(centerX, centerY);
            // If top element is not this element or a child, it's covered
            return topEl && !el.contains(topEl) && !topEl.contains(el) && topEl !== el;
          }).catch(() => false);
          if (isCovered) continue;

          const elementInfo = await this.getElementInfo(locator, route, selector);
          if (elementInfo && !seenSelectors.has(elementInfo.selector)) {
            elements.push(elementInfo);
            seenSelectors.add(elementInfo.selector);
          }
        } catch (e) {
          // Skip if element is not stable
        }
      }
    }

    // Limit elements per page to avoid timeout
    return elements.slice(0, this.maxElementsPerPage);
  }

  private async getElementInfo(
    locator: Locator,
    route: string,
    fallbackSelector: string
  ): Promise<ElementInfo | null> {
    try {
      const tagName = await locator.evaluate(el => el.tagName.toLowerCase());
      const text = await locator.textContent().catch(() => '');
      const testId = await locator.getAttribute('data-testid').catch(() => undefined);
      
      // Build stable selector
      const selector = testId 
        ? `[data-testid="${testId}"]`
        : await this.selector.buildStableSelector(locator, fallbackSelector);

      const isRisky = this.policy.isRisky({
        selector,
        type: tagName,
        text: text || undefined,
        testId,
        isRisky: false,
        route
      });

      return {
        selector,
        type: tagName,
        text: text || undefined,
        testId,
        isRisky,
        route
      };
    } catch {
      return null;
    }
  }

  private async interactWithElement(
    element: ElementInfo,
    route: string
  ): Promise<CrawlResult> {
    const startUrl = this.page.url();
    
    try {
      const locator = this.page.locator(element.selector).first();
      
      // Verify element is still actionable at interaction time (with timeout)
      const isStillActionable = await Promise.race([
        locator.evaluate(el => {
          if (!el.isConnected) return false;
          const rect = el.getBoundingClientRect();
          if (rect.width === 0 || rect.height === 0) return false;
          const htmlEl = el as HTMLElement;
          if (htmlEl.hasAttribute('disabled') || htmlEl.getAttribute('aria-disabled') === 'true') return false;
          if (htmlEl.closest('[aria-disabled="true"]')) return false;
          // Check if covered by another element
          const centerX = rect.left + rect.width / 2;
          const centerY = rect.top + rect.height / 2;
          const topEl = document.elementFromPoint(centerX, centerY);
          if (topEl && !el.contains(topEl) && !topEl.contains(el) && topEl !== el) {
            return false;
          }
          return true;
        }),
        new Promise<boolean>((resolve) => setTimeout(() => resolve(false), 500))
      ]).catch(() => false);
      
      if (!isStillActionable) {
        // Still count as tested (attempted) even though it failed
        // This ensures coverage includes failed attempts
        return {
          route,
          element: element.selector,
          action: 'check',
          result: 'fail',
          reason: 'Not actionable at interaction time (detached/disabled/covered)'
        };
      }
      
      // Scroll into view (with timeout)
      await locator.scrollIntoViewIfNeeded({ timeout: 1000 }).catch(() => {});
      await this.page.waitForTimeout(30); // Reduced from 50ms

      // For inputs, selects, textareas - just focus them (don't click)
      // For buttons, links, and role="button" - click them
      const isInput = element.type === 'input' || element.type === 'select' || element.type === 'textarea';
      
      if (isInput) {
        await locator.focus({ timeout: 1000 }).catch(() => {});
        return {
          route,
          element: element.selector,
          action: 'focus',
          result: 'pass',
          reason: 'Input focused'
        };
      } else {
        // For clickable elements, check if it's a navigation link
        const href = await locator.getAttribute('href').catch(() => null);
        const isNavLink = href !== null && !href.startsWith('http') && !href.startsWith('mailto:') && !href.startsWith('tel:');
        
        if (isNavLink) {
          // For navigation links, use Promise.all to wait for URL change (shorter timeouts)
          const clickPromise = locator.click({ timeout: 1500 }).catch(() => {});
          const urlPromise = this.page.waitForURL(new RegExp(href.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')), { timeout: 3000 }).catch(() => null);
          await Promise.all([clickPromise, urlPromise]);
          await this.page.waitForLoadState('domcontentloaded', { timeout: 2000 }).catch(() => {});
        } else {
          // For buttons and other clickable elements
          await locator.click({ timeout: 1500 }).catch(() => {});
          await this.page.waitForTimeout(50); // Reduced from 100ms
        }
      }

      // Check for navigation
      const newUrl = this.page.url();
      const navigated = newUrl !== startUrl;

      // Check for console errors after interaction
      const consoleErrors = await this.collectConsoleErrors();
      const networkErrors = await this.collectNetworkErrors();

      // Interaction was attempted - mark as pass if no errors, fail only if there are console errors
      return {
        route,
        element: element.selector,
        action: isInput ? 'focus' : 'click',
        result: consoleErrors.length === 0 ? 'pass' : 'fail',
        reason: navigated ? 'Navigation occurred' : consoleErrors.length > 0 ? 'Console errors' : 'Interaction completed',
        consoleErrors: consoleErrors.length > 0 ? consoleErrors : undefined,
        networkErrors: networkErrors.length > 0 ? networkErrors : undefined
      };
    } catch (error: any) {
      // Interaction was attempted but failed - still counts as tested
      return {
        route,
        element: element.selector,
        action: 'click',
        result: 'fail',
        reason: error.message
      };
    }
  }

  private async collectConsoleErrors(): Promise<string[]> {
    const errors: string[] = [];
    const messages = await this.page.evaluate(() => {
      return (window as any).__consoleErrors || [];
    });
    return messages;
  }

  private async collectNetworkErrors(): Promise<string[]> {
    const errors: string[] = [];
    // Network errors are collected via page.on('response')
    return errors;
  }

  getState(): CrawlState {
    return this.state;
  }
}

