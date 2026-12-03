// first-look.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run first-look.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = { vus: 5, duration: '3s' };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'menu loaded': (r) => r.status === 200 });
  sleep(0.5);
}
