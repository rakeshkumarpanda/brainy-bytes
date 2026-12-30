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
<h3>The order slip in the large kitchen</h3>
<p>In a small restaurant the waiter calls through the hatch, &ldquo;Two biryanis, one without onions, and the gentleman at table five wants a little more rice.&rdquo; The cook understands. It is friendly, it is flexible, and now and then something goes wrong. &ldquo;Without onions, was that table five or six?&rdquo;</p>
<p>In a large kitchen that cooks 3,000 meals for an airline, this would not work. There are printed slips. In the box at the top left is the number of the dish. Next to it the quantity. Next to that one letter for the diet. Nobody writes a sentence. Nobody asks questions. A cook can read ten slips in the time in which the waiter says one sentence. The price for this is that everybody has to have the same slip. If somebody invents a new box, all the others have to know about it.</p>
<h3>The two languages of computers</h3>
<p>Up to now our requests were like the waiter who calls. JSON is text that you can read: {{&ldquo;name&rdquo;: &ldquo;Chicken Biryani&rdquo;, &ldquo;price&rdquo;: 220}}. With every single dish the words &ldquo;name&rdquo; and &ldquo;price&rdquo; are sent along. For a browser this is right. It is easy to understand, and when looking for mistakes you can simply look at it.</p>
<p>But inside large companies programs talk to programs. If you press &ldquo;Order&rdquo; in a food app, 30 small services may talk to each other in the background. Is the restaurant open? Is there a rider nearby? Is there a voucher? How much is the tax? Nobody reads these messages. They should only be quick. For this there is gRPC, the printed slip.</p>
{conf('cafe.proto: the contract for the Bytes Cafe Kitchen', PROTO, 'protobuf')}
<h3>Reading the slip</h3>
<p>This file is the contract. It has the ending .proto, and both sides have it. The word service names the kitchen, and underneath are the things that you can order from it: GetItem, &ldquo;tell me about a dish&rdquo;, and PlaceOrder, &ldquo;place an order&rdquo;. Each has a slip for the question and one for the answer.</p>
<p>In the slip there is a number behind every field: id = 1. This is not a value. It is the number of the box. On the line only &ldquo;box 1: 3&rdquo; is sent, not &ldquo;id: 3&rdquo;. The word id does not travel. This is why the messages are so small. And therefore one must never change these numbers later on. If box 1 suddenly meant the quantity, the old services would cook dish number 2 instead of cooking twice.</p>
{viz('k6grpc')}
<h3>The four steps</h3>
<p>In the animation you see the course of a call. First the contract is read. This happens in the preparation, once per user. Then a line is opened, and a special one: on it many questions can be on the way at the same time without getting in each other&rsquo;s way. Then the question is packed. The object {{ id: 3 }} turns into a few bytes. And then the answer comes back and is unpacked.</p>
<p>Take the second suggestion and ask for dish 9. It does not exist. Watch what comes back: no crash and no exception, but a code. In the lesson after next this will become important.</p>
''', kw=['gRPC', 'protocol buffers', '.proto file', 'HTTP/2', 'microservices'])

K.lesson('first', 'Your first gRPC test', f'''
<h3>Four parts of a call</h3>
<p>Compare a gRPC call with calling an authority. First you get the right form. Then you call and somebody picks up. Then you say what you want, in the order in which it is on the form. In the end you hang up.</p>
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
<h3>Following the four parts</h3>
<p>client.load([&rsquo;.&rsquo;], &rsquo;cafe.proto&rsquo;) is getting the form. It is at the very top, outside the function. You know why: it has to be done once per user and not in each round. The first bracket says in which folder to look, a dot means &ldquo;here&rdquo;. If k6 says that it cannot find the file, then your terminal is not the problem. The path is meant from the script.</p>
<p>client.connect dials. plaintext: true means &ldquo;not encrypted&rdquo;. For practising on your own computer this is all right. In a real company you leave this out. If you forget it here, k6 tries to agree on a secret language with a server that does not know any, and you get an error message with the word &ldquo;handshake&rdquo;.</p>
<p>client.invoke is the actual question. The name looks unusual: cafe.Kitchen/GetItem. It is put together from three parts that are all in the contract: the package cafe, the service Kitchen, the method GetItem. A dot between the first two, a slash before the third. Upper and lower case have to be right.</p>
<p>And client.close hangs up.</p>
<p>In the output there is the answer: number 3, Chicken Biryani, 220, not vegetarian. It took 7.79 milliseconds. You get an ordinary JavaScript object back. You do not notice anything of the bytes in between.</p>
<h3>The small r && in the check</h3>
<p>In the check it says <code>r &amp;&amp; r.status === grpc.StatusOK</code>. Why this r && in front? It means, &ldquo;If there is an answer at all.&rdquo; If the connection fails completely, there is no object that you could ask for its status, and the check itself would break. With this small addition it calmly says no. This is a good habit whenever you ask something about an answer that might not exist.</p>
<p>And notice that the status is not compared with 200. gRPC has its own numbers, and OK is 0 there. Whoever checks for 200 here out of habit gets nothing but crosses.</p>
<h3>Where are the names http_req and so on</h3>
<p>If you look at the report, http_req_duration is missing. Instead there is a block GRPC with grpc_req_duration. So a rule for http_req_duration would have no effect here. It would not judge anything, since there are no requests of this kind. If you extend an old script with gRPC, check your rules, otherwise you will have a green tick that nobody has worked for.</p>
''', kw=['k6/net/grpc', 'client.load', 'client.connect', 'client.invoke', 'grpc.StatusOK'])

K.lesson('errors', 'gRPC errors are status codes, not exceptions', f'''
<h3>&ldquo;Unfortunately no&rdquo; is also an answer</h3>
<p>You call a shop and ask, &ldquo;Do you have item 99?&rdquo; The man says, &ldquo;No, we do not have that.&rdquo; This is a polite, clear answer. The telephone was not broken. Nobody hung up. The call was a success and the wish was not fulfilled.</p>
<p>In k6 a gRPC call is like this. If something goes wrong, no error message flies through the air. The answer comes back in an orderly fashion, and in it is a code that says why it did not work. If you do not look at the code, you do not notice anything.</p>
{table(['Constant', 'Code', 'Typical cause'], [
    ['grpc.StatusOK', '0', 'success'],
    ['grpc.StatusInvalidArgument', '3', 'a bad field in the request'],
    ['grpc.StatusDeadlineExceeded', '4', 'the call took longer than its timeout'],
    ['grpc.StatusNotFound', '5', 'the item does not exist'],
    ['grpc.StatusUnavailable', '14', 'the server is down or overloaded, often worth a retry with backoff']])}
