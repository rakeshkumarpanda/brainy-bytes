// chk-gate.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run chk-gate.js
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 1,
  iterations: 30,
  thresholds: { checks: ['rate>0.99'] },
};

export default function () {
  const res = http.get('http://localhost:3333/api/flaky');
  check(res, { 'status is 200': (r) => r.status === 200 });
}
