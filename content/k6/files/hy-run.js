// hy-run.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run hy-run.js
import http from 'k6/http';
import { browser } from 'k6/browser';
import { check } from 'k6';

export const options = {
  scenarios: {
    orders: {
      executor: 'constant-arrival-rate',
      rate: 60, timeUnit: '1s', duration: '5s',
      preAllocatedVUs: 10, maxVUs: 30,
      exec: 'orders',
    },
    visitor: {
      executor: 'per-vu-iterations',
      vus: 1, iterations: 2,
      startTime: '1s',
      exec: 'visit',
      options: { browser: { type: 'chromium' } },
    },
  },
  thresholds: {
    'http_req_duration{scenario:orders}': ['p(95)<300'],
    'browser_web_vital_lcp{url:http://localhost:3333/}': ['p(75)<2500'],
  },
};

export function orders() {
  http.get('http://localhost:3333/api/heavy');
}

export async function visit() {
  const page = await browser.newPage();
  try {
    await page.goto('http://localhost:3333/');
    check(await page.locator('#menu li').count(), { 'six dishes shown': (n) => n === 6 });
    await page.waitForTimeout(500);
  } finally {
    await page.close();
  }
}
