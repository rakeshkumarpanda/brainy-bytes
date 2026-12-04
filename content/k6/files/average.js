// average.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run average.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '2s', target: 10 },
    { duration: '6s', target: 10 },
    { duration: '2s', target: 0 },
  ],
  thresholds: { http_req_duration: ['p(95)<200'] },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1);
}
