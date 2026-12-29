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
<h3>The waiter who carries slips of paper</h3>
<p>In a certain restaurant the guests are not allowed to go into the kitchen, and the cooks never come out. Between the two there is a waiter who does nothing but carry slips of paper. You write on a slip, &ldquo;The menu, please.&rdquo; He carries it into the kitchen and comes back with an answer. On the answer there are three things. At the top a number that says how it went. Below it what you wanted. And on the edge a few small notes, for example in which language it is written.</p>
<p>This is HTTP, the language that every browser and every app uses with a server. The slip that goes in is called a request, and the one that comes back a response. Whenever you open a page, scroll or press a heart, such slips are going back and forth. On a large page it is a hundred of them within two seconds, and you do not notice any of it.</p>
<p>There are different kinds of slips. The most common one is GET. It means, &ldquo;Give me something.&rdquo; It changes nothing in the kitchen. You may ask for the menu ten times, and it is still the same menu.</p>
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
<h3>What came back</h3>
<p>http.get sends the slip off and waits. What comes back is in res. The script looks at the four most important things in it.</p>
<p>res.status_text says &ldquo;200 OK&rdquo;. The number is for machines, the words are for you. res.headers are the notes on the edge. Here it says application/json, that is, &ldquo;The content is in JSON.&rdquo; JSON is a way of writing down lists and properties so that every program can read them.</p>
<p>Then it becomes interesting. res.json(&rsquo;#&rsquo;) asks, &ldquo;How many are there?&rdquo; The answer is 5. res.json(&rsquo;0.name&rsquo;) asks, &ldquo;What is the name of the first one?&rdquo; Computers begin counting at 0, so 0 is the first. This saves you from unpacking the entire list if you only want to know one small thing. It is like asking the waiter, &ldquo;What is the first thing on the menu?&rdquo; instead of reading the whole card.</p>
<p>And in the last step it does unpack everything and prints the names. Look at the address once more. Behind the question mark it says veg=true. This is an addition to the request: &ldquo;The menu, please, and only without meat.&rdquo; The cafe has six dishes, and five came. The biryani is missing. So the filter works.</p>
<h3>A habit that pays off</h3>
<p>Always look at the content once, before you measure it. In a load test with a million requests you will never again see a single answer. If the server says, &ldquo;200 OK, no dishes found,&rdquo; because you have mistyped something in the filter, then you are measuring for an hour how quickly it can find nothing. That is usually very quick, and the report looks great.</p>
''', kw=['http.get', 'GET request', 'response object', 'res.json', 'res.status', 'res.headers', 'query string'])

K.lesson('crud', 'POST, GET, DELETE: a whole order journey', f'''
<h3>From the order to the cancellation</h3>
<p>You sit down in the cafe. First you show your guest card, and you get a wristband. Then you fill in an order slip, &ldquo;Two biryanis.&rdquo; The waiter brings a piece of paper with a number on it, 1005. After five minutes you ask, &ldquo;How far is 1005?&rdquo; &ldquo;It is cooking.&rdquo; Then you get a call and have to leave. You say, &ldquo;Please cancel 1005.&rdquo; &ldquo;Has been cancelled.&rdquo;</p>
<p>You have done four different things with one and the same order. You created it, you looked at it, and you deleted it. You could also have changed it. In almost every program that people use, it is always these four: create, read, update, delete. That is why there is a word for it, CRUD. In HTTP there is a kind of slip for each. POST creates. GET reads. PUT and PATCH change. DELETE removes.</p>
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
<h3>Step by step through the script</h3>
<p>The first slip is the login. It is a POST, since you are handing something over: name and password. Two things about it deserve attention. JSON.stringify turns the object into text, since only text can be written on a slip. And the header Content-Type says in which language this text is written. If you leave it out, the server gets a slip on which there is something in a language that it does not recognise. Many servers then answer with 400 or 415. This is the mistake that nearly everybody makes with their first POST.</p>
<p>The answer contains the token, the wristband. In the next line the script puts it into the header Authorization, with the word Bearer in front. Bearer means &ldquo;whoever carries this&rdquo;. The server does not ask who you are. It asks whether you have a valid wristband. This is why one must not pass it on.</p>
<p>Then comes the order. The dish with number 3, two of them. The answer is 201 and not 200. 201 means &ldquo;created&rdquo;. It is a small difference, and it is worth checking exactly for it. The script takes the number of the order out of the answer and uses it in the next two slips.</p>
<p>This is the most important thing in this lesson. The number 1005 did not exist when you wrote the script. It only came into being while the script was running. You take something out of an answer and use it in the next question. This is called correlation, and nearly every real test consists of it. Whoever writes a fixed number into the script is testing one and the same order a thousand times.</p>
<p>In the output everything is in the right order: 2 × 220 = 440 rupees, &ldquo;cooking&rdquo;, &ldquo;deleted&rdquo;.</p>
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
<h3>The parts of the table that surprise people</h3>
<p>With http.del there is a null in the middle. The second place always belongs to the body, and here there is none, so you write null. If you forget this and put the headers in second place, the server gets your wristband as a letter and not on the wrist. It answers with 401, not logged in, and you look for the mistake in the login for half an hour.</p>
<p>And http.query is new. Until now there was a gap in the language. If you wanted to search for something complicated, with twenty filters, it did not fit into the address, and with POST one was pretending to create something. QUERY closes the gap: it carries a body and nevertheless changes nothing. Not many servers understand it yet.</p>
<h3>Clean up behind you</h3>
<p>In this script each round creates an order and deletes it again. This is polite. If you leave out the deleting and run the test every night with 100,000 rounds, there will be three million invented orders in the database after a month. The test then becomes slower from night to night, and somebody will think that the program is getting worse. In reality the cupboard is just full.</p>
''', kw=['http.post', 'http.put', 'http.patch', 'http.del', 'http.request', 'JSON.stringify', 'Content-Type', 'Bearer token', 'CRUD'])

K.lesson('timings', 'Where the time goes in one request', f'''
<h3>The parcel that took three days</h3>
<p>You order something, and it takes three days until it is there. You are annoyed. But at whom? Let us look at the parcel more closely. For one day it lay in the warehouse until somebody packed it. For half a day it was on a lorry. For one day it was lying at the post office. And for half a day it was in the delivery van. If you complain to the lorry driver, you are complaining to the wrong person.</p>
<p>&ldquo;The page needs 200 milliseconds&rdquo; is just such a sentence. It says how long, and it does not say who. A request is a journey with several sections, and k6 has a stopwatch for each.</p>
<h3>The six sections as a telephone call</h3>
<p>Think of calling an office. First you look for a free telephone. This is blocked: k6 waits for a free line. Then you dial, it rings, somebody picks up and says &ldquo;Hello&rdquo;. This is connecting. Then you agree on a secret language so that nobody can listen in. This is tls_handshaking, and it only happens with https. Then you ask your question. This is sending, usually very short. Then it is quiet. On the other end somebody is leafing through a file. This is waiting. And then the answer is read out to you, receiving.</p>
{viz('k6timing')}
<p>The animation puts the six sections one behind the other. Add up the last three: 1 + 180 + 15 = 196. This is http_req_duration, the number that is at the top of every report. The first three, 2 + 20 + 40 = 62, are not in it. Many people do not know this. If somebody opens your page for the first time, he waits for 258 milliseconds and not for 196.</p>
<p>Why does k6 calculate in this way? Because you only dial once. After that the line stays open, and the next questions come without dialling. If dialling were included, the first number would be large and the others small, and you would be confused. So it is kept separately, and you can look at it when you need it.</p>
<p>Take the second suggestion, waiting at 1,500. Everything else becomes tiny next to it. This is the usual picture with a slow server. If instead receiving is the big bar, the answer is too large. And if connecting is large every time, then the line is not being kept open, and somebody is dialling anew for each sentence.</p>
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
<h3>The same thing for real</h3>
<p>The script asks for the menu twice and prints the sections. With the first request connecting is 3.59 milliseconds. With the second it is 0.00. The line was already open. Waiting is almost the same both times, 8.65 and 8.72, since the kitchen has the same work both times.</p>
<p>And look at how small the rest is. The duration is 8.79, waiting 8.65. So 98 per cent of it is waiting. The cafe takes about 8 milliseconds to answer, and that is what you see. Now you also know what to do if this number is 800 tomorrow: do not talk to the network people. Go to the kitchen.</p>
{note('A long waiting time points at the server, its database or code. Long connecting or TLS times point at the network or at connections not being reused. Long receiving times point at big responses or a slow network.', 'tip')}
<h3>How large is normal</h3>
<p>A few numbers so that you can judge what you see. Within one building connecting takes less than one millisecond. Within one country 10 to 30. From India to Europe about 150, and to the west coast of the United States over 200. This is mainly physics. Light needs its time in the cable, and no programmer can change this. So if your connecting is at 200, the solution is not quicker code. It is a server that stands nearer to the people.</p>
''', kw=['request timings', 'http_req_waiting', 'time to first byte', 'http_req_connecting', 'tls handshaking', 'http_req_blocked', 'http_req_duration'])

K.lesson('params', 'Params: headers, tags and timeouts', f'''
<h3>Instructions on the envelope</h3>
<p>You give a parcel to a courier. In it is the content. On the outside you stick notes: &ldquo;Fragile. Please ring twice. If nobody opens within one minute, bring it back.&rdquo; The content has nothing to do with this. They are instructions for the way.</p>
<p>With each request in k6 the last thing in the brackets is such a set of notes. It is called params. The three most important ones are headers, tags and timeout.</p>
<p>Headers are notes for the server. &ldquo;I am logged in, here is my wristband.&rdquo; &ldquo;What I am sending is JSON.&rdquo; Tags are notes for yourself. The server never sees them. You are writing on the measurement, &ldquo;This belongs to ordering,&rdquo; so that you can sort them later. And timeout is an instruction for the courier: how long he should wait in front of the door.</p>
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
<h3>When nobody opens</h3>
<p>The script asks for something that takes 1.5 seconds and gives the courier only one. In the output there are two lines. The first is a warning by k6 itself, &ldquo;Request Failed, request timeout&rdquo;. The second is from the script: status 0, code 1050.</p>
<p>Status 0 is a number that does not exist in HTTP. k6 uses it to say, &ldquo;There was no answer at all.&rdquo; This is different from 500. With 500 somebody opened the door and said, &ldquo;We have a problem in here.&rdquo; With 0 nobody opened. If you find many zeros in a report, first look at whether the server is running, whether the address is right, and whether the network lets you through. The error_code tells you more exactly which kind of silence it was. 1050 is &ldquo;waited too long&rdquo;.</p>
{table(['Param', 'Example', 'Why'], [
    ['<code>headers</code>', '<code>{ Authorization: &#39;Bearer abc&#39; }</code>', 'Tokens, content type, custom headers'],
    ['<code>tags</code>', '<code>{ name: &#39;menu-item&#39; }</code>', 'Group and filter metrics, used by thresholds'],
    ['<code>timeout</code>', '<code>&#39;10s&#39;</code> or <code>10000</code>', 'Do not wait forever, default 60s'],
    ['<code>redirects</code>', '<code>0</code>', 'Follow fewer redirects (default 10)'],
    ['<code>cookies</code>, <code>jar</code>', '<code>{ theme: &#39;dark&#39; }</code>', 'Send cookies or use a separate cookie jar'],
    ['<code>responseType</code>', '<code>&#39;none&#39;</code>', 'Skip keeping the body when you do not need it, saves memory'],
    ['<code>responseCallback</code>', '<code>http.expectedStatuses(404)</code>', 'Say which statuses count as success for this request'],
    ['<code>auth</code>', '<code>&#39;digest&#39;</code>', 'Digest or NTLM login']])}
<h3>How long should you wait</h3>
<p>If you do not say anything, k6 waits for 60 seconds. Think about yourself: who waits for a page for 60 seconds? Nobody. After 10 they have gone. So a test in which a request is allowed to take 60 seconds describes visitors who do not exist. And there is a practical disadvantage too. Each user who is stuck for 60 seconds makes no other requests in this time. So the load on the server drops just when it gets interesting.</p>
<p>So choose a time after which a real person would have given up, 10 seconds for example. Then a hanging request becomes an error, and this is honest. For the visitor it was one.</p>
<p>And one more note from the table that saves many a test: responseType &rsquo;none&rsquo;. If you do not need the content, k6 throws it away at once. With a picture of 5 megabytes and 1,000 users this decides whether your own computer survives the test.</p>
''', kw=['params', 'headers', 'tags', 'timeout', 'request timeout', 'error_code 1050', 'responseType', 'redirects'])

K.lesson('batch', 'Parallel requests with http.batch', f'''
<h3>Shopping alone or as a family</h3>
<p>A family needs bread, milk and vegetables. The father goes alone. To the baker, there he queues for five minutes. Then to the dairy, five minutes. Then to the market, five minutes. Together a quarter of an hour. The next week all three go. Each queues in a different place at the same time. After five minutes they meet at the exit.</p>
<p>A virtual user in k6 is the father alone. One request, wait, the next one, wait. This is easy to understand, and usually it is right too. But a browser is the family. If you open a page, it fetches the text, then it sees that 12 pictures belong to it, and it fetches many of them at the same time.</p>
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
<h3>905 or 301</h3>
<p>The script does the same thing in both ways. Three requests that take 300 milliseconds each. One after another they take 905 milliseconds, since 3 × 300 = 900, and a little on top. Together they take 301. So the time for all of them is as long as the slowest. If one took 300, one 300 and one 2,000, the family would wait at the exit for two seconds.</p>
<p>This is worth keeping in mind for real pages too. It is no use making eleven pictures quicker if the twelfth is slow.</p>
<p>Does this mean that batch is always better? No. For the server it is harder. One user is now making three demands at the same time. If 100 users do this, there are 300 requests at the door. So only use it where a browser would do it: for the parts of a page. For the steps of a person, first search, then click, then pay, it would be wrong. Nobody pays before they have found something.</p>
<p>There is a limit as well. k6 sends at most 6 at the same time to the same server, as browsers have done for a long time, and 20 altogether. If you put 30 into the list, they are worked through in groups.</p>
<h3>The new kind of slip</h3>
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
<p>This second script shows the QUERY from the lesson on orders. The search word is not in the address but in the body. The answer is a list with one drink. For you this is above all something to know about, not something that you will need tomorrow. If your server does not know it yet, it says 405, &ldquo;I do not know this kind of slip.&rdquo;</p>
''', kw=['http.batch', 'parallel requests', 'batchPerHost', 'http.query', 'QUERY method', 'k6 v2.4.0'])

K.lesson('status', 'Failed or expected? Status codes and URL grouping', f'''
<h3>When &ldquo;no&rdquo; is the right answer</h3>
<p>A bouncer stands at the door of a club. You want to test him. You send somebody without a ticket. If he says, &ldquo;No, you are not coming in,&rdquo; then he has done his work well. If he had let him in, that would be the problem.</p>
<p>With websites this is similar. You delete an order and then ask for it. The server says 404, &ldquo;does not exist&rdquo;. This is excellent. But k6 does not know what you intend. It sees 404 and writes: failed. In the end it says in the report &ldquo;25 per cent errors&rdquo;, and everybody is alarmed, although everything was right.</p>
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
<h3>Telling k6 what you expect</h3>
<p>With http.expectedStatuses(404) you say, &ldquo;With this request 404 is the right answer.&rdquo; Then it no longer counts as an error. You are sending somebody without a ticket, and you have written down beforehand that he should not come in. And the other way round, if a 200 came now, this would be an error, and quite right too.</p>
<p>By default everything from 200 to 399 counts as good and everything else as bad.</p>
{table(['Status range', 'Meaning', 'Counted by default as'], [
    ['200 to 299', 'Success', 'success'],
    ['300 to 399', 'Redirect (k6 follows up to 10)', 'success'],
    ['400 to 499', 'Your request was wrong, for example 401 not logged in, 404 not found, 429 too many requests', 'failed'],
    ['500 to 599', 'The server broke, for example 500, 502, 503 service unavailable, 504 gateway timeout', 'failed'],
    ['0', 'No answer: timeout, connection refused, DNS error', 'failed']])}
<p>Learn the first digit, and you know a hundred numbers at once. 2 means it worked. 3 means it has moved, look over there. 4 means that you did something wrong. 5 means that the server did something wrong. The difference between 4 and 5 settles arguments. If it says 400 and 401 in the report, the mistake is probably in your script. If it says 500 and 503, it is time to speak to the people who built the server. 429 is a special case. It says, &ldquo;You are asking too often.&rdquo; Then somebody is protecting the server against exactly what you are doing.</p>
<h3>A thousand drawers for one thing</h3>
<p>The second half of the script solves a problem that you do not see at first. You ask for order 1, order 2, order 3 and so on up to 1,000. Each has its own address. k6 creates a separate drawer for each address and puts one measurement into it. In the end you have 1,000 drawers with one number each. You cannot calculate a percentile from one number, and the memory fills up as well.</p>
<p>What you want is one drawer with the label &ldquo;view an order&rdquo;. For this there is http.url with the text in the slanting quotation marks. It says to k6, &ldquo;What is in the braces changes. Do not use it for the label.&rdquo; We also ran this script with --out json=results.json. In the file all three dishes carry the same label, http://localhost:3333/api/menu/${{}}. Three measurements, one drawer. You can also give a label of your own, with tags: {{ name: &rsquo;menu-item&rsquo; }}. This is often easier to read.</p>
<p>Do this from the beginning wherever there is a number in the address. Otherwise the test works wonderfully with 10 users, and with 1,000 it becomes slower and slower, and you do not know why.</p>
{note('Watch for 429 and 503 in a load test. They often mean a rate limiter or an overloaded server is pushing back, not that your script is wrong.', 'tip')}
''', kw=['expectedStatuses', 'http_req_failed', 'status codes', '404', '429', '503', 'URL grouping', 'http.url', 'name tag'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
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
<h3>A hint for the exercise</h3>
<p>There are four slips of paper, and each needs something from the one before. Login: you get the wristband. First order: you need the wristband, and you get a number. Second order: the same again, with a different number. Delete: you need the wristband and the first number. Write the numbers into two different variables, firstId and secondId for example. If you use the same one for both, you delete the wrong order, and the check will not even notice it.</p>
{grow('Send requests.', 'Shape them with params.', 'Make results clean and grouped.')}
<h3>A wrong belief</h3>
<p>&ldquo;The status is 200, so everything is right.&rdquo; A server that is overloaded sometimes sends a friendly page, &ldquo;Please try again later,&rdquo; with the status 200. Technically it did answer. For the visitor it was a failure. This is why each important request deserves a second look at its content: is the word that has to be there really there? The number says that the waiter came back. It does not say that he brought what you had ordered.</p>
''', kw=['beginner to expert', 'challenge', 'orders'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open your browser and any website that you like. Press F12, choose &ldquo;Network&rdquo;, and load the page again. Now you see all the slips of paper going back and forth. Look for a GET, look for a POST if there is one, and look for a status that is not 200. Click on one of them and look for the timing. You will find the same six sections there as in this chapter, only under slightly different names.</p>
<p>Then set the animation to what you have seen. Which section is the largest? With most pages it is waiting. If with yours it is something else, you have just made your first real finding.</p>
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
