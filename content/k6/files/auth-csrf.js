// auth-csrf.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run auth-csrf.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };
const B = 'http://localhost:3333';

export default function () {
  const form = http.get(`${B}/login`);
  const csrf = form.html().find('input[name=csrf]').attr('value');
  console.log(`token from the page: ${csrf}`);

  const res = http.post(`${B}/login`, { csrf, username: 'asha', password: 'pass123' });
  check(res, {
    'landed on account': (r) => r.url.endsWith('/account'),
    'signed in': (r) => r.html().find('#who').text() === 'Signed in as asha',
  });
  console.log(`${res.status} ${res.url}: ${res.html().find('#who').text()}`);
  console.log(`cookies now: ${Object.keys(http.cookieJar().cookiesForURL(B)).join(', ')}`);
}
