# Load modelling 7.1: scenarios. Facts from the Grafana k6 documentation (using-k6/scenarios: the scenarios object,
# common options executor, startTime 0s, gracefulStop 30s, exec default, env, tags, options; scenarios run in
# parallel unless startTime separates them; --scenario selects scenarios by name and cannot be combined with --vus,
# --duration, --iterations or --stage; --scenario with --once runs one iteration of each; concepts/graceful-stop),
# checked December 2026. All runs are real k6 v2.4.0 runs against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('why', 'One test, many kinds of users', f'''
{talk('Think of a railway station on a festival morning. Some people only look at the departure board. Some buy tickets. A few staff members refill the machines every few minutes. They all arrive in their own way and at their own pace. Until now our tests had one group of identical users. Scenarios let one k6 test hold several groups, each with its own function, its own number of users, its own schedule and its own tags. They all run at the same time and the summary adds them up, while tags keep them apart.')}
{wwh('A scenario is a named block inside options.scenarios. It says which executor plans the work, how much work there is, and which exported function runs it.',
     'Real traffic is a mix. Browsing, ordering and admin work load the system differently, and a test with only one kind of user can miss the slow path.',
     'Write options.scenarios with one key per group. Give each an executor and settings, point exec at a function, and add tags so you can read each group on its own.')}
{scene('the cafe at lunch time', '<p>At Bytes Cafe, many people read the menu, fewer place orders, and one manager checks the health page. We will build exactly that mix in this chapter, then run it for real.</p>')}
''', kw=['scenarios', 'workload mix', 'options.scenarios', 'several user types'])

K.lesson('shape', 'The parts of a scenario', f'''
{talk('Every scenario has an executor and the settings that executor needs. On top of that, every scenario accepts the same small set of common options. You will use exec and tags almost every time.')}
{table(['Option', 'What it does', 'Default'], [
    ['<code>executor</code>', 'Which planner runs the work, for example constant-vus or constant-arrival-rate. Required.', 'none'],
    ['<code>startTime</code>', 'How long after the test starts this scenario begins.', '<code>0s</code>'],
    ['<code>gracefulStop</code>', 'How long running iterations may finish after the scenario ends, before k6 stops them.', '<code>30s</code>'],
    ['<code>exec</code>', 'Name of the exported function this scenario runs.', '<code>default</code>'],
    ['<code>env</code>', 'Environment variables only this scenario sees in __ENV.', '<code>{}</code>'],
    ['<code>tags</code>', 'Tags added to every metric this scenario makes.', '<code>{}</code>'],
    ['<code>options</code>', 'Extra options, used for browser settings.', '<code>{}</code>']])}
{k6('scn-two', 'Two scenarios in one test, each with its own function', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  scenarios: {
    browsers: {                                     ## first group: people reading the menu
      executor: 'constant-vus',
      vus: 4,
      duration: '4s',
      exec: 'browse',                               ## runs the browse() function below
      tags: { journey: 'browse' },
    },
    buyers: {                                       ## second group: people placing orders
      executor: 'per-vu-iterations',
      vus: 2,
      iterations: 3,
      exec: 'buy',
      tags: { journey: 'buy' },
    },
  },
  thresholds: {
    'http_req_duration{journey:buy}': ['p(95)<300'],   ## a separate pass mark per group
    'http_req_duration{journey:browse}': ['p(95)<100'],
    'http_req_failed{journey:buy}': ['rate<0.01'],    ## and an error budget for buyers only
  },
};

export function browse() {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}

export function buy() {
  http.post('http://localhost:3333/api/orders', JSON.stringify({ item: 3, qty: 1 }),
    { headers: { 'Content-Type': 'application/json' } });
  sleep(1);
}
""", fail=True, exit=99, cut='summary', expect='journey:buy', why='The buy requests fail with 401 because we did not log in. That is on purpose: both time rules pass, but the error rule for the buy journey fails, while browse stays clean.')}
{note('The header printed when the test starts lists every scenario with its plan, for example "browsers: 4 looping VUs for 4s". Read it before the results. It tells you whether k6 understood your options the way you meant.', 'tip')}
''', kw=['executor', 'exec', 'startTime', 'gracefulStop', 'scenario tags', 'scenario env', 'common options'])

K.lesson('time', 'Running scenarios one after another', f'''
{talk('All scenarios start together unless you say otherwise. startTime delays one of them. A common pattern is a short warm up, then the main load. Another is a background group that runs for the whole test while a burst arrives in the middle, just like a flash sale on top of normal traffic.')}
{viz('k6scn')}
{k6('scn-start', 'A steady crowd, then a rush that starts after 2 seconds', """
import http from 'k6/http';
import exec from 'k6/execution';

export const options = {
  scenarios: {
    steady: { executor: 'constant-vus', vus: 2, duration: '5s' },
    rush: {
      executor: 'constant-arrival-rate',
      rate: 20, timeUnit: '1s', duration: '2s',
      preAllocatedVUs: 5,
      startTime: '2s',                              ## begins 2 seconds after the test starts
      exec: 'rush',
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}

export function rush() {
  const res = http.get('http://localhost:3333/api/heavy');
  if (exec.scenario.iterationInTest === 0) {        ## k6/execution says which scenario is running
    console.log(`first rush iteration in scenario ${exec.scenario.name}`);
  }
}
""", expect='startTime: 2s')}
{deep('graceful stop and graceful ramp down', '<p>When a scenario’s time is up, some iterations are still half way through. k6 gives them gracefulStop, 30 seconds by default, to finish. Iterations still running after that are cut off and counted as interrupted. The ramping-vus executor also has gracefulRampDown for VUs that are removed while the target goes down. Set these short in a smoke test so it ends fast, and long enough in a real test that slow requests are not cut off and hidden from the results.</p>')}
''', kw=['startTime', 'sequential scenarios', 'k6/execution', 'exec.scenario.name', 'gracefulStop', 'interrupted iterations'])

K.lesson('env', 'Different data per scenario', f'''
{talk('Each scenario can carry its own env values. The same function can then run for two different shops, two user types or two API versions, and read which one it is from __ENV. This keeps the code in one place.')}
{k6('scn-env', 'One function, two menus, chosen by scenario env', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  scenarios: {
    veg: { executor: 'shared-iterations', vus: 1, iterations: 2, env: { VEG: 'true' } },
    all: { executor: 'shared-iterations', vus: 1, iterations: 2, env: { VEG: 'false' } },
  },
};

export default function () {
  const url = __ENV.VEG === 'true'                  ## each scenario sees only its own env
    ? 'http://localhost:3333/api/menu?veg=true'
    : 'http://localhost:3333/api/menu';
  const res = http.get(url);
  check(res, { 'menu has items': (r) => r.json().length > 0 });
  console.log(`${__ENV.VEG === 'true' ? 'veg' : 'all'} menu: ${res.json().length} items`);
}
""", expect='menu has items')}
''', kw=['scenario env', '__ENV', 'same function different data'])

K.lesson('pick', 'Run only some scenarios with --scenario', f'''
{talk('A big test file may hold ten scenarios. While you work on one API you want to run only that one, without editing the file. The --scenario flag picks scenarios by name, comma separated. Each picked scenario keeps its own load. Add --once to run just one iteration of each picked scenario, which is a perfect quick smoke check.')}
{k6('scn-pick', 'Pick one scenario by name', """
import http from 'k6/http';

export const options = {
  scenarios: {
    api: { executor: 'shared-iterations', vus: 1, iterations: 2, exec: 'api' },
    checkout: { executor: 'shared-iterations', vus: 1, iterations: 3, exec: 'checkout' },
  },
};

export function api() { http.get('http://localhost:3333/api/menu'); }          ## skipped this time
export function checkout() { http.get('http://localhost:3333/api/health'); }   ## the only one that runs
""", args='--scenario checkout', lab=False, expect='checkout')}
{steps('Rules to remember', [
    'Names must exist in options.scenarios. A typo or an empty list is an error.',
    '--scenario cannot be used together with --vus, --duration, --iterations or --stage.',
    'Thresholds that name a skipped scenario with a scenario tag are removed, with a warning.',
    '--scenario api,checkout --once runs one iteration of each picked scenario.',
    'The same flag works with k6 cloud run and k6 archive.'])}
''', kw=['--scenario flag', 'select scenarios', '--once', 'run part of a test'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Scenarios are where a test stops being a loop and starts being a model of real traffic.')}
{ladder(
    '<p>Write options.scenarios with one scenario and an executor, and read the plan line k6 prints.</p>',
    '<p>Run two groups with exec and tags, and give each its own threshold.</p>',
    '<p>Use startTime for phases, env per scenario, gracefulStop on purpose, and --scenario to run a part.</p>',
    '<p>Build the scenario mix from production analytics, keep it in version control, and run subsets on every commit and the full mix nightly.</p>')}
{challenge('scn-ch', 'Browse and order together', 'Make two scenarios. browsers uses constant-vus with 3 VUs for 3s and runs browse(). orders starts at 1s, uses shared-iterations with 1 VU and 4 iterations, and runs order(). Tag each with journey.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // your two scenarios here
  },
};

export function browse() { http.get('http://localhost:3333/api/menu'); }
export function order() { http.get('http://localhost:3333/api/health'); }
""", [('Two scenarios', "Object.keys(r.options.scenarios || {}).length === 2"), ('browsers is constant-vus with 3 VUs', "(r.options.scenarios.browsers || {}).executor === 'constant-vus' && r.options.scenarios.browsers.vus === 3"), ('orders starts at 1s', "(r.options.scenarios.orders || {}).startTime === '1s'"), ('Both have a journey tag', "Object.values(r.options.scenarios).every(s => s.tags && s.tags.journey)"), ('Exactly 4 health requests ran', "r.reqLog.filter(x => x.url === '/api/health').length === 4")], """
export const options = {
  scenarios: {
    browsers: { executor: 'constant-vus', vus: 3, duration: '3s', exec: 'browse', tags: { journey: 'browse' } },
    orders: { executor: 'shared-iterations', vus: 1, iterations: 4, startTime: '1s', exec: 'order', tags: { journey: 'order' } },
  },
};""")}
{grow('One scenario with an executor.', 'Several groups with tags and phases.', 'A traffic model built from real data.')}
''', kw=['beginner to expert', 'challenge', 'scenario mix'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Scenarios</b> live in options.scenarios, one named block per group of users, and run in parallel.',
    '<b>Common options</b>: executor (required), startTime 0s, gracefulStop 30s, exec default, env, tags, options.',
    '<b>exec</b> picks the exported function. <b>tags</b> let you read and threshold each group.',
    '<b>startTime</b> builds phases. <b>k6/execution</b> tells code which scenario it is in.',
    '<b>--scenario a,b</b> runs only those scenarios. Add <b>--once</b> for one iteration of each.'],
    'Load modelling 7.2: the closed model executors and how each one hands out work.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Where do you define scenarios?', ['In a separate file only', 'In options.scenarios', 'In the default function', 'With the --scenarios flag only'], 1, 'Options.', 'One key per scenario.')
