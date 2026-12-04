// ci-throw.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run ci-throw.js
import http from 'k6/http';

const config = JSON.parse('{ "baseUrl": ');

export default function () {
  http.get(config.baseUrl + '/api/menu');
}
