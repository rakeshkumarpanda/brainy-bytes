// ci-abort.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ci-abort.js
import http from 'k6/http';
import exec from 'k6/execution';

export const options = { vus: 1, iterations: 3 };

export default function () {
  const res = http.get('http://localhost:3333/api/health');
  if (res.status !== 200) {
    exec.test.abort('the cafe is down');
  }
  if (exec.scenario.iterationInTest === 1) {
    exec.test.abort('demo: abort on the second iteration');
  }
}
