# Pro 14.2: best practices, a full project layout and careers. Facts from the Grafana k6 documentation
# (testing-guides/automated-performance-testing: start simple and modularise, separate scenario and workload, name files
# by workload such as smoke-get-api.js and load-get-api.js, always have smoke and average load tests; using-k6/modules,
# environment-variables, data-parameterization with SharedArray; secret-source: file, mock and url sources, values from
# k6/secrets are redacted from logs, the mock source is for testing only), checked December 2026. The project run is a
# real k6 v2.4.0 run of the files shown.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs, challenge, see

K = Kit()

LIB = """
// lib/cafe.js: one place for every call to the Bytes Cafe API
import http from 'k6/http';
import { check } from 'k6';

const BASE = __ENV.BASE_URL || 'http://localhost:3333';
const JSON_HDR = { headers: { 'Content-Type': 'application/json' } };

export function login(username, password) {
  const res = http.post(`${BASE}/api/login`, JSON.stringify({ username, password }), JSON_HDR);
  check(res, { 'login 200': (r) => r.status === 200 });
  return res.status === 200 ? res.json().token : null;
}

export function browseMenu() {
  const res = http.get(`${BASE}/api/menu`, { tags: { name: 'menu' } });
  check(res, { 'menu 200': (r) => r.status === 200 });
}

export function whoAmI(token) {
  const res = http.get(`${BASE}/api/me`, { headers: { Authorization: `Bearer ${token}` } });
  check(res, { 'me 200': (r) => r.status === 200 });
}
"""

WORK = """
// lib/workloads.js: how much load, kept apart from what the user does
export const workloads = {
  smoke: { executor: 'shared-iterations', vus: 1, iterations: 3 },
  average: { executor: 'ramping-vus', stages: [
    { duration: '2s', target: 5 }, { duration: '4s', target: 5 }, { duration: '2s', target: 0 }] },
  stress: { executor: 'ramping-vus', stages: [
    { duration: '2s', target: 20 }, { duration: '4s', target: 20 }, { duration: '2s', target: 0 }] },
};

export const slo = {                       // the same goals for every workload
  http_req_failed: ['rate<0.01'],
  http_req_duration: ['p(95)<300'],
  checks: ['rate>0.99'],
};
"""

USERS = """
[
  { "username": "asha" },
  { "username": "ravi" },
  { "username": "meera" }
]
"""

K.lesson('why', 'From one script to a test suite', f'''
{talk('Your first k6 test is one file. A year later a team may have fifty tests, three environments and a pipeline that runs them every night. If every file copies the same login code and the same URLs, one small API change means fifty edits. A good layout keeps each idea in one place: what the user does, how much load, which goals, and which data. Then a new test is mostly a new combination of parts you already trust.')}
{viz('k6proj')}
{conf('A project layout that grows well', """
perf/
  lib/
    cafe.js            what a user can do, one function per API call
    workloads.js       smoke, average, stress and spike shapes, plus the SLO thresholds
  data/
    users.json         test data, loaded once with SharedArray
  tests/
    smoke-order.js     a test = one journey + one workload
    load-order.js
    stress-order.js
  .github/workflows/k6.yml
  README.md            how to run, which environment, who to tell
""", 'text')}
''', kw=['project layout', 'test suite', 'modules', 'reuse'])

