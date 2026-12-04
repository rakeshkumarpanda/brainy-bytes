// grpc-first.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run grpc-first.js
import grpc from 'k6/net/grpc';
import { check } from 'k6';

const client = new grpc.Client();
client.load(['.'], 'cafe.proto');

export default function () {
  client.connect('localhost:3334', { plaintext: true });
  const res = client.invoke('cafe.Kitchen/GetItem', { id: 3 });
  check(res, {
    'status is OK': (r) => r && r.status === grpc.StatusOK,
    'it is biryani': (r) => r && r.message.name === 'Chicken Biryani',
  });
  console.log(JSON.stringify(res.message));
  client.close();
}
