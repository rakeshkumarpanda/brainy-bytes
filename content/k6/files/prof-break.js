// prof-break.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run prof-break.js
import http from 'k6/http';

export const options = {
  scenarios: {
    breakpoint: {
      executor: 'ramping-arrival-rate',
      startRate: 10, timeUnit: '1s',
      preAllocatedVUs: 20, maxVUs: 60,
      stages: [{ duration: '10s', target: 200 }],
    },
  },
  thresholds: {
    http_req_duration: [{ threshold: 'p(95)<150', abortOnFail: true, delayAbortEval: '2s' }],
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');
}
