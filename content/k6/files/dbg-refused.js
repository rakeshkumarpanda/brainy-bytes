// dbg-refused.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run dbg-refused.js
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3999/api/menu');
  console.log(res.status, res.error_code, res.error);
}
