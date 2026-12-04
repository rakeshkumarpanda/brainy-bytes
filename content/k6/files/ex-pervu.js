// ex-pervu.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ex-pervu.js
import http from 'k6/http';
import exec from 'k6/execution';
import { SharedArray } from 'k6/data';

const users = new SharedArray('users', () => ['asha', 'ravi', 'meera']);

export const options = {
  scenarios: {
    regulars: {
      executor: 'per-vu-iterations',
      vus: 3,
      iterations: 2,
    },
  },
};

export default function () {
  const name = users[exec.vu.idInTest - 1];
  const res = http.post('http://localhost:3333/api/login', JSON.stringify({ username: name, password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  console.log(`${name} login ${res.status}, iteration ${exec.vu.iterationInScenario + 1} of 2`);
}
