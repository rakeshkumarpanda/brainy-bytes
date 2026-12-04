# Foundations 1.2: the six test types. Checked against the Grafana k6 docs, testing-guides/test-types (smoke: 2 to 20
# VUs, 30 seconds to 3 minutes, more than 5 VUs is a mini load test; load and stress: 5 to 60 minutes, ramp up 5 to 15
# percent of the test, plateau at least five times the ramp up; soak: typical 3, 4, 8, 12, 24, 48 to 72 hours; spike:
# no or a very short plateau; breakpoint: ramping-arrival-rate recommended, turn off cloud elasticity), December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('family', 'One system, six questions', f'''
{talk('Think of a new bridge. Engineers ask different questions. Can one car cross it? Can a normal rush hour cross it? What about twice the rush hour? What if a whole stadium crowd crosses at once? Will it still be strong after a year of traffic? And how much can it take before it cracks? Software has the same six questions, and each one is a different test type. They use the same script. Only the shape of the load changes.')}
{table(['Test type', 'Question it answers', 'Load', 'Typical length'], [
    ['Smoke', 'Does the script and the system work at all?', '2 to 5 VUs', '30 s to 3 min'],
    ['Average load', 'Is it fast enough on a normal busy day?', 'Normal busy hour', '5 to 60 min'],
    ['Stress', 'What happens above the normal peak?', 'Above average, often 1.5 to 2 times', '5 to 60 min'],
    ['Spike', 'Do we survive a sudden rush?', 'Very high, reached in seconds', 'A few minutes'],
    ['Soak', 'Does it stay healthy for hours?', 'Average', 'Hours, sometimes days'],
    ['Breakpoint', 'Where is the ceiling?', 'Keeps rising until it breaks', 'Until failure']])}
{viz('k6types')}
{note('Start with a smoke test, then go to higher loads and longer durations. This is the order the k6 documentation recommends.', 'tip')}
''', kw=['test types', 'smoke test', 'load test', 'stress test', 'spike test', 'soak test', 'breakpoint test'])

K.lesson('smoke', 'Smoke test: is it alive?', f'''
{talk('A smoke test is the small first check, like switching on a new fan for a second before you trust it all night. It uses very few virtual users, between 2 and 5, for a few iterations or up to a few minutes. The k6 documentation says that more than 5 VUs is already a mini load test. A smoke test proves the script has no mistakes and records baseline numbers, so you can spot when something changes later. Run one every time the script or the application code changes.')}
{k6('smoke', 'A smoke test with three VUs', """
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 3,                                                       ## smoke: keep it at 2, 3, at most 5 VUs
  duration: '5s',                                               ## seconds to a few minutes (shortened for this page)
  thresholds: { http_req_failed: ['rate==0'] },                 ## a smoke test should have no errors at all
};

export default function () {
  const menu = http.get('http://localhost:3333/api/menu');      ## the main journey, step 1
  check(menu, { 'menu is 200': (r) => r.status === 200 });
  const item = http.get('http://localhost:3333/api/menu/3');    ## step 2: open one dish
  check(item, { 'dish found': (r) => r.json('name') === 'Chicken Biryani' });
  sleep(1);                                                     ## a person reads the page
}
""", expect='dish found')}
''', kw=['smoke test', 'baseline', 'few VUs', 'script check'])

K.lesson('average', 'Average load test: a normal busy day', f'''
{talk('An average load test copies a normal busy hour. It ramps up slowly, holds the load, then ramps down. The k6 guide says the ramp up usually takes 5 to 15 percent of the whole test, and the steady part should last at least five times longer than the ramp up so you see a real trend. Ramping slowly matters: if the system crashes during the ramp up, you learn at what level it broke instead of only that it broke. The script below uses stages, the shortcut for a ramping test.')}
{k6('average', 'Average load: ramp up, hold, ramp down', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [                                                     ## each stage moves the VU count to a target
    { duration: '2s', target: 10 },                             ## ramp up from 0 to 10 VUs
    { duration: '6s', target: 10 },                             ## hold the normal busy level
    { duration: '2s', target: 0 },                              ## ramp down
  ],
  thresholds: { http_req_duration: ['p(95)<200'] },             ## the goal agreed with the business
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1);
}
""", expect='p(95)<200')}
{fx('Ramp up length', eq('ramp up ≈ 5% to 15% of the test'), 'For a 40 minute test, a ramp up of 2 to 6 minutes. The k6 example uses 5 minutes up, 30 minutes hold, 5 minutes down.')}
''', kw=['average load test', 'load test', 'stages', 'ramp up', 'plateau', 'ramp down'])

K.lesson('stress', 'Stress and spike: more than usual, and all at once', f'''
{talk('A stress test asks what happens on an unusually heavy day, such as salary day, the last day to file taxes, or the end of a quarter. There is no fixed number: sometimes it is a few percent above average, often 50 to 100 percent more, sometimes far more. A spike test is different. The load arrives in seconds, like the moment a cricket match ends and everyone opens the same app, or the second tickets go on sale. A spike usually has no long plateau and drops back fast, because real users in a rush do one thing and leave.')}
{versus('Stress against spike', ['Question', 'Stress', 'Spike'], [
    ['Speed of the rise', 'Gradual ramp up', 'Seconds'],
    ['Plateau', 'Held for a while', 'None or very short'],
    ['Real life example', 'Payday, end of quarter', 'Ticket sale, product launch, flash sale'],
    ['What breaks', 'Slow leaks of capacity, queues, thread pools', 'Autoscaling that is too slow, connection limits, caches that are still cold']],
    'Both go above the normal peak. A spike also tests how fast the system reacts.')}
{k6('spike', 'A spike: from 1 to 30 VUs in one second', """
import http from 'k6/http';

