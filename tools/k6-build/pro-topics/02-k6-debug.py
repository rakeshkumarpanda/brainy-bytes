# Automation 13.2: debugging k6 scripts. Facts from the Grafana k6 documentation (using-k6/http-debugging: --http-debug
# logs requests and responses without the body, --http-debug=full adds the body, --http-debug-redact masks
# Authorization, Cookie, Set-Cookie and API key headers but not URLs or bodies; javascript-api/error-codes and the shared
# k6-errors-list: 1050 request timeout, 1101 no IP for host, 1211 dial timeout, 1212 connection refused, 1220 reset by
# peer, 1310 unknown certificate authority, 1400 to 1599 HTTP status; testing-guides/running-large-tests: context deadline
# exceeded, i/o timeout, socket: too many open files), the k6 v2.4.0 command help (k6 inspect, k6 archive, -v,
# --console-output, -w/--throw, --log-format) and real runs, checked December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs, challenge

K = Kit()

K.lesson('why', 'A calm way to find what went wrong', f'''
{talk('Every tester has seen it: the script worked yesterday, today every check fails and the summary is full of red. Guessing wastes hours. A doctor does not guess either. First they ask where it hurts, then they run one test at a time until the cause is clear. Debugging a k6 script works the same way. Make the run tiny, look at what was really sent and received, and change one thing at a time.')}
{viz('k6debug')}
{steps('The debugging routine', [
    '<b>Shrink the run.</b> Use 1 VU and 1 iteration: <code>k6 run --vus 1 --iterations 1 script.js</code>. Problems are much easier to read without noise.',
    '<b>Read the first error, not the last.</b> One early failure, such as a failed login, often causes all the errors after it.',
    '<b>See the real traffic.</b> Add <code>--http-debug</code>, or <code>--http-debug=full</code> to include bodies.',
    '<b>Print what the script sees.</b> Use <code>console.log</code> on status, headers and the parts of the body you use.',
    '<b>Fix one thing and run again.</b> Then grow the load back step by step.'])}
''', kw=['debugging', 'troubleshooting', '1 VU 1 iteration', 'debug routine'])

K.lesson('httpdebug', 'See every request and response', f'''
{talk('--http-debug prints each request k6 sends and each response it gets back, with all the headers. It is the quickest way to answer questions like: did my token go out, which status came back, did the server set a cookie. Add --http-debug-redact so passwords and tokens are hidden, because logs are often shared.')}
{k6('dbg-http', 'Headers in and out, with secrets masked', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  http.get('http://localhost:3333/api/me', {
    headers: { Authorization: 'Bearer abc123secret' },   ## a made up token, so the cafe says 401
  });
}
""", args='--summary-mode disabled --http-debug --http-debug-redact', lab=False, expect='REDACTED', why='Read the Request block: the Authorization header went out, but its value shows as Bearer ***REDACTED***. Read the Response block: 401 Unauthorized. So the request was sent fine and the token itself is wrong.')}
{table(['Flag', 'Shows', 'Use it when'], [
    ['<code>--http-debug</code>', 'method, URL, status and all headers', 'checking auth headers, cookies, redirects'],
    ['<code>--http-debug=full</code>', 'the same plus request and response bodies', 'checking the JSON you post and get back'],
    ['<code>--http-debug-redact</code>', 'masks Authorization, Cookie, Set-Cookie, X-Api-Key and similar headers', 'any log you will share or keep']])}
{note('--http-debug-redact only masks headers. A token in the URL or in a body is still printed with =full. With k6 cloud run, debug output also goes to the cloud logs.', 'warn')}
''', kw=['--http-debug', '--http-debug=full', '--http-debug-redact', 'request log', 'response log'])

