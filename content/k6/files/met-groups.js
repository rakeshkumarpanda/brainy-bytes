// met-groups.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run met-groups.js
import http from 'k6/http';
import { group, check } from 'k6';

export const options = { vus: 2, iterations: 4 };
const B = 'http://localhost:3333';
const H = { 'Content-Type': 'application/json' };

export default function () {
  group('browse', () => {
    check(http.get(`${B}/api/menu`), { 'menu 200': (r) => r.status === 200 });
  });
  let token;
  group('login', () => {
    const r = http.post(`${B}/api/login`, JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H });
    check(r, { 'logged in': (x) => x.status === 200 });
    token = r.json('token');
  });
  group('order', () => {
    const r = http.post(`${B}/api/orders`, JSON.stringify({ itemId: 1, qty: 1 }), { headers: { ...H, Authorization: `Bearer ${token}` } });
    check(r, { 'order 201': (x) => x.status === 201 });
  });
}
