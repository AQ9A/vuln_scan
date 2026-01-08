/**
 * Stable selector strategy for elements
 * Prefers data-testid, falls back to semantic selectors
 */
import { Locator } from '@playwright/test';

export class SelectorStrategy {
  async buildStableSelector(locator: Locator, fallback: string): Promise<string> {
    // Try data-testid first
    const testId = await locator.getAttribute('data-testid').catch(() => null);
    if (testId) {
      return `[data-testid="${testId}"]`;
    }

    // Try role
    const role = await locator.getAttribute('role').catch(() => null);
    if (role) {
      const text = await locator.textContent().catch(() => '');
      if (text && text.trim()) {
        return `[role="${role}"]:has-text("${text.trim().substring(0, 50)}")`;
      }
      return `[role="${role}"]`;
    }

    // Try aria-label
    const ariaLabel = await locator.getAttribute('aria-label').catch(() => null);
    if (ariaLabel) {
      return `[aria-label="${ariaLabel}"]`;
    }

    // Try id
    const id = await locator.getAttribute('id').catch(() => null);
    if (id) {
      return `#${id}`;
    }

    // Try class with text
    const text = await locator.textContent().catch(() => '');
    if (text && text.trim()) {
      const tagName = await locator.evaluate(el => el.tagName.toLowerCase()).catch(() => '');
      return `${tagName}:has-text("${text.trim().substring(0, 50)}")`;
    }

    // Fallback
    return fallback;
  }

  async getElementIdentifier(locator: Locator): Promise<string> {
    const testId = await locator.getAttribute('data-testid').catch(() => null);
    if (testId) return testId;

    const ariaLabel = await locator.getAttribute('aria-label').catch(() => null);
    if (ariaLabel) return ariaLabel;

    const text = await locator.textContent().catch(() => '');
    if (text && text.trim()) return text.trim().substring(0, 50);

    return 'unknown';
  }
}