K.lesson('console', 'Print what the script sees', f'''
{talk('Sometimes the traffic is fine and the script reads it wrongly. console.log prints any value, and in k6 each line also shows which VU and iteration printed it. Print small, useful pieces, not whole pages, or the log becomes too long to read.')}
{k6('dbg-console', 'Look inside a response before you trust it', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const res = http.post('http://localhost:3333/api/login',
    JSON.stringify({ username: 'asha', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  console.log('status', res.status);                          ## first: did it work at all
  console.log('content type', res.headers['Content-Type']);   ## is it really JSON
  console.log('keys', Object.keys(res.json()));               ## which fields can I use
}
""", args='--summary-mode disabled', expect='status 200', why='Three short lines tell you the login worked, the answer is JSON, and the field you need is called token. Now you can write res.json().token with confidence.')}
{k6('dbg-refused', 'A request that never reached the server', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const res = http.get('http://localhost:3999/api/menu');   ## wrong port on purpose
  console.log(res.status, res.error_code, res.error);       ## status 0 means no response at all
}
""", args='--summary-mode disabled', lab=False, expect='connection refused', why='Status 0 is the key. The server never answered, so look at the URL, port, DNS or firewall, not at the application. Error code 1212 means the connection was refused.')}
{ostabs([
    ('Save console to a file', term('Terminal: keep console lines apart from k6 logs', """k6 run --console-output=console.log script.js""")),
    ('JSON logs', term('Terminal: logs as JSON lines, easy to search in CI', """k6 run --log-format=json script.js""")),
    ('Verbose', term('Terminal: extra detail about what k6 itself is doing', """k6 run -v script.js""")),
])}
''', kw=['console.log', 'res.status 0', 'error_code', '--console-output', '--log-format json', 'verbose'])

K.lesson('codes', 'Read the error codes', f'''
{talk('When a request fails before any HTTP status comes back, k6 gives it a number in res.error_code and in the error_code tag. The number tells you which layer broke, so you know who to call.')}
{table(['error_code', 'Meaning', 'Look at'], [
    ['1050', 'the HTTP request timed out', 'a slow server, or a timeout that is too short'],
    ['1101', 'no IP found for the host name', 'DNS and spelling of the host'],
    ['1211', 'dial timeout', 'network path or firewall'],
    ['1212', 'connection refused', 'wrong port, or the service is down'],
    ['1220', 'connection reset by the other side', 'the server or a load balancer closing connections'],
    ['1310', 'unknown certificate authority', 'TLS setup, test certificates'],
    ['1400 to 1599', 'the HTTP status, for example 1404 for 404', 'the application itself']])}
{table(['Message in the log', 'Usual cause', 'First thing to try'], [
    ['<code>connect: connection refused</code>', 'nothing listens on that host and port', 'check BASE_URL and that the app is up'],
    ['<code>context deadline exceeded</code> or <code>i/o timeout</code>', 'the server is too slow or the network drops packets', 'look at server metrics, set the timeout param on purpose'],
    ['<code>socket: too many open files</code>', 'the load generator hit its file limit', 'raise ulimit, see the OS tuning in 12.2'],
    ['<code>Insufficient VUs, reached N active VUs</code>', 'an arrival rate executor ran out of VUs', 'raise preAllocatedVUs or maxVUs'],
    ['<code>the body is null so we can&#39;t transform it to JSON</code>', 'res.json() on a failed request', 'check res.status before reading the body'],
    ['<code>SyntaxError</code> with hint script exception', 'broken code, exit code 107', 'read the file and line number in the message']])}
{deep('Make failed requests stop the iteration', '<p>By default a failed request only prints a warning and the script carries on. With <code>-w</code> or <code>--throw</code>, warnings such as a failed request become errors that end that iteration. This is handy while writing a script, because the first problem stops the flow right where it happened.</p>')}
''', kw=['error codes', '1212', '1050', 'connection refused', 'context deadline exceeded', 'too many open files', '--throw'])

K.lesson('tools', 'k6 inspect and k6 archive', f'''
{talk('Two helper commands save a lot of trouble in teams. k6 inspect reads a script without running it and prints the final options, which is the fastest way to check that the flags, environment variables and script options combined the way you think. k6 archive packs the script, every imported module and every opened file into one tar file, so a colleague or a CI machine runs exactly the same test.')}
{term('Terminal: check the plan before a long test', """k6 inspect --execution-requirements ramp.js""", """{
  "vus": null,
  "scenarios": { "shop": { "executor": "ramping-vus", ... } },
  ...
  "totalDuration": "5m30s",
  "maxVUs": 50
}""")}
{note('The script ramps for 1m, holds for 3m and ramps down for 1m, which is 5 minutes. k6 inspect says 5m30s because it adds the default gracefulStop of 30 seconds. Knowing the real maximum length helps you set a CI job timeout.', 'tip')}
{ostabs([
    ('Make an archive', term('Terminal: pack the test and everything it needs', """k6 archive script.js -O test.tar""")),
    ('Run an archive', term('Terminal: run it anywhere, the same way', """k6 run test.tar""")),
    ('Look inside', term('Terminal: list what was packed', """tar tf test.tar""", """metadata.json
data
file
file/home/asha/perf/script.js""")),
])}
{note('An archive can contain data files and the values of environment variables used when it was made. Check it before you share it outside the team.', 'warn')}
''', kw=['k6 inspect', 'execution-requirements', 'k6 archive', 'tar', 'totalDuration'])

