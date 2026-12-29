# Metrics, data and auth 6.1: built in metrics, custom metrics, tags and groups. Facts from the Grafana k6
# documentation (using-k6/metrics and metrics/reference for the built in metrics and their types,
# javascript-api/k6-metrics for Counter, Gauge, Rate and Trend with the isTime flag, using-k6/tags-and-groups for system
# tags, custom tags, test wide tags, exec.vu.metrics.tags and group_duration), checked December 2026. The summary
# layout (CUSTOM block, GROUP blocks in full mode) is from real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('builtin', 'The metrics k6 collects for you', f'''
<h3>The dashboard that nobody ordered</h3>
<p>You get into a car and drive off. You did not order anything, and yet it says in front of you how fast you are going, how much petrol is left, how hot the engine is, how many kilometres the car has driven in its life. Somebody thought beforehand about what a driver could want to know. On most days you only look at the speed. The other instruments are there for the day on which something is wrong.</p>
<p>k6 has such a dashboard as well. You have not written a single line for it, and still every report is full of numbers. With every request, with every round and with every check, k6 writes something down. These collections of measurements are called metrics. The ones that come by themselves are the built-in metrics.</p>
<p>You already know the most important ones. http_req_duration, how long a request took. http_reqs, how many there were. http_req_failed, how many of them went wrong. iterations, how many rounds were completed. In this lesson we look at the whole dashboard once in peace, so that you know what is there when you need it.</p>
{table(['Metric', 'Type', 'What one sample is'], [
    ['<code>http_reqs</code>', 'Counter', 'One request made'],
    ['<code>http_req_duration</code>', 'Trend (time)', 'sending + waiting + receiving of one request'],
    ['<code>http_req_waiting</code>, <code>_blocked</code>, <code>_connecting</code>, <code>_tls_handshaking</code>, <code>_sending</code>, <code>_receiving</code>', 'Trend (time)', 'One phase of one request'],
    ['<code>http_req_failed</code>', 'Rate', 'Was this request a failure (true or false)'],
    ['<code>iterations</code>', 'Counter', 'One finished run of the default function'],
    ['<code>iteration_duration</code>', 'Trend (time)', 'Time of one iteration, including sleep'],
    ['<code>dropped_iterations</code>', 'Counter', 'An iteration an arrival rate executor could not start (Load modelling)'],
    ['<code>vus</code>, <code>vus_max</code>', 'Gauge', 'Active VUs and allocated VUs'],
    ['<code>checks</code>', 'Rate', 'One check answer'],
    ['<code>group_duration</code>', 'Trend (time)', 'Time to run one group'],
    ['<code>data_received</code>, <code>data_sent</code>', 'Counter', 'Bytes in or out'],
    ['<code>ws_*</code>, <code>grpc_*</code>, <code>browser_*</code>', 'various', 'Added when you use WebSockets, gRPC or the browser module']])}
