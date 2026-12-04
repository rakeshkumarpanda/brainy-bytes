// http-batch.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-batch.js
import http from 'k6/http';

export const options = { iterations: 1 };
const B = 'http://localhost:3333';

export default function () {
  let t0 = Date.now();
  http.get(`${B}/api/slow?ms=300`);
  http.get(`${B}/api/slow?ms=300`);
  http.get(`${B}/api/slow?ms=300`);
  console.log(`one by one: ${Date.now() - t0} ms`);

  t0 = Date.now();
  const res = http.batch([
    ['GET', `${B}/api/slow?ms=300`],
    ['GET', `${B}/api/slow?ms=300`],
    ['GET', `${B}/api/slow?ms=300`],
  ]);
  console.log(`batch: ${Date.now() - t0} ms, statuses ${res.map((r) => r.status).join(' ')}`);
}
