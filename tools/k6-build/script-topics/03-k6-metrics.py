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
{talk('A car dashboard shows speed, fuel and engine temperature without you asking. k6 does the same. Every request, every iteration and every check adds a sample to a built in metric. You have already met many of them in the summary. Each metric has a type, which decides how its samples are combined: added up, kept as the latest value, counted as a share, or kept in full for statistics.')}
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
''', kw=['built in metrics', 'http_reqs', 'http_req_duration', 'iteration_duration', 'vus', 'data_received', 'metric types'])

K.lesson('types', 'The four metric types', f'''
{talk('Every metric in k6, built in or your own, is one of four types. A Counter is like the click counter at a stadium gate, it only adds up. A Gauge is like a fuel gauge, it shows the latest reading. A Rate is like a goalkeeper’s save percentage, a share of yes answers. A Trend keeps every value, like a list of lap times, so it can tell you the average, the median and the percentiles. The trace below feeds the same numbers into all four.')}
{viz('k6mtypes')}
{table(['Type', 'Add a sample', 'Summary shows', 'Threshold uses'], [
    ['Counter', '<code>c.add(1)</code>', 'total and per second', 'count, rate'],
    ['Gauge', '<code>g.add(7)</code>', 'last value, min, max', 'value'],
    ['Rate', '<code>r.add(ok)</code>', 'percent true, x out of y', 'rate'],
    ['Trend', '<code>t.add(123.4)</code>', 'avg, min, med, max, p(90), p(95)', 'avg, min, max, med, p(N)']])}
''', kw=['Counter', 'Gauge', 'Rate', 'Trend', 'metric types', 'k6/metrics'])

K.lesson('custom', 'Your own metrics', f'''
{talk('Built in metrics describe requests. Your business cares about other things too: how many orders were placed, how long the menu took, how often an order succeeded, how long the kitchen queue was. Create custom metrics with the classes from k6/metrics, in init code, then add samples in VU code. They appear in the CUSTOM block of the summary and can have thresholds like any other metric. For a time Trend, pass true as the second argument so the summary prints milliseconds.')}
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
{note('Name custom metrics in lower case with underscores, and never reuse a built in name. Creating a metric inside the default function is an error, because metrics belong to init code.', 'warn')}
''', kw=['custom metrics', 'new Counter', 'new Trend', 'isTime', 'business metrics', 'orders_placed'])

K.lesson('tags', 'Tags: labels on every sample', f'''
{talk('A tag is a label stuck on a sample, like a coloured sticker on a lunch box. k6 adds system tags by itself, such as method, status, url, name, scenario and group. You can add your own on a single request, on a check, on a whole test with options.tags, or on everything a VU does from now on with exec.vu.metrics.tags. Tags are how you slice results later: by endpoint in a threshold, by test run in Grafana, by page type in a dashboard.')}
{table(['Where', 'How', 'Applies to'], [
    ['Request', '<code>http.get(url, { tags: { page: &#39;menu&#39; } })</code>', 'That request only'],
    ['Check', '<code>check(res, { ... }, { step: &#39;login&#39; })</code>', 'That check only'],
    ['Whole test', '<code>options.tags = { testid: &#39;release-2.4&#39; }</code> or <code>--tag testid=release-2.4</code>', 'Every sample of the run'],
    ['From now on in this VU', '<code>exec.vu.metrics.tags.flow = &#39;checkout&#39;</code>', 'Everything this VU does afterwards'],
    ['System tags', 'added by k6: proto, method, status, url, name, group, scenario, expected_response, error_code', 'Every request']])}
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
{note('Do not put ids, timestamps or user names in tags. Every different value creates a new series, and thousands of series can overload Prometheus or Grafana Cloud. Keep tag values to a small, fixed set.', 'warn')}
''', kw=['tags', 'system tags', 'custom tags', 'options.tags', 'testid', 'exec.vu.metrics.tags', 'cardinality'])

K.lesson('groups', 'Groups: steps of a user journey', f'''
{talk('A real visit has steps: browse the menu, log in, place an order. group() wraps the requests of one step under a name. Each group adds a group tag to everything inside it and a group_duration sample for how long the whole step took. In the full summary every group gets its own block, which makes long journeys easy to read. Since k6 v2.3, group also works with async functions.')}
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
{versus('Groups or scenarios?', ['Question', 'group()', 'scenarios'], [
    ['What it splits', 'Steps inside one journey', 'Different workloads running side by side'],
    ['Has its own load settings', 'No', 'Yes, its own executor, VUs and timing'],
    ['Metric it adds', 'group_duration', 'Samples tagged with scenario'],
    ['Use it for', 'Browse, log in, order', 'Browsers 20 percent, API clients 80 percent']],
    'Use groups for readability inside a journey. Use scenarios, from the Load modelling section, when parts of the traffic behave differently.')}
''', kw=['group', 'group_duration', 'user journey', 'summary GROUP block', 'groups vs scenarios'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Metrics are the raw material of every conclusion you draw from a test.')}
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
{grow('Read metrics.', 'Create and tag them.', 'Design metrics for whole organisations.')}
''', kw=['beginner to expert', 'challenge', 'custom counter'])

K.lesson('recap', 'Chapter summary', f'''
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