<h3>How to read the names</h3>
<p>The names look bulky, but they follow a pattern. What begins with http_req belongs to a single request. http_req_waiting is the waiting of one request, http_req_connecting the dialling. What begins with iteration belongs to a whole round. ws_ belongs to WebSockets, a kind of permanent line, grpc_ to another language between servers, and browser_ to tests with a real browser. These last three only appear if you use the thing. An instrument for the trailer is only switched on when a trailer is attached.</p>
<h3>One measurement, one note</h3>
<p>The right column of the table is the one that most people skip, and it is the most important. It says what exactly is written on one note.</p>
<p>Take iteration_duration. One note is &ldquo;one round took 1.01 seconds&rdquo;. In this time is everything that happened in the round: the requests, the calculating, and also the pauses. So if you put a sleep of 5 seconds into the script, this number goes up by 5 seconds, and the server is not a hair slower because of it. Somebody who only looks at iteration_duration and does not know this will complain to the wrong people.</p>
<p>Or take http_req_failed. One note is a yes or a no: &ldquo;Was this request a failure?&rdquo; From many such notes a share comes about. So it is the wrong place to ask how long the failures took.</p>
<p>And then there is dropped_iterations, which many people see for the first time when it is already too late. It counts the rounds that k6 should have started but could not, since no virtual user was free. This is an instrument for the driver himself. It says, &ldquo;It is not the road that is slow, it is you.&rdquo; If this number appears in a report, the test did not bring as much load as was planned. How this comes about you will see in the section on load.</p>
<h3>What is missing on the dashboard</h3>
<p>There is no instrument for the temperature of the other car. k6 is standing outside. It does not know how busy the processor of the server is, whether its memory is full, how many questions are waiting at the database. All of this can only be measured on the server itself, with other tools. This is not a weakness of k6. A guest cannot see how hot the kitchen is either. You just need to know it, so that you do not look for it in the report in vain.</p>
<p>And there is no instrument for your business. k6 does not know what an order is. It only sees that a POST went to an address and that 201 came back. If you want to know, &ldquo;How many biryanis were sold in this test?&rdquo;, you have to build an instrument of your own. How this works comes in the lesson after next. First we need to know what kinds of instruments there are.</p>
''', kw=['built in metrics', 'http_reqs', 'http_req_duration', 'iteration_duration', 'vus', 'data_received', 'metric types'])

K.lesson('types', 'The four metric types', f'''
<h3>Four ways to keep a note</h3>
<p>A small stall at a school festival sells lemonade. Four children are supposed to write something down, and each does it in a different way.</p>
<p>Aylin has a small device with a button. For each glass that is sold she presses it once. In the evening it says 214. She does not know when or to whom. She only knows how many.</p>
<p>Ben looks at the jug. &ldquo;Still three litres.&rdquo; After a while he crosses it out and writes &ldquo;still one litre&rdquo;. Then the jug is filled up again, &ldquo;still five&rdquo;. On his slip there is always only the last number. If you ask him in the evening what it was at noon, he shrugs his shoulders.</p>
<p>Carla asks each customer, &ldquo;Did you like it?&rdquo;, and makes a tick or a cross. In the evening she says, &ldquo;92 per cent.&rdquo;</p>
<p>And Deniz has a stopwatch. For each customer he writes down how long they had to wait. In the evening he has a long list with 214 times. This is the most work, and he can say the most with it: the average, the median, the longest, the 95th percentile.</p>
<p>These are precisely the four kinds of metrics in k6. Aylin is a Counter, Ben a Gauge, Carla a Rate, and Deniz a Trend.</p>
{viz('k6mtypes')}
<h3>The same six numbers, four answers</h3>
<p>The animation takes six numbers, 3, 0, 5, 2, 0, 4, and gives them to each of the four children.</p>
<p>Aylin adds up: 14. Ben only keeps the last one: 4, and he also remembers the smallest and the largest, 0 and 5. Carla only wants to know whether something was there at all. Anything that is not 0 counts as yes. There were four, out of six, so 66.67 per cent. Deniz keeps all of them and calculates: average 2.33, median 2.5.</p>
<p>Check the last one by hand. 14 ÷ 6 = 2.33. Sorted they are 0, 0, 2, 3, 4, 5. The middle is between 2 and 3, so 2.5.</p>
<p>None of the four is wrong, and none of them is the best. They simply answer different questions. With the second suggestion, three times zero, Carla says 0 per cent. Now type in your own numbers, and before you press Play, say what each of the four will answer. If you can do this three times in a row, you have understood the subject.</p>
{table(['Type', 'Add a sample', 'Summary shows', 'Threshold uses'], [
    ['Counter', '<code>c.add(1)</code>', 'total and per second', 'count, rate'],
    ['Gauge', '<code>g.add(7)</code>', 'last value, min, max', 'value'],
    ['Rate', '<code>r.add(ok)</code>', 'percent true, x out of y', 'rate'],
    ['Trend', '<code>t.add(123.4)</code>', 'avg, min, med, max, p(90), p(95)', 'avg, min, max, med, p(N)']])}
