// life-setup.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run life-setup.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 4 };
const BASE = 'http://localhost:3333';
const JSON_HEADERS = { 'Content-Type': 'application/json' };

export function setup() {
  const res = http.post(`${BASE}/api/login`, JSON.stringify({ username: 'asha', password: 'pass123' }), { headers: JSON_HEADERS });
  check(res, { 'logged in': (r) => r.status === 200 });
  return { token: res.json('token') };
}

export default function (data) {
  const res = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 5, qty: 1 }),
    { headers: { ...JSON_HEADERS, Authorization: `Bearer ${data.token}` } });
  check(res, { 'order placed': (r) => r.status === 201 });
  console.log(`VU ${__VU} ordered ${res.json('item')}, order ${res.json('id')}`);
}

export function teardown(data) {
  const res = http.get(`${BASE}/api/health`);
  console.log(`teardown: kitchen now ${res.body}`);
}
