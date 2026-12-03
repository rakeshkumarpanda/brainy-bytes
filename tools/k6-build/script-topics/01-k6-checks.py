# Scripting 5.1: checks and assertions. Facts from the Grafana k6 documentation (using-k6/checks: checks do not stop
# the test, the checks metric is a Rate, check returns a boolean and takes tags, use thresholds on checks to fail a
# run; using-k6/assertions and javascript-api/jslib/testing: expect() from k6-testing 0.6.1 on jslib.k6.io, failed
# assertions stop the iteration by default, expect.soft marks the test failed and k6 exits with code 110), checked
# December 2026. The check runs are real k6 v2.4.0 runs against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, challenge

K = Kit()

K.lesson('what', 'What a check is', f'''
{talk('When a delivery arrives at your door, you quickly check it. Is it your parcel? Is the box intact? Is everything inside? You do not send the delivery van away if one thing is wrong, you just note it. A k6 check is the same. It asks a yes or no question about a response, such as is the status 200, and k6 counts the answers. A failed check never stops the test. It is a note in the summary, and later a threshold can turn those notes into pass or fail.')}
{wwh('check(value, { name: function }) runs each function on the value and records true or false under that name.',
     'Fast is not enough. A server that answers quickly with an error page looks great on response time alone. Checks prove the answers are also correct.',
     'Import check from k6, pass the response and an object of named questions. Every answer adds a sample to the built in checks metric, a Rate.')}
{viz('k6check')}
''', kw=['check', 'checks', 'validation', 'k6 check function', 'checks rate', 'functional correctness under load'])

K.lesson('many', 'Several questions about one response', f'''
{talk('One check call can ask several questions at once. Here every menu response is checked four ways: the status, the content type, the number of dishes, and the time it took. Give each question a short name that reads like a sentence, because that name is what appears in the summary.')}
{k6('chk-many', 'Four checks on every menu response', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, duration: '3s' };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, {
    'status is 200': (r) => r.status === 200,                              ## the most common check
    'is JSON': (r) => r.headers['Content-Type'] === 'application/json',      ## the right kind of answer
    'six dishes': (r) => r.json().length === 6,                            ## the content is complete
    'under 200 ms': (r) => r.timings.duration < 200,                       ## a time check per response
  });
}
""", cut='summary', expect='six dishes')}
{note('A check on timings.duration judges one response at a time. To judge the whole test, such as 95 percent under 200 ms, use a threshold on http_req_duration instead. The next chapter does exactly that.', 'tip')}
''', kw=['multiple checks', 'check names', 'status is 200', 'content type check', 'body check', 'json length'])

K.lesson('flaky', 'Failed checks do not fail the test', f'''
{talk('The flaky endpoint of Bytes Cafe fails one call in ten with 503 Service Unavailable. Watch what happens. The summary shows a cross next to the check with how many passed and failed, but the test finishes normally with exit code 0. That surprises many beginners. A CI pipeline would call this run green, even though one customer in ten got an error.')}
{k6('chk-flaky', 'One call in ten fails, and the run still exits 0', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 1, iterations: 30 };

export default function () {
  const res = http.get('http://localhost:3333/api/flaky');
  check(res, { 'status is 200': (r) => r.status === 200 });   ## fails for every tenth call
}
""", cut='summary', expect='✗ status is 200')}
{steps('How to make failures count', [
    'Add a threshold on the checks metric, for example <code>checks: [&#39;rate&gt;0.99&#39;]</code>, so k6 exits with 99 when too many checks fail.',
    'Or add a threshold on <code>http_req_failed</code>, which counts HTTP errors without any check.',
    'For one check that must never fail, tag it and put a threshold on that tag only, shown in the next chapter.'])}
{k6('chk-gate', 'The same test with a threshold on checks', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 1,
  iterations: 30,
  thresholds: { checks: ['rate>0.99'] },                      ## at least 99 percent of checks must pass
};

export default function () {
  const res = http.get('http://localhost:3333/api/flaky');
  check(res, { 'status is 200': (r) => r.status === 200 });
}
""", fail=True, exit=99, cut='summary', expect='rate>0.99')}
''', kw=['failed checks', 'exit code 0', 'checks threshold', 'rate>0.99', 'flaky endpoint', '503'])

K.lesson('result', 'Using the answer of a check', f'''
{talk('check returns true when every question passed and false otherwise. You can use that answer to change what the VU does next, like a customer who leaves the shop if the menu does not load. Skipping the rest of the journey after a failure keeps errors from piling up into confusing follow up errors. You can also pass tags as a third argument, to label the check.')}
{k6('chk-return', 'Stop the journey when the login fails', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 2 };
const H = { headers: { 'Content-Type': 'application/json' } };

export default function () {
  const pass = __ITER === 0 ? 'pass123' : 'oops';                          ## the second iteration uses a wrong password
  const login = http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'ravi', password: pass }), H);
  const ok = check(login, { 'logged in': (r) => r.status === 200 }, { step: 'login' });   ## third argument: tags
  if (!ok) {
    console.warn(`iteration ${__ITER}: login failed with ${login.status}, skipping the order`);
    return;                                                                ## leave this iteration early
  }
  console.log(`iteration ${__ITER}: logged in, ordering now`);
}
""", cut='log', expect='skipping the order')}
''', kw=['check return value', 'skip on failure', 'check tags', 'console.warn', 'early return'])

