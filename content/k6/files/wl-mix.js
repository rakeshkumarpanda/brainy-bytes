// wl-mix.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run wl-mix.js
import http from 'k6/http';
import { group } from 'k6';

const MIX = [['browse', 70], ['search', 20], ['order', 10]];

function pick() {
  let r = Math.random() * 100;
  for (const [name, weight] of MIX) {
    if (r < weight) return name;
    r -= weight;
  }
  return MIX[0][0];
}

export const options = {
  vus: 5,
  iterations: 200,
  thresholds: {
    'http_reqs{group:::browse}': ['count>=0'],
    'http_reqs{group:::search}': ['count>=0'],
    'http_reqs{group:::order}': ['count>=0'],
  },
};

export default function () {
  const journey = pick();
  group(journey, () => {
    if (journey === 'browse') http.get('http://localhost:3333/api/menu');
    if (journey === 'search') http.get('http://localhost:3333/api/search?q=paneer');
    if (journey === 'order') http.get('http://localhost:3333/api/health');
  });
}
