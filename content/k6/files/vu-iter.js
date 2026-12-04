// vu-iter.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run vu-iter.js
import { sleep } from 'k6';

export const options = { vus: 2, iterations: 6 };

export default function () {
  console.log(`VU ${__VU} is running its iteration ${__ITER}`);
  sleep(0.2);
}
