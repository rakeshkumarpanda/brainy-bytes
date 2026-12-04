# Getting started 3.3: the test lifecycle. Facts from the Grafana k6 documentation (using-k6/test-lifecycle,
# k6-options/reference for setupTimeout and teardownTimeout, default 60s), checked December 2026. The number of times
# init code runs, exit code 107 for a request in the init context, and how setup data behaves were observed by running
# the scripts on this page with k6 v2.4.0.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('four', 'The four stages of every test', f'''
{talk('Think of a school sports day. Before the day, the teachers print the timetable and lay out the cones. That is init. In the morning, one teacher unlocks the shed and hands out the bibs. That is setup. Then the races run again and again all day. That is the VU code. In the evening, one teacher collects the bibs and locks up. That is teardown. Every k6 test follows the same four stages in the same order.')}
{viz('k6life')}
{table(['Stage', 'How you write it', 'Runs', 'Use it for'], [
    ['1. init', 'Code outside any function', 'Once to read options, once per VU, and again for the helper that runs setup and teardown', 'Imports, options, open() files, SharedArray, custom metrics'],
    ['2. setup', '<code>export function setup()</code>', 'Once, before the load', 'Log in, create test data, check the system is up'],
    ['3. VU code', '<code>export default function (data)</code>', 'Once per iteration, again and again', 'Requests, checks, sleep'],
    ['4. teardown', '<code>export function teardown(data)</code>', 'Once, after the load', 'Delete test data, send a message that the test ended']])}
{note('Only init and the default function are required. setup and teardown are optional.', 'tip')}
''', kw=['test lifecycle', 'init', 'setup', 'teardown', 'default function', 'stages of a k6 test'])

K.lesson('init', 'Init code: getting ready', f'''
{talk('Init code is everything at the top level of the file. It runs before the load starts, and it runs many times, because every VU gets its own fresh copy of your script. That is why init is the place to read files and build data, but not to call the system you are testing. If init code could make requests, a test with a thousand VUs would send a thousand surprise requests before it even started. k6 forbids it and stops with exit code 107.')}
{k6('life-init-req', 'A request at the top level: not allowed', """
import http from 'k6/http';

const menu = http.get('http://localhost:3333/api/menu');       ## init context: requests are not allowed here

export default function () {
  console.log(menu.status);
}
""", exit=107, expect='not supported')}
{k6('life-open', 'Reading a file in init is the right way', """
const dishes = JSON.parse(open('./dishes.json'));               ## open() only works in init, the path is relative to the script

export const options = { iterations: 1 };

export default function () {
  console.log(`${dishes.length} dishes to test, first is ${dishes[0]}`);   ## the data is ready for VU code
}
""", files={'dishes.json': '["Masala Dosa", "Paneer Wrap", "Filter Coffee"]'}, cut='log', expect='3 dishes')}
{note('Because init runs once per VU, a big file opened with open() is copied into every VU. For large data use SharedArray, which keeps one copy for all VUs. The Scripting section shows how.', 'warn')}
''', kw=['init context', 'init code', 'open()', 'exit code 107', 'requests in init not supported', 'load files'])

K.lesson('setup', 'setup() and teardown(): once before, once after', f'''
{talk('Imagine every VU had to log in before ordering. A thousand VUs would mean a thousand log ins, and you would be load testing the login page instead of ordering. setup() fixes this. It runs once, can make real requests, and whatever it returns is handed to every VU and to teardown(). Here setup logs in as asha, every VU places orders with her token, and teardown reports how busy the kitchen was at the end.')}
{k6('life-setup', 'Log in once in setup, use the token in every iteration', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 4 };
const BASE = 'http://localhost:3333';
const JSON_HEADERS = { 'Content-Type': 'application/json' };

export function setup() {                                       ## runs once, before any VU starts
  const res = http.post(`${BASE}/api/login`, JSON.stringify({ username: 'asha', password: 'pass123' }), { headers: JSON_HEADERS });
  check(res, { 'logged in': (r) => r.status === 200 });
  return { token: res.json('token') };                          ## this object is given to every VU and to teardown
}

export default function (data) {                                ## data is what setup returned
  const res = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId: 5, qty: 1 }),
    { headers: { ...JSON_HEADERS, Authorization: `Bearer ${data.token}` } });   ## use the shared token
  check(res, { 'order placed': (r) => r.status === 201 });
  console.log(`VU ${__VU} ordered ${res.json('item')}, order ${res.json('id')}`);
}