<h3>Choosing the right child</h3>
<p>Ask yourself what you want to say at the end. If the sentence begins with &ldquo;In total there were ...&rdquo;, it is a Counter. If it begins with &ldquo;At the moment there are ...&rdquo;, it is a Gauge. &ldquo;Out of a hundred ...&rdquo; is a Rate. &ldquo;Usually it took ..., in bad cases ...&rdquo; is a Trend.</p>
<p>The most frequent mistake is a Gauge where a Trend is needed. Somebody wants to know how long the queue in the kitchen was. They take a Gauge. In the report it says 0. &ldquo;Wonderful, no queue.&rdquo; But this is only the last measurement, taken when the test was already finished and everybody had gone. At noon there were 40 people standing there. Ben crossed it out. If you want to know how the queue was over the whole time, you need the list, so a Trend.</p>
<p>And why does one not always take a Trend, if it can do the most? Because it needs the most space. Aylin&rsquo;s device is just as large with a million glasses as with one. Deniz&rsquo;s list becomes longer with each customer. For a few hundred thousand measurements this does not matter. For something that you only want to count, it is a waste.</p>
''', kw=['Counter', 'Gauge', 'Rate', 'Trend', 'metric types', 'k6/metrics'])

K.lesson('custom', 'Your own metrics', f'''
<h3>What the owner really wants to know</h3>
<p>The owner of the cafe comes to you after the load test. You show her the report, proudly. &ldquo;http_req_duration, p(95), 31 milliseconds!&rdquo; She looks at you in a friendly way and asks, &ldquo;And how many orders did we manage to take?&rdquo;</p>
<p>You look into the report. It says 769 requests. But some of them were questions about how the kitchen is doing. And there was a login as well. How many were orders? It is not written there. k6 does not know that this is what matters to you.</p>
<p>People who run a business do not think in requests. They think in orders, bookings, payments, tickets. If your report speaks this language, they will read it. If it does not, it ends up in a drawer. So you build your own instruments.</p>
{k6('met-custom', 'Four custom metrics for the cafe', """
import http from 'k6/http';
import { Counter, Gauge, Rate, Trend } from 'k6/metrics';

const ordersPlaced = new Counter('orders_placed');                 ## made in init code, one per test
const kitchenBusy = new Gauge('kitchen_busy');
const orderOk = new Rate('order_ok');
const orderTime = new Trend('order_time', true);                   ## true: values are times, print them in ms

export const options = {
  vus: 4,
  duration: '3s',
  thresholds: { order_ok: ['rate>0.95'], order_time: ['p(95)<250'] },   ## thresholds work on custom metrics too
};
const H = { 'Content-Type': 'application/json' };

export function setup() {
  return { token: http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'asha', password: 'pass123' }), { headers: H }).json('token') };
}

export default function (data) {
  const res = http.post('http://localhost:3333/api/orders', JSON.stringify({ itemId: 2, qty: 1 }),
    { headers: { ...H, Authorization: `Bearer ${data.token}` } });
  orderOk.add(res.status === 201);                                 ## true or false
  orderTime.add(res.timings.duration);                             ## a time in ms
  if (res.status === 201) ordersPlaced.add(1);                     ## count only real orders
  kitchenBusy.add(http.get('http://localhost:3333/api/health').json('busy'));   ## the latest reading
}
""", cut='summary', expect='orders_placed')}
<h3>Four instruments for the cafe</h3>
<p>At the top four things are created, one for each of the children from the lesson before. orders_placed is a Counter: how many orders. kitchen_busy is a Gauge: how many cooks are working at the moment. order_ok is a Rate: what share succeeded. And order_time is a Trend: how long did ordering take.</p>
<p>They have to be created at the very top, outside every function. k6 wants to know before the start which instruments there are, so that it can prepare the place for them. If you create one in the middle of the test, you get an error message.</p>
<p>With the Trend there is a small addition, true. This says, &ldquo;These are times.&rdquo; Then the report prints 30.74ms. Without it there would only be 30.74, and in half a year nobody knows whether it was milliseconds, dollars or kilograms.</p>
<p>In the function itself something is written down with add. Look at the line with ordersPlaced: it says <code>if (res.status === 201)</code>. Only orders that have really been created are counted. This sounds obvious. Without this condition you would be counting attempts, and the owner would be happy about orders that never existed.</p>
<h3>What the report says now</h3>
<p>There is a new block, CUSTOM. orders_placed 384, that is 126.6 per second. Now you can give the owner an answer: &ldquo;With four customers who order without a break, we manage 126 orders per second.&rdquo; order_ok 100 per cent. order_time, p(95) 31.3 milliseconds.</p>
<p>Can we check the 126? One order takes about 30.7 milliseconds, and the question about the kitchen another fraction of one. Together about 31. One customer manages 1,000 ÷ 31 = 32 per second, and four manage 128. It fits.</p>
<p>And kitchen_busy says 0. Here is the trap from the last lesson, live. The kitchen was not idle. Next to it you see min=0 max=3. In between, up to three cooks were working. The 0 is only the last look before closing time.</p>
<p>At the top there are ticks at the two rules. For your own instruments you can set rules in just the same way as for the built-in ones. &ldquo;At least 95 per cent of the orders must succeed&rdquo; is a sentence that everybody in the company understands. This is where a load test stops being a matter for technicians.</p>
{note('Name custom metrics in lower case with underscores, and never reuse a built in name. Creating a metric inside the default function is an error, because metrics belong to init code.', 'warn')}
<h3>How many instruments of your own</h3>
<p>Three to five. In an aeroplane there are 200 instruments, and pilots train for years so that they can find the right one. In your report somebody has two minutes. Choose what somebody would really ask about: how many succeeded, what share, how long did the most important thing take. If you find that nobody has asked about one of them for three months, take it out again.</p>
''', kw=['custom metrics', 'new Counter', 'new Trend', 'isTime', 'business metrics', 'orders_placed'])

K.lesson('tags', 'Tags: labels on every sample', f'''
<h3>Stickers on lunch boxes</h3>
<p>In a kindergarten there are 40 lunch boxes on a shelf. All are blue. Before the break there is chaos every time. Then somebody has an idea. Each box gets coloured stickers. A red one for the group of the bears, a yellow one for &ldquo;no nuts&rdquo;, a green one for &ldquo;has to go into the fridge&rdquo;. Suddenly all sorts of questions can be answered. &ldquo;Give me all the ones for the bears.&rdquo; &ldquo;Give me all without nuts.&rdquo; &ldquo;Give me all of the bears that belong in the fridge.&rdquo; Nobody has moved the boxes. They are still in the same place. They only have stickers.</p>
<p>In k6 every measurement is such a box, and a sticker is called a tag. k6 puts some on by itself: which method, which status, which address. And you can add your own.</p>
{table(['Where', 'How', 'Applies to'], [
    ['Request', '<code>http.get(url, { tags: { page: &#39;menu&#39; } })</code>', 'That request only'],
    ['Check', '<code>check(res, { ... }, { step: &#39;login&#39; })</code>', 'That check only'],
    ['Whole test', '<code>options.tags = { testid: &#39;release-2.4&#39; }</code> or <code>--tag testid=release-2.4</code>', 'Every sample of the run'],
    ['From now on in this VU', '<code>exec.vu.metrics.tags.flow = &#39;checkout&#39;</code>', 'Everything this VU does afterwards'],
    ['System tags', 'added by k6: proto, method, status, url, name, group, scenario, expected_response, error_code', 'Every request']])}
