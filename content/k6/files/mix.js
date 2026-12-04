// mix.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run mix.js
import http from 'k6/http';
import { Counter } from 'k6/metrics';

const browse = new Counter('journey_browse');
const search = new Counter('journey_search');
const dish = new Counter('journey_dish');

export const options = { vus: 5, iterations: 400 };

export default function () {
  const roll = Math.random() * 100;
  if (roll < 70) {
    http.get('http://localhost:3333/api/menu');
    browse.add(1);
  } else if (roll < 90) {
    http.get('http://localhost:3333/api/search?q=dosa');
    search.add(1);
  } else {
    http.get('http://localhost:3333/api/menu/4');
    dish.add(1);
  }
}
