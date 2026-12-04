# Metrics, data and auth 6.4: modules, TypeScript and extensions. Facts from the Grafana k6 documentation
# (using-k6/modules: built in, local and remote modules, bundling npm packages; javascript-typescript-compatibility-
# mode: TypeScript on by default since k6 v0.57, esbuild strips types without type checking; extensions/run: automatic
# extension resolution needs k6 v1.2 or newer, works for official and community extensions, not for output extensions
# or scripts from stdin, K6_AUTO_EXTENSION_RESOLUTION=false turns it off, xk6 build --with for custom binaries;
# extensions/explore and the k6 2.0 release notes for k6 x subcommands and xk6 new, lint and test), checked
# December 2026. The local module and TypeScript runs are real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, term, conf, challenge

K = Kit()

LIB = """// lib/cafe.js: helpers shared by every cafe test
import http from 'k6/http';
import { check } from 'k6';

export const BASE = __ENV.BASE_URL || 'http://localhost:3333';
const JSON_H = { 'Content-Type': 'application/json' };

export function login(username, password = 'pass123') {
  const res = http.post(`${BASE}/api/login`, JSON.stringify({ username, password }), { headers: JSON_H, tags: { name: 'login' } });
  check(res, { 'logged in': (r) => r.status === 200 });
  return res.json('token');
}

export function order(token, itemId, qty = 1) {
  const res = http.post(`${BASE}/api/orders`, JSON.stringify({ itemId, qty }),
    { headers: { ...JSON_H, Authorization: `Bearer ${token}` }, tags: { name: 'order' } });
  check(res, { 'order placed': (r) => r.status === 201 });
  return res.json();
}"""

K.lesson('kinds', 'Four places an import can come from', f'''
{talk('As a test suite grows, you stop writing every request in every file. Like a kitchen that keeps ready made sauces in jars, you keep shared helpers in modules and import them. In k6 an import can come from four places: modules built into k6, your own files, modules on the internet, and extensions written in Go. Type any import path into the trace to see which kind it is.')}
{viz('k6mods')}
{table(['Kind', 'Example', 'Notes'], [
    ['Built in', '<code>k6</code>, <code>k6/http</code>, <code>k6/metrics</code>, <code>k6/data</code>, <code>k6/execution</code>, <code>k6/browser</code>, <code>k6/net/grpc</code>, <code>k6/websockets</code>, <code>k6/secrets</code>, <code>k6/crypto</code>, <code>k6/encoding</code>, <code>k6/timers</code>', 'Always available, no install'],
    ['Local file', '<code>./lib/cafe.js</code>', 'Relative to the importing file, read in init'],
    ['Remote', '<code>https://jslib.k6.io/k6-utils/1.4.0/index.js</code>', 'Downloaded at start, pin the version in the URL'],
    ['Extension', '<code>k6/x/faker</code>, <code>k6/x/sql</code>', 'Go code, fetched automatically (k6 v1.2+) or built with xk6']])}
''', kw=['modules', 'import', 'built in modules', 'local modules', 'remote modules', 'jslib', 'extensions'])

K.lesson('local', 'Your own helper modules', f'''
{talk('Put repeated steps such as logging in and ordering into a file of their own, and export them. Every test then imports the same helpers, so when the login changes, you fix one file instead of twenty. The test file becomes short and reads like a story of the user journey.')}
{k6('mod-local', 'A short test that uses lib/cafe.js', """
import { login, order } from './lib/cafe.js';                  ## our own module, path relative to this file
import { sleep } from 'k6';

export const options = { vus: 2, iterations: 4 };

export default function () {
  const token = login('meera');                                ## the helper sends the request and checks it
  const o = order(token, 4, 2);
  console.log(`VU ${__VU} ordered ${o.qty} x ${o.item}`);
  sleep(0.2);
}
""", files={'lib/cafe.js': LIB}, cut='log', expect='Veg Thali', lab=False)}
{steps('Good habits for a test repository', [
    '<code>lib/</code> for helpers such as login, order and checks.',
    '<code>data/</code> for users.json and CSV files.',
    '<code>tests/</code> with one file per journey or test type (smoke.js, load.js, stress.js).',
    '<code>config/</code> for options per environment, chosen with __ENV.',
    'Keep the base URL and credentials in environment variables or secrets, never in lib files.'])}
''', kw=['local modules', 'export function', 'helper library', 'reuse', 'test repository structure'])

