// prof-smoke.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run prof-smoke.js
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 2,
  iterations: 6,
  thresholds: {
    checks: ['rate==1'],
    http_req_failed: ['rate==0'],
  },
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'status 200': (r) => r.status === 200, 'has dosa': (r) => r.body.includes('Dosa') });
}
