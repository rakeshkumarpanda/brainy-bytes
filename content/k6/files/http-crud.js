// http-crud.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run http-crud.js
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };
const BASE = 'http://localhost:3333';

export default function () {
  const login = http.post(`${BASE}/api/login`,
    JSON.stringify({ username: 'meera', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  const auth = { headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${login.json('token')}` } };

  const made = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 3, qty: 2 }), auth);
  check(made, { 'created 201': (r) => r.status === 201 });
  const id = made.json('id');
  console.log(`placed order ${id}: ${made.json('qty')} x ${made.json('item')} = ${made.json('total')} rupees`);

  const read = http.get(`${BASE}/api/orders/${id}`, auth);
  console.log(`read back status ${read.json('status')}`);

  const gone = http.del(`${BASE}/api/orders/${id}`, null, auth);
  console.log(`delete answered ${gone.status} ${gone.body}`);
}
