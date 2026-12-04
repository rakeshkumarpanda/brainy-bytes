// http-query.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-query.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.query('http://localhost:3333/api/search',
    JSON.stringify({ term: 'lassi' }),
    { headers: { 'Content-Type': 'application/json' } });
  console.log(`${res.status} ${res.body}`);
}
