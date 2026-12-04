// ci-gate.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ci-gate.js
import http from 'k6/http';

export const options = {
  vus: 2,
  iterations: 6,
  thresholds: {
    http_req_duration: ['p(95)<300'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow');
}
