// data-shared.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run data-shared.js
import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';

const users = new SharedArray('cafe users', function () {
  return JSON.parse(open('./users.json'));
});

export const options = { vus: 3, iterations: 6 };

export default function () {
  const u = users[(exec.vu.idInTest - 1) % users.length];
  const res = http.post('http://localhost:3333/api/login', JSON.stringify(u), { headers: { 'Content-Type': 'application/json' } });
  check(res, { 'logged in': (r) => r.status === 200 });
  console.log(`VU ${exec.vu.idInTest} logged in as ${res.json('user')}`);
}
