# Requests and options 4.1: HTTP requests with k6/http. Facts from the Grafana k6 documentation (javascript-api/k6-http:
# get, post, put, del, request, query (added in v2.4.0), batch, params with the 60s default timeout, response and
# response timings, expected-statuses, set-response-callback, url, and using-k6/http-requests for URL grouping with
# the name tag), checked December 2026. Every script ran with k6 v2.4.0 against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('get', 'GET: asking for something', f'''
{talk('Every time you open an app, it quietly sends HTTP requests to a server, the way you ask a waiter for the menu. The most common request is GET, which means please give me this. In k6, http.get(url) sends one and waits for the answer, then hands you a response object. The response has the status code, the body, the headers and the timings. res.json() turns a JSON body into a JavaScript value, and res.json(path) picks one piece out, for example 0.name for the name of the first item, or # for how many items there are.')}
{k6('http-get', 'GET the vegetarian menu and read the response', """
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu?veg=true');   ## a query string after ? filters the list
  console.log(`status ${res.status_text}`);                          ## 200 OK, the number and its words
  console.log(`type ${res.headers['Content-Type']}`);                ## headers are an object
  console.log(`${res.json('#')} dishes, first is ${res.json('0.name')}`);   ## # counts, 0.name picks a field
  const dishes = res.json();                                          ## the whole body as a JavaScript array
  console.log(dishes.map((d) => d.name).join(', '));
}
""", cut='log', expect='5 dishes')}
''', kw=['http.get', 'GET request', 'response object', 'res.json', 'res.status', 'res.headers', 'query string'])

K.lesson('crud', 'POST, GET, DELETE: a whole order journey', f'''
{talk('Most real journeys use several methods. POST sends new data, like handing over an order slip. GET reads it back. PUT and PATCH change it. DELETE removes it. Bytes Cafe needs a login first, which returns a token, a kind of wristband the server checks on every later request. The body of a POST is usually JSON, so we turn our object into text with JSON.stringify and say so in the Content-Type header.')}
{k6('http-crud', 'Log in, place an order, read it, cancel it', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };
const BASE = 'http://localhost:3333';

export default function () {
  const login = http.post(`${BASE}/api/login`,
    JSON.stringify({ username: 'meera', password: 'pass123' }),       ## JSON.stringify turns the object into text
    { headers: { 'Content-Type': 'application/json' } });             ## tell the server it is JSON
  const auth = { headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${login.json('token')}` } };

  const made = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 3, qty: 2 }), auth);   ## create
  check(made, { 'created 201': (r) => r.status === 201 });
  const id = made.json('id');
  console.log(`placed order ${id}: ${made.json('qty')} x ${made.json('item')} = ${made.json('total')} rupees`);

  const read = http.get(`${BASE}/api/orders/${id}`, auth);                                      ## read
  console.log(`read back status ${read.json('status')}`);

  const gone = http.del(`${BASE}/api/orders/${id}`, null, auth);                               ## delete, the body is null
  console.log(`delete answered ${gone.status} ${gone.body}`);
}
""", cut='log', expect='created 201')}
{table(['Function', 'Method', 'Arguments'], [
    ['<code>http.get(url, params)</code>', 'GET', 'no body'],
    ['<code>http.post(url, body, params)</code>', 'POST', 'body as text, object (sent as a form) or binary'],
    ['<code>http.put(url, body, params)</code>', 'PUT', 'replace a whole item'],
    ['<code>http.patch(url, body, params)</code>', 'PATCH', 'change part of an item'],
    ['<code>http.del(url, body, params)</code>', 'DELETE', 'body is usually null'],
    ['<code>http.head(url, params)</code>, <code>http.options(url, body, params)</code>', 'HEAD, OPTIONS', 'rarely needed'],
    ['<code>http.query(url, body, params)</code>', 'QUERY', 'new in k6 v2.4.0, a safe read that carries a body'],
    ['<code>http.request(method, url, body, params)</code>', 'any', 'for any method by name']])}
{note('If you pass a plain object as the body without JSON.stringify, k6 sends it as a form (application/x-www-form-urlencoded), like an HTML form. That is right for forms, wrong for JSON APIs.', 'warn')}
''', kw=['http.post', 'http.put', 'http.patch', 'http.del', 'http.request', 'JSON.stringify', 'Content-Type', 'Bearer token', 'CRUD'])

K.lesson('timings', 'Where the time goes in one request', f'''
{talk('A request is not one single moment. First k6 may wait for a free connection (blocked). Then it opens a connection (connecting), agrees on encryption for https (TLS handshaking), sends the request (sending), waits while the server works (waiting, also called time to first byte), and downloads the answer (receiving). http_req_duration is sending plus waiting plus receiving. The connection steps are measured separately, and because a VU keeps its connection open, they are usually near zero after the first request.')}
{viz('k6timing')}
{k6('http-timings', 'Print the timings of the first and second request', """
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  for (let i = 1; i <= 2; i++) {
    const t = http.get('http://localhost:3333/api/menu').timings;      ## every response has a timings object in ms
    console.log(`request ${i}: connecting ${t.connecting.toFixed(2)} ms, waiting ${t.waiting.toFixed(2)} ms, duration ${t.duration.toFixed(2)} ms`);
  }
}
""", cut='log', expect='request 2')}
{note('A long waiting time points at the server, its database or code. Long connecting or TLS times point at the network or at connections not being reused. Long receiving times point at big responses or a slow network.', 'tip')}
''', kw=['request timings', 'http_req_waiting', 'time to first byte', 'http_req_connecting', 'tls handshaking', 'http_req_blocked', 'http_req_duration'])

K.lesson('params', 'Params: headers, tags and timeouts', f'''
{talk('The last argument of every request is params, an object with extra settings. headers adds HTTP headers. tags labels the request so you can filter it later. timeout says how long to wait before giving up, 60 seconds by default. When a timeout or a network error happens, there is no HTTP status, so res.status is 0, and res.error and res.error_code explain what went wrong.')}
{k6('http-params', 'A request that waits too long', """
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3333/api/slow?ms=1500', {
    headers: { 'X-Test-Run': 'k6-course' },                          ## any header you need
    tags: { name: 'slow-endpoint' },                                 ## a label that shows up in metrics
    timeout: '1s',                                                   ## give up after one second
  });
  console.log(`status ${res.status}, error "${res.error}", code ${res.error_code}`);   ## 0, request timeout, 1050
}
""", cut='log', expect='request timeout')}
{table(['Param', 'Example', 'Why'], [
    ['<code>headers</code>', '<code>{{ Authorization: &#39;Bearer abc&#39; }}</code>', 'Tokens, content type, custom headers'],
    ['<code>tags</code>', '<code>{{ name: &#39;menu-item&#39; }}</code>', 'Group and filter metrics, used by thresholds'],
    ['<code>timeout</code>', '<code>&#39;10s&#39;</code> or <code>10000</code>', 'Do not wait forever, default 60s'],
    ['<code>redirects</code>', '<code>0</code>', 'Follow fewer redirects (default 10)'],
    ['<code>cookies</code>, <code>jar</code>', '<code>{{ theme: &#39;dark&#39; }}</code>', 'Send cookies or use a separate cookie jar'],
    ['<code>responseType</code>', '<code>&#39;none&#39;</code>', 'Skip keeping the body when you do not need it, saves memory'],
    ['<code>responseCallback</code>', '<code>http.expectedStatuses(404)</code>', 'Say which statuses count as success for this request'],
    ['<code>auth</code>', '<code>&#39;digest&#39;</code>', 'Digest or NTLM login']])}
''', kw=['params', 'headers', 'tags', 'timeout', 'request timeout', 'error_code 1050', 'responseType', 'redirects'])

K.lesson('batch', 'Parallel requests with http.batch', f'''
{talk('When a browser opens a page, it fetches the page, the pictures and the scripts at the same time over several connections. One VU in k6 normally does one request after another. http.batch sends a list of requests together and waits for all of them, which copies what a browser does. By default at most 6 requests go to the same host at once (batchPerHost) and 20 in total (batch).')}
{k6('http-batch', 'Three requests one by one, then the same three together', """
import http from 'k6/http';

export const options = { iterations: 1 };
const B = 'http://localhost:3333';

export default function () {
  let t0 = Date.now();
  http.get(`${B}/api/slow?ms=300`);
  http.get(`${B}/api/slow?ms=300`);
  http.get(`${B}/api/slow?ms=300`);
  console.log(`one by one: ${Date.now() - t0} ms`);                    ## about 3 × 300 ms

  t0 = Date.now();
  const res = http.batch([                                          ## all three at the same time
    ['GET', `${B}/api/slow?ms=300`],
    ['GET', `${B}/api/slow?ms=300`],
    ['GET', `${B}/api/slow?ms=300`],
  ]);
  console.log(`batch: ${Date.now() - t0} ms, statuses ${res.map((r) => r.status).join(' ')}`);   ## about 300 ms
}
""", cut='log', expect='batch:')}
{k6('http-query', 'http.query: a search that carries a body (new in k6 v2.4.0)', """
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const res = http.query('http://localhost:3333/api/search',
    JSON.stringify({ term: 'lassi' }),                               ## the search sits in the body, not the URL
    { headers: { 'Content-Type': 'application/json' } });
  console.log(`${res.status} ${res.body}`);
}
""", cut='log', expect='Mango Lassi')}
''', kw=['http.batch', 'parallel requests', 'batchPerHost', 'http.query', 'QUERY method', 'k6 v2.4.0'])

K.lesson('status', 'Failed or expected? Status codes and URL grouping', f'''
{talk('By default k6 counts a response with status 200 to 399 as a success and anything else as failed in http_req_failed. Sometimes a 404 is correct, for example when you test that a deleted dish is really gone. You can tell k6 which statuses you expect with http.expectedStatuses. A second trap is URLs with ids in them. Every different URL becomes a separate entry in your metrics, so a thousand order ids make a thousand entries. Give such requests one name tag, or build the URL with the http.url template, and k6 groups them.')}
{k6('http-status', 'A 404 that is expected, and ids grouped under one name', """
import http from 'k6/http';

export const options = { iterations: 1 };

export default function () {
  const missing = http.get('http://localhost:3333/api/menu/99', {
    responseCallback: http.expectedStatuses(404),                    ## for this request, 404 is the right answer
  });
  console.log(`dish 99: ${missing.status}, which this request expects`);   ## so http_req_failed does not count it

  for (const id of [1, 2, 3]) {
    const res = http.get(http.url`http://localhost:3333/api/menu/${id}`);   ## grouped as one name in the metrics
    console.log(`fetched ${res.request.url}, status ${res.status}`);
  }
}
""", cut='log', expect='dish 99: 404')}
<p>We also ran this script with <code>--out json=results.json</code>. In that file all three dish requests carry the same tag, <code>name: http://localhost:3333/api/menu/${{}}</code>, so they form one line in the metrics instead of three.</p>
{table(['Status range', 'Meaning', 'Counted by default as'], [
    ['200 to 299', 'Success', 'success'],
    ['300 to 399', 'Redirect (k6 follows up to 10)', 'success'],
    ['400 to 499', 'Your request was wrong, for example 401 not logged in, 404 not found, 429 too many requests', 'failed'],
    ['500 to 599', 'The server broke, for example 500, 502, 503 service unavailable, 504 gateway timeout', 'failed'],
    ['0', 'No answer: timeout, connection refused, DNS error', 'failed']])}
{note('Watch for 429 and 503 in a load test. They often mean a rate limiter or an overloaded server is pushing back, not that your script is wrong.', 'tip')}
''', kw=['expectedStatuses', 'http_req_failed', 'status codes', '404', '429', '503', 'URL grouping', 'http.url', 'name tag'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Requests are the bricks of every protocol test. Knowing them well makes scripts short and results trustworthy.')}
{ladder(
    '<p>Send GET and POST requests and read status and JSON.</p>',
    '<p>Use params for headers, tags and timeouts, read timings, use batch for page resources.</p>',
    '<p>Control what counts as failed with expectedStatuses, group dynamic URLs with name tags, skip bodies you do not need.</p>',
    '<p>Tune connection reuse, DNS and TLS options, and use http.asyncRequest for concurrent async flows.</p>')}
{challenge('http-ch', 'Order two dishes and cancel one', 'Log in as john, place one order for itemId 4 and one for itemId 6, then delete only the first order. Use checks so that both orders return 201 and the delete returns 200.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };
const BASE = 'http://localhost:3333';
const H = { 'Content-Type': 'application/json' };

export default function () {
  // 1. log in as john and build the auth params
  // 2. place two orders
  // 3. delete the first one
}
""", [('Logged in once', "r.reqLog.filter(x => x.url.includes('/api/login') && x.status === 200).length === 1"), ('Two orders created', "r.reqLog.filter(x => x.method === 'POST' && x.url === '/api/orders' && x.status === 201).length === 2"), ('One order deleted', "r.reqLog.filter(x => x.method === 'DELETE' && x.status === 200).length === 1"), ('Every check passed', 'r.checks.length >= 3 && r.checks.every(c => c.fail === 0)')], """
export default function () {
  const login = http.post(`${BASE}/api/login`, JSON.stringify({ username: 'john', password: 'pass123' }), { headers: H });
  const auth = { headers: { ...H, Authorization: `Bearer ${login.json('token')}` } };
  const a = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 4, qty: 1 }), auth);
  const b = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 6, qty: 1 }), auth);
  check(a, { 'first 201': (r) => r.status === 201 });
  check(b, { 'second 201': (r) => r.status === 201 });
  const d = http.del(`${BASE}/api/orders/${a.json('id')}`, null, auth);
  check(d, { 'deleted 200': (r) => r.status === 200 });
}""")}
{grow('Send requests.', 'Shape them with params.', 'Make results clean and grouped.')}
''', kw=['beginner to expert', 'challenge', 'orders'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Methods</b>: http.get, post, put, patch, del, head, options, query (v2.4.0), request, and batch for parallel requests.',
    '<b>Response</b>: status, body, json() and json(path), headers, timings, error and error_code.',
    '<b>Timings</b>: blocked, connecting, tls_handshaking, sending, waiting, receiving. Duration = sending + waiting + receiving.',
    '<b>Params</b>: headers, tags, timeout (60s default), redirects, responseType, responseCallback.',
    '<b>Failed</b>: status 400 and above or no answer, change it with http.expectedStatuses. Group ids with name tags or http.url.'],
    'Requests and options 4.2: every place you can set options and which one wins.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which function sends a GET request in k6?', ['http.fetch', 'http.get', 'fetch.get', 'request.get'], 1, 'From k6/http.', 'It returns a response object.')
K.quiz('e', 'What does res.status hold?', ['The body', 'The HTTP status code, such as 200', 'The time', 'The URL'], 1, 'A number.', '0 means no answer at all.')
K.quiz('e', 'To send JSON in a POST body you should', ['Pass the object directly', 'Use JSON.stringify and set Content-Type: application/json', 'Use a query string', 'Use http.batch'], 1, 'Text plus header.', 'A plain object is sent as a form.')
K.quiz('m', 'http_req_duration is the sum of', ['All six phases', 'sending + waiting + receiving', 'connecting + waiting', 'blocked + receiving'], 1, 'From sending on.', 'Connection phases are separate.')
K.quiz('m', 'A request hits its timeout. What is res.status?', ['408', '504', '0', '500'], 2, 'No HTTP answer.', 'res.error says request timeout.')
K.quiz('m', 'What is the default request timeout?', ['10s', '30s', '60s', 'none'], 2, 'One minute.', 'Set timeout in params.')
K.quiz('m', 'By default, which status is counted as failed?', ['200', '301', '404', '204'], 2, '400 and above.', 'Use expectedStatuses to change it.')
K.quiz('h', 'Why give /api/orders/1001, /1002, ... one name tag?', ['It is faster', 'So metrics group them instead of creating one entry per id', 'Servers need it', 'To hide errors'], 1, 'Many URLs, one name.', 'http.url does this automatically.')
K.quiz('h', 'What does http.batch do?', ['Runs requests one by one', 'Sends several requests in parallel and waits for all', 'Runs one request many times', 'Merges responses'], 1, 'Like a browser.', 'batchPerHost is 6 by default.')
K.quiz('h', 'Which method was added to k6/http in v2.4.0?', ['http.fetch', 'http.query', 'http.stream', 'http.graphql'], 1, 'A safe read with a body.', 'Defined in an RFC for the QUERY method.')
K.quiz('x', 'Interview: response times are fine but http_req_failed is 30 percent with status 429. What does it mean?', ['The script is wrong', 'A rate limiter is rejecting requests, the test is hitting a limit, not measuring real capacity', 'The server is fast', 'k6 has a bug'], 1, 'Too many requests.', 'Agree limits or allow list the test traffic.')

K.calc('e', 'Three requests of 300 ms each, one after another. About how long in total (ms)?', '900', 'Add them.', ['300 + 300 + 300.', 'Sequential.', eq('900 ms')], check=900)
K.calc('e', 'The same three in http.batch run in parallel. About how long (ms)?', '300', 'The slowest one.', ['All start together.', 'Each takes 300 ms.', eq('about 300 ms')], check=300)
K.calc('m', 'sending 0.1 ms, waiting 180 ms, receiving 15 ms. What is http_req_duration (ms)? Give 1 decimal.', '195.1', 'Add the three.', ['0.1 + 180 = 180.1.', '+ 15.', eq('195.1 ms')], check=195.1)
K.calc('m', 'Of 2,000 requests, 30 returned 503. What percentage failed?', '1.5', 'Divide and × 100.', ['30 ÷ 2000 = 0.015.', '× 100.', eq('1.5%')], check=1.5)
K.calc('h', 'A page has 13 resources, batchPerHost is 6. How many rounds of parallel requests are needed?', '3', 'Divide and round up.', ['13 ÷ 6 = 2.17.', 'Round up.', eq('3 rounds')], check=3)
K.calc('h', 'An order for qty 2 of Chicken Biryani at 220 rupees each. What total does Bytes Cafe return?', '440', 'Price × quantity.', ['220 per plate.', '2 plates.', eq('440 rupees')], check=440)

K.must('Request functions', 'http.get(url, params), http.post(url, body, params), put, patch, del, query (v2.4.0), request(method, ...), batch([...]).')
K.must('Response', 'res.status, res.body, res.json() or res.json(&#39;0.name&#39;), res.headers, res.timings, res.error, res.error_code.')
K.must('JSON bodies', 'JSON.stringify(body) with the header Content-Type: application/json. A plain object is sent as a form.')
K.must('Timings', 'http_req_duration = sending + waiting + receiving. waiting is time to first byte.')
K.must('Failed requests', 'Status 400 and above or 0. Change with responseCallback: http.expectedStatuses(...). Group dynamic URLs with tags name or http.url.')

T = K.topic(
    slug='k6-http', topic='k6-http', step=(4, 'Requests and options', 'k6-s4', 'HTTP requests and every way to configure a test.', 'Beginner'),
    title='HTTP requests: GET, POST, params, timings and batch', short='HTTP requests', badge='4.1', minutes=50,
    lead='Every request method in k6/http with real runs against Bytes Cafe: GET and JSON, a full log in and order journey, the six timing phases, params for headers, tags and timeouts, parallel batch requests, the new http.query, and what counts as a failed request.',
    desc='k6 http.get, http.post, http.del, http.query, http.batch, params, headers, tags, timeout, response timings, http_req_duration, expectedStatuses, URL grouping',
    summary='Requests, responses, timings, params, batch and failed statuses with k6/http.',
    keywords=['http.get', 'http.post', 'http.batch', 'timings', 'expectedStatuses'],
    recap='<p>k6/http sends real requests and gives back a response with status, body, headers and timings. Params shape each request, and expectedStatuses decides what counts as failed.</p>',
    added='2026-12-03')