K.quiz('e', 'Which option is required in every scenario?', ['exec', 'tags', 'executor', 'startTime'], 2, 'The planner.', 'Without it k6 cannot know how to plan the work.')
K.quiz('e', 'What is the default exec?', ['main', 'default', 'run', 'setup'], 1, 'The default function.', 'Set exec to run another exported function.')
K.quiz('m', 'Two scenarios have no startTime. When do they run?', ['One after another', 'At the same time', 'Randomly', 'Only the first runs'], 1, 'Parallel.', 'startTime defaults to 0s.')
K.quiz('m', 'What is the default gracefulStop?', ['0s', '10s', '30s', '1m'], 2, 'Half a minute.', 'Running iterations get this long to finish.')
K.quiz('m', 'Why add tags to each scenario?', ['They make the test faster', 'So metrics and thresholds can be read for each group separately', 'They are required', 'To skip a scenario'], 1, 'Filtering.', 'For example http_req_duration{journey:buy}.')
K.quiz('m', 'How does a function learn which scenario runs it?', ['It cannot', 'exec.scenario.name from k6/execution', '__VU', 'options.name'], 1, 'k6/execution.', 'It also gives iteration counters.')
K.quiz('h', 'Which flag can NOT be combined with --scenario?', ['--once', '--out', '--vus', '--summary-mode'], 2, 'Load flags.', 'Also --duration, --iterations and --stage.')
K.quiz('h', 'An iteration is still running when the scenario ends and gracefulStop runs out. What happens?', ['It runs forever', 'It is stopped and counted as interrupted', 'It is retried', 'The test fails with exit 99'], 1, 'Cut off.', 'The summary shows interrupted iterations.')
K.quiz('x', 'Interview: how would you model a shop with browsers, buyers and an admin job in k6?', ['One loop with if statements', 'Three scenarios with their own executors, exec functions and tags, sized from production analytics, each with its own thresholds', 'Three separate tests run on different days', 'Only buyers matter'], 1, 'Mix in one test.', 'They share the system, so they must run together.')

