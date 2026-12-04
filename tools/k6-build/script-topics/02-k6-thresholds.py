# Scripting 5.2: thresholds. Facts from the Grafana k6 documentation (using-k6/thresholds: syntax
# aggregation_method operator value, aggregation methods per metric type, thresholds on tags and on group_duration,
# abortOnFail and delayAbortEval, cloud runs evaluate thresholds every 60 seconds, exit code 99), and the k6 v2.1
# release notes (invalid percentile values are rejected), checked December 2026. All runs are real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('what', 'Thresholds turn numbers into pass or fail', f'''
{talk('A school report card shows marks, but the school also has a pass mark. Thresholds are the pass marks of a load test. You write them next to the options, for example 95 percent of requests must finish under 200 milliseconds and fewer than 1 percent may fail. At the end, k6 compares the real numbers with your pass marks, prints a tick or a cross for each, and exits with code 99 if any failed. That one exit code is what lets a CI pipeline stop a slow release on its own.')}
{fx('Threshold expression', eq('aggregation operator value'), 'For example p(95) &lt; 200: the 95th percentile must be below 200 ms. Spaces around the operator are allowed.', key=True)}
{viz('k6thresh')}
{k6('thr-first', 'Two thresholds that pass', """
import http from 'k6/http';

export const options = {
  vus: 3,
  duration: '3s',
  thresholds: {
    http_req_duration: ['p(95)<200'],          ## 95 percent of requests under 200 ms
    http_req_failed: ['rate<0.01'],            ## fewer than 1 percent of requests failed
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", cut='summary', expect="✓ 'p(95)<200'")}
''', kw=['thresholds', 'pass fail criteria', 'SLO', 'p(95)<200', 'rate<0.01', 'exit code 99'])

K.lesson('agg', 'What you can measure in a threshold', f'''
{talk('Each metric type allows its own kind of number in a threshold. A Trend, such as a response time, has averages and percentiles. A Rate, such as http_req_failed, has a share. A Counter, such as http_reqs, has a total and a per second rate. A Gauge keeps one value. Using the wrong one, for example p(95) on a Rate, is an error and k6 will not start.')}
{table(['Metric type', 'Allowed in thresholds', 'Example metric', 'Example threshold'], [
    ['Trend', '<code>avg</code>, <code>min</code>, <code>max</code>, <code>med</code>, <code>p(N)</code>', 'http_req_duration', '<code>p(99)&lt;500</code>'],
    ['Rate', '<code>rate</code>', 'http_req_failed, checks', '<code>rate&lt;0.01</code>'],
    ['Counter', '<code>count</code>, <code>rate</code> (per second)', 'http_reqs, iterations', '<code>rate&gt;100</code>'],
    ['Gauge', '<code>value</code>', 'vus', '<code>value&lt;=50</code>']])}
{k6('thr-many', 'Several rules: three fail, one passes', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  vus: 4,
  duration: '4s',
  thresholds: {
    http_req_duration: ['p(95)<300', 'avg<200', 'max<400'],   ## a list: every rule must pass
    http_reqs: ['rate>10'],                                   ## at least 10 requests per second
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=350');          ## each answer takes about 350 ms
  sleep(0.1);
}
""", fail=True, exit=99, cut='summary', expect="✓ 'max<400'")}
{note('Read the THRESHOLDS block at the top of the summary first. Each rule shows a tick or a cross and the real value next to it, so you can see by how much it missed.', 'tip')}
''', kw=['aggregation methods', 'avg', 'med', 'p(N)', 'rate', 'count', 'value', 'multiple thresholds'])

K.lesson('tags', 'Thresholds for one endpoint or one step', f'''
{talk('Not every page needs the same pass mark. A search may be allowed 500 ms while the menu must answer in 100 ms. Give the requests a tag, then write the threshold on the metric with the tag in curly brackets. k6 builds a sub metric for just those requests. Groups get a group_duration metric that works the same way, with the group name after three colons.')}
{k6('thr-tags', 'A tight rule for the menu, a looser one for the slow report', """
import http from 'k6/http';
import { group } from 'k6';

export const options = {
  vus: 2,
  duration: '3s',
  thresholds: {
    'http_req_duration{page:menu}': ['p(95)<100'],              ## only requests tagged page=menu
    'http_req_duration{page:report}': ['p(95)<700'],            ## only requests tagged page=report
    'group_duration{group:::checkout}': ['avg<1000'],           ## the whole checkout group
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu', { tags: { page: 'menu' } });
  group('checkout', () => {
    http.get('http://localhost:3333/api/slow?ms=500', { tags: { page: 'report' } });
  });
}
""", cut='summary', expect='page:report')}
{note('A tagged threshold also makes the summary print a line for that sub metric, which is a handy trick: add a threshold such as p(95)&gt;=0 just to see one endpoint separately.', 'tip')}
''', kw=['tagged thresholds', 'sub metric', 'http_req_duration{page:menu}', 'group_duration', 'per endpoint SLO'])

K.lesson('abort', 'Stop early with abortOnFail', f'''
{talk('If a stress test is already failing badly after one minute, there is no point running the other fifty nine. Worse, it may harm a shared system. abortOnFail stops the whole test as soon as the threshold fails. Because the first few seconds are noisy, delayAbortEval waits before judging. On your own computer k6 checks thresholds every few seconds while the test runs. In Grafana Cloud k6 it checks every 60 seconds.')}
{k6('thr-abort', 'Stop the test as soon as p(95) goes above 300 ms', """
import http from 'k6/http';

export const options = {
  vus: 10,
  duration: '30s',                                             ## planned for 30 seconds
  thresholds: {
    http_req_duration: [{
      threshold: 'p(95)<300',
      abortOnFail: true,                                       ## stop the whole test when this fails
      delayAbortEval: '2s',                                    ## but not during the first two seconds
    }],
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=400');           ## every answer is too slow
}
""", fail=True, exit=99, cut='summary', expect='p(95)<300')}
<p>In this real run the test was planned for 30 seconds but stopped after about 4 seconds, with 10 iterations cut off mid way. The last line of the output says why: at least one threshold has abortOnFail enabled.</p>
''', kw=['abortOnFail', 'delayAbortEval', 'stop test early', 'threshold evaluation interval'])

K.lesson('slo', 'Writing good thresholds', f'''
{talk('Thresholds should come from real promises, the service level objectives your team agreed, not from numbers picked because they pass. A good set checks speed, errors and correctness together, uses percentiles not averages, and is strict enough that a real slowdown fails the build. Start from a baseline: run a smoke test, look at today’s p(95), and set the limit with a little room above it. Then tighten it as the system improves.')}
{table(['Goal in plain words', 'Threshold'], [
    ['95 percent of all requests under 300 ms', "<code>http_req_duration: ['p(95)&lt;300']</code>"],
    ['Fewer than 1 in 100 requests fail', "<code>http_req_failed: ['rate&lt;0.01']</code>"],
    ['At least 99 percent of checks pass', "<code>checks: ['rate&gt;0.99']</code>"],
    ['Login is fast for 99 percent of users', "<code>'http_req_duration{name:login}': ['p(99)&lt;800']</code>"],
    ['The whole checkout journey on average under 2 s', "<code>'group_duration{group:::checkout}': ['avg&lt;2000']</code>"],
    ['The system serves at least 50 orders per second', "<code>orders_placed: ['rate&gt;50']</code> (a custom Counter, next chapter)"]])}
{steps('Common mistakes', [
    'Only an average: a few very slow users hide behind it. Add p(95) or p(99).',
    'No error threshold: a fast stream of 500 errors passes a time threshold easily.',
    'Thresholds on a smoke test with 1 VU copied to a stress test: the same numbers mean different things under load.',
    'A typo in the metric name: k6 v2 stops with an error for unknown metrics, so read the message, do not delete the threshold.',
    'Running with --no-thresholds in CI and forgetting it there.'])}
