// sum-handle.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run sum-handle.js
import http from 'k6/http';

export const options = { vus: 2, iterations: 10, thresholds: { http_req_duration: ['p(95)<200'] } };

export default function () {
  http.get('http://localhost:3333/api/menu');
}

export function handleSummary(data) {
  const d = data.metrics.http_req_duration.values;
  const ok = data.metrics.http_req_duration.thresholds['p(95)<200'].ok;
  const line = `menu test: p95 ${d['p(95)'].toFixed(1)} ms, ${data.metrics.http_reqs.values.count} requests, ${ok ? 'PASS' : 'FAIL'}\n`;
  return {
    stdout: line,
    'summary.json': JSON.stringify(data, null, 2),
  };
}
