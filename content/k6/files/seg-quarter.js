// seg-quarter.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run seg-quarter.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 8, duration: '2s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
