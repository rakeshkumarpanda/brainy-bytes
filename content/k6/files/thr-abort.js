// thr-abort.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run thr-abort.js
import http from 'k6/http';

export const options = {
  vus: 10,
  duration: '30s',
  thresholds: {
    http_req_duration: [{
      threshold: 'p(95)<300',
      abortOnFail: true,
      delayAbortEval: '2s',
    }],
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=400');
}
