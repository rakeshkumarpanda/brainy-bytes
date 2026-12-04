// auth-hard.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run auth-hard.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };

export default function () {
  const res = http.post('http://localhost:3333/login', {
    csrf: '4b1c9d2e7f001122',
    username: 'asha',
    password: 'pass123',
  });
  check(res, { 'logged in': (r) => r.status === 200 });
  console.log(`status ${res.status}: ${res.html().find('p').text()}`);
}
