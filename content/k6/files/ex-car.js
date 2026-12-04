// ex-car.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ex-car.js
import http from 'k6/http';

export const options = {
  scenarios: {
    steady_orders: {
      executor: 'constant-arrival-rate',
      rate: 10,
      timeUnit: '1s',
      duration: '3s',
      preAllocatedVUs: 2,
      maxVUs: 5,
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