<h3>Four places where you can stick something on</h3>
<p>The table shows how large the area is for which a sticker holds. On one single request. On one check. On everything in the entire test. Or on everything that this user does from now on.</p>
<p>The third one is more useful than it looks. With --tag testid=release-2.4 every measurement of this run gets the name of the version. If you collect the results of many tests in a database, you can later put two versions next to each other with one click. Without this sticker they are all in one heap, and you can only tell them apart by the time of day. &ldquo;Was it the one at 14:10 or the one at 14:25?&rdquo;</p>
{k6('met-tags', 'Slice one test by page type', """
import http from 'k6/http';
import exec from 'k6/execution';

export const options = {
  vus: 2,
  duration: '3s',
  tags: { testid: 'cafe-course' },                                 ## on every sample of this run
  thresholds: {
    'http_req_duration{type:api}': ['p(95)>=0'],                   ## always true, used only to print the line
    'http_req_duration{type:page}': ['p(95)>=0'],
  },
};

export default function () {
  exec.vu.metrics.tags.type = 'api';                               ## from here on this VU's samples get type=api
  http.get('http://localhost:3333/api/menu');
  http.get('http://localhost:3333/api/menu/4');
  exec.vu.metrics.tags.type = 'page';                              ## now type=page
  http.get('http://localhost:3333/');
  delete exec.vu.metrics.tags.type;                                ## stop tagging
}
""", cut='summary', expect='type:page')}
<h3>A user who changes the sticker on the way</h3>
<p>In this script the user puts &ldquo;api&rdquo; onto himself. From then on everything that he does carries this sticker: two requests for data. Then he changes it to &ldquo;page&rdquo; and fetches a web page. In the end he takes it off again. This is practical if there are many requests, since you do not have to write the sticker on every single one.</p>
<p>In the report there are three lines. All together: 5.04 milliseconds on average. Only api: 7.43. Only page: 249 microseconds, so 0.25 milliseconds. Again the overall average is a place in which nobody lives. The page is thirty times faster than the data, as it is a finished text that only has to be handed over, while the data is cooked fresh each time.</p>
<p>Calculate the average yourself, it is a nice exercise. In each round there are two requests at 7.43 and one at 0.25. Together 15.11, divided by 3 is 5.04. It fits exactly.</p>
<p>And look at the two rules in the script. &rsquo;p(95)>=0&rsquo; is always true, since no time is negative. They are not meant as rules. They are only there because k6 prints a separate line for each sticker for which there is a rule. This is a well-known trick, and it is worth leaving a comment next to it, so that a colleague does not delete the &ldquo;pointless&rdquo; rule.</p>
<h3>The danger of too many different stickers</h3>
<p>Stickers cost nothing as long as there are only a few kinds. 40 boxes, three colours. But imagine that somebody puts the name of the child, the date and the time on every box. Then each sticker exists exactly once, and you can no longer sort by anything. In addition a database has to keep a separate drawer for each combination.</p>
<p>With k6 this happens quickly when you use the number of the user or of the order as a sticker. With 10,000 orders there are 10,000 drawers. In the report you do not notice it. But k6 needs more and more memory, and if the results go into a database, the people who look after it will call you. A simple rule is: if you cannot write down all the possible values on a sheet of paper beforehand, it should not be a sticker.</p>
{note('Do not put ids, timestamps or user names in tags. Every different value creates a new series, and thousands of series can overload Prometheus or Grafana Cloud. Keep tag values to a small, fixed set.', 'warn')}
''', kw=['tags', 'system tags', 'custom tags', 'options.tags', 'testid', 'exec.vu.metrics.tags', 'cardinality'])

K.lesson('groups', 'Groups: steps of a user journey', f'''
<h3>The chapters of a journey</h3>
<p>Somebody comes back from a journey. You ask, &ldquo;How was it?&rdquo; He could tell you about each single step. &ldquo;I opened the door. I closed the door. I pressed the button of the lift.&rdquo; Nobody wants to hear this. Or he says, &ldquo;It was fine.&rdquo; This does not help either. A good answer has chapters. &ldquo;The flight was exhausting, the hotel was lovely, and on the way back we lost two hours at the border.&rdquo;</p>
<p>Now you know where the problem was. A visit to a website has such chapters too: looking around, logging in, ordering. In each of them there may be several requests. With group() you put them together and give the chapter a name.</p>
{k6('met-groups', 'Browse, log in, order: three groups', """
import http from 'k6/http';
import { group, check } from 'k6';

export const options = { vus: 2, iterations: 4 };
const B = 'http://localhost:3333';
const H = { 'Content-Type': 'application/json' };

export default function () {
  group('browse', () => {                                          ## step 1
    check(http.get(`${B}/api/menu`), { 'menu 200': (r) => r.status === 200 });
  });
  let token;
  group('login', () => {                                           ## step 2
    const r = http.post(`${B}/api/login`, JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H });
    check(r, { 'logged in': (x) => x.status === 200 });
    token = r.json('token');
  });
  group('order', () => {                                           ## step 3
    const r = http.post(`${B}/api/orders`, JSON.stringify({ itemId: 1, qty: 1 }), { headers: { ...H, Authorization: `Bearer ${token}` } });
    check(r, { 'order 201': (x) => x.status === 201 });
  });
}
""", args='--summary-mode=full', cut='summary', expect='GROUP: order')}
<h3>Reading a report with chapters</h3>
<p>The script has three groups: browse, login, order. The report was printed in the long form with --summary-mode=full, and now there are four blocks. First everything together, then each group on its own. Do not be frightened by the length. You only need one line from each block.</p>
<p>browse: on average 9.22 milliseconds. login: 26.18. order: 30.74. So ordering takes three times as long as looking at the menu. And the login is expensive as well, since checking a password takes work, on purpose. If the owner asks, &ldquo;Where should we begin if we want to become faster?&rdquo;, you now have an answer. Without groups there would only have been one number, 22.05, and nobody would have known anything.</p>
<p>Notice too that in the first block 12 questions were asked, and 4 in each group. 4 rounds times 3 chapters.</p>
<p>There is one small thing in the script that beginners like to stumble over. <code>let token;</code> is standing outside the groups. What is created inside the braces of a group is gone at the end of the group. Since the token is fetched in the login group and needed in the order group, it has to lie on the table between the two.</p>
{versus('Groups or scenarios?', ['Question', 'group()', 'scenarios'], [
    ['What it splits', 'Steps inside one journey', 'Different workloads running side by side'],
    ['Has its own load settings', 'No', 'Yes, its own executor, VUs and timing'],
    ['Metric it adds', 'group_duration', 'Samples tagged with scenario'],
    ['Use it for', 'Browse, log in, order', 'Browsers 20 percent, API clients 80 percent']],
    'Use groups for readability inside a journey. Use scenarios, from the Load modelling section, when parts of the traffic behave differently.')}
