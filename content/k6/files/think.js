// think.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run think.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 3, duration: '6s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1 + Math.random() * 2);
}
