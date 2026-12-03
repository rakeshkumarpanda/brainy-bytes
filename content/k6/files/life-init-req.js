// life-init-req.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run life-init-req.js
import http from 'k6/http';

const menu = http.get('http://localhost:3333/api/menu');

export default function () {
  console.log(menu.status);
}
