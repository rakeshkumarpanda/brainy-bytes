// wl-think.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run wl-think.js
import http from 'k6/http';
import { sleep } from 'k6';

function think(min, max) {
  return min + Math.random() * (max - min);
}

export const options = { vus: 3, duration: '4s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(think(0.5, 1.5));
  http.get('http://localhost:3333/api/search?q=dosa');
  sleep(think(0.5, 1.5));
}
