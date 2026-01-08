/**
 * Crawler safety policies - defines what actions are safe vs risky
 */
import { ElementInfo } from './crawler';

export class CrawlerPolicy {
  private riskyKeywords = [
    'delete',
    'remove',
    'destroy',
    'clear',
    'reset',
    'irreversible',
    'permanent'
    // Removed 'danger' and 'warning' as they're too broad and catch legitimate UI elements
  ];

  private riskySelectors = [
    '[data-danger]',
    '[data-destructive]',
    '[aria-label*="delete" i]',
    '[aria-label*="remove" i]',
    'button.danger',
    'button.destructive',
    '.text-red-500',
    '.text-red-600',
    '.bg-red-500',
    '.bg-red-600'
  ];

  private allowedActions = [
    'navigate',
    'open',
    'view',
    'show',
    'expand',
    'collapse',
    'filter',
    'search',
    'export',
    'download',
    'preview',
    'select',
    'switch',
    'toggle'
  ];

  isRisky(element: ElementInfo): boolean {
    // Check by selector
    for (const riskySelector of this.riskySelectors) {
      if (element.selector.includes(riskySelector.replace(/[\[\]]/g, ''))) {
        return true;
      }
    }

    // Check by text content
    if (element.text) {
      const lowerText = element.text.toLowerCase();
      for (const keyword of this.riskyKeywords) {
        if (lowerText.includes(keyword)) {
          return true;
        }
      }
    }

    // Check by test ID
    if (element.testId) {
      const lowerTestId = element.testId.toLowerCase();
      for (const keyword of this.riskyKeywords) {
        if (lowerTestId.includes(keyword)) {
          return true;
        }
      }
    }

    // Check by type and context
    if (element.type === 'button' && element.text) {
      const lowerText = element.text.toLowerCase();
      if (lowerText.includes('delete') || lowerText.includes('remove')) {
        return true;
      }
    }

    return false;
  }

  isAllowed(element: ElementInfo): boolean {
    // All non-risky elements are allowed
    return !this.isRisky(element);
  }

  shouldSkip(element: ElementInfo, context: { route: string; depth: number }): boolean {
    // Skip if risky
    if (this.isRisky(element)) {
      return true;
    }

    // Skip if too deep
    if (context.depth > 10) {
      return true;
    }

    // Skip external links
    if (element.type === 'a' && element.text?.includes('http')) {
      return true;
    }

    return false;
  }
}