K.lesson('remote', 'Remote modules and jslib', f'''
{talk('Grafana publishes ready made helper libraries on jslib.k6.io. k6 downloads them over HTTPS when the test starts. They include k6-utils for random values and helpers, k6-testing for expect() assertions, papaparse for CSV, and k6-summary for custom summaries. Always write the exact version in the URL, so the test does not change by itself when a new version comes out. On machines without internet, download the file once and import it locally.')}
{conf('utils.js (run on your own computer, it downloads the library from jslib.k6.io)', """import http from 'k6/http';
import { randomIntBetween, randomItem, uuidv4 } from 'https://jslib.k6.io/k6-utils/1.4.0/index.js';

export default function () {
  const dish = randomItem([1, 2, 3, 4, 5, 6]);
  const qty = randomIntBetween(1, 3);
  console.log(`order ${uuidv4()}: dish ${dish}, qty ${qty}`);
  http.get(`http://localhost:3333/api/menu/${dish}`);
}""", 'js')}
{table(['jslib library', 'What it gives'], [
    ['k6-utils', 'randomIntBetween, randomItem, randomString, uuidv4, findBetween, normalDistributionStages'],
    ['k6-testing', 'expect() assertions (Scripting 5.1)'],
    ['papaparse', 'CSV parsing in JavaScript (k6/experimental/csv is faster)'],
    ['k6-summary', 'textSummary and jUnit for handleSummary (Results section)'],
    ['aws', 'Signed requests to S3, SQS, Secrets Manager and others']])}
''', kw=['jslib', 'remote modules', 'k6-utils', 'randomIntBetween', 'uuidv4', 'version pinning'])

K.lesson('ts', 'Writing tests in TypeScript', f'''
{talk('Since k6 v0.57, k6 runs TypeScript files directly. Name the file script.ts and run k6 run script.ts. k6 uses esbuild to strip the types before running, which is fast, but it does not check them. So a type mistake will not stop the test. Run tsc --noEmit with @types/k6 in your editor or CI if you want real type checking.')}
{k6('mod-ts', 'A typed test, run directly with k6 run script.ts', """
import http from 'k6/http';
import { check } from 'k6';
import { Options } from 'k6/options';                          ## types from k6, they vanish at run time

interface Dish { id: number; name: string; price: number; veg: boolean; }   ## our own type

export const options: Options = { iterations: 1 };

export default function (): void {
  const res = http.get('http://localhost:3333/api/menu');
  const dishes = res.json() as unknown as Dish[];              ## tell TypeScript the shape of the data
  const cheap: Dish[] = dishes.filter((d) => d.price < 100);
  check(res, { 'status is 200': (r) => r.status === 200 });
  console.log(`cheap dishes: ${cheap.map((d) => `${d.name} (${d.price})`).join(', ')}`);
}
""", name='script.ts', cut='log', expect='Filter Coffee', lab=False)}
{term('Type check in CI (k6 itself does not check types)', '''npm install --save-dev typescript @types/k6
npx tsc --noEmit --target es2020 --moduleResolution node script.ts''')}
''', kw=['TypeScript', 'k6 run script.ts', 'esbuild', 'types', 'k6/options', 'tsc --noEmit'])

K.lesson('npm', 'npm packages and bundling', f'''
{talk('k6 is not Node.js, so it cannot read node_modules or use Node features such as fs or process. Some plain JavaScript npm packages still work if you bundle them first, which means joining the package and your code into one file. Use esbuild, webpack or Rollup, mark the k6 modules as external, and run the bundle with k6. Packages that need Node APIs or the browser DOM will not work, whatever you do.')}
{term('Bundle with esbuild', '''npm install --save-dev esbuild
npx esbuild src/test.js --bundle --format=esm --outfile=dist/test.js --external:k6 --external:"k6/*"
k6 run dist/test.js''')}
{note('Before bundling a package, check whether k6 already has what you need: k6/crypto, k6/encoding, k6/experimental/csv, k6/html, k6/timers and jslib cover most needs without any bundle.', 'tip')}
''', kw=['npm', 'node_modules', 'bundling', 'esbuild', 'webpack', 'external k6', 'Node APIs not supported'])

