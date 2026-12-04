// met-custom.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run met-custom.js
import http from 'k6/http';
import { Counter, Gauge, Rate, Trend } from 'k6/metrics';

const ordersPlaced = new Counter('orders_placed');
const kitchenBusy = new Gauge('kitchen_busy');
const orderOk = new Rate('order_ok');
const orderTime = new Trend('order_time', true);

export const options = {
  vus: 4,
  duration: '3s',
  thresholds: { order_ok: ['rate>0.95'], order_time: ['p(95)<250'] },
};
const H = { 'Content-Type': 'application/json' };

export function setup() {
  return { token: http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'asha', password: 'pass123' }), { headers: H }).json('token') };
}

export default function (data) {
  const res = http.post('http://localhost:3333/api/orders', JSON.stringify({ itemId: 2, qty: 1 }),
    { headers: { ...H, Authorization: `Bearer ${data.token}` } });
  orderOk.add(res.status === 201);
  orderTime.add(res.timings.duration);
  if (res.status === 201) ordersPlaced.add(1);
  kitchenBusy.add(http.get('http://localhost:3333/api/health').json('busy'));
}
