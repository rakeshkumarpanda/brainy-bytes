// first-flags.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run first-flags.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 5, duration: '10s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  console.log(`VU ${__VU} finished iteration ${__ITER}`);
  sleep(0.5);
}
