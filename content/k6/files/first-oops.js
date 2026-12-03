// first-oops.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run first-oops.js
import http from 'k6/http';

export const options = { iterations: 2 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  const dishes = res.json();
  console.log(dishes[0].nmae.toUpperCase());
}