K.lesson('ch', 'Hands on: find the bug', f'''
{challenge('debug-ch', 'Fix the login flow', 'This script logs in and then reads /api/me, but /api/me keeps answering 401. Use what you learned to find out why and fix it, so that both checks pass. Hint: print the login answer and look at how the token must be sent.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 1, iterations: 1 };

export default function () {
  const login = http.post('http://localhost:3333/api/login',
    JSON.stringify({ username: 'asha', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' } });
  check(login, { 'logged in': (r) => r.status === 200 });
  const me = http.get('http://localhost:3333/api/me', {
    headers: { Authorization: login.json().tokn },
  });
  check(me, { 'me is 200': (r) => r.status === 200 });
}
""", [('Login check passes', "r.checks.some(c => c.name === 'logged in' && c.fail === 0 && c.pass > 0)"), ('/api/me answers 200', "r.checks.some(c => c.name === 'me is 200' && c.fail === 0 && c.pass > 0)"), ('The token is sent as a Bearer header', "/Bearer/.test(src)")], """
  const me = http.get('http://localhost:3333/api/me', {
    headers: { Authorization: `Bearer ${login.json().token}` },
  });""")}
{ladder(
    '<p>Run with 1 VU and 1 iteration and read the first error.</p>',
    '<p>Use --http-debug, console.log and res.status to see what really happened.</p>',
    '<p>Read error codes, use k6 inspect to check options and k6 archive to share a test.</p>',
    '<p>Separate script bugs, load generator limits and real server problems quickly, and teach the routine to the team.</p>')}
{grow('Shrink the run.', 'Look at the real traffic.', 'Name the broken layer.')}
''', kw=['challenge', 'fix the script', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Shrink first</b>: 1 VU, 1 iteration, read the first error.',
    '<b>--http-debug</b> shows headers, <b>=full</b> adds bodies, <b>--http-debug-redact</b> hides secrets in headers.',
    '<b>console.log</b> small pieces: status, content type, the keys you need. Status 0 means no response at all.',
    '<b>error_code</b> names the layer: 1212 refused, 1050 timeout, 1101 DNS, 14xx and 15xx are HTTP statuses.',
    '<b>k6 inspect</b> shows final options and total duration, <b>k6 archive</b> packs a test to run anywhere.'],
    'Pro 14.1: finding the real bottleneck in a system under load.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the first step when a script fails?', ['Add more VUs', 'Run it with 1 VU and 1 iteration', 'Delete the checks', 'Restart the server'], 1, 'Shrink.', 'Small runs are easy to read.')
