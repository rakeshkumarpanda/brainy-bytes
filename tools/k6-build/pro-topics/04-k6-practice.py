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
<h3>The kitchen drawer</h3>
<p>When you move into your first flat, you have one drawer. In it are the knife, the spoon, the tape, two batteries and a receipt. You find everything at once, since there are only ten things. After five years there are 200 in it. You are looking for the corkscrew. You find three pairs of scissors.</p>
<p>At some point somebody buys boxes. Cutlery here, tools there, batteries in the small one. It takes an afternoon. From then on you find everything blindly, and, what is more important, everybody else does too. A guest who is looking for a spoon opens one drawer and not seven.</p>
<p>With tests it is the same. The first is one file, and it is wonderful. After a year there are fifty. In each of them the login is written out, copied from the last one. Then the developers change the address of the login. Now somebody has to change fifty files. They manage 47. The other three go wrong at night, and nobody knows why.</p>
<h3>Four questions, four boxes</h3>
<p>If you look at a load test, there are always the same four things in it. What does a visitor do? How many of them come, and how quickly? What is good enough? And with which names and products?</p>
<p>These four change for different reasons and at different times. The address of the login changes when the developers rebuild something. The number of visitors changes when the shop grows. The goal changes when the boss promises something. The names change when somebody clears out the test database. If all four are in the same file, you have to open the same file for each of these reasons, and each time you may break one of the other three.</p>
<p>So put them in four boxes. This is the whole idea.</p>
{viz('k6proj')}
<h3>Putting together a test like a meal</h3>
<p>The animation shows how the parts come together. The first step shows the four boxes. The second takes the visit: log in, look at the menu, ask who I am. Notice what it says there: this part does not know how many users are coming. It only knows how one visits.</p>
<p>The third step takes the crowd. With smoke that is one user with three rounds. Now choose stress. Only this step changes. The visit remains the same, the goal remains the same. And the fourth shows why the goal has a place of its own: every kind of crowd is judged by the same rule. Otherwise at some point somebody would write a softer one for the stress test, and nobody would notice.</p>
<p>It is like at a buffet. There are three main dishes and four side dishes, and that makes twelve different meals. Nobody has cooked twelve. If tomorrow a fifth side dish is added, there are fifteen, with the work of one.</p>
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
<h3>A walk through the folders</h3>
<p>lib is the tool box. In cafe.js is one function for each thing that a visitor can do. If the address of the login changes, you change it here, in one line, and all fifty tests are right again. In workloads.js are the crowds and the goals.</p>
<p>data holds the names. tests holds the actual tests, and they are tiny. Each one says only, &ldquo;Take this visit and this crowd.&rdquo; Look at the names: smoke-order, load-order, stress-order. You understand them without opening them.</p>
<p>And README.md. Nobody likes writing it. In it are three things: how do I start it, where am I allowed to run it, whom do I have to tell beforehand? The third saves you a telephone call from the operations team at eleven at night.</p>
''', kw=['project layout', 'test suite', 'modules', 'reuse'])

K.lesson('run', 'The layout in action', f'''
<h3>A theatre group with one play</h3>
<p>A small theatre group has a single play, and it performs it everywhere. In the school hall for 30 children. In the town theatre for 400 guests. In the open air for 2,000. The play is the same, the text, the costumes. What changes is the stage and the number of chairs. Nobody would write a separate play for each hall.</p>
<p>The test in this lesson is such a play.</p>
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
<h3>Reading the few lines</h3>
<p>At the top the names are fetched, once for everybody, with SharedArray. You know this from the chapter on test data.</p>
<p><code>const profile = __ENV.PROFILE || 'smoke'</code> asks from outside, &ldquo;Which hall today?&rdquo; If nobody says anything, it is the small one. This is on purpose. If somebody starts the file out of curiosity without knowing what it does, one single visitor comes and not two hundred. The harmless setting always has to be the default.</p>
<p><code>scenarios: {{ order: workloads[profile] }}</code> fetches the right number of chairs. <code>thresholds: slo</code> fetches the goals. And tags sticks a label on each measurement, so that afterwards in Grafana you can tell which hall it was.</p>
<p>The actual function only has four lines. Choose a user, log in, look at the menu, ask who I am. It reads like a sentence. Somebody who has never seen k6 can tell you what happens here. This is the best test of whether a script is well written.</p>
<h3>The password does not lie in the drawer</h3>
<p><code>await secrets.get('password')</code> fetches the password from a secret source. It is not in the script and not in the start command, and if it appears in an output by mistake, k6 puts a black bar over it.</p>
<p>You should imagine what happens without it. The password is in the script. The script is in the repository. The repository was once private and then it was opened, or 60 people have access to it, or somebody copied it onto their laptop. Even if you delete the line tomorrow, it is still there in the history. A password that has once been in a repository is no longer a secret. You have to change it.</p>
<h3>The report</h3>
<p>Three rounds with three different names. In each there are three requests, so nine altogether. 9 checks, all right. p(95) is 25.85 milliseconds, 300 were allowed. The middle value is 8.43. Why is there such a gap between the two? Because of the login. Checking a password deliberately takes a while, about 25 milliseconds, and the menu only 8. So in this small number you can recognise the character of the individual addresses, if you know what you are looking at.</p>
{ostabs([
    ('lib/cafe.js', conf('lib/cafe.js', LIB, 'javascript')),
    ('lib/workloads.js', conf('lib/workloads.js', WORK, 'javascript')),
    ('data/users.json', conf('data/users.json', USERS, 'json')),
])}
<h3>The three parts at a glance</h3>
<p>Open the tabs one after another. In cafe.js there is one function per request, and in each one the check is built in. So whoever uses the function gets the check along with it and cannot forget it. In workloads.js the three crowds stand below each other, and underneath them the goals. If you want to add a fourth crowd, for example a sudden rush, you write two lines here, and from this moment on every test can do it. And users.json is only a list.</p>
{ostabs([
    ('Smoke in CI', term('Terminal', """k6 run -e PROFILE=smoke --secret-source=file=secrets.txt tests/order.js""")),
    ('Average at night', term('Terminal', """k6 run -e PROFILE=average -e BASE_URL=https://staging.example.com --secret-source=file=secrets.txt tests/order.js""")),
    ('Stress before release', term('Terminal', """k6 run -e PROFILE=stress --secret-source=file=secrets.txt tests/order.js""")),
])}
<h3>The same file, three purposes</h3>
<p>Look at the three commands. They only differ in one word, and the second in the address as well. In the pipeline, with every change, smoke. At night, average, against the staging environment. Before a release, stress.</p>
<p>This is also a protection. If you had three files, then after half a year the login would have a small correction in the first, and not in the third. Then the stress test would test something different from the smoke test, and nobody would know.</p>
{note('The mock secret source is only for trying things out. In real projects use the file or url source, or the cloud source with Grafana Cloud k6, and keep the secrets file out of git.', 'warn')}
<h3>How such a project grows, month by month</h3>
<p>Nobody builds this layout on the first day. Let us watch how it comes about in a small team, since the order is more instructive than the result.</p>
<p>In January Meera writes one file, test.js, with 40 lines. The address is fixed, the password is in it, 10 users, no rules. It finds out that the menu is slow. Everybody is happy.</p>
<p>In February somebody wants the same thing for the test server. Meera copies the file. Now there are two. When the login changes, she repairs the first and forgets the second. It cost an afternoon to find out. After this she takes the address out and passes it from outside. The two files become one again.</p>
<p>In March the team wants a small test with each change and a large one at night. She does not copy this time. She writes both crowds into one object and chooses with a word. This is the birth of workloads. At the same time somebody asks, &ldquo;Is 280 milliseconds good?&rdquo; They agree on 300 and write it into the same file. This is the birth of the goals.</p>
<p>In April there is a second journey, paying. It also needs the login. Meera notices that she is about to copy it, stops, and makes a function out of it. She puts it into a folder called lib. In May a new colleague, Jonas, wants to write a test for the search. He opens tests/order.js, sees seven lines, understands them, and writes search.js in 20 minutes. This is the moment in which the work pays off.</p>
<p>In June somebody sees the password in the history of the repository. A bad day. It is changed on all the systems, and from then on it comes from a secret source. In July the operations team calls at eleven at night, since nobody told them about the stress test. On the next day there is a README.</p>
<p>Look back at this half year. Every box came about because something hurt. None was built in advance. And none was postponed for a year after it hurt. This is the right speed for tidying up: not before the first pain, and not after the third.</p>
''', kw=['SharedArray', 'k6/secrets', '--secret-source', 'PROFILE', 'modules', 'workloads', 'SLO thresholds'])

K.lesson('rules', 'Best practices that save you later', f'''
<h3>What the experienced ones do differently</h3>
<p>An experienced cook does not cook so well because she knows secret recipes. She has habits. She sharpens the knife before she begins. She puts everything ready. She tastes several times. None of it is difficult, and nearly all beginners leave it out, because it does not look like cooking.</p>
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
<h3>The stories behind the rules</h3>
<p>Each line in this table exists because somebody once had to learn it the hard way. Here are a few.</p>
<p>Goals first. A team tested for two weeks and then presented the result: &ldquo;p(95) is 640 milliseconds.&rdquo; &ldquo;Is this good?&rdquo;, asked the boss. Silence. If you only agree on the goal afterwards, everybody agrees on what was measured.</p>
<p>Smoke first. A test for the weekend, eight hours, was started on Friday evening. On Monday there were 14 million errors. In the second line there was a typing error in the address. One minute with one user would have found it.</p>
<p>Checks. A system became faster and faster during a stress test. People were enthusiastic. From minute six on it had only been sending the page &ldquo;We are currently carrying out maintenance&rdquo;, and that one is very quick.</p>
<p>The generator. A report said that the new version was twice as slow. It was tested from a laptop on which a video conference was running at the same time.</p>
<p>And the last line, the people. A tester started a large test on a Tuesday morning without telling anybody. The operations team saw 20,000 requests per second from an unknown address, thought it was an attack, and shut off the whole office network. For three hours nobody could work. It was a good test. It was only that nobody knew about it.</p>
<p>This last point also has a serious side. A load test against a system that does not belong to you, and for which you have no permission, is an attack in the eyes of the law in many countries, even if you only wanted to try something out. Practise against your own systems, or against pages that expressly invite you to do so.</p>
{versus('Habits that hurt and habits that help', ['Topic', 'Weak habit', 'Strong habit'], [
    ['Data', 'every VU logs in as the same user', 'a pool of test users in SharedArray'],
    ['Results', 'reading only the average', 'p(95), p(99), errors and throughput together'],
    ['Reports', 'one big test the day before launch', 'small tests every day, big tests on a plan'],
    ['Environment', 'testing a tiny QA box and promising production numbers', 'a production like environment, or scaled goals']],
    'Most performance surprises come from habits, not from the tool.')}
