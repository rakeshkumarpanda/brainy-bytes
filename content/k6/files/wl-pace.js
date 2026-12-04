// wl-pace.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run wl-pace.js
import http from 'k6/http';
import { sleep } from 'k6';

const PACE = 2;

export const options = { vus: 4, duration: '6s' };

export default function () {
  const start = Date.now();
  http.get('http://localhost:3333/api/menu');
  http.get('http://localhost:3333/api/slow?ms=300');
  const used = (Date.now() - start) / 1000;
  sleep(Math.max(0, PACE - used));
}
