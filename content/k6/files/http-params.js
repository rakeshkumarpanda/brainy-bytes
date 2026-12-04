// http-params.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-params.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3333/api/slow?ms=1500', {
    headers: { 'X-Test-Run': 'k6-course' },
    tags: { name: 'slow-endpoint' },
    timeout: '1s',
  });
  console.log(`status ${res.status}, error "${res.error}", code ${res.error_code}`);
}
