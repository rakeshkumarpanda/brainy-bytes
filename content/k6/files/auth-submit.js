// auth-submit.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run auth-submit.js
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const page = http.get('http://localhost:3333/login');
  const res = page.submitForm({
    formSelector: 'form',
    fields: { username: 'meera', password: 'pass123' },
  });
  console.log(`${res.status}: ${res.html().find('#who').text()}`);
}
