// http-get.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-get.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu?veg=true');
  console.log(`status ${res.status_text}`);
  console.log(`type ${res.headers['Content-Type']}`);
  console.log(`${res.json('#')} dishes, first is ${res.json('0.name')}`);
  const dishes = res.json();
  console.log(dishes.map((d) => d.name).join(', '));
}
