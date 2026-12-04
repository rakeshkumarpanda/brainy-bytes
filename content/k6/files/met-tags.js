// met-tags.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run met-tags.js
import http from 'k6/http';
import exec from 'k6/execution';

export const options = {
  vus: 2,
  duration: '3s',
  tags: { testid: 'cafe-course' },
  thresholds: {
    'http_req_duration{type:api}': ['p(95)>=0'],
    'http_req_duration{type:page}': ['p(95)>=0'],
  },
};

export default function () {
  exec.vu.metrics.tags.type = 'api';
  http.get('http://localhost:3333/api/menu');
  http.get('http://localhost:3333/api/menu/4');
  exec.vu.metrics.tags.type = 'page';
  http.get('http://localhost:3333/');
  delete exec.vu.metrics.tags.type;
}
