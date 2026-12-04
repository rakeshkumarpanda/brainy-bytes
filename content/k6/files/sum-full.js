// sum-full.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run sum-full.js
import http from 'k6/http';
import { group, check } from 'k6';

export const options = { vus: 2, iterations: 4 };

export default function () {
  group('browse', () => {
    check(http.get('http://localhost:3333/api/menu'), { 'menu 200': (r) => r.status === 200 });
  });
  group('search', () => {
    check(http.get('http://localhost:3333/api/search?q=dosa'), { 'search 200': (r) => r.status === 200 });
  });
}