K.calc('e', 'Scenario A runs 4 VUs, scenario B runs 2 VUs, both from 0s. How many VUs at most?', '6', 'They run together.', ['Both start at 0s.', '4 + 2.', eq('6 VUs')], check=6)
K.calc('e', 'B has startTime 3s and duration 4s. When does B end, in seconds from the test start?', '7', 'Start plus length.', ['Starts at 3 s.', 'Runs 4 s.', eq('3 + 4 = 7 s')], check=7)
K.calc('m', 'A starts at 0s for 5s. B starts at 5s for 5s. A has 10 VUs, B has 20. What is the highest VU count at any moment?', '20', 'They do not overlap.', ['A ends when B starts.', 'Never both at once.', eq('max(10, 20) = 20')], check=20)
K.calc('m', 'per-vu-iterations, 2 VUs, 3 iterations each. How many iterations in total?', '6', 'Each VU does its own.', ['3 per VU.', '2 VUs.', eq('2 × 3 = 6')], check=6)
K.calc('h', 'Production has 80 percent browsers and 20 percent buyers. You want 50 VUs in total. How many VUs for buyers?', '10', 'Share of total.', ['20 percent of 50.', '0.2 × 50.', eq('10 VUs')], check=10)
K.calc('h', 'A 30 s scenario has gracefulStop 30s and a startTime of 10s. What is the latest moment, in seconds, it can still be running?', '70', 'Start, length, grace.', ['Starts at 10 s.', 'Ends at 40 s.', eq('40 + 30 = 70 s')], check=70)

