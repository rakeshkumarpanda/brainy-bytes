// auth-token.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run auth-token.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 6 };
const B = 'http://localhost:3333';
const users = ['ravi', 'fatima'];
let token;

export default function () {
  if (!token) {
    const u = users[(__VU - 1) % users.length];
    token = http.post(`${B}/api/login`, JSON.stringify({ username: u, password: 'pass123' }),
      { headers: { 'Content-Type': 'application/json' } }).json('token');
    console.log(`VU ${__VU} logged in as ${u}`);
  }
  const me = http.get(`${B}/api/me`, { headers: { Authorization: `Bearer ${token}` } });
  check(me, { 'token works': (r) => r.status === 200 });
}