''', kw=['good thresholds', 'SLO thresholds', 'baseline', 'common mistakes', 'percentiles not averages'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Thresholds are where performance testing meets the business. They encode what fast enough means.')}
{ladder(
    '<p>Add p(95) on http_req_duration and rate on http_req_failed.</p>',
    '<p>Use several rules per metric, read the THRESHOLDS block, know the aggregation methods per metric type.</p>',
    '<p>Write tagged and group thresholds per endpoint, use abortOnFail with delayAbortEval, derive limits from SLOs.</p>',
    '<p>Keep thresholds in version control next to SLOs, alert in Grafana on the same rules, and review them every release.</p>')}
{challenge('thr-ch', 'Protect the login', 'Add thresholds so that requests tagged name:login have p(95) under 200 ms, no more than 1 percent of all requests fail, and the test stops early if login p(95) goes above 200 ms after 1 second.', """
import http from 'k6/http';

export const options = {
  vus: 3,
  duration: '4s',
  // thresholds here
};

export default function () {
  http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'fatima', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' }, tags: { name: 'login' } });
  http.get('http://localhost:3333/api/menu');
}
""", [('A threshold on http_req_duration{name:login}', "Object.keys(r.options.thresholds || {}).some(k => k.replace(/\\s/g, '') === 'http_req_duration{name:login}')"), ('A threshold on http_req_failed', "!!(r.options.thresholds && r.options.thresholds.http_req_failed)"), ('abortOnFail is used', "src.includes('abortOnFail')"), ('All thresholds passed', 'r.results.length >= 2 && r.results.every(x => x.ok)')], """
export const options = {
  vus: 3,
  duration: '4s',
  thresholds: {
    'http_req_duration{name:login}': [{ threshold: 'p(95)<200', abortOnFail: true, delayAbortEval: '1s' }],
    http_req_failed: ['rate<0.01'],
  },
};""")}
{grow('Add pass marks.', 'Target endpoints and stop early.', 'Turn SLOs into living thresholds.')}
''', kw=['beginner to expert', 'challenge', 'login threshold'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Syntax</b>: thresholds: { metric: [&#39;aggregation operator value&#39;] }. Any failure gives exit code 99.',
    '<b>Aggregations</b>: Trend avg, min, max, med, p(N). Rate rate. Counter count and rate. Gauge value.',
    '<b>Targeted</b>: &#39;http_req_duration{page:menu}&#39; for a tag, &#39;group_duration{group:::checkout}&#39; for a group.',
    '<b>Stop early</b>: { threshold, abortOnFail: true, delayAbortEval: &#39;10s&#39; }. Cloud evaluates every 60 s.',
    '<b>Good sets</b> combine a percentile time, an error rate and a checks rate, taken from agreed SLOs.'],
    'Metrics, data and auth 6.1: built in and custom metrics, tags and groups.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which exit code means a threshold failed?', ['0', '1', '99', '107'], 2, 'Two nines.', 'CI marks the step failed.')
K.quiz('e', 'What does p(95)&lt;200 mean?', ['The average is under 200 ms', '95 percent of requests finished under 200 ms', '95 requests were under 200 ms', 'Under 95 ms'], 1, 'A percentile.', 'The slowest 5 percent may be above.')
K.quiz('e', 'Which threshold limits failed requests to under 1 percent?', ["http_req_failed: ['rate<0.01']", "http_reqs: ['count<1']", "checks: ['rate<0.01']", "http_req_failed: ['p(99)<1']"], 0, 'A Rate.', 'http_req_failed is a Rate metric.')
K.quiz('m', 'Which aggregations are allowed on a Trend?', ['rate only', 'count and rate', 'avg, min, max, med and p(N)', 'value only'], 2, 'Times.', 'Rates use rate, counters count and rate.')
K.quiz('m', 'How do you put a threshold on requests tagged page=menu?', ["'http_req_duration{page:menu}': [...]", "http_req_duration.menu: [...]", "page_menu: [...]", 'It is not possible'], 0, 'Curly brackets.', 'This creates a sub metric.')
K.quiz('m', 'What does abortOnFail: true do?', ['Ignores the threshold', 'Stops the whole test as soon as the threshold fails', 'Retries the request', 'Fails only that VU'], 1, 'Stop early.', 'Pair it with delayAbortEval.')
K.quiz('m', 'How is a group threshold written?', ["'group_duration{group:::checkout}'", "'checkout_duration'", "'group{checkout}'", "'duration:checkout'"], 0, 'Three colons.', 'Groups are nested with :: in their path.')
K.quiz('h', 'Why use delayAbortEval?', ['To slow the test', 'To let enough samples arrive before judging, so a noisy start does not abort the run', 'To delay setup', 'To retry'], 1, 'Warm up.', 'Early percentiles jump around.')
K.quiz('h', 'How often are thresholds evaluated in Grafana Cloud k6?', ['Every second', 'Every 10 seconds', 'Every 60 seconds', 'Only at the end'], 2, 'One minute.', 'So abortOnFail can be up to a minute late there.')
K.quiz('h', 'A test passes avg&lt;200 but users complain. Why?', ['k6 is wrong', 'The average hides a slow tail, add p(95) or p(99)', 'Users are wrong', 'The test was too long'], 1, 'Percentiles.', 'Foundations 2.1 showed why.')
K.quiz('x', 'Interview: how do you decide threshold values for a new service?', ['Pick round numbers', 'Start from SLOs agreed with the business, measure a baseline, set limits slightly above it, and include latency percentiles, error rate and checks', 'Use the defaults', 'Copy another team'], 1, 'Promises plus data.', 'Review them as the system changes.')

K.calc('e', '1,000 requests, 7 failed. What is http_req_failed as a rate?', '0.007', 'Divide.', ['7 ÷ 1000.', '= 0.007.', eq('0.007 = 0.7%')], check=0.007)
K.calc('e', 'With rate&lt;0.01 and 2,000 requests, what is the most failures allowed? Give the largest whole number.', '19', 'Rate must stay below 0.01.', ['0.01 × 2000 = 20.', '20 would be exactly 0.01, not below.', eq('19 failures')], check=19)
K.calc('m', 'A test made 1,500 requests in 60 s. Does http_reqs rate&gt;20 pass? Give the rate.', '25', 'Requests ÷ seconds.', ['1500 ÷ 60.', '= 25 per second.', eq('25 &gt; 20, passes')], check=25)
K.calc('m', 'Sorted times have 20 values, p(95) uses linear interpolation. At which position (counting from 0) does it sit? Give 2 decimals.', '18.05', '0.95 × (n − 1).', ['n − 1 = 19.', '0.95 × 19.', eq('18.05')], check=18.05)
K.calc('h', 'abortOnFail with delayAbortEval 10s, and the run is planned for 30 minutes. If it fails at 12 s, what percent of the planned time is saved? Give 1 decimal.', '99.3', 'Saved ÷ planned.', ['30 min = 1800 s.', 'Saved 1800 − 12 = 1788 s.', eq('1788 ÷ 1800 ≈ 99.3%')], check=1788 / 18, tol=0.05)
K.calc('h', 'Baseline p(95) is 160 ms. You set the threshold 25 percent above it. What is the limit in ms?', '200', 'Multiply by 1.25.', ['160 × 1.25.', '= 200.', eq('p(95)&lt;200')], check=200)

K.must('Syntax', "thresholds: { http_req_duration: ['p(95)<200'], http_req_failed: ['rate<0.01'] }. A failure gives exit 99.")
K.must('Aggregations', 'Trend: avg min max med p(N). Rate: rate. Counter: count, rate. Gauge: value.')
K.must('Targeted thresholds', "'http_req_duration{page:menu}' for a tag, 'group_duration{group:::checkout}' for a group.")
K.must('Abort early', "{ threshold: 'p(95)<300', abortOnFail: true, delayAbortEval: '10s' }. Cloud evaluates every 60 s.")
K.must('Good thresholds', 'From SLOs and a baseline. Combine percentile latency, error rate and checks rate.')

T = K.topic(
    slug='k6-thresholds', topic='k6-thresholds', step=(5, 'Checks and thresholds', 'k6-s5', 'Prove answers are correct and turn numbers into pass or fail.', 'Intermediate'),
    title='Thresholds: pass or fail rules', short='Thresholds', badge='5.2', minutes=45,
    lead='Turn the numbers of a test into pass or fail with thresholds: the expression syntax, what each metric type allows, thresholds for one tag or one group, stopping early with abortOnFail, and how to choose good values from SLOs.',
    desc='k6 thresholds, p(95), http_req_failed rate, aggregation methods, tagged thresholds, group_duration threshold, abortOnFail, delayAbortEval, exit code 99, SLO',
    summary='Thresholds as pass or fail rules, targeted thresholds and early abort.',
    keywords=['thresholds', 'abortOnFail', 'SLO', 'exit code 99', 'tagged thresholds'],
    recap='<p>Thresholds compare the results with your pass marks and make k6 exit with 99 when any of them fails, which lets CI stop a slow release.</p>',
    added='2026-12-03')
