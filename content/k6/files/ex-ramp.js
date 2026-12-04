// ex-ramp.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ex-ramp.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    morning: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '2s', target: 6 },
        { duration: '2s', target: 6 },
        { duration: '1s', target: 0 },
      ],
      gracefulRampDown: '1s',
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.3);
}
