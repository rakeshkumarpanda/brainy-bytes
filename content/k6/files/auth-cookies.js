// auth-cookies.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run auth-cookies.js
import http from 'k6/http';

export const options = { vus: 1, iterations: 2 };
const B = 'http://localhost:3333';

export default function () {
  const before = http.get(`${B}/account`);
  console.log(`iteration ${__ITER} starts on ${before.url.replace(B, '')}`);
  before.submitForm({ formSelector: 'form', fields: { username: 'john', password: 'pass123' } });
  const jar = http.cookieJar();
  console.log(`iteration ${__ITER} ends with sid=${jar.cookiesForURL(B).sid ? 'set' : 'missing'}`);
}
