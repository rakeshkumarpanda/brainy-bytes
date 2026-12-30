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
<h3>The hotel with guests from all over the world</h3>
<p>At the reception of a large hotel there is a man who speaks four languages. With these he gets by with nine out of ten guests. For the tenth he has a list with telephone numbers: for Japanese call Ms Tanaka, for Swahili Mr Otieno. They do not sit in the hotel all day. They are fetched when they are needed.</p>
<p>k6 speaks four languages by itself. The language of websites, HTTP. The open line, WebSocket. The printed slip, gRPC. And it can operate a real browser. With this you can test most of what exists. For all the others there is the list with telephone numbers: the extensions.</p>
<p>You have already met extensions in the chapter on modules. Here we look at which ones there are for foreign languages, and for each one at a situation in which somebody needs it.</p>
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
<h3>How to read the table</h3>
<p>The third column is the one that decides how much you can rely on something. &ldquo;built in&rdquo; is always there, for every version, without internet. &ldquo;official extension&rdquo; is looked after by the makers of k6 themselves. &ldquo;extension in the k6 docs&rdquo; is described in their documentation. &ldquo;community&rdquo; means that somebody out there wrote it because they needed it themselves. That may be excellent. It may also be that this person changed jobs two years ago.</p>
<p>So before you build an important test on a community extension, look at two things: when was something last changed, and does it work with your version of k6? This takes two minutes and saves you a nasty surprise.</p>
{viz('k6mods')}
<p>You know this animation. This time type in k6/x/mqtt and k6/net/grpc. One of them is on the list with telephone numbers, the other lives in the hotel. The letter x in the middle gives it away.</p>
<h3>Do you have to speak the language at all</h3>
<p>Before you begin with a special protocol, ask yourself a question that saves a lot of work: do real users speak this language? The visitors of a shop do not talk to the database and not to the cache. They talk to the website, and this in turn talks to all the others. If you test the website, you are testing the rest along with it, and in the right proportion.</p>
<p>There are three good reasons to go to a system directly all the same. It has no website, for example a broker for sensors. Or you have found out that this one part is the narrow place, and want to look at it on its own. Or you want to prepare or check something for which the way through the front door would take too long.</p>
{note('The first run with a new extension needs internet, because k6 asks the Grafana build service for a binary that contains it. Behind a strict company proxy, build your own binary with xk6 instead, as shown in Scripting 6.4.', 'warn')}
''', kw=['protocols k6 supports', 'extensions', 'automatic extension resolution', 'k6/x', 'xk6'])

K.lesson('redis', 'Redis: test the cache, or use it as test data', f'''
<h3>The note next to the telephone</h3>
<p>In an office there is a filing cabinet with all the customers&rsquo; files. To look for a telephone number there takes two minutes. The numbers that somebody needs ten times a day are therefore on a note next to the telephone. A look is enough, one second.</p>
<p>Redis is this note. It is a database that keeps everything in its working memory and is therefore very quick. Behind nearly every large website there is one. If you put something into your basket, the basket is very often lying in Redis. If you look at the most popular product of the day, the page probably comes from there.</p>
<p>And with this it becomes a danger. If everybody only looks at the note, nobody needs the cabinet any more. But if the note is torn, everybody runs to the cabinet at the same time. This is why one tests it.</p>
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
<h3>Reading the script</h3>
<p>There are two uses for this, and the script shows the first. Each user puts a number into the note, increases it by 10, reads it again and checks whether 11 comes out. Then it is deleted.</p>
<p>The word await in front of every line means, &ldquo;Wait until the answer is there.&rdquo; Without it the script would run on while the question is still on its way, and value would not be 11 but a promise. The function therefore says async at the front. If you forget await in one place, it looks as if Redis were giving nonsense answers.</p>
<p>Notice the key: <code>cart-${{exec.vu.idInTest}}</code>. Each user has a note of their own. If all of them used the same key, &ldquo;cart&rdquo;, then one would write 1 while another was just adding 10, and 11 would only come out by luck. This would be a mistake in the test and not in Redis.</p>
<h3>The second use</h3>
<p>Redis is also excellent as a letter box for test data. Suppose that you have 50,000 voucher codes and each one may only be used once. And your test runs on three computers at the same time. A SharedArray does not help here, since each computer has its own. If you put the codes into a list in Redis, each user takes one from the top, on whichever computer they are. None can ever be taken twice.</p>
<p>You have to be careful with one thing. Fetching the code takes time too, about half a millisecond. This is not visible in http_req_duration, but it is in iteration_duration.</p>
<h3>What to look for</h3>
<p>Redis normally answers in less than a millisecond. If it takes 5, something is wrong. It works through its tasks one after the other, like a single, very quick person at a counter. A single large command, for example &ldquo;Show me all the keys&rdquo;, keeps this person busy for two seconds, and everybody behind it waits. In a load test you see this as single, sudden peaks: 0.3, 0.3, 0.3, 2,000, 0.3. If you see this pattern, do not look for too much load. Look for one single, unwise command.</p>
''', kw=['Redis load test', 'k6/x/redis', 'cache testing', 'async client'])

K.lesson('mqtt', 'MQTT: thousands of small devices', f'''
<h3>A million postcards</h3>
<p>In a city there is a small device in every flat that measures the electricity. Every quarter of an hour it wants to tell somebody a number. It is not a computer. It has a tiny chip, runs on a weak radio connection, and is supposed to live for ten years. It cannot open a website. It can write a postcard.</p>
<p>MQTT is the language of such postcards. In the middle there is a post office, the broker. Each device sends its card to an address, &ldquo;meters/readings&rdquo;. Whoever is interested in this address tells the post office, and gets a copy of everything that arrives there. The sender does not know who is reading. The reader does not know who is writing. If somebody joins, nobody else has to be told.</p>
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
<h3>Following a postcard</h3>
<p>When the line to the post office is open, the script first says, &ldquo;I am interested in meters/readings.&rdquo; Then it sends a card to this very address, with the number of the meter and the reading. When the card comes back, it is printed, and the line is closed. So this user is a sender and a reader at the same time. In a real test you would separate them: thousands of senders in one scenario, three readers in another.</p>
<p>The order is important here. If you first sent the card and only then said that you are interested, the card would already be gone. The post office does not keep cards for people who come later, unless you ask it to.</p>
<h3>Three ways of sending something</h3>
<p>When sending you can choose how important it is. The first, 0, is the postcard. It is posted, and nobody checks whether it arrives. The second, 1, is a letter with an acknowledgement. If none comes, it is sent once more. So it arrives for certain, but perhaps twice. The third, 2, is handed over personally with a signature on both sides. It arrives exactly once, and it takes four trips instead of one.</p>
<p>For a temperature that comes every minute, 0 is sufficient. If one is missing, the next one comes. For &ldquo;Open the door&rdquo; you take at least 1. And for &ldquo;Transfer 50 dollars&rdquo; you take 2, or you take care yourself that a double card does no harm.</p>
<p>For your load test this makes a large difference. With level 2 the broker has four times as much to do with the same number of cards. So test with the level that is used in reality.</p>
<h3>The morning after the power cut</h3>
<p>The interesting question with devices is seldom, &ldquo;How many messages per second?&rdquo; A million meters every 15 minutes are 1,111 per second, a decent broker manages that in passing. The interesting one is, &ldquo;What happens when all of them come back at once?&rdquo; After a power cut a million devices switch on in the same minute and all want to open a line. Opening a line is much more expensive than a card. So a good test has two parts: a long quiet one with many open lines, and a short one in which all of them dial at once.</p>
''', kw=['MQTT load test', 'k6/x/mqtt', 'IoT', 'QoS', 'broker'])

K.lesson('tcp', 'Raw TCP and DNS', f'''
<h3>The language without a dictionary</h3>
<p>Some systems do not speak any of the known languages. A card terminal at the cash desk of a supermarket. A game server. An old machine in a factory. Somebody invented a language of its own 20 years ago, &ldquo;First two characters for the length, then a letter for the command, then the number.&rdquo; It is not written down in any library, only in a document in the company, and with a bit of luck it is still right.</p>
<p>Such systems use the bare line, TCP. It is like a tube through which you can push characters. What they mean is something that only the two ends know.</p>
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
<h3>Reading the script</h3>
<p>A socket is one end of the tube. connect lays the tube to the other side. write pushes something in, here the word PING and the character for a new line. data is called when something comes out at your end. destroy takes the tube away. And closed is a small trick with which the script waits until everything has really been cleared away before the round ends.</p>
<p>When something comes out, the script only prints how many bytes it was. In a real test you would take them apart here, according to the document from the company, and check whether they are right.</p>
<p>Pay attention to one thing that every beginner gets wrong with this. A tube does not know any messages. If the other side sends &ldquo;HELLO&rdquo;, and then &ldquo;WORLD&rdquo;, it may be that data is called once with &ldquo;HELLOWORLD&rdquo;. Or twice, with &ldquo;HEL&rdquo; and &ldquo;LOWORLD&rdquo;. The network packs in the way that suits it. Where a message ends is something that your protocol has to say, for example with a new line or with a length at the front. So collect the bytes until a message is complete, and only then look at it.</p>
{term('Run it on your own computer (k6 fetches the extension on the first run)', 'k6 run -e TCP_HOST=localhost -e TCP_PORT=8080 tcp.js')}
<p>In the start command the address and the door number are passed from outside. The first time k6 fetches the extension, after that it is there.</p>
<h3>The telephone directory of the internet</h3>
<p>The second extension in this lesson, k6/x/dns, is for something that everybody uses and nobody thinks of. Before your browser can open a page, it has to look up the number for the name. &ldquo;example.com is 93.184.215.14.&rdquo; This is what DNS servers do. If they take 200 milliseconds, then each first visit begins with 200 milliseconds in which nothing happens at all. And if they fail, your shop is gone for the whole world, although all your servers are running perfectly.</p>
<p>If you use a DNS service by a large provider, you do not need to test it, and you are not allowed to either. If your company runs one of its own for its internal names, then it is worth it. In many companies this server is ten years old, stands in a corner, and everything depends on it.</p>
''', kw=['TCP load test', 'k6/x/tcp', 'DNS load test', 'k6/x/dns', 'custom protocol'])

K.lesson('choose', 'Choosing how to test a protocol', f'''
<h3>Which door do you go through</h3>
{steps('A simple order to follow', [
    'Look for a built in module first: http, websockets, grpc or browser.',
    'Then look in the k6 extension registry for an official or community extension.',
    'Try automatic resolution with a plain import. Use xk6 build when you need a fixed binary for CI or have no internet.',
    'Pin extension versions so a new release does not change your results.',
    'If nothing exists, you can write an extension in Go. The k6 docs explain the steps under Extensions, Create.'])}
