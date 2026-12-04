# Protocols 9.2: gRPC. Facts from the Grafana k6 documentation (javascript-api/k6-net-grpc: Client.load and
# loadProtoset in init code, connect(address, params) with plaintext default false, reflect, timeout default 60s,
# invoke(url, request, params) returning a Response with status, message, headers, trailers and error,
# asyncInvoke, healthCheck, Stream with on, write and end, constants StatusOK, StatusNotFound, StatusUnavailable,
# StatusDeadlineExceeded; metrics grpc_req_duration, grpc_streams, grpc_streams_msgs_sent and _received),
# checked December 2026. Runs are real k6 v2.4.0 runs against the Bytes Cafe Kitchen service on port 3334.
import os
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf

PROTO = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'practice', 'cafe.proto'), encoding='utf-8').read()
FILES = {'cafe.proto': PROTO}

K = Kit()

K.lesson('what', 'gRPC: a strict, fast menu card', f'''
{talk('Imagine every waiter and cook in a big kitchen agreed on one printed order slip. Every slip has the same boxes in the same places, so nobody has to read handwriting. That is gRPC. A .proto file is the slip. It lists the services, the methods and the exact fields of each message. Messages travel as small binary bundles over HTTP/2, which makes gRPC popular between microservices inside companies such as payment systems and ride hailing apps, where thousands of internal calls happen for every tap on a phone.')}
{conf('cafe.proto: the contract for the Bytes Cafe Kitchen', PROTO, 'protobuf')}
{viz('k6grpc')}
''', kw=['gRPC', 'protocol buffers', '.proto file', 'HTTP/2', 'microservices'])

K.lesson('first', 'Your first gRPC test', f'''
{talk('A k6 gRPC script has four parts. Load the .proto file in init code, so it is read once per VU. Connect to the server in the iteration. Invoke a method with a plain JavaScript object, which k6 turns into protobuf bytes. Check the status and the message. Note the method name has the form package.Service/Method.')}
{k6('grpc-first', 'Ask the Kitchen for item 3', """
import grpc from 'k6/net/grpc';
import { check } from 'k6';

const client = new grpc.Client();
client.load(['.'], 'cafe.proto');                       ## init code: read the contract once

export default function () {
  client.connect('localhost:3334', { plaintext: true });  ## no TLS on the practice server
  const res = client.invoke('cafe.Kitchen/GetItem', { id: 3 });
  check(res, {
    'status is OK': (r) => r && r.status === grpc.StatusOK,
    'it is biryani': (r) => r && r.message.name === 'Chicken Biryani',
  });
  console.log(JSON.stringify(res.message));
  client.close();                                         ## hang up at the end of the iteration
}
""", files=FILES, expect='status is OK', lab=False)}
''', kw=['k6/net/grpc', 'client.load', 'client.connect', 'client.invoke', 'grpc.StatusOK'])

K.lesson('errors', 'gRPC errors are status codes, not exceptions', f'''
{talk('In HTTP a missing page is a 404. gRPC has its own list of status codes. NotFound is 5, Unavailable is 14, DeadlineExceeded is 4. A failed call does not throw an error in k6. The response comes back with res.status set to the code and res.error holding the message. So every gRPC test must check the status, otherwise a stream of errors looks like a fast success.')}
{table(['Constant', 'Code', 'Typical cause'], [
    ['grpc.StatusOK', '0', 'success'],
    ['grpc.StatusInvalidArgument', '3', 'a bad field in the request'],
    ['grpc.StatusDeadlineExceeded', '4', 'the call took longer than its timeout'],
    ['grpc.StatusNotFound', '5', 'the item does not exist'],
    ['grpc.StatusUnavailable', '14', 'the server is down or overloaded, often worth a retry with backoff']])}
{k6('grpc-err', 'Ask for item 99 and place a bad order', """
import grpc from 'k6/net/grpc';
import { check } from 'k6';

const client = new grpc.Client();
client.load(['.'], 'cafe.proto');

export default function () {
  client.connect('localhost:3334', { plaintext: true });

  const missing = client.invoke('cafe.Kitchen/GetItem', { id: 99 });
  check(missing, { 'item 99 is NotFound': (r) => r.status === grpc.StatusNotFound });
  console.log(`GetItem 99: status ${missing.status}, ${missing.error.message}`);

  const order = client.invoke('cafe.Kitchen/PlaceOrder', { item_id: 0, qty: 2 });   ## item 0 is invalid
  check(order, { 'order accepted': (r) => r.status === grpc.StatusOK });           ## this check fails
  console.log(`PlaceOrder: status ${order.status}, ${order.error.message}`);
  client.close();
}
""", files=FILES, expect='item_id must be 1 to 6', lab=False)}
''', kw=['gRPC status codes', 'StatusNotFound', 'StatusInvalidArgument', 'StatusUnavailable', 'res.error'])

