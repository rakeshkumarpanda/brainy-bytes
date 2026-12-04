// ex-shared.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ex-shared.js
import http from 'k6/http';
import { sleep } from 'k6';
import exec from 'k6/execution';

export const options = {
  scenarios: {
    worksheets: {
      executor: 'shared-iterations',
      vus: 2,
      iterations: 8,
      maxDuration: '30s',
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(exec.vu.idInTest === 1 ? 0.2 : 0.6);
  console.log(`VU ${exec.vu.idInTest} did iteration ${exec.scenario.iterationInTest}`);
}