<h3>Chapters or different travellers</h3>
<p>Groups and scenarios are often mixed up, although the difference is simple. A group is a chapter in the journey of one person. First he looks around, then he orders. A scenario is a different kind of traveller. Some only look around and never buy. Others are programs that fetch prices. They have nothing to do with each other, come in different numbers and at different times.</p>
<p>If you find yourself writing a group for &ldquo;customers who only look&rdquo; and another one for &ldquo;customers who buy&rdquo;, and choosing between them at random, then you actually want scenarios. They get a section of their own.</p>
<p>And one word about the time of a group. It counts everything that happens between the opening and the closing brace, so the pauses too. If you put a sleep into the group order because a person thinks there, then group_duration says that ordering takes 5 seconds. So put the pauses between the groups. The chapter &ldquo;at the hotel&rdquo; does not include the taxi.</p>
''', kw=['group', 'group_duration', 'user journey', 'summary GROUP block', 'groups vs scenarios'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Read the built in metrics in the summary.</p>',
    '<p>Know the four types, make custom metrics for business events, add thresholds to them.</p>',
    '<p>Tag requests, checks and whole runs, slice results by tags, group journeys, keep tag values few.</p>',
    '<p>Design metric and tag naming for Grafana dashboards across many teams and runs, and watch cardinality.</p>')}
{challenge('met-ch', 'Count the vegetarian orders', 'Create a Counter called veg_orders and a Trend called menu_load (as a time). For each iteration, load the menu into menu_load, then pick dish 4 if __ITER is even and dish 3 otherwise, and add 1 to veg_orders only for dish 4. Add a threshold veg_orders count&gt;=4.', """
import http from 'k6/http';

export const options = { vus: 2, iterations: 10 };

export default function () {
  const menu = http.get('http://localhost:3333/api/menu');
  const id = __ITER % 2 === 0 ? 4 : 3;
  const dish = http.get(`http://localhost:3333/api/menu/${id}`);
}
""", [('veg_orders exists and counted at least 4', "r.M.veg_orders && r.M.veg_orders.samples.reduce((a, s) => a + s.v, 0) >= 4"), ('menu_load has 10 samples', 'r.M.menu_load && r.M.menu_load.samples.length === 10'), ('The threshold on veg_orders passed', "r.results.some(x => x.metric === 'veg_orders' && x.ok)")], """
import { Counter, Trend } from 'k6/metrics';

const vegOrders = new Counter('veg_orders');
const menuLoad = new Trend('menu_load', true);

export const options = { vus: 2, iterations: 10, thresholds: { veg_orders: ['count>=4'] } };

export default function () {
  const menu = http.get('http://localhost:3333/api/menu');
  menuLoad.add(menu.timings.duration);
  const id = __ITER % 2 === 0 ? 4 : 3;
  const dish = http.get(`http://localhost:3333/api/menu/${id}`);
  if (dish.json('veg')) vegOrders.add(1);
}""")}
<h3>A hint for the exercise</h3>
<p>There are two instruments to build. Ask yourself which of the four children you need for each. &ldquo;How many vegetarian orders&rdquo; begins with &ldquo;In total there were&rdquo;. &ldquo;How long did the menu take&rdquo; begins with &ldquo;Usually it took&rdquo;. Create both at the very top. For the second one do not forget the true. And then the condition: only count if it was dish number 4. If you put the add outside the condition, the number will be twice as large, and the rule count>=4 will be green all the same. So also look at whether the number itself makes sense.</p>
{grow('Read metrics.', 'Create and tag them.', 'Design metrics for whole organisations.')}
<h3>A wrong belief</h3>
<p>&ldquo;We measure everything, then we will have it when we need it.&rdquo; In a flat where nothing is ever thrown away, you find nothing. A metric that nobody looks at costs memory, takes up space in the report and hides those that matter. Do it the other way round. Begin with the question that somebody will ask after the test. Then choose the instrument that answers it. If there is no question, you do not need an instrument.</p>
''', kw=['beginner to expert', 'challenge', 'custom counter'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go to a place where people are served and be all four children for ten minutes. Count the customers. Write down how many are standing in the queue right now, always over the old number. Ask yourself with each one whether he looked satisfied when he left. And stop the waiting time of each. Then write down one sentence from each of the four slips. You will notice that no slip can replace another.</p>
<p>Then type your waiting times into the animation. It shows you what a Counter, a Gauge, a Rate and a Trend would make of them. For waiting times only one of the four makes sense. Which one, and what nonsense do the other three tell you?</p>
{recap([
    '<b>Built in</b>: http_reqs, http_req_duration and its phases, http_req_failed, iterations, iteration_duration, vus, checks, data.',
    '<b>Types</b>: Counter adds, Gauge keeps the last value, Rate is a share of true, Trend keeps all values for statistics.',
    '<b>Custom</b>: new Counter(&#39;orders_placed&#39;) in init code, .add() in VU code, thresholds allowed. Trend(&#39;x&#39;, true) for times.',
    '<b>Tags</b>: on requests, checks, options.tags, exec.vu.metrics.tags. Keep values few to avoid high cardinality.',
    '<b>Groups</b>: group(&#39;name&#39;, fn) adds group_duration and a GROUP block in the full summary.'],
    'Metrics, data and auth 6.2: test data from files, CSV and environment variables.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which metric type only adds values up?', ['Gauge', 'Counter', 'Trend', 'Rate'], 1, 'Like a turnstile.', 'http_reqs is a Counter.')
K.quiz('e', 'Which type keeps every value so it can give percentiles?', ['Counter', 'Gauge', 'Rate', 'Trend'], 3, 'A list of lap times.', 'http_req_duration is a Trend.')
K.quiz('e', 'Where must custom metrics be created?', ['In the default function', 'In init code', 'In teardown', 'In a config file'], 1, 'Once per test.', 'Then .add() in VU code.')
K.quiz('m', 'What does new Trend(&#39;order_time&#39;, true) mean?', ['It is a counter', 'The values are times, so the summary prints them as ms or s', 'It is required', 'It fails on true'], 1, 'isTime.', 'Without it, plain numbers are printed.')
K.quiz('m', 'Which metric type is http_req_failed?', ['Counter', 'Gauge', 'Rate', 'Trend'], 2, 'A share.', 'Thresholds use rate.')
K.quiz('m', 'How do you tag every sample of a whole run?', ['options.tags or --tag', 'Only per request', 'With group()', 'You cannot'], 0, 'Test wide.', 'Useful as testid in Grafana.')
K.quiz('m', 'Which summary mode shows a block per group?', ['compact', 'full', 'disabled', 'legacy'], 1, 'More detail.', 'legacy was removed in v2.0.')
K.quiz('h', 'Why is putting an order id in a tag a bad idea?', ['Tags must be numbers', 'Every new value creates a new time series, causing high cardinality in Prometheus or Grafana', 'Tags are secret', 'k6 forbids it'], 1, 'Too many series.', 'Use a fixed set of values.')
K.quiz('h', 'What does exec.vu.metrics.tags.flow = &#39;checkout&#39; do?', ['Nothing', 'Adds flow=checkout to everything this VU does from that point on', 'Changes the scenario', 'Starts a group'], 1, 'Dynamic tags.', 'Delete it to stop.')
K.quiz('h', 'Groups or scenarios for 20 percent browser users and 80 percent API clients?', ['Groups', 'Scenarios, because each needs its own load settings', 'Tags only', 'Thresholds'], 1, 'Different workloads.', 'Groups are steps within one journey.')
K.quiz('x', 'Interview: what custom metrics would you add to an e-commerce load test?', ['None', 'Business events such as orders placed (Counter), checkout time (Trend), payment success (Rate), with thresholds tied to SLOs', 'Only CPU', 'Only data_sent'], 1, 'Business view.', 'Stakeholders understand orders, not bytes.')

K.calc('e', 'A Counter gets 1, 1, 1, 1, 1. What does the summary show as the total?', '5', 'Add them.', ['Five samples of 1.', 'Sum.', eq('5')], check=5)
K.calc('e', 'A Gauge gets 3, 8, 2. What value does it show?', '2', 'The last one.', ['Gauge keeps the latest.', 'Last was 2.', eq('value = 2')], check=2)
K.calc('m', 'A Rate gets true, false, true, true. What percent?', '75', 'True ÷ all.', ['3 true.', '4 samples.', eq('3 ÷ 4 = 75%')], check=75)
K.calc('m', 'A Trend gets 10, 20, 30, 40. What is the average?', '25', 'Sum ÷ count.', ['10 + 20 + 30 + 40 = 100.', '4 values.', eq('25')], check=25)
K.calc('h', '6 orders in 0.25 s. What per second rate does the Counter show?', '24', 'Count ÷ seconds.', ['6 orders.', '0.25 s.', eq('6 ÷ 0.25 = 24/s')], check=24)
K.calc('h', 'A tag holds the user id for 50,000 users, on 12 metrics. How many series could that create at most?', '600000', 'Multiply.', ['50,000 values.', '12 metrics.', eq('600,000 series')], check=600000)

K.must('Four types', 'Counter (sum), Gauge (last value), Rate (share of true), Trend (all values, statistics).')
K.must('Custom metrics', "import { Counter, Trend } from 'k6/metrics'. Create in init, .add() in VU code. new Trend('t', true) for times.")
K.must('Tags', 'Per request, per check, options.tags or --tag for the run, exec.vu.metrics.tags for a VU. Keep values few.')
K.must('Groups', "group('login', () => {...}) adds group_duration and the group tag. Full summary shows GROUP blocks.")
K.must('Built in metrics', 'http_reqs, http_req_duration, http_req_failed, iterations, iteration_duration, vus, checks, data_received, data_sent, dropped_iterations.')

T = K.topic(
    slug='k6-metrics', topic='k6-metrics', step=(6, 'Metrics, data and auth', 'k6-s6', 'Custom metrics, tags, test data, correlation and modules.', 'Intermediate'),
    title='Metrics, tags and groups', short='Metrics, tags and groups', badge='6.1', minutes=45,
    lead='The metrics k6 collects by itself, the four metric types, custom business metrics with thresholds, tags at every level and the cardinality trap, and groups for the steps of a user journey.',
    desc='k6 built in metrics, Counter, Gauge, Rate, Trend, custom metrics, k6/metrics, tags, system tags, options.tags, exec.vu.metrics.tags, group, group_duration, cardinality',
    summary='Built in and custom metrics, tags and groups.',
    keywords=['metrics', 'custom metrics', 'tags', 'groups', 'Trend'],
    recap='<p>Every sample in k6 belongs to a Counter, Gauge, Rate or Trend, carries tags, and can be grouped. Custom metrics measure what the business cares about.</p>',
    added='2026-12-03')
