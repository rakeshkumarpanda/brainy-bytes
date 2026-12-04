// chk-flaky.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run chk-flaky.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 1, iterations: 30 };

export default function () {
  const res = http.get('http://localhost:3333/api/flaky');
  check(res, { 'status is 200': (r) => r.status === 200 });
}
