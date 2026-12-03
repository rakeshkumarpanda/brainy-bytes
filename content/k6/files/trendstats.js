// trendstats.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run trendstats.js
import http from 'k6/http';

export const options = {
  vus: 4,
  iterations: 60,
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max', 'count'],
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=' + (__ITER % 10 === 0 ? 400 : 20));
}
