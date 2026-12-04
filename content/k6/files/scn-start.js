// scn-start.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run scn-start.js
import http from 'k6/http';
import exec from 'k6/execution';

export const options = {
  scenarios: {
    steady: { executor: 'constant-vus', vus: 2, duration: '5s' },
    rush: {
      executor: 'constant-arrival-rate',
      rate: 20, timeUnit: '1s', duration: '2s',
      preAllocatedVUs: 5,
      startTime: '2s',
      exec: 'rush',
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}

export function rush() {
  const res = http.get('http://localhost:3333/api/heavy');
  if (exec.scenario.iterationInTest === 0) {
    console.log(`first rush iteration in scenario ${exec.scenario.name}`);
  }
}
