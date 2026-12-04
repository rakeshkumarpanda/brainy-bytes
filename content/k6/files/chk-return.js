// chk-return.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run chk-return.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 2 };
const H = { headers: { 'Content-Type': 'application/json' } };

export default function () {
  const pass = __ITER === 0 ? 'pass123' : 'oops';
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: pass }), H);
  const ok = check(login, { 'logged in': (r) => r.status === 200 }, { step: 'login' });
  if (!ok) {
    console.warn(`iteration ${__ITER}: login failed with ${login.status}, skipping the order`);
    return;
  }
  console.log(`iteration ${__ITER}: logged in, ordering now`);
}
