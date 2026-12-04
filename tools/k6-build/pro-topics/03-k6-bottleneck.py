# Pro 14.1: finding the bottleneck. Facts from the Grafana k6 documentation (testing-guides/test-types/stress and
# breakpoint testing, running-large-tests: keep load generator CPU under about 80 percent and watch its memory and
# network, using-k6/scenarios open model and dropped_iterations), Little's Law L = lambda W, the USE method
# (Brendan Gregg: utilisation, saturation and errors for every resource) and the RED method (Tom Wilkie: rate, errors,
# duration for every service), checked December 2026. The step load run is a real k6 v2.4.0 run against the Bytes Cafe
# practice server, whose /api/heavy dish takes 60 ms with 6 cooks, so its ceiling is about 100 dishes per second.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs, challenge

K = Kit()

K.lesson('why', 'The narrowest part of the road', f'''
{talk('Think of a highway with four lanes that squeezes into one lane at a bridge. It does not matter how wide the rest of the road is. Every car waits at the bridge. A software system is the same. A fast web server does not help if every request waits for one slow database query. That narrow spot is the bottleneck, and finding it is the real reason we load test. A report that only says the system is slow is not enough. A good performance engineer can say why, and where.')}
{wwh('The one resource that runs out first as load grows: CPU, memory, a connection pool, a lock, a disk, a network link, or a downstream service.',
     'Making anything else faster does not help. Only fixing the bottleneck raises the capacity of the whole system.',
     'Raise the load step by step, watch throughput and latency from k6, and at the same moment watch each resource on the server side.')}
{viz('k6knee')}
''', kw=['bottleneck', 'capacity', 'knee', 'saturation'])

K.lesson('signs', 'The three signs in the k6 numbers', f'''
{talk('Before you even look at the server, k6 shows when a limit is reached. Throughput stops growing, response times climb, and with an open model executor, iterations start to be dropped or VUs run out.')}
{table(['Sign', 'What it looks like', 'What it means'], [
    ['Throughput flattens', 'http_reqs per second stops growing while you add load', 'something is full, extra work waits in a queue'],
    ['Latency climbs', 'p(95) and p(99) grow much faster than the average', 'requests queue, and the slowest ones wait longest'],
    ['Errors or drops appear', 'http_req_failed rises, dropped_iterations or Insufficient VUs warnings', 'timeouts, a full pool, or the generator cannot keep up']])}
{fx('Little&#39;s Law', 'L = λ × W', 'L is how many requests are inside the system at once, λ is how many arrive per second, W is how long each one stays. If W grows while λ stays the same, L grows, and something must hold all those waiting requests.')}
{k6('neck-steps', 'Step the load up and watch for the knee', """
import http from 'k6/http';
import { sleep } from 'k6';
import { Trend } from 'k6/metrics';

const queue = new Trend('cafe_queue');                   ## a server side number, read from /api/health

const step = (rate, start) => ({
  executor: 'constant-arrival-rate', rate, timeUnit: '1s', duration: '4s',
  preAllocatedVUs: 40, maxVUs: 200, startTime: start, exec: 'order',
});

export const options = {
  scenarios: {
    r40: step(40, '0s'),                                 ## 40 orders per second
    r80: step(80, '4s'),                                 ## then 80
    r120: step(120, '8s'),                               ## then 120, above the 100 per second ceiling
    watch: { executor: 'constant-vus', vus: 1, duration: '12s', exec: 'watch' },
  },
  thresholds: {                                          ## always true rules, only to show each step apart
    'http_reqs{scenario:r40}': ['count>=0'],
    'http_reqs{scenario:r80}': ['count>=0'],
    'http_reqs{scenario:r120}': ['count>=0'],
    'http_req_duration{scenario:r40}': ['p(95)>=0'],
    'http_req_duration{scenario:r80}': ['p(95)>=0'],
    'http_req_duration{scenario:r120}': ['p(95)>=0'],
    'cafe_queue{phase:r40}': ['max>=0'],
    'cafe_queue{phase:r80}': ['max>=0'],
    'cafe_queue{phase:r120}': ['max>=0'],
  },
};

export function order() {
  http.get('http://localhost:3333/api/heavy');           ## each dish takes 60 ms, 6 cooks
}

const t0 = Date.now();
export function watch() {
  const h = http.get('http://localhost:3333/api/health', { tags: { name: 'health' } }).json();
  const s = (Date.now() - t0) / 1000;
  queue.add(h.queued, { phase: s < 4 ? 'r40' : s < 8 ? 'r80' : 'r120' });   ## orders waiting in the kitchen
  sleep(0.25);
}
""", cut='summary', expect='cafe_queue', lab=False, why='Read the three steps side by side. At 40 and 80 per second, p(95) stays near the 60 ms cooking time and the kitchen queue stays at 0. At 120 per second, p(95) jumps about ten times and dozens of orders wait in the queue, because the six cooks cannot finish more than about 100 dishes per second. The knee sits between 80 and 120 per second.')}
{note('The watch scenario is a small trick: one VU reads a server number while the load runs, so k6 and the server tell the same story in one summary. In real projects you read server numbers from Grafana, Prometheus or an APM tool instead.', 'tip')}
''', kw=['throughput plateau', 'latency knee', 'Little\'s Law', 'step load', 'dropped_iterations'])