K.lesson('ext', 'Extensions and xk6', f'''
{talk('When JavaScript is not enough, for example to talk to a SQL database, Kafka or a special protocol, k6 can be extended with Go code. Since k6 v1.2, official and community extensions are fetched automatically the first time a script imports them, which is called automatic extension resolution. For your own extensions, or ones not in the registry, you build a custom k6 binary with the xk6 tool. Since k6 2.0 there are also subcommand extensions, run with k6 x.')}
{conf('faker.js: an extension fetched automatically when k6 sees the import (needs internet)', """import faker from 'k6/x/faker';

export default function () {
  console.log(faker.person.firstName());
}""", 'js')}
{term('Build a custom k6 with xk6 (Go or Docker)', '''# with Go installed
go install go.k6.io/xk6/cmd/xk6@latest
xk6 build --with github.com/grafana/xk6-sql@v0.0.1 --with github.com/grafana/xk6-output-influxdb
./k6 run test.js

# without Go, using Docker (Linux)
docker run --rm -u "$(id -u):$(id -g)" -v "${PWD}:/xk6" grafana/xk6 build --with github.com/grafana/xk6-sql@v0.0.1''')}
{table(['Fact', 'Detail'], [
    ['Automatic resolution needs', 'k6 v1.2 or newer, an official or community extension, a .js, .ts or .tar file (not stdin)'],
    ['Not covered by it', 'Output extensions, private extensions, scripts piped from stdin'],
    ['Turn it off', '<code>K6_AUTO_EXTENSION_RESOLUTION=false</code>'],
    ['Subcommands (k6 2.0)', '<code>k6 x &lt;name&gt;</code>, for example <code>k6 x mcp</code> and <code>k6 x agent</code>'],
    ['Write your own', '<code>xk6 new</code> starts a project, <code>xk6 lint</code> and <code>xk6 test</code> check it (k6 2.0 era xk6)']])}
''', kw=['extensions', 'xk6', 'automatic extension resolution', 'k6/x/faker', 'xk6-sql', 'custom binary', 'k6 x subcommands'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Modules turn a pile of scripts into a maintainable test suite.')}
{ladder(
    '<p>Import from k6 and k6/http.</p>',
    '<p>Write your own helper modules, use pinned jslib modules, run TypeScript files.</p>',
    '<p>Structure a test repository, bundle plain npm packages, type check in CI.</p>',
    '<p>Use and write Go extensions with xk6, publish shared libraries for many teams.</p>')}
{challenge('mod-ch', 'Write a helper function', 'Write a function getDish(id) in the script that fetches /api/menu/id, checks the status is 200 and returns the parsed dish. Use it to fetch dishes 1, 2 and 3 and print their total price (120 + 150 + 220 = 490).', """
import http from 'k6/http';
import { check } from 'k6';

export const options = { iterations: 1 };

// write getDish(id) here

export default function () {
  // use getDish three times and print the total
}
""", [('A getDish function exists', "/function getDish|getDish\\s*=/.test(src)"), ('Three dish requests', "r.reqLog.filter(x => /^\\/api\\/menu\\/[123]$/.test(x.url)).length === 3"), ('Printed 490', "r.logs.some(l => l.includes('490'))"), ('Every check passed', 'r.checks.length > 0 && r.checks.every(c => c.fail === 0)')], """
function getDish(id) {
  const res = http.get(`http://localhost:3333/api/menu/${id}`);
  check(res, { 'dish 200': (r) => r.status === 200 });
  return res.json();
}

export default function () {
  const total = [1, 2, 3].map(getDish).reduce((sum, d) => sum + d.price, 0);
  console.log(`total ${total}`);
}""")}
{grow('Import modules.', 'Write and share helpers.', 'Extend k6 itself.')}
''', kw=['beginner to expert', 'challenge', 'helper function'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Import kinds</b>: built in (k6/...), local (./lib/x.js), remote (https:// with a pinned version), extensions (k6/x/...).',
    '<b>Local modules</b> keep login and order helpers in one place for every test.',
    '<b>TypeScript</b>: k6 run script.ts works directly, types are stripped by esbuild, not checked.',
    '<b>npm</b>: no node_modules in k6, bundle plain packages with esbuild and mark k6 as external.',
    '<b>Extensions</b>: automatic resolution since v1.2 for registry extensions, xk6 build --with for the rest.'],
    'Load modelling 7.1: scenarios, several workloads in one test.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How do you import your own helper file?', ["import { login } from './lib/cafe.js'", "require('cafe')", "import cafe", "include cafe.js"], 0, 'Relative path.', 'Paths are relative to the importing file.')
K.quiz('e', 'Can k6 run a .ts file directly?', ['No', 'Yes, since v0.57 TypeScript runs directly', 'Only in the cloud', 'Only with Node.js'], 1, 'Built in.', 'Types are stripped, not checked.')
K.quiz('e', 'Where is jslib hosted?', ['npmjs.com', 'jslib.k6.io', 'github.io', 'k6.org'], 1, 'k6 domain.', 'Pin the version in the URL.')
K.quiz('m', 'Why pin the version in a remote module URL?', ['It is faster', 'So the test does not change when a new version appears', 'URLs need numbers', 'jslib requires it'], 1, 'Repeatable.', 'Same reason you pin k6.')
K.quiz('m', 'Does k6 check TypeScript types?', ['Yes, fully', 'No, esbuild strips them, use tsc --noEmit to check', 'Only in CI', 'Only for k6 modules'], 1, 'Strip only.', 'Type check separately.')
K.quiz('m', 'Can k6 import packages from node_modules directly?', ['Yes', 'No, bundle plain packages first, and Node APIs never work', 'Only lodash', 'Only in Docker'], 1, 'Not Node.js.', 'esbuild with k6 as external.')
K.quiz('m', 'What does import faker from &#39;k6/x/faker&#39; need in k6 v1.2+?', ['Nothing, if the extension is official or community, it is fetched automatically', 'A Node install', 'A cloud account', 'It never works'], 0, 'Automatic resolution.', 'Needs network on first use.')
K.quiz('h', 'Which tool builds a custom k6 binary with extensions?', ['npm', 'xk6', 'make', 'k6 build'], 1, 'x for extensions.', 'xk6 build --with module@version.')
K.quiz('h', 'Which does automatic extension resolution NOT support?', ['JavaScript extensions', 'Scripts piped from stdin and output extensions', '.ts files', 'Community extensions'], 1, 'Limits.', 'Build those with xk6.')
K.quiz('h', 'How do you turn automatic extension resolution off?', ['--no-ext', 'K6_AUTO_EXTENSION_RESOLUTION=false', 'Delete k6', 'options.ext = false'], 1, 'Environment variable.', 'Then the import fails unless built in.')
K.quiz('x', 'Interview: how would you structure a k6 repository for 10 teams?', ['One huge file', 'Shared lib modules for auth and common steps, data and config folders, one test per journey, pinned versions, TypeScript types and CI type checks', 'Copy scripts per team', 'Only jslib'], 1, 'Shared helpers, clear folders.', 'Review changes to lib like product code.')

K.calc('e', '20 test files each repeat a 15 line login. Moved into one helper, how many login lines remain?', '15', 'One copy.', ['20 copies before.', 'One helper after.', eq('15 lines')], check=15)
K.calc('e', 'How many lines were removed in total (20 copies of 15 lines, one kept)?', '285', '300 minus 15.', ['20 × 15 = 300.', 'Keep 15.', eq('285 lines removed')], check=285)
K.calc('m', 'Dishes 1, 2 and 3 cost 120, 150 and 220. What is the total?', '490', 'Add.', ['120 + 150 = 270.', '+ 220.', eq('490')], check=490)
K.calc('m', 'Dishes under 100 rupees: Filter Coffee 40 and Mango Lassi 70. What is their average price?', '55', 'Sum ÷ 2.', ['40 + 70 = 110.', '÷ 2.', eq('55')], check=55)
K.calc('h', 'k6 v0.57 enabled TypeScript and v1.2 added automatic extension resolution. How many minor versions apart if 0.57 to 1.0 counts as 1 step and 1.0 to 1.2 as 2?', '3', 'Add the steps.', ['0.57 to 1.0: 1.', '1.0 to 1.2: 2.', eq('3 steps')], check=3)
K.calc('h', 'A remote module is 40 KB and downloads once per test start. 30 CI runs a day for 30 days. How many MB? (1 MB = 1000 KB)', '36', 'Multiply.', ['40 × 30 × 30 = 36,000 KB.', '÷ 1000.', eq('36 MB')], check=36)

K.must('Import kinds', 'Built in k6/..., local ./file.js, remote https://... with a pinned version, extensions k6/x/....')
K.must('Local modules', 'export function login() in lib/cafe.js, then import { login } from ./lib/cafe.js.')
K.must('TypeScript', 'k6 run script.ts. esbuild strips types without checking, so run tsc --noEmit with @types/k6 in CI.')
K.must('npm', 'No node_modules or Node APIs. Bundle plain packages with esbuild --external:k6 --external:k6/*.')
K.must('Extensions', 'Automatic resolution since v1.2 for registry extensions. xk6 build --with github.com/... for custom binaries.')

T = K.topic(
    slug='k6-modules', topic='k6-modules', step=(6, 'Metrics, data and auth', 'k6-s6', 'Custom metrics, tags, test data, correlation and modules.', 'Intermediate'),
    title='Modules, TypeScript and extensions', short='Modules and extensions', badge='6.4', minutes=40,
    lead='Organise tests with your own helper modules, use pinned remote modules from jslib, write tests in TypeScript, bundle npm packages, and extend k6 with Go extensions through automatic resolution or xk6.',
    desc='k6 modules, local modules, jslib, k6-utils, TypeScript, k6 run script.ts, esbuild, npm bundling, extensions, xk6, automatic extension resolution, k6 x',
    summary='Local and remote modules, TypeScript, bundling and extensions.',
    keywords=['modules', 'TypeScript', 'jslib', 'xk6', 'extensions'],
    recap='<p>Keep shared steps in your own modules, pin remote modules, run TypeScript directly, and reach for Go extensions when JavaScript is not enough.</p>',
    added='2026-12-03')
