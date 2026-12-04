// sum-stats.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run sum-stats.js
import http from 'k6/http';

export const options = {
  vus: 2,
  iterations: 20,
  summaryTrendStats: ['avg', 'p(95)', 'p(99)', 'max', 'count'],
  summaryTimeUnit: 'ms',
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=120');
}
