// ci-fail.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ci-fail.js
import http from 'k6/http';
import exec from 'k6/execution';

export const options = { vus: 1, iterations: 3 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  if (!res.body.includes('Dosa')) {
    exec.test.fail('menu has no dosa');
  }
  if (exec.scenario.iterationInTest === 0) {
    exec.test.fail('demo: mark this run as failed');
  }
}
