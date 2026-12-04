# Protocols 9.3: more protocols through extensions. Facts from the Grafana k6 documentation (extensions: JavaScript,
# Output, Secret Source and Subcommand extensions; automatic extension resolution; javascript-api/k6-x-tcp Socket with
# connect, write, on and destroy; k6-x-mqtt Client modelled on MQTT.js with QoS 0, 1 and 2; k6-x-redis promise based
# Client with set, get, incrBy, del, sadd, srandmember; k6-x-dns resolve and lookup; k6-x-icmp; built in protocols
# HTTP/1.1, HTTP/2, WebSockets, gRPC; using-k6/protocols), checked December 2026. Automatic resolution needs the
# Grafana build service, which the build machine cannot reach, so these scripts are shown to run on your computer.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import conf, term

K = Kit()

K.lesson('map', 'Which protocols k6 speaks', f'''
{talk('Out of the box k6 speaks HTTP/1.1, HTTP/2, WebSockets and gRPC, and drives a real Chromium browser. Everything else comes from extensions written in Go. Since k6 v1.2 you only import an extension, for example k6/x/redis, and k6 fetches a matching k6 binary the first time, which is called automatic extension resolution. The modules in this chapter are documented by Grafana itself. Community extensions cover even more, such as Kafka, SQL databases and AMQP queues.')}
{table(['Need', 'Import', 'Kind'], [
    ['Web APIs and pages', '<code>k6/http</code>', 'built in'],
    ['Live two way messages', '<code>k6/websockets</code>', 'built in'],
    ['Service to service calls', '<code>k6/net/grpc</code>', 'built in'],
    ['A real browser', '<code>k6/browser</code>', 'built in'],
    ['Raw TCP sockets', '<code>k6/x/tcp</code>', 'official extension'],
    ['IoT messages', '<code>k6/x/mqtt</code>', 'official extension'],
    ['Caches and queues in Redis', '<code>k6/x/redis</code>', 'extension in the k6 docs'],
    ['DNS servers', '<code>k6/x/dns</code>', 'extension in the k6 docs'],
    ['SQL databases, Kafka', 'community extensions such as xk6-sql, xk6-kafka', 'community']])}
{viz('k6mods')}
{note('The first run with a new extension needs internet, because k6 asks the Grafana build service for a binary that contains it. Behind a strict company proxy, build your own binary with xk6 instead, as shown in Scripting 6.4.', 'warn')}
''', kw=['protocols k6 supports', 'extensions', 'automatic extension resolution', 'k6/x', 'xk6'])

K.lesson('redis', 'Redis: test the cache, or use it as test data', f'''
{talk('Many fast websites keep hot data in Redis, an in memory store. When the festival sale starts, Redis may get more calls than the main database. k6/x/redis gives a promise based client, so the functions are async and every call is awaited. The docs show two uses: load Redis directly, or keep shared test data in Redis while load testing an HTTP API.')}
{conf('redis.js (run on your own computer with Redis on port 6379)', """import redis from 'k6/x/redis';
import exec from 'k6/execution';

const client = new redis.Client('redis://localhost:6379');

export const options = { vus: 10, duration: '30s' };

export default async function () {
  const key = `cart-${exec.vu.idInTest}`;     // one key per VU, so VUs do not clash
  await client.set(key, 1);
  await client.incrBy(key, 10);
  const value = await client.get(key);
  if (value !== '11') throw new Error('cart should be 11');
  await client.del(key);
}""", 'javascript')}
''', kw=['Redis load test', 'k6/x/redis', 'cache testing', 'async client'])

K.lesson('mqtt', 'MQTT: thousands of small devices', f'''
{talk('Smart meters, delivery bikes and factory sensors send tiny messages through an MQTT broker. A city may have a million meters, each sending a reading every minute. k6/x/mqtt is an official extension whose API looks like the MQTT.js library. It supports the three quality of service levels: 0 at most once, 1 at least once and 2 exactly once.')}
{conf('mqtt.js (run on your own computer against your own broker)', """import { Client } from 'k6/x/mqtt';

export default function () {
  const client = new Client();

  client.on('connect', () => {
    client.subscribe('meters/readings');
    client.publish('meters/readings', JSON.stringify({ meter: __VU, kwh: 3.2 }));
  });

  client.on('message', (topic, message) => {
    console.info(topic, new TextDecoder().decode(message));
    client.end();
  });

  client.connect(__ENV.MQTT_BROKER || 'mqtt://localhost:1883');
}""", 'javascript')}
''', kw=['MQTT load test', 'k6/x/mqtt', 'IoT', 'QoS', 'broker'])

