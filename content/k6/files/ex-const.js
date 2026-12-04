// ex-const.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ex-const.js
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    lunch_crowd: {
      executor: 'constant-vus',
      vus: 5,
      duration: '3s',
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
