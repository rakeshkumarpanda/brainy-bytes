// scn-pick.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run scn-pick.js
import http from 'k6/http';

export const options = {
  scenarios: {
    api: { executor: 'shared-iterations', vus: 1, iterations: 2, exec: 'api' },
    checkout: { executor: 'shared-iterations', vus: 1, iterations: 3, exec: 'checkout' },
  },
};

export function api() { http.get('http://localhost:3333/api/menu'); }
export function checkout() { http.get('http://localhost:3333/api/health'); }