K.lesson('run', 'The layout in action', f'''
{talk('Here is a real, small version of that layout. The test file only chooses a journey and a workload. The workload comes from an environment variable, so the same file runs as a smoke test in CI and as a load test at night. The password comes from a secret source, so it never appears in the code or the logs.')}
{k6('proj-run', 'tests/order.js: a journey plus a workload chosen at run time', """
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';
import secrets from 'k6/secrets';
import { login, browseMenu, whoAmI } from '../lib/cafe.js';
import { workloads, slo } from '../lib/workloads.js';

const users = new SharedArray('users', () => JSON.parse(open('../data/users.json')));   ## loaded once, shared by all VUs
const profile = __ENV.PROFILE || 'smoke';                ## smoke, average or stress

export const options = {
  scenarios: { order: workloads[profile] },              ## how much load
  thresholds: slo,                                       ## the same goals every time
  tags: { profile },                                     ## every sample says which profile made it
};

export default async function () {
  const user = users[exec.scenario.iterationInTest % users.length];   ## a different user each iteration
  const token = login(user.username, await secrets.get('password'));   ## never hard code a password
  browseMenu();
  whoAmI(token);
}
""", name='tests/order.js', files={'lib/cafe.js': LIB, 'lib/workloads.js': WORK, 'data/users.json': USERS}, env={'PROFILE': 'smoke'}, args='--secret-source=mock=password=pass123', cut='summary', lab=False, expect='checks', why='Three iterations ran with three different users. All checks and all three SLO thresholds pass. Run the same file with -e PROFILE=average and only the load changes.')}
{ostabs([
    ('lib/cafe.js', conf('lib/cafe.js', LIB, 'javascript')),
    ('lib/workloads.js', conf('lib/workloads.js', WORK, 'javascript')),
    ('data/users.json', conf('data/users.json', USERS, 'json')),
])}
{ostabs([
    ('Smoke in CI', term('Terminal', """k6 run -e PROFILE=smoke --secret-source=file=secrets.txt tests/order.js""")),
    ('Average at night', term('Terminal', """k6 run -e PROFILE=average -e BASE_URL=https://staging.example.com --secret-source=file=secrets.txt tests/order.js""")),
    ('Stress before release', term('Terminal', """k6 run -e PROFILE=stress --secret-source=file=secrets.txt tests/order.js""")),
])}
{note('The mock secret source is only for trying things out. In real projects use the file or url source, or the cloud source with Grafana Cloud k6, and keep the secrets file out of git.', 'warn')}
''', kw=['SharedArray', 'k6/secrets', '--secret-source', 'PROFILE', 'modules', 'workloads', 'SLO thresholds'])

K.lesson('rules', 'Best practices that save you later', f'''
{table(['Area', 'Do', 'Why'], [
    ['Goals', 'write SLOs as thresholds before you write the test', 'a test without a goal cannot pass or fail'],
    ['Start small', 'run a smoke test before every bigger test', 'catches script errors in seconds, not after 30 minutes'],
    ['Realism', 'use think time, real data and the real mix of journeys', 'ten users with no pauses are not ten real users'],
    ['Model', 'pick open or closed on purpose', 'arrivals per second and users on screen behave differently under stress'],
    ['Checks', 'check status and a key part of the body', 'a fast 500 error page is not a fast success'],
    ['Names', 'group dynamic URLs with the name tag', 'one line per endpoint instead of thousands'],
    ['Config', 'URLs and profiles in environment variables, secrets in a secret source', 'the same file runs anywhere, nothing leaks'],
    ['Generator', 'watch k6 CPU and memory, keep CPU under about 80 percent', 'an overloaded generator gives false results'],
    ['Baselines', 'save results of every run with a test id and compare', 'a number alone means little, a trend tells a story'],
    ['People', 'agree a test window, tell the owners, never load test systems you have no permission for', 'a load test looks exactly like an attack to the people on call']])}
{versus('Habits that hurt and habits that help', ['Topic', 'Weak habit', 'Strong habit'], [
    ['Data', 'every VU logs in as the same user', 'a pool of test users in SharedArray'],
    ['Results', 'reading only the average', 'p(95), p(99), errors and throughput together'],
    ['Reports', 'one big test the day before launch', 'small tests every day, big tests on a plan'],
    ['Environment', 'testing a tiny QA box and promising production numbers', 'a production like environment, or scaled goals']],
    'Most performance surprises come from habits, not from the tool.')}
{see('playwright', 'pw-locators', 'Browser automation in depth', 'If your k6 browser tests grow, the Playwright subject explains locators and waiting in more depth.')}
''', kw=['best practices', 'SLO', 'think time', 'baseline', 'permission', 'test data'])

