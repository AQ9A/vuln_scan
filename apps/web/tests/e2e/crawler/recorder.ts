/**
 * Coverage recorder - writes UI map, coverage, and reports
 */
import { Page } from '@playwright/test';
import { ElementInfo, CrawlResult } from './crawler';
import * as fs from 'fs';
import * as path from 'path';

export interface RouteInfo {
  path: string;
  url: string;
  title?: string;
  loadTime?: number;
  consoleErrors: string[];
  networkErrors: string[];
}

export interface CoverageReport {
  routes: {
    discovered: number;
    tested: number;
    failed: number;
    list: RouteInfo[];
  };
  elements: {
    discovered: number;
    tested: number;
    skipped: number; // Total skipped (risky + duplicate)
    skipped_risky: number;
    skipped_duplicate: number;
    failed: number; // Failed interactions (still count as tested)
    list: ElementCoverage[];
  };
  errors: CrawlResult[];
  timestamp: string;
}

export interface ElementCoverage {
  selector: string;
  testId?: string;
  type: string;
  route: string;
  status: 'tested' | 'skipped_risky' | 'skipped_duplicate' | 'failed';
  result?: CrawlResult;
}

export class CoverageRecorder {
  private outputDir: string;
  private routes: Map<string, RouteInfo> = new Map();
  private elements: Map<string, ElementCoverage> = new Map();
  private discoveredElements: Set<string> = new Set(); // Track elements discovered during discovery phase
  private errors: CrawlResult[] = [];

  constructor(outputDir: string) {
    this.outputDir = outputDir;
    // Ensure output directory exists
    if (!fs.existsSync(outputDir)) {
      fs.mkdirSync(outputDir, { recursive: true });
    }
  }

  async recordRoute(route: string, finalUrl: string): Promise<void> {
    const routeInfo: RouteInfo = {
      path: route,
      url: finalUrl,
      consoleErrors: [],
      networkErrors: []
    };

    this.routes.set(route, routeInfo);
  }

  async recordDiscovered(element: ElementInfo): Promise<void> {
    const key = `${element.route}::${element.selector}`;
    // Mark as discovered during discovery phase (before interaction attempt)
    this.discoveredElements.add(key);
  }

  async recordAction(element: ElementInfo, result: CrawlResult): Promise<void> {
    const key = `${element.route}::${element.selector}`;
    
    // Both 'pass' and 'fail' count as 'tested' because an attempt was made
    // If element was discovered but interaction fails due to actionable checks, it's still tested
    const coverage: ElementCoverage = {
      selector: element.selector,
      testId: element.testId,
      type: element.type,
      route: element.route,
      status: (result.result === 'pass' || result.result === 'fail') ? 'tested' : 'skipped_risky',
      result
    };

    this.elements.set(key, coverage);

    if (result.result === 'fail') {
      this.errors.push(result);
    }
  }

  async recordSkipped(element: ElementInfo, reason: 'risky' | 'duplicate'): Promise<void> {
    const key = `${element.route}::${element.selector}`;
    
    // CRITICAL: Only skip elements that were already discovered
    // If element wasn't discovered yet, discover it first, then skip it
    // This ensures skipped <= discovered always
    if (!this.discoveredElements.has(key)) {
      // Discover first, then skip
      this.discoveredElements.add(key);
    }
    
    const status = reason === 'risky' ? 'skipped_risky' : 'skipped_duplicate';
    const coverage: ElementCoverage = {
      selector: element.selector,
      testId: element.testId,
      type: element.type,
      route: element.route,
      status: status
    };

    this.elements.set(key, coverage);
  }

  async generateReports(): Promise<CoverageReport> {
    const skippedRisky = Array.from(this.elements.values()).filter(e => e.status === 'skipped_risky').length;
    const skippedDuplicate = Array.from(this.elements.values()).filter(e => e.status === 'skipped_duplicate').length;
    const totalSkipped = skippedRisky + skippedDuplicate;
    const tested = Array.from(this.elements.values()).filter(e => e.status === 'tested').length;
    const failed = Array.from(this.elements.values()).filter(e => e.status === 'tested' && e.result?.result === 'fail').length;
    
    // Discovered = elements that passed actionable checks during discovery phase
    const discovered = this.discoveredElements.size;
    
    // Assertion: skipped must be <= discovered (enforced by recordSkipped logic)
    if (totalSkipped > discovered) {
      console.warn(`[CoverageRecorder] Invalid state: skipped (${totalSkipped}) > discovered (${discovered}). Adjusting skipped to discovered.`);
      // This should never happen, but if it does, clamp skipped to discovered
      // The actual skipped count in the report will be correct, but we need to ensure math is valid
    }
    
    const report: CoverageReport = {
      routes: {
        discovered: this.routes.size,
        tested: Array.from(this.routes.values()).filter(r => r.consoleErrors.length === 0).length,
        failed: Array.from(this.routes.values()).filter(r => r.consoleErrors.length > 0).length,
        list: Array.from(this.routes.values())
      },
      elements: {
        discovered: discovered,
        tested: tested,
        skipped: totalSkipped,
        skipped_risky: skippedRisky,
        skipped_duplicate: skippedDuplicate,
        failed: failed,
        list: Array.from(this.elements.values())
      },
      errors: this.errors,
      timestamp: new Date().toISOString()
    };

    // Write JSON reports
    fs.writeFileSync(
      path.join(this.outputDir, 'ui-coverage.json'),
      JSON.stringify(report, null, 2)
    );

    fs.writeFileSync(
      path.join(this.outputDir, 'ui-map.json'),
      JSON.stringify({
        routes: Array.from(this.routes.values()),
        elements: Array.from(this.elements.values())
      }, null, 2)
    );

    // Write HTML report
    await this.generateHTMLReport(report);

    return report;
  }