<h3>If you only keep three of them</h3>
<p>Ten rules are too many to remember. Take three. First, write down the goal before you begin. Second, one user before a thousand. Third, look at the wrong answers before you look at the quick ones. Whoever does these three is ahead of most of the teams.</p>
{see('playwright', 'pw-locators', 'Browser automation in depth', 'If your k6 browser tests grow, the Playwright subject explains locators and waiting in more depth.')}
''', kw=['best practices', 'SLO', 'think time', 'baseline', 'permission', 'test data'])

K.lesson('career', 'Careers in performance engineering', f'''
<h3>A profession between the chairs</h3>
<p>In a hospital there is somebody who is neither a doctor nor a nurse nor a technician. They look at how patients move through the building. Why do they wait for two hours in front of the X-ray room? Is a device missing, or do all of them come at nine because the letters all say nine? This person needs a bit of everything: they have to understand what the doctors are doing, they have to be able to calculate, and they have to be able to tell somebody that their favourite plan is the problem, without offending them.</p>
<p>Performance engineering is such a profession. It lies between testing, developing and operations. This is why there are few people who do it well, and why they are sought after.</p>
{table(['Role', 'Day to day', 'Where k6 fits'], [
    ['QA or SDET', 'automated tests for features and releases', 'smoke and load gates in CI next to functional tests'],
    ['Performance engineer', 'plans load models, runs tests, finds bottlenecks', 'the main tool, plus Grafana and APM for analysis'],
    ['SRE', 'reliability, SLOs, incidents and capacity', 'capacity tests and checks that SLOs hold before peak days'],
    ['Backend developer', 'builds services and APIs', 'quick tests on a branch before code review']])}
