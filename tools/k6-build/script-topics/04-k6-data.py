# Metrics, data and auth 6.2: test data and parameterisation. Facts from the Grafana k6 documentation
# (javascript-api/k6-data/sharedarray, init-context/open, k6-experimental/csv with parse, Parser and the options
# asObjects and skipFirstLine, k6-experimental/fs, k6-execution for vu.idInTest and scenario.iterationInTest,
# using-k6/environment-variables, using-k6/secret-source and javascript-api/k6-secrets, where secrets print as
# ***SECRET_REDACTED***), checked December 2026. Every run on this page is a real k6 v2.4.0 run.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

USERS = '''[
  { "username": "asha", "password": "pass123" },
  { "username": "ravi", "password": "pass123" },
  { "username": "meera", "password": "pass123" },
  { "username": "john", "password": "pass123" },
  { "username": "fatima", "password": "pass123" }
]'''
CSV = '''username,password,dish
asha,pass123,1
ravi,pass123,3
meera,pass123,5
john,pass123,2'''

K.lesson('why', 'Why one user is not enough', f'''
{talk('Imagine testing a shop where a thousand pretend customers all log in as the same person and order the same dish. The server would cache that one answer and look amazingly fast, while real customers, all different, would be slower. Real traffic has many users, many search words and many products. Parameterisation means feeding your script with varied data from files, so each VU or iteration behaves like a different person.')}
{steps('Where test data comes from', [
    '<b>JSON or text files</b> read with open() in init code.',
    '<b>SharedArray</b> from k6/data, so a big file is kept in memory once for all VUs.',
    '<b>CSV files</b> with k6/experimental/csv, parsed fast in Go.',
    '<b>setup()</b>, for data the system itself must create, such as new accounts.',
    '<b>Environment variables and secrets</b>, for settings and passwords that must not live in the script.'])}
{note('Make sure the test data exists in the system under test before the run, for example the user accounts. A login test with accounts that do not exist measures error pages, not log ins.', 'warn')}
''', kw=['parameterisation', 'test data', 'data driven testing', 'caching', 'unique users'])

K.lesson('shared', 'SharedArray: one copy for every VU', f'''
{talk('Remember that init code runs once per VU. If 1,000 VUs each open a 10 MB file, k6 needs 10 GB of memory. SharedArray solves this. Its function runs only once, the result is stored once, and every VU reads the same copy. It must be created in init code and is read only. The script below gives each VU its own user from a JSON file, using exec.vu.idInTest, which counts VUs from 1.')}
{k6('data-shared', 'Each VU logs in as a different user from users.json', """
import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';

const users = new SharedArray('cafe users', function () {         ## runs once, the result is shared by all VUs
  return JSON.parse(open('./users.json'));                         ## must return an array
});

export const options = { vus: 3, iterations: 6 };

export default function () {
  const u = users[(exec.vu.idInTest - 1) % users.length];          ## VU 1 gets row 0, VU 2 row 1, and so on
  const res = http.post('http://localhost:3333/api/login', JSON.stringify(u), { headers: { 'Content-Type': 'application/json' } });
  check(res, { 'logged in': (r) => r.status === 200 });
  console.log(`VU ${exec.vu.idInTest} logged in as ${res.json('user')}`);
}
""", files={'users.json': USERS}, cut='log', expect='logged in as')}
{viz('k6pick')}
{table(['Need', 'Pick the row with', 'Result'], [
    ['Each VU is one person all test long', '<code>users[(exec.vu.idInTest - 1) % users.length]</code>', 'Stable user per VU, like a real session'],
    ['Every iteration uses a new row', '<code>users[exec.scenario.iterationInTest % users.length]</code>', 'Unique rows until the file runs out, then repeats'],
    ['Any row will do', '<code>users[Math.floor(Math.random() * users.length)]</code>', 'Spread out, but repeats can happen any time'],
    ['Every row exactly once, then stop', 'shared-iterations executor with iterations equal to the number of rows', 'Covered in Load modelling']])}
''', kw=['SharedArray', 'k6/data', 'open()', 'users.json', 'exec.vu.idInTest', 'iterationInTest', 'memory per VU'])