<h3>Going through the order with a real case</h3>
<p>A colleague comes to you and says, &ldquo;We have a service that takes its work out of Kafka. It has no website. Can you test it?&rdquo;</p>
<p>First step: is there something built in? No. Second: is there an extension? Yes, xk6-kafka, from the community. You look at when it was last changed: two months ago, it supports your version. Good. Third: automatic fetching or building it yourself? On your laptop you write the import, and k6 fetches it. But the test is to run on the server at night, and it is not allowed to go onto the internet. So you build a k6 of your own with xk6 and put the file there. Fourth: you write down the exact version, so that in half a year the same thing is built. Fifth: writing one yourself is not necessary.</p>
<p>Then the script. One round is one message that is put into Kafka. An arrival rate, 200 per second. But what do you measure? How long putting it in took is not interesting, that is always quick. You want to know how long it takes until the service has processed it. So you write the time into each message, and the service writes it back into a second list with its result. A second scenario reads this list and calculates the difference.</p>
<p>And the most important number is neither of the two. It is the length of the queue. If 200 come in per second and the service manages 190, then the queue grows by 10 every second. After one hour 36,000 are waiting. No single measurement looks bad, everything is &ldquo;running&rdquo;. Only the queue tells the truth.</p>
<h3>Where you stand</h3>
<h3>A second example: testing a car wash</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Someone wants to test a car wash from top to bottom. It has many doors. Customers drive in at the front. At the back a lorry brings soap. A technician connects his laptop to a socket behind a flap and reads out the pressure of the pumps. And on the roof is a sensor that reports the outside temperature to the weather service every ten minutes.</p>
<p>Which door should you test? If you want to know how many cars per hour are possible, go through the front, with cars. In doing so you test the brushes, the water, the soap and the drying at the same time, and in the right proportion, exactly as a customer does. This is HTTP or the browser, the ordinary entrance.</p>
<p>Then you notice that from the 30th car on everything becomes slower. You suspect the water pump. Now it is worth opening the flap and testing the pump on its own: how many litres does it manage per minute when nothing else is running? This is the direct way to Redis, to a database or to a TCP port. You did not begin with it. You were led there by the front door.</p>
<p>And the sensor on the roof? It has nothing at all to do with the cars. It has its own language, and it speaks by itself. If you wanted to test it, you would do so as with MQTT: not one sensor many times, but a thousand car washes that all want to report the temperature at the same moment after a power cut.</p>
<p>From this you can take a rule for your own system. Make a drawing with all the doors. Write next to each who comes in there, how often, and in which language. Then put a cross next to the one through which the most people or the most money come. Begin there. You will find that for most systems it is the front door, that k6 speaks its language without any extension, and that the exotic doors only become interesting when the front one has given you a reason to look behind the flap.</p>
<p>One last thing about the technician behind the flap. When testing directly at the pump he can produce much more pressure than thirty cars ever could. The pipes may burst, and then he says, &ldquo;The pump is bad.&rdquo; It was not. He tested something that never happens in real life. If you go directly to a database and send 50,000 queries per second to it although your website never makes more than 2,000, then you have found a number, and it does not mean anything to anybody.</p>
{ladder(
    '<p>Know which protocols are built in and which need an extension.</p>',
    '<p>Run an extension with automatic resolution and pass settings with -e.</p>',
    '<p>Build a pinned custom binary with xk6 for CI and air gapped networks.</p>',
    '<p>Write and publish a Go extension for an in house protocol.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;If k6 does not support it, we need a different tool.&rdquo; Perhaps. But first look at whether the special language is only the inner side of something that is accessible from outside through an ordinary door. In most cases it is. A tool that you know and with which you test 90 per cent well is worth more than five tools with which you test 100 per cent badly. Every additional tool has to be learned, looked after and explained to the next colleague.</p>
''', kw=['choose a protocol module', 'extension registry', 'xk6 build', 'write an extension'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your flat and look for devices that are connected to the network: a lamp, a loudspeaker, a television, a heating system, a doorbell. For each think about whether it writes letters, holds a telephone call or sends postcards. Does it only speak when somebody asks it, or by itself as well? How often? Then imagine that there is one of them in each flat of your town, and there was a power cut. What happens in the first minute after it?</p>
<p>With this thought you have designed the test that most manufacturers of such devices forget.</p>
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
