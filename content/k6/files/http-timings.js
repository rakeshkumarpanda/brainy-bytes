// http-timings.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-timings.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  for (let i = 1; i <= 2; i++) {
    const t = http.get('http://localhost:3333/api/menu').timings;
    console.log(`request ${i}: connecting ${t.connecting.toFixed(2)} ms, waiting ${t.waiting.toFixed(2)} ms, duration ${t.duration.toFixed(2)} ms`);
  }
}