K.lesson('where', 'Look on the server side: USE and RED', f'''
{talk('k6 tells you that a limit was hit. The server tells you which one. Two short checklists help you look in a fixed order instead of guessing.')}
{versus('Two checklists for the server side', ['Question', 'USE method', 'RED method'], [
    ['Made by', 'Brendan Gregg', 'Tom Wilkie'],
    ['Looks at', 'every resource: CPU, memory, disk, network, pools', 'every service or endpoint'],
    ['Asks', 'Utilisation, Saturation, Errors', 'Rate, Errors, Duration'],
    ['Finds', 'which resource is full', 'which service is slow or failing']],
    'Use RED to find the slow service, then USE inside it to find the full resource.')}
{table(['Resource', 'Full when you see', 'Common fix'], [
    ['CPU', 'near 100 percent, run queue grows', 'faster code, caching, more instances'],
    ['Memory', 'swapping, garbage collection pauses, out of memory restarts', 'fix leaks, tune heap, more memory'],
    ['Database', 'slow queries, lock waits, connection pool exhausted', 'indexes, query fixes, a bigger pool, read replicas'],
    ['Thread or worker pool', 'all workers busy, requests wait for a worker', 'bigger pool, or non blocking calls'],
    ['Downstream service', 'its own latency rises first', 'timeouts, retries with backoff, caching, talk to its owners'],
    ['Network', 'bandwidth near the link limit, retransmits', 'compression, a CDN, a bigger link']])}
{deep('Do not blame the server for a tired generator', '<p>The load generator can be the bottleneck too. The k6 guide for large tests says to keep the generator CPU under about 80 percent and to watch its memory and network. If the k6 machine is saturated, response times grow because k6 itself is late, not the server. Check the generator first when numbers look strange.</p>')}
''', kw=['USE method', 'RED method', 'utilisation', 'saturation', 'database pool', 'load generator CPU'])

K.lesson('flow', 'A routine for bottleneck hunting', f'''
{steps('Find, fix and prove', [
    '<b>Get a baseline.</b> Run an average load test and save p(95), throughput and error rate.',
    '<b>Step the load up.</b> Use a ramping arrival rate or steps like the run above, until throughput flattens.',
    '<b>Mark the time.</b> Note the second where latency starts to climb.',
    '<b>Line it up.</b> At that second, look at RED for each service and USE for each resource of the slow one.',
    '<b>Change one thing.</b> Add an index, grow a pool, cache a result.',
    '<b>Run the same test again.</b> Compare with the baseline. If the knee moved to the right, the fix worked, and the next bottleneck is now visible.'])}
{note('Fixing one bottleneck always uncovers the next one. That is normal. Stop when the capacity meets the goal with a safety margin, not when nothing is left to fix.', 'tip')}
''', kw=['bottleneck routine', 'baseline', 'compare runs', 'one change at a time'])