K.lesson('career', 'Careers in performance engineering', f'''
{talk('Performance testing is a skill many teams need and few people have in depth. It sits between testing, development and operations. People start from many directions: a manual tester who learns scripting, a developer who gets curious about why things are slow, or an SRE who wants to test before incidents happen.')}
{table(['Role', 'Day to day', 'Where k6 fits'], [
    ['QA or SDET', 'automated tests for features and releases', 'smoke and load gates in CI next to functional tests'],
    ['Performance engineer', 'plans load models, runs tests, finds bottlenecks', 'the main tool, plus Grafana and APM for analysis'],
    ['SRE', 'reliability, SLOs, incidents and capacity', 'capacity tests and checks that SLOs hold before peak days'],
    ['Backend developer', 'builds services and APIs', 'quick tests on a branch before code review']])}
{steps('A learning plan from here', [
    '<b>Foundations.</b> Test types, percentiles, Little&#39;s Law, open and closed models.',
    '<b>Tool depth.</b> k6 scripting, scenarios, thresholds, outputs and the browser module.',
    '<b>Systems.</b> How web servers, databases, caches, queues and networks behave under load.',
    '<b>Observability.</b> Grafana, Prometheus, traces and logs, and how to read them together.',
    '<b>Automation.</b> CI pipelines, test environments, containers and Kubernetes.',
    '<b>Communication.</b> Turn numbers into a clear story for developers and business owners.'])}
{note('A small public project helps a lot in interviews: a repository with a k6 suite like the one above, a GitHub Actions workflow and a short write up of one bottleneck you found and fixed.', 'tip')}
''', kw=['career', 'performance engineer', 'SDET', 'SRE', 'learning plan', 'portfolio'])

K.lesson('ch', 'Hands on: split workload from journey', f'''
{challenge('proj-ch', 'Choose the load at run time', 'Write one test with an object named workloads that holds smoke (shared-iterations, 1 VU, 2 iterations) and average (constant-vus, 3 VUs, 2s). Choose the scenario from __ENV.PROFILE, defaulting to smoke. Add a threshold on http_req_failed. Each iteration gets the menu.', """
import http from 'k6/http';

const workloads = {
  // smoke: ..., average: ...
};

export const options = {
  // scenarios and thresholds here
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", [('A scenario was chosen from workloads', "Object.keys(r.options.scenarios || {}).length === 1"), ('It defaults to the smoke shape', "Object.values(r.options.scenarios)[0].executor === 'shared-iterations'"), ('PROFILE is read', "/__ENV\\.PROFILE/.test(src)"), ('An error rate threshold', "Object.keys(r.options.thresholds || {}).includes('http_req_failed')")], """
const workloads = {
  smoke: { executor: 'shared-iterations', vus: 1, iterations: 2 },
  average: { executor: 'constant-vus', vus: 3, duration: '2s' },
};

export const options = {
  scenarios: { menu: workloads[__ENV.PROFILE || 'smoke'] },
  thresholds: { http_req_failed: ['rate<0.01'] },
};""")}
{ladder(
    '<p>Keep tests in git with clear names such as smoke-order.js and load-order.js.</p>',
    '<p>Split journeys, workloads, data and thresholds into modules, and read settings from environment variables.</p>',
    '<p>Run a suite from CI with secrets, baselines and tagged results.</p>',
    '<p>Own the performance strategy of a product: goals, environments, schedules, reviews and training.</p>')}
{grow('One good script.', 'A tidy suite.', 'A performance practice.')}
''', kw=['challenge', 'workloads', '__ENV.PROFILE', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Layout</b>: lib for journeys and workloads, data for test data, tests that combine them.',
    '<b>One file, many loads</b>: choose the workload with -e PROFILE, keep the same SLO thresholds.',
    '<b>Secrets</b>: k6/secrets with --secret-source, values are redacted from logs.',
    '<b>Habits</b>: smoke first, realistic data and pauses, percentiles, baselines, permission before testing.',
    '<b>Careers</b>: QA, SDET, performance engineer, SRE and developers all use these skills.'],
    'You have finished the k6 path. Try the interview questions and the cheatsheet next.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why put API calls in lib/cafe.js?', ['k6 requires it', 'So a change to the API is fixed in one place for every test', 'It runs faster', 'For the cloud'], 1, 'One place.', 'Tests import it.')