<h3>Four doors into the same room</h3>
<p>You do not have to begin with this title. If you test, add a small load test to your next feature, and you will be the one who found out before the release that the search breaks down with 50 users. If you are a developer, test your own branch before somebody else does. If you work in operations, you will ask before each festival, &ldquo;How much can we take?&rdquo;, and have a number instead of a feeling. And at some point you notice that people are coming to you when something is slow. Then you have the profession, whatever is written on your card.</p>
{steps('A learning plan from here', [
    '<b>Foundations.</b> Test types, percentiles, Little&#39;s Law, open and closed models.',
    '<b>Tool depth.</b> k6 scripting, scenarios, thresholds, outputs and the browser module.',
    '<b>Systems.</b> How web servers, databases, caches, queues and networks behave under load.',
    '<b>Observability.</b> Grafana, Prometheus, traces and logs, and how to read them together.',
    '<b>Automation.</b> CI pipelines, test environments, containers and Kubernetes.',
    '<b>Communication.</b> Turn numbers into a clear story for developers and business owners.'])}
<h3>The sixth step is the hardest</h3>
<p>The first five can be learned from books and pages like this one. The sixth is what makes the difference.</p>
<p>Imagine that you have found out that the shop breaks down with 1,200 visitors, and that 3,000 are expected for the festival. You could write to the boss: &ldquo;At a rate of 1,200 per second the connection pool is saturated, p(99) degrades to 8 seconds.&rdquo; It is completely right. He reads it, nods, and does nothing, since he has not understood that he should do something.</p>
<p>Or you write: &ldquo;On the evening of the festival, around eight, the shop will stop working. We expect 3,000 visitors, and it can take 1,200. The repair takes two days. If we begin by the 14th, we will manage it.&rdquo; It is the same finding. This time he picks up the telephone.</p>
<p>Three sentences: what will happen, how you know this, what is to be done by when. Practise this with each test, even with the small ones. The curves are your proof. They are not your message.</p>
{note('A small public project helps a lot in interviews: a repository with a k6 suite like the one above, a GitHub Actions workflow and a short write up of one bottleneck you found and fixed.', 'tip')}
''', kw=['career', 'performance engineer', 'SDET', 'SRE', 'learning plan', 'portfolio'])

K.lesson('ch', 'Hands on: split workload from journey', f'''
<h3>The last exercise</h3>
<p>In the lab you separate the crowd from the visit, in one single small file.</p>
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
<h3>A hint for the exercise</h3>
<p>Begin with the object workloads and write in two entries, smoke and average, each with its executor. Then in options: scenarios: {{ menu: workloads[__ENV.PROFILE || &rsquo;smoke&rsquo;] }}. The two vertical lines mean &ldquo;or, if there is nothing there&rdquo;. Do not forget the rule for the errors. If the check says that the default is wrong, look at whether you have written &rsquo;smoke&rsquo; in quotation marks.</p>
<p>Once it is green, add a third entry of your own, for example spike. Notice that you do not have to touch any other line. This is the feeling that a good layout gives you.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Keep tests in git with clear names such as smoke-order.js and load-order.js.</p>',
    '<p>Split journeys, workloads, data and thresholds into modules, and read settings from environment variables.</p>',
    '<p>Run a suite from CI with secrets, baselines and tagged results.</p>',
    '<p>Own the performance strategy of a product: goals, environments, schedules, reviews and training.</p>')}
{grow('One good script.', 'A tidy suite.', 'A performance practice.')}
<h3>A wrong belief</h3>
<p>&ldquo;First we need a proper framework, and then we begin to test.&rdquo; There are teams that have been building on their framework for five months. It has layers, factories and a logo. It has not yet sent a single request. In the same time the team next door wrote one ugly file, found the bridge in the database in the second week, and repaired it.</p>
<p>Begin with one file. When you copy something for the third time, make a function out of it. When you have three functions, make a folder. The order in this chapter is not the beginning. It is what remains when somebody has tidied up again and again. A house also gets its boxes after people have moved in and not before.</p>
''', kw=['challenge', 'workloads', '__ENV.PROFILE', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>You have reached the end of the path. Think back to the first chapter, to the small cafe that opened its doors and wanted to know how many guests it could take. By now you can answer this question. You know which questions to ask before you begin. You can write a visitor who pauses, chooses and sometimes gives up. You can send a crowd in the shape that you need. You can read what comes back, and find the place at which it gets stuck.</p>
<p>Now do it once from the beginning to the end, with something that belongs to you: a small page, a practice project, or the Bytes Cafe. One goal in a single sentence. One visit. One minute with one user. Then a staircase. Find the bend, explain it with a calculation, and write three sentences about it that somebody who knows nothing about computers would understand. If you succeed in this, you are no longer somebody who has read about load tests. You are somebody who carries them out.</p>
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
