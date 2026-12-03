// chk-many.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run chk-many.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, duration: '3s' };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, {
    'status is 200': (r) => r.status === 200,
    'is JSON': (r) => r.headers['Content-Type'] === 'application/json',
    'six dishes': (r) => r.json().length === 6,
    'under 200 ms': (r) => r.timings.duration < 200,
  });
}