K.lesson('csv', 'CSV files with k6/experimental/csv', f'''
{talk('Testers love CSV files because anyone can edit them in a spreadsheet. The k6/experimental/csv module parses them in fast Go code and returns a SharedArray directly. It reads the file with k6/experimental/fs, and because those functions are asynchronous, the init code uses await at the top level. With asObjects: true each row becomes an object named by the header line.')}
{k6('data-csv', 'Each iteration takes the next row of orders.csv', """
import http from 'k6/http';
import { open } from 'k6/experimental/fs';
import csv from 'k6/experimental/csv';
import exec from 'k6/execution';

const file = await open('orders.csv');                             ## await works in init code
const rows = await csv.parse(file, { asObjects: true });           ## a SharedArray of objects, header row as keys

export const options = { vus: 2, iterations: 4 };

export default function () {
  const row = rows[exec.scenario.iterationInTest % rows.length];   ## a new row for every iteration
  const login = http.post('http://localhost:3333/api/login', JSON.stringify(row), { headers: { 'Content-Type': 'application/json' } });
  const dish = http.get(`http://localhost:3333/api/menu/${row.dish}`);
  console.log(`iteration ${exec.scenario.iterationInTest}: ${login.json('user')} looks at ${dish.json('name')}`);
}
""", files={'orders.csv': CSV}, cut='log', expect='looks at', lab=False)}
{note('Values from CSV are always text. row.dish is the string "3", which works in a URL, but convert with Number(row.dish) before doing maths.', 'tip')}
''', kw=['CSV', 'k6/experimental/csv', 'csv.parse', 'asObjects', 'k6/experimental/fs', 'top level await', 'papaparse'])

K.lesson('unique', 'Random and unique values', f'''
{talk('Some data you do not read from a file, you make on the fly: a random quantity, a unique order note, a search word picked from a list. Plain JavaScript does the job. For values that must never repeat in the whole test, combine the VU number and the iteration number, which together are unique.')}
{k6('data-random', 'Random dish and quantity, unique order note', """
import http from 'k6/http';
import exec from 'k6/execution';

const words = ['dosa', 'wrap', 'thali', 'coffee', 'lassi'];

function randomInt(min, max) {                                     ## a whole number from min to max
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

export const options = { vus: 2, iterations: 4 };

export default function () {
  const word = words[randomInt(0, words.length - 1)];
  const found = http.get(`http://localhost:3333/api/search?q=${word}`).json();
  const note = `vu${exec.vu.idInTest}-it${exec.vu.iterationInInstance}`;   ## unique for every iteration of the test
  console.log(`searched "${word}", found ${found.length}, qty ${randomInt(1, 3)}, note ${note}`);
}
""", cut='log', expect='searched')}
{note('Random data makes two runs differ a little. When you compare runs, use a fixed data file instead, so a change in the numbers comes from the system and not from the dice.', 'tip')}
''', kw=['random data', 'Math.random', 'unique values', 'iterationInInstance', 'search words'])