<h3>The five that you really meet</h3>
<p>0 means that all is well. 3, InvalidArgument, says, &ldquo;You filled in the slip incorrectly.&rdquo; The mistake is in your script. 5, NotFound, says, &ldquo;There is no such thing.&rdquo; Often this is right and proper. 4, DeadlineExceeded, says, &ldquo;It took too long, and I stopped waiting.&rdquo; And 14, Unavailable, &ldquo;Nobody is picking up at all&rdquo; or &ldquo;We are too full.&rdquo;</p>
<p>Under load 4 and 14 are the interesting ones. 4 means that the service was there and could not keep up. 14 means that it could not even accept the call. If you see 3 or 5 in a load test, then it has nothing to do with load. Then your test data is wrong.</p>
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
<h3>One tick and one cross</h3>
<p>The script does two things wrong on purpose. First it asks for dish 99. The check expects NotFound, and that is what comes. A tick. This is like the bouncer who sends away the guest without a ticket: a no, and it is right.</p>
<p>Then it orders dish 0, twice. This does not exist, the numbers begin with 1. The answer says InvalidArgument, with the text &ldquo;item_id must be 1 to 6&rdquo;. The check expected OK. A cross.</p>
<p>Look at the response time in the report: 2.45 milliseconds on average. The successful question from the lesson before had taken 7.79. So the mistakes are three times as quick. If you had not checked the status, you would now be happy about how quick your service is. You know this pattern from HTTP by now. With gRPC it is even more treacherous, since there is no http_req_failed that counts along by itself. Here nobody warns you. The only alarm that exists is the one that you build yourself, a check on the status and a threshold on checks.</p>
<h3>The detail in res.error</h3>
<p>In the output you also see res.error.message, the sentence that the server gave as a reason. Print it, but only for the first few errors. If you print it with each of 100,000 calls, your terminal is busy with writing, and your computer no longer has time to make load.</p>
''', kw=['gRPC status codes', 'StatusNotFound', 'StatusInvalidArgument', 'StatusUnavailable', 'res.error'])

K.lesson('load', 'Putting gRPC under load', f'''
<h3>Do not hang up after every sentence</h3>
<p>Two offices talk to each other all day. Nobody would dial for each question, wait until somebody picks up, ask, hang up, and dial again for the next one. The dialling would take longer than talking. You leave the line open.</p>
<p>In the first two scripts we hung up at the end of each round. For one single question that was fine. For a load test it would be wrong, since real services do not do so. They open a line in the morning and use it for hours.</p>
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
<h3>Connecting only in the first round</h3>
<p>In the function it says <code>if (exec.vu.iterationInScenario === 0)</code>. In words, &ldquo;Only if this is my first round.&rdquo; Then the user dials. In all the later ones the line is still there, since client is at the very top and keeps its value. You know this trick from the token in the chapter on logging in.</p>
<p>There is no close. This is on purpose. At the end k6 clears it away.</p>
<p>475 orders came in in three seconds, 157.6 per second. Let us check: each took 31.5 milliseconds, so one user manages 1,000 ÷ 31.5 = 31.7 per second. Five manage 159. It fits.</p>
<p>And why exactly these 31.5? In the cafe placing an order keeps a cook busy for about 30 milliseconds, just as with the ordinary orders by HTTP. So nearly all of the time is cooking. gRPC itself only takes one or two milliseconds. This is an important thought before somebody changes an entire system over to gRPC &ldquo;because it is faster&rdquo;. The envelope became lighter. What is in the kitchen remains as it is. If your database takes 300 milliseconds, it does not matter in the least whether the question comes in 1 or in 3.</p>
{deep('server reflection and protosets', '<p>If you do not have the .proto file, a server with gRPC reflection switched on can describe itself. Connect with reflect: true and skip client.load. Large companies often ship a compiled protoset file instead, loaded with client.loadProtoset(). Both lead to the same invoke calls. Keep the .proto in version control next to the test so the test fails loudly when the contract changes.</p>')}
<h3>The line that carries everything</h3>
<p>There is a peculiarity that has surprised many people. If the line stays open for hours, then all questions of this user go to the same server. Suppose that you have three servers, and a distributor in front of them that assigns every new line to one of them. With HTTP there are many short lines, and they are spread out nicely. With gRPC there are few long ones. If five users open a line each, it may be that two servers get two each and one gets one. If you now add a fourth server because it is too slow, nothing changes. All the lines have already been assigned. The new one is standing there and has nothing to do.</p>
<p>In a load test you see this from the fact that one server is at 95 per cent and another at 20. If you did not know about it, you would look for the mistake in the program. It is in the way in which the lines are handed out.</p>
''', kw=['grpc_req_duration', 'connect once per VU', 'gRPC thresholds', 'reflection', 'loadProtoset'])

K.lesson('stream', 'Streams and health checks', f'''
<h3>The sports reporter</h3>
<p>Until now it was always the same: one question, one answer. But think of a sports reporter on the radio. You switch it on once, and he talks for 90 minutes. Or the other way round: you are dictating a long letter to somebody. You talk and talk, and only at the end do they say, &ldquo;I have written it down, it is three pages.&rdquo; Or two people who talk at the same time and listen while doing so.</p>
<p>gRPC knows all four forms. One question and one answer. One question and many answers. Many questions and one answer. And many in both directions. The last three are called streams.</p>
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
<h3>Reading the dictation</h3>
<p>The example is of the second-last kind. A walker sends his position again and again, and at the end he gets a summary: so many points, so many kilometres.</p>
<p>You recognise the way of writing from the WebSockets. stream.on(&rsquo;data&rsquo;, ...) means, &ldquo;When something comes, do this.&rdquo; stream.on(&rsquo;end&rsquo;, ...) means, &ldquo;When the other side has finished, hang up.&rdquo; Then two positions are sent with write, and end says, &ldquo;I have finished dictating.&rdquo; If you forget end, the other side waits politely for the next sentence, and you wait for the summary. Both wait for ever.</p>
<p>The large numbers are degrees of latitude and longitude, multiplied by ten million, so that no decimal point is needed. 406109563 is 40.6109563 degrees. This is a common trick in contracts of this kind.</p>
<p>You cannot run this script against the cafe, since our kitchen only knows single questions. If your own company has a service with streams, take this as a pattern and replace the names.</p>
{steps('Other gRPC tools in k6', [
    'client.healthCheck() calls the standard gRPC health checking service.',
    'client.asyncInvoke() returns a promise, for async functions.',
    'Request params take metadata (headers), tags and a timeout.',
    'Stream metrics: grpc_streams, grpc_streams_msgs_sent and grpc_streams_msgs_received.',
    'For TLS, leave plaintext off and pass tls with cert, key and cacerts if mutual TLS is needed.'])}
