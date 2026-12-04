// opt-stats.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run opt-stats.js
import http from 'k6/http';

export const options = {
  vus: 3,
  duration: '3s',
  summaryTrendStats: ['avg', 'p(50)', 'p(95)', 'p(99)', 'max'],
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
