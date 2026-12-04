// hello-cafe.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run hello-cafe.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3333/api/health');
  console.log(`status ${res.status}, body ${res.body}`);
}