export function teardown(data) {                                ## runs once, after all iterations
  const res = http.get(`${BASE}/api/health`);
  console.log(`teardown: kitchen now ${res.body}`);
}
""", cut='log', expect='teardown')}
{steps('Rules that catch people out', [
    'setup() must finish within <b>setupTimeout</b>, 60 seconds by default, or the test fails before any VU starts. teardown() has <b>teardownTimeout</b>, also 60 seconds.',
    'What setup returns is copied as JSON. Numbers, strings, arrays and plain objects work. Functions and class objects do not survive the trip.',
    'Each VU gets its own copy. If one VU changes data.token, only that VU sees the change.',
    'If setup() throws an error, teardown() is not called. Clean up carefully inside setup.',
    'Skip them with <code>k6 run --no-setup --no-teardown</code>, useful when you rerun against data that already exists.'])}
''', kw=['setup function', 'teardown function', 'setup data', 'token', 'setupTimeout', 'no-setup', 'login once'])

K.lesson('order', 'Watching the order of the stages', f'''
{talk('Let us prove the order instead of trusting a diagram. This script prints a line from every stage. Read the output from top to bottom. The init line appears several times. __VU is 0 when k6 runs init for reading options, setup, teardown and the summary, and 1 or 2 for the real VUs. Then setup runs once, the iterations run, and teardown runs once at the end.')}
{k6('life-order', 'Print a line from every stage', """
console.log(`init code (__VU=${__VU})`);                        ## top level: runs several times

export const options = { vus: 2, iterations: 4 };

export function setup() {
  console.log('setup, once');
  return { started: Date.now() };
}

export default function (data) {
  console.log(`VU ${__VU}, iteration ${__ITER}`);               ## the VU code loop
}

