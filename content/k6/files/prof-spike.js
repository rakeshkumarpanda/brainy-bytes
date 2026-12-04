// prof-spike.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run prof-spike.js
import http from 'k6/http';

export const options = {
  stages: [
    { duration: '1s', target: 2 },
    { duration: '1s', target: 30 },
    { duration: '2s', target: 30 },
    { duration: '1s', target: 2 },
  ],
  thresholds: {
    'http_req_duration': ['p(95)<150'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');
}
