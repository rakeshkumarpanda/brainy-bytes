// grpc-err.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run grpc-err.js
import grpc from 'k6/net/grpc';
import { check } from 'k6';

const client = new grpc.Client();
client.load(['.'], 'cafe.proto');

export default function () {
  client.connect('localhost:3334', { plaintext: true });

  const missing = client.invoke('cafe.Kitchen/GetItem', { id: 99 });
  check(missing, { 'item 99 is NotFound': (r) => r.status === grpc.StatusNotFound });
  console.log(`GetItem 99: status ${missing.status}, ${missing.error.message}`);

  const order = client.invoke('cafe.Kitchen/PlaceOrder', { item_id: 0, qty: 2 });
  check(order, { 'order accepted': (r) => r.status === grpc.StatusOK });
  console.log(`PlaceOrder: status ${order.status}, ${order.error.message}`);
  client.close();
}