export function teardown(data) {
  console.log(`teardown, once, ${Date.now() - data.started} ms after setup`);
}
""", cut='log', expect='teardown, once')}
{note('Which VU runs which iteration is up to k6. With shared iterations a fast VU can take more than its half. Never write a script that depends on a fixed order between VUs.', 'tip')}
''', kw=['lifecycle order', '__VU 0', 'init runs many times', 'setup once', 'teardown once'])

K.lesson('loop', 'The VU loop: what resets between iterations', f'''
{talk('When a VU reaches the end of the default function, it starts again from the top, like a runner finishing a lap and starting the next one. Between laps k6 tidies up. Cookies are cleared, so each iteration starts like a new visitor, unless you set noCookiesReset. Keep alive connections are kept by default, which is what a real browser does. Variables you declared at the top level keep their value inside that VU, but other VUs never see them.')}
{table(['Thing', 'Between iterations of one VU', 'Between different VUs'], [
    ['Cookies', 'Cleared (keep them with noCookiesReset: true)', 'Never shared'],
    ['TCP connections', 'Reused (drop with noVUConnectionReuse: true)', 'Never shared'],
    ['Top level variables', 'Keep their value', 'Each VU has its own copy'],
    ['Data from setup()', 'Same copy, any change stays in that VU', 'Each VU has its own copy']])}
{deep('async functions and the event loop', '<p>The default function, setup and teardown may be async functions. k6 waits until every promise they start has finished. If a promise can never finish, k6 v2 reports that the function did not finish because it is still awaiting an operation that never completed. Use async for the browser module, WebSockets and http.asyncRequest. Plain synchronous http.get is still the simplest choice for most protocol tests.</p>')}
''', kw=['VU loop', 'iteration reset', 'cookies cleared', 'noCookiesReset', 'connection reuse', 'async default function'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Putting work in the right stage keeps a test fast and honest.')}
{ladder(
    '<p>Know the four stages: init, setup, VU code, teardown.</p>',
    '<p>Read files in init, log in once in setup, pass the token through data, clean up in teardown.</p>',
    '<p>Avoid measuring the wrong thing, for example logging in every iteration by mistake, and know the timeouts.</p>',
    '<p>Design setup for huge tests: pre created users, tokens per VU from a SharedArray, and teardown that is safe to rerun.</p>')}
{challenge('life-setup-ch', 'Move the login to setup', 'This script logs in on every iteration, so most of the load hits the login page. Move the login into setup() and pass the token to the default function, so that only one login request is made in the whole test.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 3, iterations: 9 };
const H = { 'Content-Type': 'application/json' };

export default function () {
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H });
  const token = login.json('token');
  const res = http.post('http://localhost:3333/api/orders', JSON.stringify({ itemId: 1, qty: 2 }), { headers: { ...H, Authorization: `Bearer ${token}` } });
  check(res, { 'order placed': (r) => r.status === 201 });
}
""", [('Only one login request in the whole test', "r.reqLog.filter(x => x.url.includes('/api/login')).length === 1"), ('9 orders placed', "r.reqLog.filter(x => x.url.includes('/api/orders') && x.status === 201).length === 9"), ('A setup function is used', "src.includes('export function setup')")], """
export function setup() {
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: 'pass123' }), { headers: H });
  return { token: login.json('token') };
}

export default function (data) {
  const res = http.post('http://localhost:3333/api/orders', JSON.stringify({ itemId: 1, qty: 2 }), { headers: { ...H, Authorization: `Bearer ${data.token}` } });
  check(res, { 'order placed': (r) => r.status === 201 });
}""")}
{grow('Name the four stages.', 'Use setup and teardown well.', 'Design data flow for very large tests.')}
''', kw=['beginner to expert', 'challenge', 'login once'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>init</b>: top level code, runs once per VU and a few extra times, no requests (exit code 107), open() files here.',
    '<b>setup()</b>: once before the load, can make requests, returns data for every VU. 60 second setupTimeout.',
    '<b>default(data)</b>: the VU loop, cookies cleared each iteration, connections kept.',
    '<b>teardown(data)</b>: once after the load, not called if setup threw.',
    '<b>Flags</b>: --no-setup and --no-teardown skip them.'],
    'Requests and options 4.1: every kind of HTTP request and what the response gives you.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which stage runs once before the load starts and may make requests?', ['init', 'setup', 'default', 'teardown'], 1, 'Before the load.', 'Its return value goes to every VU.')
K.quiz('e', 'Which two stages are required?', ['setup and teardown', 'init and the default function', 'only teardown', 'all four'], 1, 'The minimum script.', 'setup and teardown are optional.')
K.quiz('e', 'Where should open() be called?', ['In the default function', 'In init code', 'In teardown', 'Anywhere'], 1, 'Files load before the test.', 'open() fails in VU code.')
K.quiz('m', 'What happens if init code calls http.get?', ['It works', 'k6 stops with exit code 107: requests are not supported in the init context', 'It is retried', 'Only VU 1 runs it'], 1, 'Not allowed.', 'Use setup for requests before the load.')
K.quiz('m', 'What does default(data) receive?', ['The options', 'A copy of what setup returned', 'The response', 'Nothing'], 1, 'From setup.', 'Copied as JSON.')
K.quiz('m', 'Between two iterations of the same VU, cookies are', ['kept', 'cleared, unless noCookiesReset is true', 'shared with other VUs', 'sent to teardown'], 1, 'New visitor each time.', 'Connections are kept.')
K.quiz('m', 'Why log in once in setup instead of every iteration?', ['It is required', 'Otherwise most of the load hits the login page and you measure the wrong thing', 'Tokens expire', 'setup is faster'], 1, 'Measure what you mean.', 'Unless login itself is what you test.')
K.quiz('h', 'setup() takes 90 seconds with default options. What happens?', ['Nothing', 'The test fails before any VU starts, setupTimeout is 60s', 'Teardown runs', 'VUs start anyway'], 1, '60 seconds.', 'Raise setupTimeout if needed.')
K.quiz('h', 'setup returns { fn: () => 1 }. What does the VU get?', ['The function', 'No working function, data is copied as JSON', 'An error at init', 'A promise'], 1, 'JSON copy.', 'Only plain data survives.')
K.quiz('h', 'setup() throws an error. Is teardown() called?', ['Yes', 'No', 'Only in the cloud', 'Twice'], 1, 'Docs warning.', 'Clean up inside setup.')
K.quiz('x', 'Interview: why does k6 run init code once per VU?', ['A bug', 'Each VU is its own JavaScript runtime, so each one needs its own copy of the script, imports and options', 'To warm the cache', 'To count VUs'], 1, 'Separate runtimes.', 'That is also why large data needs SharedArray.')

K.calc('e', 'A test has 50 VUs. At least how many times does init code run (once per VU plus once to read options)?', '51', 'Add one.', ['50 VUs.', 'Plus 1 for the options.', eq('50 + 1 = 51')], check=51)
K.calc('e', 'With login in every iteration, 3 VUs run 9 iterations. How many login requests?', '9', 'One per iteration.', ['9 iterations.', '1 login each.', eq('9 logins')], check=9)
K.calc('m', 'Moving login to setup leaves 1 login request instead of 9. By what percent did logins drop? Give 1 decimal.', '88.9', '(old − new) ÷ old.', ['9 − 1 = 8.', '8 ÷ 9 = 0.889.', eq('88.9%')], check=800 / 9, tol=0.05)
K.calc('m', 'A 2 MB JSON file is opened with open() in init and the test has 200 VUs. About how many MB of copies is that?', '400', 'One copy per VU.', ['2 MB per VU.', '200 VUs.', eq('2 × 200 = 400 MB')], check=400)
K.calc('h', 'setup creates 500 users, each in 120 ms, one after another. Is it within the 60 s setupTimeout? Give the seconds.', '60', '500 × 0.12.', ['500 × 120 ms = 60,000 ms.', '= 60 s, right at the limit.', eq('60 s, raise setupTimeout to be safe')], check=60)
K.calc('h', 'The same 2 MB file in a SharedArray is kept once. How many MB are saved compared with 200 copies?', '398', 'Copies minus one.', ['200 copies = 400 MB.', 'Shared = 2 MB.', eq('400 − 2 = 398 MB')], check=398)

K.must('Four stages', 'init (top level), setup() once, default(data) per iteration, teardown(data) once.')
K.must('Init rules', 'Runs once per VU and a few extra times. Imports, options and open() go here. No requests (exit code 107).')
K.must('setup data', 'Returned value is copied as JSON to every VU and to teardown. Each VU has its own copy.')
K.must('Timeouts', 'setupTimeout and teardownTimeout are 60s by default.')
K.must('Iteration reset', 'Cookies cleared each iteration, keep alive connections kept, top level variables stay per VU.')

T = K.topic(
    slug='k6-lifecycle', topic='k6-lifecycle', step=(3, 'Install and first run', 'k6-s3', 'Install k6, run your first test and learn the test lifecycle.', 'Beginner'),
    title='The test lifecycle: init, setup, VU code and teardown', short='Test lifecycle', badge='3.3', minutes=40,
    lead='The four stages every k6 test goes through, what belongs in each one, why init cannot make requests, how setup passes data such as a login token to every VU, and what resets between iterations.',
    desc='k6 test lifecycle, init context, setup function, teardown function, setup data, setupTimeout, open(), exit code 107, VU loop, cookies reset',
    summary='init, setup, VU code and teardown, with real runs that prove the order.',
    keywords=['test lifecycle', 'setup', 'teardown', 'init context', 'setup data'],
    recap='<p>Init prepares, setup runs once before the load, the default function is the loop every VU repeats, and teardown runs once at the end.</p>',
    added='2026-12-03')
