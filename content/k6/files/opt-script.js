// opt-script.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run opt-script.js
import http from 'k6/http';
import exec from 'k6/execution';

export const options = { vus: 10, iterations: 20 };

export default function () {
  const res = http.get('http://localhost:3333/api/health');
  if (exec.scenario.iterationInTest === 0) {
    const s = exec.test.options.scenarios.default;
    console.log(`vus=${s.vus} iterations=${s.iterations} user agent=${res.request.headers['User-Agent']}`);
  }
}
