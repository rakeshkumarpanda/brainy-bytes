// thr-tags.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run thr-tags.js
import http from 'k6/http';
import { group } from 'k6';

export const options = {
  vus: 2,
  duration: '3s',
  thresholds: {
    'http_req_duration{page:menu}': ['p(95)<100'],
    'http_req_duration{page:report}': ['p(95)<700'],
    'group_duration{group:::checkout}': ['avg<1000'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu', { tags: { page: 'menu' } });
  group('checkout', () => {
    http.get('http://localhost:3333/api/slow?ms=500', { tags: { page: 'report' } });
  });
}