K.lesson('expect', 'Assertions with expect()', f'''
{talk('Since k6 2.0 there is a second way to verify responses: expect(), from the k6-testing library on jslib.k6.io. It reads like the assertions in Playwright and Jest. The big difference from check is what happens on failure. A failed expect stops that iteration straight away, like a strict teacher stopping the exam at the first mistake. expect.soft notes the failure and lets the iteration carry on, and at the end k6 exits with code 110 to say the test failed.')}
{conf('assert.js (run on your own computer, it downloads the library from jslib.k6.io)', """import http from 'k6/http';
import { expect } from 'https://jslib.k6.io/k6-testing/0.6.1/index.js';

export const options = { iterations: 3 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/2');
  expect(res.status).toBe(200);                       // stops this iteration if it fails
  expect(res.json()).toHaveProperty('name');
  expect(res.json('name')).toEqual('Paneer Wrap');
  expect.soft(res.timings.duration).toBeLessThan(100); // notes a failure, carries on, exit code 110 at the end
}""", 'js')}
{versus('check() or expect()?', ['Question', 'check()', 'expect()'], [
    ['Where from', 'Built in: import { check } from k6', 'k6-testing library: https://jslib.k6.io/k6-testing/0.6.1/index.js'],
    ['On failure', 'Records false, the iteration continues', 'Stops the iteration (expect.soft continues)'],
    ['In the summary', 'checks metric with a tick or cross per name', 'Errors in the log, and soft failures mark the run failed'],
    ['Exit code', '0, unless a threshold fails (99)', '110 after soft failures'],
    ['Best for', 'Load tests, where you want rates', 'Functional and browser tests, where one wrong answer matters']],
    'In load tests use check plus thresholds. In browser and functional tests expect() reads well and its auto retrying matchers wait for pages.')}
''', kw=['expect', 'assertions', 'k6-testing', 'jslib', 'expect.soft', 'exit code 110', 'check vs expect'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Checks are cheap and powerful. Every serious load test has them.')}
{ladder(
    '<p>Add a status is 200 check to every request.</p>',
    '<p>Check content and headers too, read ticks and crosses in the summary, gate the run with a checks threshold.</p>',
    '<p>Use the return value to skip broken journeys, tag important checks, choose check or expect for the job.</p>',
    '<p>Design check names and tags so dashboards show which business step fails, and alert on check rates in Grafana.</p>')}
{challenge('chk-ch', 'Catch the wrong dish', 'The script fetches dish 3 but checks nothing. Add checks so that the status is 200, the name is Chicken Biryani and veg is false. Then add a threshold so the run fails if fewer than 100 percent of checks pass.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { vus: 2, iterations: 10 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/3');
  // add your checks here
}
""", [('At least 3 checks named', 'r.checks.length >= 3'), ('Every check passed', 'r.checks.every(c => c.fail === 0)'), ('A threshold on checks exists', "!!(r.options.thresholds && r.options.thresholds.checks)"), ('Exit code 0', 'r.exitCode === 0')], """
export const options = { vus: 2, iterations: 10, thresholds: { checks: ['rate==1'] } };

export default function () {
  const res = http.get('http://localhost:3333/api/menu/3');
  check(res, {
    'status is 200': (r) => r.status === 200,
    'is biryani': (r) => r.json('name') === 'Chicken Biryani',
    'not veg': (r) => r.json('veg') === false,
  });
}""")}
{grow('Check status codes.', 'Gate runs on check rates.', 'Design checks for dashboards and alerts.')}
''', kw=['beginner to expert', 'challenge', 'checks'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>check(res, { name: fn })</b> records true or false per name in the checks Rate metric. It never stops the test.',
    '<b>Failed checks alone</b> still give exit code 0. Add <code>thresholds: { checks: [&#39;rate&gt;0.99&#39;] }</code> to fail the run with 99.',
    '<b>Return value</b>: true only if all questions passed, use it to skip the rest of a journey. Third argument adds tags.',
    '<b>expect()</b> from k6-testing 0.6.1 stops the iteration on failure. expect.soft continues and leads to exit code 110.',
    '<b>Use</b> check plus thresholds in load tests, expect in functional and browser tests.'],
    'Scripting 5.2: thresholds, the pass or fail rules of a test.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a failed check do to the test?', ['Stops it', 'Nothing except recording a failure in the checks metric', 'Restarts the VU', 'Retries the request'], 1, 'Just a note.', 'Thresholds turn notes into pass or fail.')
K.quiz('e', 'Where do you import check from?', ['k6/http', 'k6', 'k6/checks', 'k6/metrics'], 1, 'The main module.', 'import { check, sleep } from k6.')
K.quiz('e', 'The checks metric is which type?', ['Counter', 'Gauge', 'Rate', 'Trend'], 2, 'A share of true answers.', 'Shown as checks_succeeded percent.')
K.quiz('m', '30 calls, 3 checks fail, no thresholds. Exit code?', ['99', '0', '107', '110'], 1, 'No rule broken.', 'Add a checks threshold to fail it.')
K.quiz('m', 'What does check() return?', ['The response', 'true if every question passed, else false', 'A number', 'Nothing'], 1, 'A boolean.', 'Use it to skip the rest of a journey.')
K.quiz('m', 'How do you add tags to a check?', ['In the name', 'As the third argument: check(res, {...}, { step: &#39;login&#39; })', 'With options.tags only', 'You cannot'], 1, 'Third argument.', 'Thresholds can filter on tags.')
K.quiz('m', 'Which threshold fails the run if more than 1 percent of checks fail?', ["checks: ['rate>0.99']", "checks: ['count<1']", "http_reqs: ['rate>0.99']", "checks: ['p(99)>1']"], 0, 'Rate of passes.', 'checks is a Rate metric.')
K.quiz('h', 'What happens when expect(res.status).toBe(200) fails?', ['Only a log line', 'The iteration stops at that line', 'The whole test stops at once', 'k6 retries'], 1, 'Strict by default.', 'expect.soft continues instead.')
K.quiz('h', 'Which exit code follows soft assertion failures?', ['0', '99', '108', '110'], 3, 'Marked as failed.', '110 is exec.test.fail territory.')
K.quiz('h', 'Why check the body and not only the status?', ['Status is always wrong', 'Some servers return 200 with an error page or empty data', 'Bodies are faster', 'k6 requires it'], 1, 'Fast but wrong.', 'Check what the user would see.')
K.quiz('x', 'Interview: your load test is green but users saw errors during it. What would you change?', ['Run longer', 'Add checks on status and content, and thresholds on checks and http_req_failed so errors fail the run', 'Add more VUs', 'Remove sleep'], 1, 'Make correctness count.', 'Speed without correctness is a false pass.')

K.calc('e', '30 calls to /api/flaky, one in ten fails. How many checks fail?', '3', 'Divide by ten.', ['30 calls.', '1 in 10 fail.', eq('3 failures')], check=3)
K.calc('e', '27 of 30 checks passed. What is the checks rate in percent?', '90', 'Pass ÷ all × 100.', ['27 ÷ 30 = 0.9.', '× 100.', eq('90%')], check=90)
K.calc('m', 'Each iteration runs 4 checks, the test does 250 iterations. How many check samples?', '1000', 'Multiply.', ['4 per iteration.', '250 iterations.', eq('1,000 samples')], check=1000)
K.calc('m', 'With threshold rate>0.99 and 1,000 samples, how many failures make the run fail? Give the smallest number.', '10', 'Rate must be above 0.99.', ['990 of 1000 = 0.99, not above 0.99.', 'So 10 failures already fail.', eq('10 failures')], check=10)
K.calc('h', '5,000 checks, 0.4 percent failed. How many failed?', '20', 'Percent of total.', ['0.4 ÷ 100 = 0.004.', '× 5000.', eq('20')], check=20)
K.calc('h', 'An iteration stops at the first failed expect. Of 200 iterations, 6 fail at step 1 of 3. How many step 3 requests are made?', '194', 'Only passing iterations go on.', ['200 − 6 = 194 pass step 1.', 'They reach step 3.', eq('194 requests')], check=194)

K.must('check()', 'check(res, { name: fn }, tags) adds true or false to the checks Rate and returns true only if all passed.')
K.must('Checks never stop a test', 'Failed checks alone give exit 0. Add thresholds: { checks: [rate>0.99] } to fail with 99.')
K.must('Good checks', 'Check status, content type and body content, not only the status code.')
K.must('expect()', "import { expect } from 'https://jslib.k6.io/k6-testing/0.6.1/index.js'. Failure stops the iteration. expect.soft leads to exit 110.")
K.must('Which to use', 'Load tests: check plus thresholds. Functional and browser tests: expect.')

T = K.topic(
    slug='k6-checks', topic='k6-checks', step=(5, 'Checks and thresholds', 'k6-s5', 'Prove answers are correct and turn numbers into pass or fail.', 'Intermediate'),
    title='Checks and assertions', short='Checks and assertions', badge='5.1', minutes=40,
    lead='Use check() to ask yes or no questions about every response, see why failed checks alone never fail a run, gate the run with a threshold on checks, use the return value and tags, and meet the expect() assertions of the k6-testing library.',
    desc='k6 check, checks metric, checks rate, failed checks exit code, checks threshold, check return value, check tags, expect, k6-testing, expect.soft, exit code 110',
    summary='check() for load tests, expect() for functional tests, and how failures are counted.',
    keywords=['check', 'checks', 'expect', 'assertions', 'k6-testing'],
    recap='<p>Checks record whether responses are correct without stopping the test. A threshold on checks makes failures fail the run. expect() is the strict assertion style.</p>',
    added='2026-12-03')