K.lesson('ch', 'Hands on: find the knee in the practice lab', f'''
{challenge('neck-ch', 'Push the kitchen past its limit', 'Write one ramping-arrival-rate scenario named climb that starts at 20 orders per second and rises to 140 per second over 4s, ordering /api/heavy. Give it 20 preAllocatedVUs and 200 maxVUs. Then read when p(95) starts to climb.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // climb: ...
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');
}
""", [('A scenario named climb uses ramping-arrival-rate', "(r.options.scenarios.climb || {}).executor === 'ramping-arrival-rate'"), ('It starts at 20 per second', "r.options.scenarios.climb.startRate === 20"), ('It reaches 140', "(r.options.scenarios.climb.stages || []).some(s => s.target === 140)"), ('The heavy dish was ordered', "r.reqLog.some(x => x.url === '/api/heavy')")], """
export const options = {
  scenarios: {
    climb: {
      executor: 'ramping-arrival-rate',
      startRate: 20,
      timeUnit: '1s',
      preAllocatedVUs: 20,
      maxVUs: 200,
      stages: [{ duration: '4s', target: 140 }],
    },
  },
};""")}
{ladder(
    '<p>Know that a bottleneck is the part that runs out first, and spot a flat throughput line.</p>',
    '<p>Run step or ramping arrival rate tests and read where p(95) starts to climb.</p>',
    '<p>Use Little&#39;s Law, RED and USE to name the full resource, and check the generator is not the limit.</p>',
    '<p>Lead a fix and retest loop, set capacity with a safety margin, and explain it to business owners.</p>')}
{grow('See the knee.', 'Name the full resource.', 'Move the knee to the right.')}
''', kw=['challenge', 'ramping-arrival-rate', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Bottleneck</b>: the first resource to run out. Only fixing it raises capacity.',
    '<b>k6 signs</b>: throughput flattens, p(95) climbs, errors or dropped_iterations appear.',
    '<b>Little&#39;s Law</b> L = λ × W: longer waits at the same arrival rate mean more requests piling up.',
    '<b>RED</b> per service, then <b>USE</b> per resource, at the second the knee appears.',
    '<b>Check the generator</b>: keep k6 CPU under about 80 percent, then change one thing and retest.'],
    'Pro 14.2: best practices, a full project layout and careers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is a bottleneck?', ['The fastest server', 'The first resource to run out as load grows', 'A k6 option', 'A test type'], 1, 'First to run out.', 'It limits the whole system.')
K.quiz('e', 'Which k6 sign shows a limit was reached?', ['Throughput keeps growing with load', 'Throughput flattens while latency climbs', 'Fewer VUs', 'Shorter tests'], 1, 'Flat and climbing.', 'That is the knee.')
K.quiz('e', 'What do the letters in RED stand for?', ['Read, Edit, Delete', 'Rate, Errors, Duration', 'Retry, Error, Delay', 'Requests, Events, Data'], 1, 'RED.', 'Per service.')
K.quiz('m', 'What do the letters in USE stand for?', ['Users, Sessions, Events', 'Utilisation, Saturation, Errors', 'Uptime, Speed, Errors', 'Usage, Stress, Endurance'], 1, 'USE.', 'Per resource.')
K.quiz('m', 'In the step run, why did p(95) jump at 120 per second?', ['A k6 bug', 'Arrivals passed the kitchen limit of about 100 per second, so orders queued', 'The network failed', 'Too few checks'], 1, 'Queue.', 'Six cooks at 60 ms each.')
K.quiz('m', 'Little\'s Law says L = ?', ['λ ÷ W', 'λ × W', 'W − λ', 'λ + W'], 1, 'Multiply.', 'Arrivals times time in system.')
K.quiz('m', 'Why watch the load generator CPU?', ['To save money', 'A saturated generator makes results look slow even when the server is fine', 'k6 needs it', 'It is a threshold'], 1, 'Generator limit.', 'Keep it under about 80 percent.')
K.quiz('h', 'All web servers are at 30 percent CPU but p(95) climbs. Where do you look next?', ['Add web servers', 'Database waits, connection pools, locks and downstream services', 'The k6 script only', 'Nowhere'], 1, 'Not CPU.', 'Waiting is the clue.')
K.quiz('h', 'After fixing one bottleneck, a new one appears. What does it mean?', ['The fix failed', 'Normal: the next narrowest part now limits the system', 'k6 is wrong', 'Roll back'], 1, 'Next one.', 'Stop at the goal plus a margin.')
K.quiz('x', 'Interview: walk through how you found a real bottleneck.', ['I added servers until it was fast', 'Baseline, stepped load until throughput flattened, marked the time, used RED to find the slow service and USE to find the full resource, changed one thing, reran the same test and compared', 'I asked the developers', 'I read the summary'], 1, 'Method.', 'Evidence before and after.')