K.must('Scenarios', 'options.scenarios: { name: { executor, ...settings } }. All run in parallel unless startTime delays one.')
K.must('Common options', 'executor (required), startTime 0s, gracefulStop 30s, exec default, env {}, tags {}, options {}.')
K.must('exec and tags', 'exec runs another exported function. Tags make per group metrics and thresholds possible.')
K.must('k6/execution', 'exec.scenario.name and iteration counters tell code where it is.')
K.must('--scenario', 'k6 run --scenario a,b script.js runs only those. Not with --vus, --duration, --iterations or --stage.')

T = K.topic(
    slug='k6-scenarios', topic='k6-scenarios', step=(7, 'Scenarios and executors', 'k6-s7', 'Model real traffic with scenarios and pick the right executor for closed and open workloads.', 'Intermediate'),
    title='Scenarios: several workloads in one test', short='Scenarios', badge='7.1', minutes=45,
    lead='Model a real mix of users in one test with scenarios: the scenario options, exec and tags per group, phases with startTime, env per scenario, graceful stop, and running only some scenarios with --scenario.',
    desc='k6 scenarios, options.scenarios, executor, exec, startTime, gracefulStop, scenario tags, scenario env, k6/execution, --scenario flag, workload mix',
    summary='Several workloads in one test with scenarios, exec, tags and startTime.',
    keywords=['scenarios', 'exec', 'startTime', 'gracefulStop', '--scenario'],
    recap='<p>A scenario is a named group of users with its own executor, function, schedule and tags. Several scenarios run together in one test and model a real mix of traffic.</p>',
    added='2026-12-03')
