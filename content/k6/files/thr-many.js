// thr-many.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run thr-many.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  vus: 4,
  duration: '4s',
  thresholds: {
    http_req_duration: ['p(95)<300', 'avg<200', 'max<400'],
    http_reqs: ['rate>10'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=350');
  sleep(0.1);
}
