// mod-local.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run mod-local.js
import { login, order } from './lib/cafe.js';
import { sleep } from 'k6';

export const options = { vus: 2, iterations: 4 };

export default function () {
  const token = login('meera');
  const o = order(token, 4, 2);
  console.log(`VU ${__VU} ordered ${o.qty} x ${o.item}`);
  sleep(0.2);
}
