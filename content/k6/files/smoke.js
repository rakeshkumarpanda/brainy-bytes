// smoke.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run smoke.js
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 3,
  duration: '5s',
  thresholds: { http_req_failed: ['rate==0'] },
};

export default function () {
  const menu = http.get('http://localhost:3333/api/menu');
  check(menu, { 'menu is 200': (r) => r.status === 200 });
  const item = http.get('http://localhost:3333/api/menu/3');
  check(item, { 'dish found': (r) => r.json('name') === 'Chicken Biryani' });
  sleep(1);
}