K.lesson('load', 'Putting gRPC under load', f'''
{talk('Connecting is costly, so a real client keeps one connection open and sends many calls over it. In k6 you can connect only in the first iteration of each VU and reuse the connection. The timing metric is grpc_req_duration, and you can put thresholds on it the same way as on http_req_duration.')}
{k6('grpc-load', 'Reuse one connection per VU, with thresholds', """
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
  if (exec.vu.iterationInScenario === 0) {                ## connect once per VU
    client.connect('localhost:3334', { plaintext: true, timeout: '5s' });
  }
  const res = client.invoke('cafe.Kitchen/PlaceOrder', { item_id: 1 + (__ITER % 6), qty: 1 });
  check(res, { 'order placed': (r) => r.status === grpc.StatusOK });
}
""", files=FILES, cut='summary', expect='grpc_req_duration', lab=False)}
{deep('server reflection and protosets', '<p>If you do not have the .proto file, a server with gRPC reflection switched on can describe itself. Connect with reflect: true and skip client.load. Large companies often ship a compiled protoset file instead, loaded with client.loadProtoset(). Both lead to the same invoke calls. Keep the .proto in version control next to the test so the test fails loudly when the contract changes.</p>')}
''', kw=['grpc_req_duration', 'connect once per VU', 'gRPC thresholds', 'reflection', 'loadProtoset'])

K.lesson('stream', 'Streams and health checks', f'''
{talk('Some gRPC methods are streams. The client, the server or both send many messages over one call, for example a stream of live driver locations. k6 supports streams with grpc.Stream, which has on to listen, write to send and end to finish. The practice Kitchen only has single calls, so here is the shape from the docs to run against your own streaming service.')}
{conf('stream.js: a client stream to a service you own (run on your own computer)', """import grpc from 'k6/net/grpc';

const client = new grpc.Client();
client.load(['.'], 'route_guide.proto');

export default () => {
  client.connect('localhost:10000', { plaintext: true });
  const stream = new grpc.Stream(client, 'main.RouteGuide/RecordRoute');

  stream.on('data', (summary) => console.log('route summary', JSON.stringify(summary)));
  stream.on('end', () => client.close());

  stream.write({ latitude: 406109563, longitude: -742186778 });
  stream.write({ latitude: 407838351, longitude: -746143763 });
  stream.end();
};""", 'javascript')}
{steps('Other gRPC tools in k6', [
    'client.healthCheck() calls the standard gRPC health checking service.',
    'client.asyncInvoke() returns a promise, for async functions.',
    'Request params take metadata (headers), tags and a timeout.',
    'Stream metrics: grpc_streams, grpc_streams_msgs_sent and grpc_streams_msgs_received.',
    'For TLS, leave plaintext off and pass tls with cert, key and cacerts if mutual TLS is needed.'])}
''', kw=['gRPC streaming', 'grpc.Stream', 'healthCheck', 'asyncInvoke', 'gRPC metadata', 'mutual TLS'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Load a .proto, connect, invoke one method and check StatusOK.</p>',
    '<p>Check error codes, reuse one connection per VU and set thresholds on grpc_req_duration.</p>',
    '<p>Use reflection or protosets, metadata, TLS and streams.</p>',
    '<p>Model service to service traffic for a whole microservice chain and find which hop adds the most time.</p>')}
