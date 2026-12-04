// ci-pass.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ci-pass.js
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 2,
  iterations: 10,
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<300'],
    checks: ['rate==1'],
  },
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'menu is 200': (r) => r.status === 200 });
}
