// data-secret.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run data-secret.js
import http from 'k6/http';
import secrets from 'k6/secrets';

export const options = { iterations: 1 };

export default async function () {
  const key = await secrets.get('cafe_api_key');
  const res = http.get('http://localhost:3333/api/echo', { headers: { 'X-Api-Key': key } });
  console.log(`the key is ${key}`);
  console.log(`request sent with status ${res.status}`);
}