K.lesson('tcp', 'Raw TCP and DNS', f'''
{talk('Some systems speak their own protocol straight over TCP, for example a payment terminal or a game server. k6/x/tcp gives a Socket that feels like the Node.js net.Socket, with connect, write and events such as data and close. k6/x/dns measures how fast a DNS server answers, which matters because every visit starts with a DNS lookup.')}
{conf('tcp.js (run on your own computer)', """import { Socket } from 'k6/x/tcp';

export default async function () {
  const socket = new Socket();
  const closed = new Promise((resolve) => socket.on('close', resolve));
  socket.on('data', (data) => console.log('got', data.length, 'bytes'));

  await socket.connect(__ENV.TCP_PORT || '8080', __ENV.TCP_HOST || 'localhost');
  await socket.write('PING\\n');
  socket.destroy();
  await closed;
}""", 'javascript')}
{term('Run it on your own computer (k6 fetches the extension on the first run)', 'k6 run -e TCP_HOST=localhost -e TCP_PORT=8080 tcp.js')}
''', kw=['TCP load test', 'k6/x/tcp', 'DNS load test', 'k6/x/dns', 'custom protocol'])

K.lesson('choose', 'Choosing how to test a protocol', f'''
{steps('A simple order to follow', [
    'Look for a built in module first: http, websockets, grpc or browser.',
    'Then look in the k6 extension registry for an official or community extension.',
    'Try automatic resolution with a plain import. Use xk6 build when you need a fixed binary for CI or have no internet.',
    'Pin extension versions so a new release does not change your results.',
    'If nothing exists, you can write an extension in Go. The k6 docs explain the steps under Extensions, Create.'])}
{ladder(
    '<p>Know which protocols are built in and which need an extension.</p>',
    '<p>Run an extension with automatic resolution and pass settings with -e.</p>',
    '<p>Build a pinned custom binary with xk6 for CI and air gapped networks.</p>',
    '<p>Write and publish a Go extension for an in house protocol.</p>')}
''', kw=['choose a protocol module', 'extension registry', 'xk6 build', 'write an extension'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Built in</b>: k6/http, k6/websockets, k6/net/grpc, k6/browser.',
    '<b>Extensions</b>: import k6/x/... and k6 v1.2+ fetches a matching binary on the first run (needs internet).',
    '<b>Redis</b>: promise based client, use await. <b>MQTT</b>: MQTT.js style events and QoS 0, 1, 2.',
    '<b>TCP</b>: Socket with connect, write, on, destroy. <b>DNS</b>: resolve and lookup.',
    '<b>No internet in CI</b>: build a pinned binary with xk6.'],
    'Browser testing 10.1: the k6 browser module.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which protocol needs an extension?', ['HTTP', 'WebSockets', 'gRPC', 'MQTT'], 3, 'Not built in.', 'k6/x/mqtt is an official extension.')
K.quiz('e', 'What does k6 do the first time a script imports k6/x/redis (v1.2+)?', ['Fails', 'Fetches a k6 binary that includes the extension', 'Asks for a licence', 'Uses Node.js'], 1, 'Automatic resolution.', 'It needs internet the first time.')
K.quiz('e', 'Which language are k6 extensions written in?', ['Python', 'Go', 'Java', 'Rust'], 1, 'Same as k6.', 'xk6 builds them in.')
K.quiz('m', 'Why are Redis calls awaited?', ['Redis is slow', 'The client is promise based', 'k6 requires it for all modules', 'To add think time'], 1, 'Promises.', 'Use an async default function.')
K.quiz('m', 'What does MQTT QoS 1 mean?', ['At most once', 'At least once', 'Exactly once', 'Never'], 1, 'At least.', '0 at most once, 2 exactly once.')
K.quiz('m', 'Your CI has no internet. How do you use an extension?', ['You cannot', 'Build a custom binary with xk6 and use it in CI', 'Copy the import', 'Use the cloud'], 1, 'xk6.', 'Pin the versions.')
K.quiz('m', 'Which module would test a payment terminal that speaks its own protocol over TCP?', ['k6/http', 'k6/x/tcp', 'k6/browser', 'k6/x/dns'], 1, 'Raw sockets.', 'It looks like Node.js net.Socket.')
K.quiz('h', 'Why give each VU its own Redis key in a test?', ['Redis needs it', 'So parallel VUs do not change the same key and break each other’s checks', 'To save memory', 'It is faster'], 1, 'Isolation.', 'exec.vu.idInTest helps.')
K.quiz('h', 'Why pin extension versions?', ['They are free', 'A new release could change behaviour or results between runs', 'k6 needs it', 'For speed'], 1, 'Repeatable.', 'Same as pinning remote modules.')
K.quiz('x', 'Interview: your company uses Kafka between services. How do you load test it with k6?', ['k6 cannot', 'Use a Kafka extension such as xk6-kafka, built with xk6 or resolved automatically, produce and consume at the target rate, and threshold its metrics', 'Use k6/http against Kafka', 'Only test the REST API'], 1, 'Community extension.', 'Check the registry first.')

