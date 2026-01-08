/**
 * Global setup for Playwright tests
 * Verifies API is accessible with retries
 */
import { FullConfig } from '@playwright/test';

async function globalSetup(config: FullConfig) {
  const fs = require('fs');
  const path = require('path');
  const testResultsDir = path.join(process.cwd(), 'test-results');
  if (!fs.existsSync(testResultsDir)) {
    fs.mkdirSync(testResultsDir, { recursive: true });
  }

  // Determine API URL - try env var first, then default
  const API_BASE_URL = process.env.API_BASE_URL;
  const API_URL = API_BASE_URL || 'http://localhost:8000';
  console.log(`Checking API reachability at: ${API_URL}`);

  const https = require('https');
  const http = require('http');
  
  const apiUrl = new URL(API_URL);
  const client = apiUrl.protocol === 'https:' ? https : http;
  
  // Retry logic: try /openapi.json first, then /health, up to 30 seconds
  const maxRetries = 30;
  const retryDelay = 1000; // 1 second
  
  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    // Try /openapi.json first (FastAPI default), then /health as fallback
    const openApiUrl = `${API_URL}/openapi.json`;
    const healthUrl = `${API_URL}/health`;
    
    const success = await new Promise<boolean>((resolve) => {
      let resolved = false;
      
      // Try /openapi.json first
      const req = client.get(openApiUrl, (res: any) => {
        if (!resolved && res.statusCode === 200) {
          resolved = true;
          resolve(true);
        } else if (!resolved) {
          // Try /health as fallback
          const healthReq = client.get(healthUrl, (healthRes: any) => {
            if (!resolved && healthRes.statusCode === 200) {
              resolved = true;
              resolve(true);
            } else if (!resolved) {
              resolved = true;
              resolve(false);
            }
          });
          
          healthReq.on('error', () => {
            if (!resolved) {
              resolved = true;
              resolve(false);
            }
          });
          
          healthReq.setTimeout(5000, () => {
            healthReq.destroy();
            if (!resolved) {
              resolved = true;
              resolve(false);
            }
          });
        }
      });
      
      req.on('error', () => {
        // Try /health as fallback
        const healthReq = client.get(healthUrl, (healthRes: any) => {
          if (!resolved && healthRes.statusCode === 200) {
            resolved = true;
            resolve(true);
          } else if (!resolved) {
            resolved = true;
            resolve(false);
          }
        });
        
        healthReq.on('error', () => {
          if (!resolved) {
            resolved = true;
            resolve(false);
          }
        });
        
        healthReq.setTimeout(5000, () => {
          healthReq.destroy();
          if (!resolved) {
            resolved = true;
            resolve(false);
          }
        });
      });
      
      req.setTimeout(5000, () => {
        req.destroy();
        if (!resolved) {
          resolved = true;
          resolve(false);
        }
      });
    });
    
    if (success) {
      console.log(`✓ API is accessible at ${API_URL} (attempt ${attempt}/${maxRetries})`);
      return;
    }
    
    if (attempt < maxRetries) {
      process.stdout.write('.');
      await new Promise(resolve => setTimeout(resolve, retryDelay));
    }
  }
  
  // All retries failed
  console.error('');
  console.error(`✗ API is not accessible at ${API_URL} after ${maxRetries} attempts`);
  console.error('');
  console.error('API is not running on http://localhost:8000. Start the API server before running E2E.');
  console.error('');
  console.error('Options:');
  console.error('  1. Docker: docker compose up -d api');
  console.error('  2. Local:  cd services/api && ENVIRONMENT=dev E2E_SEED=true python -m uvicorn app.main:app --port 8000');
  console.error('');
  console.error('After starting, ensure test data is seeded:');
  console.error('  docker compose exec api python test_seed.py');
  console.error('  or set E2E_SEED=true when starting API');
  
  throw new Error(`API is not running on ${API_URL}. Start the API server before running E2E.`);
}

export default globalSetup;

