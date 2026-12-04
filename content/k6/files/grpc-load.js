// grpc-load.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run grpc-load.js
import grpc from 'k6/net/grpc';
import exec from 'k6/execution';
import { check } from 'k6';

const client = new grpc.Client();
client.load(['.'], 'cafe.proto');

export const options = {
  vus: 5,
  duration: '3s',
  thresholds: {
    grpc_req_duration: ['p(95)<50'],
    checks: ['rate>0.99'],
  },
};

export default function () {
  if (exec.vu.iterationInScenario === 0) {
    client.connect('localhost:3334', { plaintext: true, timeout: '5s' });
  }
  const res = client.invoke('cafe.Kitchen/PlaceOrder', { item_id: 1 + (__ITER % 6), qty: 1 });
  check(res, { 'order placed': (r) => r.status === grpc.StatusOK });
}