K.calc('e', '6 cooks, each dish takes 60 ms. Dishes per second at most?', '100', '6 ÷ 0.06.', ['One cook makes 1 ÷ 0.06 ≈ 16.7 per second.', '× 6.', eq('100 per second')], check=100)
K.calc('e', 'Little\'s Law: 50 requests per second, each stays 0.2 s. How many inside at once?', '10', 'L = λ × W.', ['λ = 50.', 'W = 0.2.', eq('L = 10')], check=10)
K.calc('m', 'At 120 per second for 4 s with a ceiling of 100 per second, how many orders pile up?', '80', '(120 − 100) × 4.', ['20 extra each second.', '× 4 s.', eq('80 orders')], check=80)
K.calc('m', 'Same arrival rate 50 per second, W grows from 0.2 s to 2 s. New L?', '100', '50 × 2.', ['λ = 50.', 'W = 2.', eq('L = 100')], check=100)
K.calc('h', 'A 4 s step at 80 per second made 320 requests. Throughput per second?', '80', '320 ÷ 4.', ['320 requests.', '÷ 4 s.', eq('80 per second')], check=80)
K.calc('h', 'The goal is 70 per second with a 30 percent margin. Minimum capacity needed?', '91', '70 × 1.3.', ['70.', '× 1.3.', eq('91 per second')], check=91)

K.must('Bottleneck', 'The first resource to run out. Fixing anything else does not raise capacity.')
K.must('k6 signs', 'Throughput flattens, p(95) climbs fast, errors or dropped_iterations appear.')
K.must('Little\'s Law', 'L = λ × W. Longer waits at the same arrival rate mean more requests in the system.')
K.must('RED then USE', 'Rate, Errors, Duration per service. Utilisation, Saturation, Errors per resource.')
K.must('Generator', 'Keep k6 CPU under about 80 percent, change one thing at a time, rerun and compare.')

T = K.topic(
    slug='k6-bottleneck', topic='k6-bottleneck', step=(14, 'Becoming a pro', 'k6-p14', 'Find real bottlenecks, organise a test project well, and grow a career in performance engineering.', 'Expert'),
    title='Finding the bottleneck', short='Bottlenecks', badge='14.1', minutes=45,
    lead='Turn a slow result into a clear cause: read the knee in k6 numbers, use Little\'s Law, check services with RED and resources with USE, and fix one thing at a time.',
    desc='k6 bottleneck analysis, throughput plateau, latency knee, Little\'s Law, USE method, RED method, saturation, load generator CPU, step load test',
    summary='Find where and why a system slows down under load, using k6 numbers with RED and USE.',
    keywords=['bottleneck', 'knee', 'Little\'s Law', 'USE method', 'RED method'],
    recap='<p>A bottleneck is the first resource to run out. k6 shows the knee, RED points to the slow service, USE names the full resource, and a retest proves the fix.</p>',
    added='2026-12-04')
