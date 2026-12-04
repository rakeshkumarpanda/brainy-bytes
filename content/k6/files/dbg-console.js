// dbg-console.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run dbg-console.js
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const res = http.post('http://localhost:3333/api/login',
    JSON.stringify({ username: 'asha', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  console.log('status', res.status);
  console.log('content type', res.headers['Content-Type']);
  console.log('keys', Object.keys(res.json()));
}