K.quiz('e', 'Which flag prints requests and responses?', ['--verbose-http', '--http-debug', '--trace', '--log'], 1, 'HTTP debug.', 'Add =full for bodies.')
K.quiz('e', 'What does res.status 0 mean?', ['Success', 'No response came back at all', '404', 'A redirect'], 1, 'No response.', 'Look at network, DNS or port.')
K.quiz('m', 'What does --http-debug-redact hide?', ['Everything', 'Secret parts of credential headers such as Authorization and cookies', 'URLs and bodies', 'Status codes'], 1, 'Headers only.', 'Tokens in URLs or bodies still show.')
K.quiz('m', 'error_code 1212 means?', ['Timeout', 'Connection refused', 'DNS failure', 'HTTP 404'], 1, 'Refused.', 'Wrong port or service down.')
K.quiz('m', 'What does k6 inspect --execution-requirements add?', ['Runs the test', 'Total duration and max VUs', 'A report', 'A Docker image'], 1, 'Requirements.', 'It includes gracefulStop.')
K.quiz('m', 'Why use k6 archive?', ['To compress results', 'To pack the script, modules and files so the same test runs anywhere', 'To speed up k6', 'To delete old runs'], 1, 'Same test anywhere.', 'Run it with k6 run test.tar.')
K.quiz('h', 'res.json() throws the body is null. Most likely cause?', ['A bug in k6', 'The request failed, so there is no body', 'Wrong JSON library', 'Too many VUs'], 1, 'Failed request.', 'Check res.status first.')
K.quiz('h', 'At high load you see socket: too many open files. Where is the problem?', ['The server', 'The load generator hit its file descriptor limit', 'The script', 'DNS'], 1, 'Load generator.', 'Raise ulimit.')
K.quiz('x', 'Interview: checks fail only above 200 VUs. How do you tell a script bug from a real server limit?', ['Lower the VUs and ship', 'Prove the script works at 1 VU, then watch error codes and load generator CPU and file limits as load grows, and line up failures with server metrics. Script bugs fail at any load, limits appear at a load level', 'Rewrite the test', 'Use more machines'], 1, 'Separate the layers.', 'Same failure at low load means the script.')

K.calc('e', 'error_code 1404 maps to which HTTP status?', '404', 'Subtract 1000.', ['1404.', '− 1000.', eq('404')], check=404)
K.calc('e', 'Debug logs are 2 lines per request. 1 VU makes 5 requests per iteration for 4 iterations. Lines?', '40', 'Multiply.', ['5 × 4 = 20 requests.', '× 2.', eq('40 lines')], check=40)
K.calc('m', 'Ramp 1m, hold 3m, ramp down 1m, gracefulStop 30s. Total duration in seconds?', '330', 'Add.', ['60 + 180 + 60 = 300.', '+ 30.', eq('330 s')], check=330)
K.calc('m', 'The same debug run at 50 VUs makes how many times more log lines than at 1 VU?', '50', 'Lines grow with VUs.', ['1 VU makes L lines.', '50 VUs make 50 L.', eq('50 times')], check=50)
K.calc('h', '50 million requests with 100 failures. Error rate in percent?', '0.0002', '100 ÷ 50,000,000 × 100.', ['100 ÷ 50,000,000 = 0.000002.', '× 100.', eq('0.0002 percent')], check=0.0002)
K.calc('h', 'A load generator allows 1024 open files. Each VU keeps 3 connections. Max VUs before the limit?', '341', 'Divide and round down.', ['1024 ÷ 3 = 341.3.', 'Round down.', eq('341 VUs')], check=341)

K.must('Routine', 'Run with 1 VU and 1 iteration, read the first error, fix one thing, then grow the load again.')
K.must('See traffic', '--http-debug for headers, --http-debug=full for bodies, --http-debug-redact to hide credential headers.')
K.must('Print', 'console.log res.status, content type and keys. Status 0 means no response, look at network not app.')
K.must('Error codes', '1050 timeout, 1101 DNS, 1211 dial timeout, 1212 refused, 1220 reset, 1310 TLS, 14xx and 15xx HTTP.')
K.must('Helpers', 'k6 inspect --execution-requirements for options and duration. k6 archive -O test.tar to share a test.')

T = K.topic(
    slug='k6-debug', topic='k6-debug', step=(13, 'Automation', 'k6-a13', 'Run k6 by itself in CI pipelines, read exit codes, and debug scripts when they misbehave.', 'Advanced'),
    title='Debugging k6 scripts', short='Debugging', badge='13.2', minutes=40,
    lead='A calm routine for broken scripts: shrink the run, read real traffic with --http-debug, print what the script sees, read error codes, and use k6 inspect and k6 archive.',
    desc='k6 debugging, --http-debug, --http-debug=full, --http-debug-redact, console.log, error codes 1212 1050, connection refused, k6 inspect, k6 archive, --throw',
    summary='Find what went wrong with --http-debug, console.log, error codes, k6 inspect and k6 archive.',
    keywords=['--http-debug', 'debugging', 'error codes', 'k6 inspect', 'k6 archive'],
    recap='<p>Make the run tiny, look at the real requests and responses, print only what you need, and let the error code tell you which layer broke.</p>',
    added='2026-12-04')