<h3>What should you measure with a stream</h3>
<p>grpc_req_duration does not say much here. How long does a sports report take? As long as the match. Think back to the telephone call. Better questions are: how long does it take until the first word comes? How large are the gaps between two messages? How many streams can the server keep open at the same time? For the first two you build a Trend of your own and stop the time inside stream.on(&rsquo;data&rsquo;).</p>
''', kw=['gRPC streaming', 'grpc.Stream', 'healthCheck', 'asyncInvoke', 'gRPC metadata', 'mutual TLS'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Load a .proto, connect, invoke one method and check StatusOK.</p>',
    '<p>Check error codes, reuse one connection per VU and set thresholds on grpc_req_duration.</p>',
    '<p>Use reflection or protosets, metadata, TLS and streams.</p>',
    '<p>Model service to service traffic for a whole microservice chain and find which hop adds the most time.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;gRPC is only for large companies with thousands of services, I will never need it.&rdquo; Perhaps. But it is found in more places than one thinks. Many ready-made building blocks, for example for collecting measurements or for machine learning, speak gRPC inside. If somebody in your team says, &ldquo;Our service has no website, you cannot test it with k6,&rdquo; then this chapter is the answer.</p>
<p>And the opposite one: &ldquo;gRPC is faster, so we do not have to test it.&rdquo; You have seen that nearly all the time was spent on cooking. A quicker envelope does not help with a slow kitchen. If anything, it helps the guests to bring the kitchen to its knees more quickly.</p>
<h3>A second example: the electricity meter</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Let us go through the idea once more with something else. An electricity company has 200,000 smart meters. Every 15 minutes each one sends a reading: number, time, value. With JSON such a message is about 80 characters: {{&ldquo;meter&rdquo;: 118204, &ldquo;time&rdquo;: &ldquo;2026-12-03T10:15:00Z&rdquo;, &ldquo;kwh&rdquo;: 3.21}}. As a printed slip it is about 20, since the words are left out.</p>
<p>200,000 messages in 15 minutes are 222 per second. With 80 characters that is 18 kilobytes per second. With 20 it is 4. Does it matter? For the server hardly, both are tiny. For the meter it does, since it sends by mobile radio and pays for every kilobyte. In a year, 200,000 meters save about 420 gigabytes. So here gRPC is a good choice, and not because of speed.</p>
<p>How would you test this? A constant arrival rate with 222 per second, and in each round PlaceReading with a random number. Then the difficult case: after a power cut all the meters are switched on again at the same moment, and 200,000 readings come within one minute. That is 3,333 per second. This is a spike, and it does not come from people but from machines. No analytics tool in the world would have predicted it. You only find it if you ask, &ldquo;What happens if all of them do it at once?&rdquo;</p>
''', kw=['beginner to expert', 'gRPC skills'])

K.lesson('recap', 'Chapter summary', f'''
<p>Design a slip for something in your everyday life that is always ordered in the same way. The canteen, a parcel service, the library. Which boxes does it need, and which number does each get? What does the slip for the answer look like? And which kinds of &ldquo;no&rdquo; are there: wrongly filled in, does not exist, takes too long, closed at the moment? You have just designed a gRPC service with its error codes.</p>
<p>Then ask for dish 6 and dish 7 in the animation, one after the other. Say beforehand which code will come. And think about whether 7 is a mistake of the server, a mistake of the test, or no mistake at all.</p>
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
