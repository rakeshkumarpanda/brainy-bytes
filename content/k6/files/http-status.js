// http-status.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-status.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const missing = http.get('http://localhost:3333/api/menu/99', {
    responseCallback: http.expectedStatuses(404),
  });
  console.log(`dish 99: ${missing.status}, which this request expects`);

  for (const id of [1, 2, 3]) {
    const res = http.get(http.url`http://localhost:3333/api/menu/${id}`);
    console.log(`fetched ${res.request.url}, status ${res.status}`);
  }
}
