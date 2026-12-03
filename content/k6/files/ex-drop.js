// ex-drop.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ex-drop.js
import http from 'k6/http';

export const options = {
  scenarios: {
    rush: {
      executor: 'constant-arrival-rate',
      rate: 20, timeUnit: '1s', duration: '3s',
      preAllocatedVUs: 3,
      maxVUs: 5,
    },
  },
  thresholds: {
    dropped_iterations: ['count<1'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=500');
}
