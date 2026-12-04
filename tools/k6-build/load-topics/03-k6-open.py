# Load modelling 7.3: open model executors. Facts from the Grafana k6 documentation (scenarios/executors/
# constant-arrival-rate: duration, rate and preAllocatedVUs required, timeUnit 1s, maxVUs defaults to preAllocatedVUs,
# do not put sleep at the end of an iteration; ramping-arrival-rate: stages and preAllocatedVUs required, startRate 0;
# concepts/arrival-rate-vu-allocation: preAllocatedVUs = median iteration duration × rate + a constant, preAllocatedVUs
# count against a cloud subscription; concepts/dropped-iterations; concepts/open-vs-closed: coordinated omission),
# checked December 2026. All runs are real k6 v2.4.0 runs against Bytes Cafe, whose kitchen has 6 cooks.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('idea', 'Open model: arrivals on a timetable', f'''
{talk('A metro station does not wait for the last train to empty before people walk in. People keep arriving at their own rate, and if the trains are slow, the platform fills up. Websites work the same way. New visitors do not care that the server is slow for everyone else. An open model test copies this. You set how many iterations start per second, and k6 starts them on time whatever the server does. If every VU is busy, the iteration cannot start and k6 counts it as a dropped iteration.')}
{wwh('An arrival rate executor starts a fixed number of iterations per timeUnit, using any free VU from a pool you size.',
     'In a closed model a slow server makes the test send less load, which hides the problem. Testing literature calls this coordinated omission. The open model keeps the pressure steady.',
     'Use constant-arrival-rate or ramping-arrival-rate, set rate and timeUnit, and give enough preAllocatedVUs and maxVUs.')}
{viz('k6openclosed')}
''', kw=['open model', 'arrival rate', 'coordinated omission', 'requests per second'])

K.lesson('const', 'constant-arrival-rate: a steady flow', f'''
{talk('constant-arrival-rate starts rate iterations every timeUnit for the whole duration. rate 10 with timeUnit 1s means a new iteration every 100 milliseconds. rate 10 with timeUnit 1m means one every 6 seconds. k6 creates preAllocatedVUs before the start, and can add more up to maxVUs if they are all busy. If you do not set maxVUs it equals preAllocatedVUs.')}
{table(['Option', 'Meaning', 'Default'], [
    ['<code>rate</code>', 'Iterations to start in each timeUnit. Required.', 'none'],
    ['<code>timeUnit</code>', 'The period for rate.', '<code>1s</code>'],
    ['<code>duration</code>', 'How long to keep starting iterations. Required.', 'none'],
    ['<code>preAllocatedVUs</code>', 'VUs created before the start. Required.', 'none'],
    ['<code>maxVUs</code>', 'Most VUs allowed if more are needed.', 'same as preAllocatedVUs']])}
{k6('ex-car', 'Exactly 10 orders a second for 3 seconds', """
import http from 'k6/http';

export const options = {
  scenarios: {
    steady_orders: {
      executor: 'constant-arrival-rate',
      rate: 10,                                      ## 10 iterations ...
      timeUnit: '1s',                                ## ... every second
      duration: '3s',
      preAllocatedVUs: 2,                            ## created before the start
      maxVUs: 5,                                     ## k6 may add up to 3 more
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');        ## no sleep: the executor already paces the starts
}
""", cut='summary', expect='iterations')}
{note('Do not put sleep at the end of an iteration in an arrival rate test. The executor already decides when the next one starts, so a sleep only keeps a VU busy and makes k6 need more VUs.', 'warn')}
''', kw=['constant-arrival-rate', 'rate', 'timeUnit', 'preAllocatedVUs', 'maxVUs', 'no sleep at the end'])

K.lesson('size', 'How many VUs does an arrival rate need', f'''
{talk('Each VU can run one iteration at a time. If 20 iterations start every second and each takes half a second, about 10 are running at any moment, so you need about 10 VUs. That is Little’s Law again, from Foundations 2.2. The docs give the same idea: pre allocate the median iteration time multiplied by the rate, plus some spare for the slow ones. In Grafana Cloud k6, preAllocatedVUs count against your subscription, so a quick local trial run to size them is worth it.')}
{fx('VUs for an arrival rate', eq('preAllocatedVUs ≈ median iteration time × rate + spare'), 'With rate 20 per second and a 0.5 s iteration: 0.5 × 20 = 10 VUs, plus a few spare.', key=True)}
{viz('k6exec', ex='constant-arrival-rate', rate=20, it=0.6, vus=10)}
{k6('ex-drop', 'Too few VUs: k6 drops iterations and says so', """
import http from 'k6/http';

export const options = {
  scenarios: {
    rush: {
      executor: 'constant-arrival-rate',
      rate: 20, timeUnit: '1s', duration: '3s',
      preAllocatedVUs: 3,
      maxVUs: 5,                                     ## needs about 10, only 5 allowed
    },
  },
  thresholds: {
    dropped_iterations: ['count<1'],                 ## fail the test if any iteration was dropped
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=500'); ## every iteration takes about 0.5 s
}
""", fail=True, exit=99, expect='dropped_iterations', why='Read the warning near the top: "Insufficient VUs, reached 5 active VUs and cannot initialize more". Then read dropped_iterations in the summary.')}
''', kw=['size VUs', "Little's Law", 'dropped_iterations', 'Insufficient VUs warning', 'preAllocatedVUs formula'])

K.lesson('ramp', 'ramping-arrival-rate: raise the rate step by step', f'''
{talk('ramping-arrival-rate is the open model version of stages. Each stage moves the iteration rate to a target over a duration. It starts from startRate, which is 0 by default. This is the best executor for a breakpoint test, where you keep raising requests per second until the system breaks. The Bytes Cafe kitchen has 6 cooks and each heavy dish takes 60 ms, so it can serve at most 6 ÷ 0.06 = 100 dishes a second. Let us ask for 160 a second and watch.')}
{k6('ex-rar', 'Push the kitchen past its limit of 100 a second', """
import http from 'k6/http';

export const options = {
  scenarios: {
    climb: {
      executor: 'ramping-arrival-rate',
      startRate: 20,                                 ## begin at 20 iterations per second
      timeUnit: '1s',
      preAllocatedVUs: 10,
      maxVUs: 40,
      stages: [
        { duration: '3s', target: 160 },             ## raise the rate to 160 per second
        { duration: '2s', target: 160 },             ## and hold it
      ],
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<200'],
    dropped_iterations: ['count<1'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');       ## 6 cooks, 60 ms each: at most 100 per second
}
""", fail=True, exit=99, cut='summary', expect='dropped_iterations', why='Three signals tell the same story. iterations per second stays below 100, the real limit. p(95) grows far above 60 ms because orders wait in the queue. And dropped_iterations counts the arrivals k6 could not even start.')}
{deep('why both signals matter', '<p>Response time grows first, because requests queue up inside the server. Dropped iterations come next, when so many requests are waiting that every VU is stuck holding one. If you only raise maxVUs, the drops go away but the response time keeps growing, which is exactly what real users would feel. So a dropped iteration is not always a k6 problem. Early in a test it usually means too few VUs. Later in a test it usually means the system under test has slowed down.</p>')}
''', kw=['ramping-arrival-rate', 'startRate', 'breakpoint test', 'capacity', 'queueing'])

K.lesson('pick', 'Open or closed: choosing', f'''
{versus('Open model or closed model', ['Question', 'Closed model (VUs)', 'Open model (arrival rate)'], [
    ['What you set', 'number of users', 'iterations per second'],
    ['When the server slows', 'less load is sent', 'the same load is sent, VUs grow, drops appear'],
    ['Matches', 'a fixed group, for example 200 call centre staff', 'a public site or API where new users keep arriving'],
    ['Production numbers you have', 'concurrent users', 'requests or transactions per second'],
    ['Executors', 'shared-iterations, per-vu-iterations, constant-vus, ramping-vus', 'constant-arrival-rate, ramping-arrival-rate']],
    'For most public APIs, SLOs are written in requests per second, so the open model fits better. For a fixed internal team, a closed model is honest.')}
{ladder(
    '<p>Write constant-arrival-rate with rate, timeUnit, duration and preAllocatedVUs.</p>',
    '<p>Size VUs from rate × iteration time, read dropped_iterations and the Insufficient VUs warning.</p>',
    '<p>Run a breakpoint test with ramping-arrival-rate and explain coordinated omission.</p>',
    '<p>Translate production traffic into arrival rates per endpoint, combine open and closed scenarios, and set a dropped_iterations error budget.</p>')}
{challenge('open-ch', 'A steady 8 orders a second', 'Write a constant-arrival-rate scenario named orders with rate 8 per second for 3s. Each iteration takes about 0.5 s, so give it enough VUs that nothing is dropped, and add a threshold that fails if any iteration is dropped.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // orders: ...
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=500');
}
""", [('orders uses constant-arrival-rate', "(r.options.scenarios.orders || {}).executor === 'constant-arrival-rate'"), ('rate 8 per second', "r.options.scenarios.orders.rate === 8 && (r.options.scenarios.orders.timeUnit || '1s') === '1s'"), ('A dropped_iterations threshold', "!!(r.options.thresholds && r.options.thresholds.dropped_iterations)"), ('Nothing was dropped', "!(r.M.dropped_iterations && r.M.dropped_iterations.samples.length)"), ('All thresholds passed', 'r.results.length >= 1 && r.results.every(x => x.ok)')], """
export const options = {
  scenarios: {
    orders: {
      executor: 'constant-arrival-rate',
      rate: 8, timeUnit: '1s', duration: '3s',
      preAllocatedVUs: 5,
      maxVUs: 10,
    },
  },
  thresholds: { dropped_iterations: ['count<1'] },
};""")}
{grow('Start iterations at a rate.', 'Size VUs and read drops.', 'Model real arrivals per endpoint.')}
''', kw=['open vs closed', 'choose a model', 'challenge', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Open model</b>: iterations start on a timetable whatever the server does. It avoids coordinated omission.',
    '<b>constant-arrival-rate</b>: rate, timeUnit 1s, duration, preAllocatedVUs required, maxVUs defaults to preAllocatedVUs.',
    '<b>ramping-arrival-rate</b>: stages of rate targets from startRate 0. Best for breakpoint tests.',
    '<b>Sizing</b>: VUs ≈ median iteration time × rate, plus spare. No sleep at the end of an iteration.',
    '<b>dropped_iterations</b>: arrivals with no free VU. Early means too few VUs, later means the system slowed down.'],
    'Load modelling 8.1: turn each test type into a real k6 load profile.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In an open model, what do you set?', ['The number of VUs only', 'How many iterations start per time unit', 'Response time', 'Think time'], 1, 'Arrivals.', 'k6 uses VUs from a pool to run them.')
K.quiz('e', 'What is the default timeUnit?', ['1ms', '1s', '1m', '1h'], 1, 'One second.', 'rate 10 means 10 per second.')
K.quiz('e', 'Which metric counts iterations that could not start?', ['iterations', 'dropped_iterations', 'http_req_failed', 'vus_max'], 1, 'Dropped.', 'It is a Counter.')
K.quiz('m', 'If maxVUs is not set, what is it?', ['Unlimited', 'Equal to preAllocatedVUs', '100', '1'], 1, 'Same as the pool.', 'So k6 cannot add VUs.')
K.quiz('m', 'rate 30, timeUnit &#39;1m&#39;. How often does an iteration start?', ['Every 30 s', 'Every 2 s', 'Every 0.5 s', '30 times a second'], 1, '60 ÷ 30.', 'Starts are spread evenly.')
K.quiz('m', 'Why should you not sleep at the end of an arrival rate iteration?', ['sleep is not allowed', 'The executor already paces starts, so sleep only keeps VUs busy and needs more of them', 'It slows the server', 'It breaks thresholds'], 1, 'Pacing.', 'Think time inside a journey is still fine.')
K.quiz('m', 'What is the default startRate of ramping-arrival-rate?', ['0', '1', '10', 'Same as preAllocatedVUs'], 0, 'Zero.', 'Set it to start higher.')
K.quiz('h', 'What is coordinated omission?', ['A k6 bug', 'A closed model test sending less load when the server slows, hiding the true impact', 'Dropping requests on purpose', 'Running two tests together'], 1, 'Closed model weakness.', 'Arrival rate executors avoid it.')
K.quiz('h', 'Many dropped iterations appear only in the last minute of a ramp. What is the likely cause?', ['Too few preAllocatedVUs from the start', 'The system under test slowed down, so each iteration took longer and every VU was busy', 'A typo', 'Thresholds'], 1, 'Late drops.', 'Early drops usually mean the pool is too small.')
K.quiz('x', 'Interview: production peaks at 1,200 requests per second on checkout. How would you test it in k6?', ['constant-vus with 1,200 VUs', 'ramping-arrival-rate to 1,200 per second on the checkout journey, VUs sized from iteration time, thresholds on p(95), errors and dropped_iterations', 'shared-iterations with 1,200 iterations', 'A single VU in a loop'], 1, 'Rates mean open model.', 'Iteration time sets the VU count.')

K.calc('e', 'rate 10, timeUnit 1s, duration 30s. How many iterations start?', '300', 'Rate × time.', ['10 per second.', '30 seconds.', eq('10 × 30 = 300')], check=300)
K.calc('e', 'rate 120, timeUnit 1m. How many per second?', '2', 'Divide by 60.', ['120 per minute.', '÷ 60.', eq('2 per second')], check=2)
K.calc('m', 'rate 20 per second, median iteration 0.5 s. About how many VUs are busy?', '10', 'Rate × time.', ['20 per second.', '× 0.5 s.', eq('10 VUs')], check=10)
K.calc('m', 'Kitchen: 6 cooks, each dish takes 60 ms. Most dishes per second?', '100', 'Cooks ÷ time.', ['One cook does 1 ÷ 0.06 ≈ 16.7 per second.', '× 6 cooks.', eq('6 ÷ 0.06 = 100')], check=100)
K.calc('h', 'rate 50 per second, iteration 0.8 s, add 20 percent spare. How many preAllocatedVUs?', '48', 'Busy VUs × 1.2.', ['50 × 0.8 = 40 busy.', '20 percent spare.', eq('40 × 1.2 = 48')], check=48)
K.calc('h', 'rate 20 per second, iteration 0.5 s, maxVUs 5. Roughly how many iterations per second are dropped?', '10', 'What 5 VUs can do.', ['5 VUs ÷ 0.5 s = 10 per second can start.', '20 are asked.', eq('20 − 10 = 10 dropped per second')], check=10)

K.must('Open model', 'Iterations start at a rate whatever the server does. Avoids coordinated omission.')
K.must('constant-arrival-rate', 'rate, timeUnit (1s), duration, preAllocatedVUs required. maxVUs defaults to preAllocatedVUs.')
K.must('ramping-arrival-rate', 'stages of rate targets, startRate 0, preAllocatedVUs required. Best for breakpoint tests.')
K.must('Sizing VUs', 'VUs ≈ median iteration time × rate, plus spare. No sleep at the end of the iteration.')
K.must('dropped_iterations', 'Arrivals with no free VU. Threshold it, for example count<1 or rate<0.01.')

T = K.topic(
    slug='k6-open', topic='k6-open', step=(7, 'Scenarios and executors', 'k6-s7', 'Model real traffic with scenarios and pick the right executor for closed and open workloads.', 'Intermediate'),
    title='Open model executors: arrival rate load', short='Open executors', badge='7.3', minutes=50,
    lead='Start iterations on a timetable with constant-arrival-rate and ramping-arrival-rate: rate and timeUnit, sizing preAllocatedVUs and maxVUs, reading dropped_iterations, finding the real capacity of a system, and choosing between the open and closed model.',
    desc='k6 open model, constant-arrival-rate, ramping-arrival-rate, rate, timeUnit, preAllocatedVUs, maxVUs, dropped_iterations, coordinated omission, breakpoint, capacity',
    summary='Arrival rate executors, VU sizing and dropped iterations.',
    keywords=['constant-arrival-rate', 'ramping-arrival-rate', 'dropped_iterations', 'open model', 'coordinated omission'],
    recap='<p>Arrival rate executors start iterations at a set rate whatever the server does. Size the VU pool from rate times iteration time and watch dropped_iterations.</p>',
    added='2026-12-03')
