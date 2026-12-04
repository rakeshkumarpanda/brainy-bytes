// scn-two.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run scn-two.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    browsers: {
      executor: 'constant-vus',
      vus: 4,
      duration: '4s',
      exec: 'browse',
      tags: { journey: 'browse' },
    },
    buyers: {
      executor: 'per-vu-iterations',
      vus: 2,
      iterations: 3,
      exec: 'buy',
      tags: { journey: 'buy' },
    },
  },
  thresholds: {
    'http_req_duration{journey:buy}': ['p(95)<300'],
    'http_req_duration{journey:browse}': ['p(95)<100'],
    'http_req_failed{journey:buy}': ['rate<0.01'],
  },
};

export function browse() {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}

export function buy() {
  http.post('http://localhost:3333/api/orders', JSON.stringify({ item: 3, qty: 1 }),
    { headers: { 'Content-Type': 'application/json' } });
  sleep(1);
}
