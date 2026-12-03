// scn-env.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run scn-env.js
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    veg: { executor: 'shared-iterations', vus: 1, iterations: 2, env: { VEG: 'true' } },
    all: { executor: 'shared-iterations', vus: 1, iterations: 2, env: { VEG: 'false' } },
  },
};

export default function () {
  const url = __ENV.VEG === 'true'
    ? 'http://localhost:3333/api/menu?veg=true'
    : 'http://localhost:3333/api/menu';
  const res = http.get(url);
  check(res, { 'menu has items': (r) => r.json().length > 0 });
  console.log(`${__ENV.VEG === 'true' ? 'veg' : 'all'} menu: ${res.json().length} items`);
}