K.quiz('e', 'What should run before every big test?', ['A spike test', 'A smoke test', 'Nothing', 'A soak test'], 1, 'Smoke first.', 'Script errors show in seconds.')
K.quiz('e', 'Where should a password live?', ['In the script', 'In a secret source used through k6/secrets', 'In the file name', 'In a tag'], 1, 'Secret source.', 'Values are redacted from logs.')
K.quiz('m', 'Why keep workload apart from the journey?', ['It is faster', 'The same journey can run as smoke, average or stress without copying code', 'k6 needs two files', 'For logging'], 1, 'Reuse.', 'The Grafana guide recommends it.')
K.quiz('m', 'What does SharedArray give you?', ['Faster HTTP', 'Test data loaded once and shared by all VUs, saving memory', 'Shared cookies', 'Thresholds'], 1, 'Load once.', 'Use it for users and products.')
K.quiz('m', 'Why add a profile tag in options.tags?', ['Required', 'Every sample shows which profile made it, so runs can be compared', 'For speed', 'To hide data'], 1, 'Compare runs.', 'Filter by tag in Grafana.')
K.quiz('m', 'Which secret source is only for trying things out?', ['file', 'mock', 'url', 'cloud'], 1, 'Mock.', 'Do not use it in production.')
K.quiz('h', 'A test runs 50 VUs as the same user and looks great. What is wrong?', ['Nothing', 'Caches and sessions make one user much faster than many different users', 'Too few VUs', 'Wrong executor'], 1, 'Unreal data.', 'Use a pool of users.')
K.quiz('h', 'Before load testing a partner API, what must you do?', ['Nothing', 'Get permission and agree a time window with its owners', 'Use more VUs', 'Hide the user agent'], 1, 'Permission.', 'A load test looks like an attack.')
K.quiz('x', 'Interview: how would you organise k6 tests for a team of 20 developers?', ['One big shared script', 'A repository with lib modules for journeys, shared workloads and SLO thresholds, data files with SharedArray, env based config, secrets from a secret source, smoke gates in CI, scheduled larger runs, tagged results and a README', 'Each developer writes their own', 'Only a performance team runs tests'], 1, 'Structure and automation.', 'Make the right way the easy way.')

K.calc('e', '50 test files each copy the same login. The API changes. How many edits without a shared lib?', '50', 'One per file.', ['50 files.', '1 edit each.', eq('50 edits')], check=50)
K.calc('e', 'With a shared lib, how many edits for the same change?', '1', 'One place.', ['lib/cafe.js.', 'Every test imports it.', eq('1 edit')], check=1)
K.calc('m', '3 users in SharedArray. Iteration number 7 picks users[7 % 3]. Which index?', '1', '7 mod 3.', ['7 ÷ 3 = 2 remainder 1.', 'Index 1.', eq('index 1, ravi')], check=1)
K.calc('m', 'The average workload ramps 2s, holds 4s, ramps down 2s. Total seconds, before gracefulStop?', '8', 'Add.', ['2 + 4 + 2.', 'No pauses between stages.', eq('8 s')], check=8)
K.calc('h', 'A users file is 2 MB. 500 VUs each load their own copy. Memory in MB?', '1000', 'Multiply.', ['2 MB.', '× 500.', eq('1000 MB')], check=1000)
K.calc('h', 'With SharedArray the same file is held once. Memory saved in MB compared with 500 copies?', '998', '1000 − 2.', ['500 copies = 1000 MB.', 'One shared copy = 2 MB.', eq('998 MB saved')], check=998)

K.must('Layout', 'lib for journeys and workloads, data for test data, tests that combine them, a README.')
K.must('One file many loads', 'Pick the workload with -e PROFILE and keep the same SLO thresholds for all.')
K.must('Secrets', "import secrets from 'k6/secrets', await secrets.get('name'), run with --secret-source=file=secrets.txt.")
K.must('Habits', 'Smoke first, real data with SharedArray, think time, percentiles, baselines, tagged results.')
K.must('People', 'Agree a window and get permission before any load test. Never test systems you do not own.')

T = K.topic(
    slug='k6-practice', topic='k6-practice', step=(14, 'Becoming a pro', 'k6-p14', 'Find real bottlenecks, organise a test project well, and grow a career in performance engineering.', 'Expert'),
    title='Best practices, project layout and careers', short='Best practices', badge='14.2', minutes=40,
    lead='Grow from one script to a test suite: a modular project layout, workloads chosen at run time, shared data and secrets, the habits that keep results honest, and where these skills take your career.',
    desc='k6 best practices, project structure, modules, workloads, SharedArray, k6/secrets, secret source, environment variables, test data, performance engineer career, SDET, SRE',
    summary='A modular k6 project, best practices for honest results, and careers in performance engineering.',
    keywords=['best practices', 'project layout', 'k6/secrets', 'SharedArray', 'career'],
    recap='<p>Keep each idea in one place, choose the load at run time, keep secrets out of code, and build habits that make results trustworthy.</p>',
    added='2026-12-04')