K.calc('e', '1,000,000 meters send one reading per minute. Messages per second? Round to the nearest whole number.', '16667', 'Divide by 60.', ['1,000,000 per minute.', '÷ 60.', eq('≈ 16,667 per second')], check=1e6 / 60, tol=1)
K.calc('e', 'A Redis test does 4 calls per iteration and 500 iterations per second. Calls per second?', '2000', 'Multiply.', ['4 calls.', '× 500.', eq('2000')], check=2000)
K.calc('m', 'Each MQTT message is 200 bytes. At 16,667 messages per second, how many MB per second? Use 1 MB = 1,000,000 bytes, 2 decimals.', '3.33', 'Multiply.', ['16667 × 200 = 3,333,400 bytes.', '÷ 1,000,000.', eq('≈ 3.33 MB/s')], check=3.3334, tol=0.01)
K.calc('m', 'A DNS lookup takes 20 ms and a page needs 5 different hosts. Time spent on DNS if done one after another?', '100', 'Multiply.', ['5 lookups.', '× 20 ms.', eq('100 ms')], check=100)
K.calc('h', 'QoS 1 delivers at least once. If 2 percent of 50,000 messages arrive twice, how many arrive in total?', '51000', 'Add the duplicates.', ['2% of 50000 = 1000 duplicates.', '50000 + 1000.', eq('51,000')], check=51000)
K.calc('h', 'A cache hit takes 1 ms and a miss goes to the database for 40 ms. With a 90 percent hit rate, what is the average in ms?', '4.9', 'Weighted average.', ['0.9 × 1 = 0.9.', '0.1 × 40 = 4.', eq('0.9 + 4 = 4.9 ms')], check=4.9)

K.must('Built in', 'k6/http, k6/websockets, k6/net/grpc and k6/browser need no extension.')
K.must('Extensions', 'import ... from k6/x/name. k6 v1.2+ resolves it automatically on the first run, needing internet.')
K.must('Offline or CI', 'xk6 build --with the extension at a pinned version, then run that binary.')
K.must('Redis and MQTT', 'Redis: await client.set/get. MQTT: on connect, subscribe, publish, QoS 0/1/2.')
K.must('TCP and DNS', 'k6/x/tcp Socket connect, write, on, destroy. k6/x/dns resolve and lookup.')

T = K.topic(
    slug='k6-protocols', topic='k6-protocols', step=(9, 'Beyond HTTP', 'k6-p9', 'Test WebSockets, gRPC and other protocols.', 'Advanced'),
    title='More protocols with extensions', short='More protocols', badge='9.3', minutes=30,
    lead='See which protocols k6 speaks out of the box and how official and community extensions add Redis, MQTT, raw TCP, DNS, SQL and Kafka, with automatic extension resolution and pinned xk6 builds.',
    desc='k6 extensions, k6/x/redis, k6/x/mqtt, k6/x/tcp, k6/x/dns, xk6-kafka, xk6-sql, automatic extension resolution, xk6 build, protocols',
    summary='Redis, MQTT, TCP and DNS testing through k6 extensions.',
    keywords=['extensions', 'Redis', 'MQTT', 'TCP', 'automatic extension resolution'],
    recap='<p>Anything beyond HTTP, WebSockets, gRPC and the browser comes from Go extensions, fetched automatically on first use or built into a pinned binary with xk6.</p>',
    added='2026-12-03')
