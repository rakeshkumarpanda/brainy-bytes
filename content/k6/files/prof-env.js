// prof-env.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run prof-env.js
import http from 'k6/http';
import { sleep } from 'k6';

const PROFILES = {
  smoke: [{ duration: '2s', target: 2 }],
  average: [{ duration: '1s', target: 5 }, { duration: '3s', target: 5 }, { duration: '1s', target: 0 }],
  stress: [{ duration: '1s', target: 10 }, { duration: '3s', target: 10 }, { duration: '1s', target: 0 }],
};

export const options = {
  stages: PROFILES[__ENV.PROFILE || 'smoke'],
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