K.lesson('secrets', 'Environment variables and secrets', f'''
{talk('Passwords and API keys must never be written in a script that goes into Git. You met __ENV for settings. For real secrets, k6 has secret sources. You point k6 at a secret source with --secret-source, and the script reads the value with the k6/secrets module. The big extra benefit: if the secret value is ever printed in a log, k6 replaces it with ***SECRET_REDACTED***, so it does not leak into CI logs.')}
{k6('data-secret', 'Read an API key from a secret source', """
import http from 'k6/http';
import secrets from 'k6/secrets';

export const options = { iterations: 1 };

export default async function () {                                 ## secrets.get is async
  const key = await secrets.get('cafe_api_key');                   ## read from the file given on the command line
  const res = http.get('http://localhost:3333/api/echo', { headers: { 'X-Api-Key': key } });
  console.log(`the key is ${key}`);                                ## k6 hides it in the log
  console.log(`request sent with status ${res.status}`);
}
""", files={'secrets.txt': 'cafe_api_key=sk-cafe-12345'}, args='--secret-source=file=secrets.txt', cut='log', expect='SECRET_REDACTED', lab=False)}
{table(['Source', 'How to run', 'Good for'], [
    ['File', '<code>--secret-source=file=secrets.txt</code> with lines name=value', 'Local runs, file kept out of Git'],
    ['Environment', '<code>--secret-source=env</code>, reads environment variables', 'CI systems that inject secrets as variables'],
    ['Grafana Cloud', 'Secrets stored in Grafana Cloud k6 (since k6 2.0)', 'Cloud runs'],
    ['Plain __ENV', '<code>-e API_KEY=...</code>', 'Settings, not real secrets, because they are not redacted']])}
''', kw=['secrets', 'k6/secrets', 'secret source', 'SECRET_REDACTED', '__ENV', 'API key', 'password safety'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Good test data is often the difference between a realistic test and a flattering one.')}
{ladder(
    '<p>Read a JSON file with open() and loop over users.</p>',
    '<p>Use SharedArray, CSV with asObjects, pick rows per VU or per iteration.</p>',
    '<p>Plan data volume so rows do not repeat, create data in setup, keep secrets in secret sources.</p>',
    '<p>Generate large realistic data sets, split them across load generators, and reset the system between runs.</p>')}
{challenge('data-ch', 'One user per VU', 'Put the five cafe users in a SharedArray (the starter already has the list) and make each VU log in as its own user, chosen with exec.vu.idInTest. Use 5 VUs with 1 iteration each (iterations: 5) and check that every login returns 200.', """
import http from 'k6/http';
import { check } from 'k6';
import { SharedArray } from 'k6/data';
import exec from 'k6/execution';

const LIST = ['asha', 'ravi', 'meera', 'john', 'fatima'];

export const options = { vus: 5, iterations: 5 };

export default function () {
  // build a SharedArray in init code above and pick this VU's user
}
""", [('A SharedArray is used', "src.includes('new SharedArray')"), ('5 log ins', "r.reqLog.filter(x => x.url === '/api/login').length === 5"), ('Every check passed', 'r.checks.length > 0 && r.checks.every(c => c.fail === 0)')], """
const users = new SharedArray('users', () => LIST.map((u) => ({ username: u, password: 'pass123' })));

export default function () {
  const u = users[(exec.vu.idInTest - 1) % users.length];
  const res = http.post('http://localhost:3333/api/login', JSON.stringify(u), { headers: { 'Content-Type': 'application/json' } });
  check(res, { 'logged in': (r) => r.status === 200 });
}""")}
{grow('Load data from a file.', 'Share and pick rows well.', 'Design data for huge, repeatable tests.')}
''', kw=['beginner to expert', 'challenge', 'SharedArray'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: one user and one product let caches flatter the system. Vary users, words and products.',
    '<b>SharedArray</b>: new SharedArray(name, () => array) in init code, one read only copy for all VUs.',
    '<b>CSV</b>: await open() from k6/experimental/fs, then await csv.parse(file, { asObjects: true }).',
    '<b>Pick rows</b>: per VU with exec.vu.idInTest, per iteration with exec.scenario.iterationInTest, or at random.',
    '<b>Secrets</b>: --secret-source=file=... and k6/secrets, values print as ***SECRET_REDACTED***.'],
    'Metrics, data and auth 6.3: correlation, cookies, csrf tokens and log in flows.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why use different users in a load test?', ['k6 needs it', 'One repeated user lets caches make the system look faster than it is', 'It is faster to write', 'Servers reject one user'], 1, 'Realism.', 'Real traffic is varied.')
K.quiz('e', 'Where must open() and SharedArray be used?', ['In the default function', 'In init code', 'In teardown', 'Anywhere'], 1, 'Before the load.', 'VU code cannot read files.')
K.quiz('e', 'Which module gives SharedArray?', ['k6/http', 'k6/data', 'k6/metrics', 'k6/execution'], 1, 'Data.', 'import { SharedArray } from k6/data.')
K.quiz('m', 'Why use SharedArray instead of plain open() for a big file?', ['It is faster to type', 'It keeps one copy in memory for all VUs instead of one per VU', 'It encrypts data', 'It can be changed'], 1, 'Memory.', 'It is read only.')
K.quiz('m', 'exec.vu.idInTest starts at', ['0', '1', '-1', 'random'], 1, 'Like __VU.', 'Subtract 1 for array indexes.')
K.quiz('m', 'Which picks a new row every iteration across the whole test?', ['exec.vu.idInTest', 'exec.scenario.iterationInTest', '__VU', 'Math.PI'], 1, 'Iteration counter.', 'Use % length to wrap around.')
K.quiz('m', 'A CSV value row.qty is', ['a number', 'text', 'a boolean', 'an array'], 1, 'Always text.', 'Convert with Number().')
K.quiz('h', 'What does csv.parse return?', ['A string', 'A SharedArray', 'A promise of nothing', 'A file'], 1, 'Shared and fast.', 'Parsed in Go, not JavaScript.')
K.quiz('h', 'A secret read with k6/secrets is printed with console.log. What appears?', ['The value', '***SECRET_REDACTED***', 'undefined', 'An error'], 1, 'Redacted.', 'Plain __ENV values are not redacted.')
K.quiz('h', '1,000 VUs each open() a 5 MB file. Roughly how much memory for the copies?', ['5 MB', '500 MB', '5 GB', '50 GB'], 2, 'Per VU.', 'SharedArray would keep 5 MB.')
K.quiz('x', 'Interview: how do you make sure each VU logs in with a unique account in a 500 VU test?', ['Hard code one account', 'Prepare at least 500 accounts, load them in a SharedArray and pick by exec.vu.idInTest, or create them in setup', 'Use random names', 'Use one account per test'], 1, 'Enough data, stable mapping.', 'Check rows ≥ VUs.')

K.calc('e', '5 users in the file and 3 VUs. Which row index does VU 3 get with (idInTest − 1) % 5?', '2', 'Subtract 1 then modulo.', ['3 − 1 = 2.', '2 % 5 = 2.', eq('row 2')], check=2)
K.calc('e', '4 rows, iteration number 6. Which row with iterationInTest % 4?', '2', 'Remainder.', ['6 ÷ 4 = 1 remainder 2.', 'Row 2.', eq('row 2')], check=2)
K.calc('m', '200 VUs each open() a 3 MB file. How many MB of copies? And with SharedArray?', '600', 'Multiply.', ['200 × 3 = 600 MB.', 'SharedArray keeps 3 MB.', eq('600 MB vs 3 MB')], check=600)
K.calc('m', 'A test runs 1,200 iterations with a 300 row file, one row per iteration. How many times is each row used?', '4', 'Divide.', ['1200 ÷ 300.', '= 4.', eq('4 times each')], check=4)
K.calc('h', 'You need unique rows for 50 VUs × 40 iterations. How many rows at least?', '2000', 'Multiply.', ['50 × 40.', '= 2000.', eq('2,000 rows')], check=2000)
K.calc('h', 'Random pick from 10 rows, 2 iterations. What is the chance both pick the same row? Give a percent.', '10', 'Second pick matches first.', ['First pick any row.', 'Second matches with 1 in 10.', eq('10%')], check=10)

K.must('SharedArray', "new SharedArray('name', () => JSON.parse(open('./users.json'))) in init code. One read only copy for all VUs.")
K.must('CSV', "const f = await open('data.csv') from k6/experimental/fs, then await csv.parse(f, { asObjects: true }).")
K.must('Pick rows', 'Per VU: (exec.vu.idInTest - 1) % n. Per iteration: exec.scenario.iterationInTest % n. Random: Math.floor(Math.random() * n).')
K.must('Secrets', 'k6 run --secret-source=file=secrets.txt, then await secrets.get(name). Logs show ***SECRET_REDACTED***.')
K.must('Data rules', 'Accounts must exist in the system, CSV values are text, enough rows to avoid unwanted repeats.')

T = K.topic(
    slug='k6-data', topic='k6-data', step=(6, 'Metrics, data and auth', 'k6-s6', 'Custom metrics, tags, test data, correlation and modules.', 'Intermediate'),
    title='Test data: files, CSV, SharedArray and secrets', short='Test data', badge='6.2', minutes=45,
    lead='Feed tests with realistic, varied data: JSON files in a SharedArray, CSV files parsed with k6/experimental/csv, one row per VU or per iteration, random and unique values, and secrets that k6 hides from logs.',
    desc='k6 parameterisation, test data, SharedArray, open(), CSV, k6/experimental/csv, asObjects, exec.vu.idInTest, iterationInTest, random data, k6/secrets, secret source, SECRET_REDACTED',
    summary='Data driven k6 tests with SharedArray, CSV and secrets.',
    keywords=['SharedArray', 'CSV', 'test data', 'secrets', 'parameterisation'],
    recap='<p>Realistic tests need varied data. Load it once into a SharedArray, pick rows per VU or per iteration, and keep secrets in secret sources.</p>',
    added='2026-12-03')