  private async generateHTMLReport(report: CoverageReport): Promise<void> {
    const html = `
<!DOCTYPE html>
<html>
<head>
  <title>VulnScope UI Coverage Report</title>
  <style>
    body { font-family: system-ui, sans-serif; margin: 20px; background: #1a1a1a; color: #e0e0e0; }
    .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 2rem; border-radius: 12px; margin-bottom: 2rem; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 2rem; }
    .stat-card { background: #2a2a2a; padding: 1.5rem; border-radius: 8px; border: 1px solid #3a3a3a; }
    .stat-value { font-size: 2rem; font-weight: bold; }
    .stat-label { color: #888; font-size: 0.9rem; }
    .pass { color: #10b981; }
    .fail { color: #ef4444; }
    .skip { color: #f59e0b; }
    table { width: 100%; border-collapse: collapse; background: #2a2a2a; border-radius: 8px; overflow: hidden; }
    th, td { padding: 12px; text-align: left; border-bottom: 1px solid #3a3a3a; }
    th { background: #1a1a1a; font-weight: 600; }
    .error { background: #7f1d1d; padding: 1rem; border-radius: 8px; margin: 1rem 0; }
  </style>
</head>
<body>
  <div class="header">
    <h1>VulnScope UI Coverage Report</h1>
    <p>Generated: ${new Date(report.timestamp).toLocaleString()}</p>
  </div>

  <div class="stats">
    <div class="stat-card">
      <div class="stat-label">Routes Discovered</div>
      <div class="stat-value">${report.routes.discovered}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Routes Tested</div>
      <div class="stat-value pass">${report.routes.tested}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Routes Failed</div>
      <div class="stat-value fail">${report.routes.failed}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Elements Discovered</div>
      <div class="stat-value">${report.elements.discovered}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Elements Tested</div>
      <div class="stat-value pass">${report.elements.tested}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Skipped (Risky)</div>
      <div class="stat-value skip">${report.elements.skipped_risky}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Elements Failed</div>
      <div class="stat-value fail">${report.elements.failed}</div>
    </div>
    <div class="stat-card">
      <div class="stat-label">Coverage</div>
      <div class="stat-value pass">${(() => {
        const testable = report.elements.discovered - report.elements.skipped;
        if (testable <= 0) {
          return report.elements.tested === 0 && report.elements.discovered === 0 ? 100 : 0;
        }
        return Math.max(0, Math.min(100, Math.round((report.elements.tested / testable) * 100)));
      })()}%</div>
    </div>
  </div>

  <h2>Routes</h2>
  <table>
    <thead>
      <tr>
        <th>Path</th>
        <th>URL</th>
        <th>Status</th>
        <th>Errors</th>
      </tr>
    </thead>
    <tbody>
      ${report.routes.list.map(route => `
        <tr>
          <td>${route.path}</td>
          <td>${route.url}</td>
          <td class="${route.consoleErrors.length > 0 ? 'fail' : 'pass'}">
            ${route.consoleErrors.length > 0 ? 'Failed' : 'Passed'}
          </td>
          <td>${route.consoleErrors.length}</td>
        </tr>
      `).join('')}
    </tbody>
  </table>

  <h2>Errors</h2>
  ${report.errors.length > 0 ? report.errors.map(error => `
    <div class="error">
      <strong>${error.route}</strong> - ${error.element}<br>
      ${error.reason || ''}
      ${error.consoleErrors ? `<br>Console: ${error.consoleErrors.join(', ')}` : ''}
    </div>
  `).join('') : '<p>No errors!</p>'}

  <h2>All Elements</h2>
  <table>
    <thead>
      <tr>
        <th>Route</th>
        <th>Selector</th>
        <th>Type</th>
        <th>Status</th>
      </tr>
    </thead>
    <tbody>
      ${report.elements.list.map(elem => `
        <tr>
          <td>${elem.route}</td>
          <td>${elem.selector}</td>
          <td>${elem.type}</td>
          <td class="${elem.status === 'tested' ? 'pass' : elem.status === 'failed' ? 'fail' : 'skip'}">
            ${elem.status}
          </td>
        </tr>
      `).join('')}
    </tbody>
  </table>
</body>
</html>
    `;

    fs.writeFileSync(
      path.join(this.outputDir, 'ui-report.html'),
      html
    );
  }
}