export const options = {
  stages: [
    { duration: '1s', target: 30 },                             ## a sudden jump, like the moment tickets go on sale
    { duration: '3s', target: 30 },                             ## a short peak
    { duration: '1s', target: 0 },                              ## everyone leaves just as fast
  ],
};

export default function () {
  http.get('http://localhost:3333/api/heavy');                  ## a dish that keeps a cook busy for 60 ms
}
""", cut='summary')}
{note('Look at http_req_duration in the result. With no sleep, 30 VUs ask for more than the 6 cooks of Bytes Cafe can make, so requests wait in the queue and the p(95) grows far above the 60 ms cooking time.', 'warn')}
''', kw=['stress test', 'spike test', 'sudden load', 'flash sale', 'autoscaling'])

K.lesson('soak', 'Soak and breakpoint: for hours, and until it breaks', f'''
{talk('A soak test keeps an average load running for a very long time. The k6 guide lists typical lengths of 3, 4, 8, 12, 24 and even 48 to 72 hours. It finds problems that need time: memory that grows a little every hour, log files that fill the disk, a database connection that is never returned. A breakpoint test keeps raising the load until something breaks, to find the true ceiling. k6 recommends the ramping-arrival-rate executor for it, and warns to turn off cloud autoscaling first, otherwise the only limit you find is your cloud bill.')}
{table(['Soak finds', 'Because'], [
    ['Memory leaks', 'A tiny leak per request becomes gigabytes after hours'],
    ['Disk filling up', 'Logs and temp files grow without cleanup'],
    ['Connection pool exhaustion', 'Connections that are never returned run out slowly'],
    ['Slow database growth', 'Tables and indexes grow, queries slow down over time']])}
{steps('Running a breakpoint test safely', [
    'Use a test environment, never production, and tell the people who run it.',
    'Turn off autoscaling so you find the limit of the system, not of your budget.',
    'Raise the load slowly with ramping-arrival-rate.',
    'Stop the test as soon as errors or response times cross the line, with abortOnFail.',
    'Write down the load at the first sign of trouble. That is the breaking point.'])}
''', kw=['soak test', 'endurance test', 'memory leak', 'breakpoint test', 'capacity test', 'ramping-arrival-rate'])

K.lesson('choose', 'Choosing the right test', f'''
{talk('You do not need every test every day. A good plan starts with smoke tests on every change, runs an average load test regularly, and saves stress, spike, soak and breakpoint tests for when they answer a real question, such as an upcoming sale or a new data centre. Always reuse the same script and change only the options, so the tests stay comparable.')}
{ladder(
    '<p>Different tests ask different questions: is it alive, is it fast on a busy day, what if it gets much busier, what if everyone comes at once, does it last, and where does it break.</p>',
    '<p>Smoke 2 to 5 VUs and short, load and stress 5 to 60 minutes, spike in seconds, soak for hours, breakpoint until failure.</p>',
    '<p>Ramp up for 5 to 15 percent of the test, hold for at least five times the ramp up, use arrival rate executors for breakpoint tests, and stop early with abortOnFail.</p>',
    '<p>Build a test strategy that links each test type to business events, release gates and capacity plans, and compares every run with the last one.</p>')}
{challenge('types-smoke', 'Turn a load test into a smoke test', 'This script is an average load test. Change only the options so that it becomes a smoke test: at most 5 VUs and at most 1 minute, and keep the threshold.', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 50 },
    { duration: '3m', target: 50 },
    { duration: '30s', target: 0 },
  ],
  thresholds: { http_req_duration: ['p(95)<300'] },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1);
}
""", [('The test ran with at most 5 VUs', 'r.vusMax <= 5'), ('It lasted at most 60 seconds', 'r.end <= 61'), ('The threshold p(95)<300 is still there and passed', "r.results.some(x => x.expr === 'p(95)<300' && x.ok)")], """
export const options = {
  vus: 3,
  duration: '30s',
  thresholds: { http_req_duration: ['p(95)<300'] },
};""")}
{grow('Name the six test types.', 'Pick the right one for a question.', 'Plan a full performance test strategy.')}
''', kw=['test strategy', 'which test to run', 'test plan'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Smoke</b>: 2 to 5 VUs, short, checks the script and records a baseline.',
    '<b>Average load</b>: a normal busy hour, ramp up 5 to 15 percent, hold at least five times longer.',
    '<b>Stress</b>: above the normal peak, often 50 to 100 percent more. <b>Spike</b>: very high load in seconds, short or no plateau.',
    '<b>Soak</b>: average load for hours (3 to 72) to find leaks. <b>Breakpoint</b>: keep rising to find the ceiling, autoscaling off.',
    '<b>Same script</b>, different options. Start small and grow.'],
    'Foundations 2.1: the metrics that matter and how to read percentiles.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which test checks that a script works with very few VUs?', ['Soak', 'Smoke', 'Stress', 'Spike'], 1, 'The small first check.', '2 to 5 VUs, short.')
K.quiz('e', 'A soak test is mainly about', ['Very high load in seconds', 'Average load for a long time', 'Finding the ceiling', 'Only one user'], 1, 'Hours.', 'It finds leaks that need time.')
K.quiz('e', 'Tickets for a huge concert go on sale at 10 AM. Which test fits?', ['Smoke', 'Spike', 'Soak', 'None'], 1, 'Everyone at once.', 'The load arrives in seconds.')
K.quiz('m', 'According to the k6 guide, more than how many VUs turns a smoke test into a mini load test?', ['1', '5', '50', '500'], 1, 'Small number.', 'Keep a smoke test at 2, 3, at most 5 VUs.')
K.quiz('m', 'The ramp up of an average load test usually takes', ['1 percent of the test', '5 to 15 percent of the test', 'Half the test', 'No time at all'], 1, 'A short slope.', 'Then hold for at least five times longer.')
K.quiz('m', 'Why turn off autoscaling for a breakpoint test in the cloud?', ['To save electricity', 'Otherwise the system keeps growing and you only find the limit of your cloud bill', 'k6 requires it', 'Autoscaling makes requests fail'], 1, 'What limit do you want to find?', 'The k6 guide warns about exactly this.')
K.quiz('m', 'Which executor does the k6 guide recommend for a breakpoint test?', ['shared-iterations', 'ramping-arrival-rate', 'per-vu-iterations', 'constant-vus'], 1, 'Raise the arrival rate.', 'It keeps adding load even when the system slows down.')
K.quiz('h', 'A stress test should use exactly 2 times the average load.', ['True, always', 'False, there is no fixed percentage. It depends on the stressful situation you expect.', 'True for websites only', 'False, it must be 10 times'], 1, 'The docs say no fixed number.', 'Often 50 to 100 percent more, sometimes far more.')
K.quiz('h', 'A soak test that runs 8 hours finds a memory leak. Why did the 30 minute load test miss it?', ['The load was different', 'A small leak needs many hours to grow big enough to matter', 'k6 hides leaks', 'Soak tests use more VUs'], 1, 'Time.', 'The load is usually the same. Only the duration differs.')
K.quiz('h', 'Which part of a spike test is usually very short or missing?', ['The ramp up', 'The plateau', 'The script', 'The thresholds'], 1, 'People do one thing and leave.', 'A spike has a short or no plateau.')
K.quiz('x', 'Interview: how would you plan performance tests for an exam results website?', ['Only a smoke test', 'Smoke on every change, an average load test regularly, and before results day a spike test at the expected peak plus margin, with thresholds and monitoring', 'Only a soak test', 'Test in production on results day'], 1, 'Everyone opens it at the same minute.', 'The spike is the key test here.')

K.calc('e', 'A load test lasts 40 minutes. The ramp up is 10 percent of it. How many minutes is the ramp up?', '4', 'Ten percent.', ['40 × 0.10.', '= 4.', eq('4 minutes')], check=4)
K.calc('e', 'A normal busy hour has 200 users. A stress test adds 50 percent. How many users?', '300', 'Add half.', ['50 percent of 200 = 100.', '200 + 100.', eq('300 users')], check=300)
K.calc('m', 'The ramp up is 5 minutes. The plateau must be at least five times longer. What is the shortest plateau in minutes?', '25', 'Multiply.', ['5 × 5.', '= 25.', eq('25 minutes or more')], check=25)
K.calc('m', 'A soak test runs for 12 hours. A memory leak adds 3 MB every minute. How many MB leak in total?', '2160', 'Minutes times MB.', ['12 hours = 720 minutes.', '720 × 3.', eq('2,160 MB, about 2.1 GB')], check=2160)
K.calc('h', 'A spike goes from 0 to 2,000 VUs in 2 minutes, like the k6 example. How many VUs are added each second on average? Give 1 decimal.', '16.7', 'VUs over seconds.', ['2 minutes = 120 s.', '2000 ÷ 120.', eq('16.7 VUs per second')], check=2000 / 120, tol=0.05)
K.calc('h', 'A breakpoint test adds 50 requests per second every minute from 0. Errors start at 15 minutes. What is the breaking point in requests per second?', '750', 'Steps times step size.', ['15 minutes of steps.', '15 × 50.', eq('750 requests per second')], check=750)

K.must('Smoke', '2 to 5 VUs, seconds to a few minutes. Proves the script works and records a baseline. Run it on every change.')
K.must('Average load', 'A normal busy hour. Ramp up 5 to 15 percent of the test, hold at least five times the ramp up, then ramp down.')
K.must('Stress and spike', 'Stress goes above the normal peak (no fixed percentage). A spike reaches very high load in seconds with a short or no plateau.')
K.must('Soak', 'Average load for hours (3 to 72) to find leaks, full disks and exhausted pools.')
K.must('Breakpoint', 'Keep raising the load, ideally with ramping-arrival-rate, with autoscaling off, and stop at the first failure.')

T = K.topic(
    slug='k6-types', topic='k6-types', step=(1, 'Why performance matters', 'k6-f1', 'What performance testing is, the test types and the numbers that matter.', 'Beginner'),
    title='The six test types: smoke, load, stress, spike, soak and breakpoint', short='Test types', badge='1.2', minutes=45,
    lead='Six questions about one system, six load shapes, and how to write each one in k6 with the same script and different options.',
    desc='smoke test, average load test, stress test, spike test, soak test, breakpoint test, stages, ramp up, k6 test types',
    summary='The six performance test types, what each answers, and how to shape each one in k6.',
    keywords=['test types', 'smoke', 'load test', 'stress', 'spike', 'soak', 'breakpoint'],
    recap='<p>Every test type uses the same script with a different load shape. Start with a smoke test and grow towards longer and heavier tests.</p>',
    added='2026-12-03')
