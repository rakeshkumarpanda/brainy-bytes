import http from 'k6/http';
import { check, sleep } from 'k6';
export const options = {
  stages: [{ duration: '10s', target: 20 }, { duration: '10s', target: 20 }, { duration: '5s', target: 0 }],
  thresholds: { http_req_duration: ['p(95)<300'], http_req_failed: ['rate<0.01'] },
};
export default function () {
  const r = http.get('http://localhost:3333/api/heavy');
  check(r, { 'status 200': (x) => x.status === 200 });
  http.get('http://localhost:3333/api/flaky');
  sleep(0.2);
}