''', kw=['beginner to expert', 'gRPC skills'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Load</b> the .proto in init code with client.load([dirs], file), or use reflect: true.',
    '<b>Connect</b> with client.connect(host:port, { plaintext }) once per VU, then <b>invoke</b>(&#39;pkg.Service/Method&#39;, object).',
    '<b>Status</b>: errors come back in res.status and res.error. Always check grpc.StatusOK.',
    '<b>Metrics</b>: grpc_req_duration for calls, grpc_streams and stream message counters for streams.',
    '<b>Streams</b>: new grpc.Stream(client, method), on, write, end.'],
    'Protocols 9.3: more protocols through official extensions.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a .proto file describe?', ['The test load', 'Services, methods and message fields', 'The server CPU', 'HTML pages'], 1, 'The contract.', 'Both sides agree on it.')
K.quiz('e', 'Which module tests gRPC?', ['k6/http', 'k6/net/grpc', 'k6/websockets', 'k6/x/grpc'], 1, 'net.', 'It is built in.')
K.quiz('e', 'Where should client.load() run?', ['In the default function', 'In init code', 'In teardown', 'Anywhere'], 1, 'Once per VU.', 'Reading files is only allowed in init code.')
K.quiz('m', 'How is the method named in invoke?', ['GetItem', '/api/GetItem', 'package.Service/Method, for example cafe.Kitchen/GetItem', 'GET GetItem'], 2, 'Full name.', 'Package, service, method.')
K.quiz('m', 'A gRPC call returns NotFound. What does k6 do?', ['Throws an exception', 'Returns a response with res.status 5 and res.error', 'Retries', 'Counts http_req_failed'], 1, 'Status, not exception.', 'So check the status.')
K.quiz('m', 'What does plaintext: true mean?', ['Send text messages', 'Connect without TLS', 'Use JSON', 'Skip the .proto'], 1, 'Insecure.', 'The default is false, which means TLS.')
K.quiz('m', 'Which metric times gRPC calls?', ['http_req_duration', 'grpc_req_duration', 'iteration_duration', 'grpc_streams'], 1, 'grpc.', 'A Trend.')
K.quiz('h', 'Why connect only on the first iteration of each VU?', ['It is required', 'Real clients reuse a connection, and connecting every time adds cost the real system would not see', 'To save memory in k6 only', 'It makes errors go away'], 1, 'Realism.', 'Use exec.vu.iterationInScenario === 0.')
K.quiz('h', 'You have no .proto file but the server supports reflection. What do you do?', ['Give up', 'Connect with reflect: true and skip client.load', 'Use k6/http', 'Write the proto by guessing'], 1, 'Reflection.', 'The server describes itself.')
K.quiz('x', 'Interview: how do you load test a chain of gRPC microservices?', ['Only test the front door', 'Test each service on its own with k6/net/grpc and thresholds per method, then the full chain, tagging calls, checking status codes and correlating with tracing to find the slow hop', 'Use HTTP instead', 'One VU per service'], 1, 'Each hop, then the chain.', 'Tracing shows where time goes.')

K.calc('e', 'A gRPC test makes 1,200 calls in 60 s. Calls per second?', '20', 'Divide.', ['1200 calls.', '÷ 60 s.', eq('20 per second')], check=20)
K.calc('e', '1,000 calls, 12 had StatusUnavailable. Error rate in percent?', '1.2', 'Share.', ['12 ÷ 1000.', '= 0.012.', eq('1.2%')], check=1.2)
K.calc('m', 'Connecting takes 30 ms and a call takes 5 ms. A VU makes 100 calls, connecting every time. Total ms?', '3500', 'Each call pays both.', ['35 ms per call.', '× 100.', eq('3500 ms')], check=3500)
K.calc('m', 'Same VU connects once and makes 100 calls. Total ms?', '530', 'One connect.', ['30 ms once.', '100 × 5 = 500 ms.', eq('530 ms')], check=530)
K.calc('h', 'A tap calls 4 services in a row: 12, 30, 8 and 50 ms. Which share of the total is the slowest hop, in percent?', '50', 'Slowest ÷ total.', ['Total 12 + 30 + 8 + 50 = 100 ms.', 'Slowest is 50 ms.', eq('50%')], check=50)
K.calc('h', '6 cooks, each order takes 60 ms in the kitchen. Most orders per second?', '100', 'Cooks ÷ time.', ['1 ÷ 0.06 ≈ 16.7 per cook.', '× 6.', eq('100 per second')], check=100)

K.must('Setup', "In init code: const client = new grpc.Client(), then client.load(['.'], 'cafe.proto').")
K.must('Call', "client.connect('host:port', { plaintext: true }), then client.invoke('pkg.Service/Method', {...}).")
K.must('Status', 'Errors are in res.status and res.error, never thrown. Check grpc.StatusOK.')
K.must('Metrics', 'grpc_req_duration. Streams: grpc_streams, grpc_streams_msgs_sent, grpc_streams_msgs_received.')
K.must('Load', 'Connect once per VU, reflect: true without a .proto, grpc.Stream for streaming methods.')

T = K.topic(
    slug='k6-grpc', topic='k6-grpc', step=(9, 'Beyond HTTP', 'k6-p9', 'Test WebSockets, gRPC and other protocols.', 'Advanced'),
    title='gRPC: fast calls between services', short='gRPC', badge='9.2', minutes=40,
    lead='Load test gRPC services with k6/net/grpc: load a .proto, connect, invoke methods, read gRPC status codes, reuse connections under load, threshold grpc_req_duration, and know the stream, reflection and health check APIs.',
    desc='k6 gRPC, k6/net/grpc, protobuf, .proto, client.invoke, grpc.StatusOK, grpc_req_duration, gRPC load test, reflection, grpc.Stream, microservices',
    summary='gRPC load tests with k6/net/grpc, status codes and grpc_req_duration.',
    keywords=['gRPC', 'k6/net/grpc', 'protobuf', 'grpc_req_duration', 'status codes'],
    recap='<p>k6/net/grpc loads a .proto contract, connects over HTTP/2 and invokes methods with plain objects. Errors arrive as status codes, so always check res.status.</p>',
    added='2026-12-03')
