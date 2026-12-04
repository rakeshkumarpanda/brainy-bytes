// neck-steps.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run neck-steps.js
import http from 'k6/http';
import { sleep } from 'k6';
import { Trend } from 'k6/metrics';

const queue = new Trend('cafe_queue');

const step = (rate, start) => ({
  executor: 'constant-arrival-rate', rate, timeUnit: '1s', duration: '4s',
  preAllocatedVUs: 40, maxVUs: 200, startTime: start, exec: 'order',
});

export const options = {
  scenarios: {
    r40: step(40, '0s'),
    r80: step(80, '4s'),
    r120: step(120, '8s'),
    watch: { executor: 'constant-vus', vus: 1, duration: '12s', exec: 'watch' },
  },
  thresholds: {
    'http_reqs{scenario:r40}': ['count>=0'],
    'http_reqs{scenario:r80}': ['count>=0'],
    'http_reqs{scenario:r120}': ['count>=0'],
    'http_req_duration{scenario:r40}': ['p(95)>=0'],
    'http_req_duration{scenario:r80}': ['p(95)>=0'],
    'http_req_duration{scenario:r120}': ['p(95)>=0'],
    'cafe_queue{phase:r40}': ['max>=0'],
    'cafe_queue{phase:r80}': ['max>=0'],
    'cafe_queue{phase:r120}': ['max>=0'],
  },
};

export function order() {
  http.get('http://localhost:3333/api/heavy');
}

const t0 = Date.now();
export function watch() {
  const h = http.get('http://localhost:3333/api/health', { tags: { name: 'health' } }).json();
  const s = (Date.now() - t0) / 1000;
  queue.add(h.queued, { phase: s < 4 ? 'r40' : s < 8 ? 'r80' : 'r120' });
  sleep(0.25);
}
