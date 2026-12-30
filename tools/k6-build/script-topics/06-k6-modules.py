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
<h3>Where the ingredients come from</h3>
<p>You want to cook a curry. Some things are always in your kitchen: water, salt, fire. For these you do not have to go anywhere. The spice mixture you mixed yourself last week, it is in a jar on the shelf. Coconut milk you get from the shop round the corner. And for one special leaf you have to ask a friend who grows it in the garden.</p>
<p>Four sources, one dish. When something is missing, it is useful to know which of the four it should have come from. Nobody runs to the shop because there is no water. Nobody looks in the shop for the mixture that they mixed themselves.</p>
<p>In a k6 script the ingredients are fetched at the very top, with import. They can also come from four places. There are the modules that are built in. There are your own files. There are finished collections on the internet. And there are extensions, which were written in a different language and give k6 new abilities.</p>
{viz('k6mods')}
<h3>How to recognise the source</h3>
<p>The animation asks for the text behind &ldquo;from&rdquo; and says what it is. Try the five suggestions one after the other. k6/http is built in. ./lib/cafe.js is your own file. You recognise it by the dot at the beginning, &ldquo;from here&rdquo;. An address with https comes from the internet. k6/x/faker is an extension, the x gives it away. And lodash?</p>
<p>The last one is the interesting one. This is the name of a very popular package from the world of Node.js. In k6 it does not work like this. k6 does not have the large cupboard with a million packages that Node has. Many beginners copy such a line from an article, and then k6 says that it does not know the module. Now you know why, and further down there is a lesson on what you can do about it.</p>
{table(['Kind', 'Example', 'Notes'], [
    ['Built in', '<code>k6</code>, <code>k6/http</code>, <code>k6/metrics</code>, <code>k6/data</code>, <code>k6/execution</code>, <code>k6/browser</code>, <code>k6/net/grpc</code>, <code>k6/websockets</code>, <code>k6/secrets</code>, <code>k6/crypto</code>, <code>k6/encoding</code>, <code>k6/timers</code>', 'Always available, no install'],
    ['Local file', '<code>./lib/cafe.js</code>', 'Relative to the importing file, read in init'],
    ['Remote', '<code>https://jslib.k6.io/k6-utils/1.4.0/index.js</code>', 'Downloaded at start, pin the version in the URL'],
    ['Extension', '<code>k6/x/faker</code>, <code>k6/x/sql</code>', 'Go code, fetched automatically (k6 v1.2+) or built with xk6']])}
<h3>Rule of thumb</h3>
<p>First look at whether it is built in. The list in the table is longer than most people think. Encoding, encrypting, reading secrets, waiting, all of this is already there. Then write it yourself, if it is less than 20 lines. Only then look on the internet. Each foreign ingredient is something that can be missing tomorrow, taste different, or go bad. In a small kitchen with few jars you find everything more quickly.</p>
''', kw=['modules', 'import', 'built in modules', 'local modules', 'remote modules', 'jslib', 'extensions'])

K.lesson('local', 'Your own helper modules', f'''
<h3>The jar with the ready-made sauce</h3>
<p>A restaurant has 30 dishes. In 20 of them there is the same tomato sauce. In the first week each cook makes it anew for each dish. It takes time, and it tastes slightly different each time. Then somebody says, &ldquo;Let us make a large pot in the morning.&rdquo; From now on the recipe for pasta says, &ldquo;Two ladles of tomato sauce.&rdquo; It has become three lines shorter. And when the boss wants less salt, she changes it in one place, and all 20 dishes are right.</p>
<p>With tests it is the same. You have a script for ordering, one for paying, one for the smoke test, one for the soak test. In every one of them there are twelve lines for logging in. One day the login changes, one more field is needed. You change it in four files. In the fifth you forget it. A week later the soak test is running over the weekend and fails at the very first step, and nobody notices until Monday.</p>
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
<h3>A test that you can read aloud</h3>
<p>Look at the function: log in as meera, order dish 4, two of them, print it, wait. Four lines, and you do not have to know anything about headers or JSON to understand it. All of this is in lib/cafe.js. There are two functions there, login and order, with the word export in front of them. Export means, &ldquo;Others may use this.&rdquo; What does not have export remains in the kitchen.</p>
<p>In the other direction the test says import {{ login, order }} from &rsquo;./lib/cafe.js&rsquo;. The path is meant from the point of view of the test file. If the file with the test is in the folder tests and the helper in the folder lib, it is &rsquo;../lib/cafe.js&rsquo;: first one folder up, then into lib. If you get &ldquo;cannot find module&rdquo;, in nine cases out of ten it is this path.</p>
<p>In the output each of the two users ordered twice, 2 x Veg Thali each time.</p>
{steps('Good habits for a test repository', [
    '<code>lib/</code> for helpers such as login, order and checks.',
    '<code>data/</code> for users.json and CSV files.',
    '<code>tests/</code> with one file per journey or test type (smoke.js, load.js, stress.js).',
    '<code>config/</code> for options per environment, chosen with __ENV.',
    'Keep the base URL and credentials in environment variables or secrets, never in lib files.'])}
<h3>What belongs in the jar and what does not</h3>
<p>Everything that is the same in every test belongs in: logging in, ordering, the usual checks. What makes a test this particular test stays in the test itself: how many users, how long, which rules.</p>
<p>Be careful with a well-meant exaggeration. Somebody builds a helper for everything, and in the end the test says <code>runEverything(config)</code>. It is one line long, and nobody knows what it does. A good test tells the story of the visitor. If you have to open three files to find out whether the visitor pays or not, there is too much in the jars.</p>
<p>And one more practical tip about the checks. If they are inside the helper, you can never forget them. login() returns a token, and it has checked for itself that the login worked. Whoever uses it gets this for free.</p>
<h3>A small folder plan</h3>
<p>The steps above suggest four folders. This looks like a lot for two files, and at the beginning it is. Start with a single folder and one helper file. When you have the fifth test, sort them. But write the address of the server and the passwords into none of these files from the very first day. A test that says &rsquo;http://staging.example.com&rsquo; in a helper will hit this server some day when nobody wanted it to.</p>
''', kw=['local modules', 'export function', 'helper library', 'reuse', 'test repository structure'])

K.lesson('remote', 'Remote modules and jslib', f'''
<h3>The library in the next street</h3>
<p>You do not have to own every book. There is a library. You go there, borrow what you need, and it was written by somebody who understands more about it than you do.</p>
<p>Grafana runs such a library for k6. It is on the internet at jslib.k6.io. In it are small helpers that nearly everybody needs at some time: draw a random number between 1 and 3, pick something from a list, create a unique number. You could write all of it yourself, you did so in the chapter on test data. But here it is already tested.</p>
{conf('utils.js (run on your own computer, it downloads the library from jslib.k6.io)', """import http from 'k6/http';
import { randomIntBetween, randomItem, uuidv4 } from 'https://jslib.k6.io/k6-utils/1.4.0/index.js';

export default function () {
  const dish = randomItem([1, 2, 3, 4, 5, 6]);
  const qty = randomIntBetween(1, 3);
  console.log(`order ${uuidv4()}: dish ${dish}, qty ${qty}`);
  http.get(`http://localhost:3333/api/menu/${dish}`);
}""", 'js')}
<h3>How borrowing works</h3>
<p>In the import line there is a complete web address instead of a file. When the test starts, k6 fetches this file, reads it, and from then on it is as if it were lying next to your script. randomItem picks one from the list. randomIntBetween(1, 3) does what your own function did, only without the danger that you forget the &ldquo;+ 1&rdquo;. uuidv4() makes a long string of characters that is so unlikely to occur twice that the whole world uses it for this purpose.</p>
<p>This script is not run on this page, since the page has no way out to that library. On your computer it works.</p>
<h3>Why the number in the address is so important</h3>
<p>In the address it says 1.4.0. This is the edition of the book. If you leave out such a number, you would always get the newest one. This sounds good, until one day the newest one works differently. Your test behaves differently on Tuesday from Monday, and nobody has changed anything. You look for hours. With the number you get exactly the same thing in three years as today.</p>
<p>There is another reason. A file that you fetch from the internet is a program by somebody else that runs on your computer. Only take it from places that you trust. jslib.k6.io belongs to the makers of k6. Some address from a forum post belongs to somebody whom you do not know.</p>
{table(['jslib library', 'What it gives'], [
    ['k6-utils', 'randomIntBetween, randomItem, randomString, uuidv4, findBetween, normalDistributionStages'],
    ['k6-testing', 'expect() assertions (Scripting 5.1)'],
    ['papaparse', 'CSV parsing in JavaScript (k6/experimental/csv is faster)'],
    ['k6-summary', 'textSummary and jUnit for handleSummary (Results section)'],
    ['aws', 'Signed requests to S3, SQS, Secrets Manager and others']])}
<h3>If the computer is not allowed to go outside</h3>
<p>In many companies the server that runs the tests has no connection to the internet. Then the test fails before it has begun, with a message that the file cannot be loaded. The solution is simple: download the file once, put it into your lib folder and import it like your own. As a side effect the test also starts more quickly, and it still works when the library is closed for repairs.</p>
''', kw=['jslib', 'remote modules', 'k6-utils', 'randomIntBetween', 'uuidv4', 'version pinning'])

K.lesson('ts', 'Writing tests in TypeScript', f'''
<h3>Labels on the jars</h3>
<p>In a shared kitchen there are ten jars with white powder. Sugar, salt, flour, baking powder. Whoever filled them knows which is which. The others taste. One day there is salt in the cake. Then somebody sticks labels on them. It does not change anything about the contents. But if you now reach for the salt when you want sugar, you notice it before it is in the dough.</p>
<p>JavaScript is the kitchen without labels. A variable can contain a number, a text or a list, and nobody tells you which. You only notice it when the cake is finished. TypeScript is JavaScript with labels. You write, &ldquo;This is a dish. It has a number, a name, a price, and yes or no for vegetarian.&rdquo; If you then write dish.prise, your editor underlines it in red immediately.</p>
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
<h3>Reading the labels</h3>
<p>At the top is an interface with the name Dish. This is the label: which fields there are and what kind they are. Behind options it says &ldquo;: Options&rdquo;, so your editor knows which options exist at all and warns you if you write &ldquo;duratoin&rdquo;. Behind the function it says &ldquo;: void&rdquo;, &ldquo;returns nothing&rdquo;.</p>
<p>The strangest line is <code>res.json() as unknown as Dish[]</code>. k6 cannot know what the server sends. It could be anything. You are saying here, &ldquo;Trust me, it is a list of dishes.&rdquo; The detour via unknown means, &ldquo;I know that I am claiming something here.&rdquo; The square brackets mean &ldquo;a list of&rdquo;. From then on the editor knows what is in it.</p>
<p>Then it filters for everything under 100 rupees and prints coffee and lassi.</p>
<h3>A label is not a guard</h3>
<p>Now comes something that you have to know. k6 does not read the labels. When it starts the file, it tears them all off and runs what is left. That is quick, and it means that even a script with wrong labels starts without complaint.</p>
<p>The checking is done by somebody else: your editor while you are typing, or a program called tsc.</p>
{term('Type check in CI (k6 itself does not check types)', '''npm install --save-dev typescript @types/k6
npx tsc --noEmit --target es2020 --moduleResolution node script.ts''')}
<p>The word --noEmit says, &ldquo;Only check, do not create anything.&rdquo; Run it on the server before the test, then a script with a wrong label does not even get as far as the start.</p>
<p>And there is a second limit. The label says what you expect. It does not check what comes. If the server sends price as a text tomorrow, &ldquo;120&rdquo; instead of 120, then no label will notice it. For this you still need checks. Labels protect you from yourself. Checks protect you from the server.</p>
<h3>Is it worth it</h3>
<p>For a script of 20 lines, no. For a collection of 40 tests on which five people are working, yes, very much so. If you do not know TypeScript yet, learn k6 first and take the labels later. The two are independent of each other, and you can change over file by file.</p>
''', kw=['TypeScript', 'k6 run script.ts', 'esbuild', 'types', 'k6/options', 'tsc --noEmit'])

K.lesson('npm', 'npm packages and bundling', f'''
<h3>Baby food</h3>
<p>A baby cannot eat a roast with potatoes and carrots, although everything in it is healthy. It does not have any teeth. So everything is put into the blender, and out of it comes a purée. Now it works. But with a bone the blender is of no use either.</p>
<p>In the world of Node.js there are over two million packages, and each of them can use others. They are lying in a folder with thousands of files. k6 cannot chew this. It does not know this folder, and it does not know how to look for something in it. But it can read one single file.</p>
<p>So you put everything into the blender. The blender is called a bundler, for example esbuild. It takes your script, looks at which packages it uses, takes from them only what is needed, and makes one single file out of it.</p>
{term('Bundle with esbuild', '''npm install --save-dev esbuild
npx esbuild src/test.js --bundle --format=esm --outfile=dist/test.js --external:k6 --external:"k6/*"
k6 run dist/test.js''')}
<h3>The one instruction that matters</h3>
<p>Look at the end of the second line: --external:k6 and --external:&ldquo;k6/*&rdquo;. This says to the blender, &ldquo;Do not try to blend k6 itself. You will not find it in the cupboard. Leave these lines as they are.&rdquo; If you forget this, the blender complains that it cannot find the module &ldquo;k6/http&rdquo;. This is the most common error message with this subject.</p>
<p>Then you run the finished file, dist/test.js, and not your original. After every change to the original you have to blend again. This is easily forgotten, and then you wonder why your change has no effect. Most people therefore write both into one command.</p>
<h3>The bones</h3>
<p>What does not work even so? Everything that needs something that k6 does not have. A package that reads files, since there is no fs. A package that opens network connections by itself, since k6 has its own way of doing this. A package that needs a web page, since there is no page. A package that calculates, formats or sorts will usually work.</p>
<p>There is a quick way to find out. Look at the page of the package. If it says &ldquo;works in the browser and in Node, no dependencies&rdquo;, the chances are good. If it says &ldquo;for Node.js&rdquo;, then leave it.</p>
{note('Before bundling a package, check whether k6 already has what you need: k6/crypto, k6/encoding, k6/experimental/csv, k6/html, k6/timers and jslib cover most needs without any bundle.', 'tip')}
<h3>Often there is an easier way</h3>
<p>Before you set up a blender, look at what you need at all. Many people bring in a package with 70,000 lines for one single function, for example to format a date. Copy these five lines into your own helper, or look at whether k6-utils has them. Each package that you do not have cannot break, cannot be outdated, and cannot be taken over by somebody with bad intentions. For load tests one rarely needs npm at all.</p>
''', kw=['npm', 'node_modules', 'bundling', 'esbuild', 'webpack', 'external k6', 'Node APIs not supported'])

K.lesson('ext', 'Extensions and xk6', f'''
<h3>A new tool for the workshop</h3>
<p>A bicycle workshop can do everything about bicycles. One day somebody comes with an electric bicycle. The mechanics are good, but for the motor they need a device that they do not have. No amount of skill replaces it. They buy the device, and from now on they can do it.</p>
<p>With JavaScript in k6 you can do everything that k6 can do. But if you want to talk directly to a database, or to a system by the name of Kafka that passes messages on, then you lack the device. It cannot be built in JavaScript, since JavaScript in k6 has no direct access to the network. It has to be built in Go, the language in which k6 itself is written. Such an additional device is called an extension.</p>
{conf('faker.js: an extension fetched automatically when k6 sees the import (needs internet)', """import faker from 'k6/x/faker';

export default function () {
  console.log(faker.person.firstName());
}""", 'js')}
<h3>How you get one</h3>
<p>In the past this was laborious. You had to build your own k6 with the extension inside. Since version 1.2 it is much simpler. You just write the import, here k6/x/faker, a device that invents names. When the test starts, k6 notices that it does not have it, fetches it, and goes on. The first time it takes a little longer, and after that it is there.</p>
<p>This works for extensions that are on the official list. For one that you have written yourself, or that is on some strange page, it does not. That is intended. An extension is a complete program that is allowed to do everything on your computer. It is good that not everything is fetched by itself just because it is written in an import line.</p>
{term('Build a custom k6 with xk6 (Go or Docker)', '''# with Go installed
go install go.k6.io/xk6/cmd/xk6@latest
xk6 build --with github.com/grafana/xk6-sql@v0.0.1 --with github.com/grafana/xk6-output-influxdb
./k6 run test.js

# without Go, using Docker (Linux)
docker run --rm -u "$(id -u):$(id -g)" -v "${PWD}:/xk6" grafana/xk6 build --with github.com/grafana/xk6-sql@v0.0.1''')}
<p>For these cases there is xk6. It builds a k6 of your own, in which the extension is firmly installed. You name each one with --with. At the end there is a new file, k6, in your folder. Notice the ./ in front of the last call: ./k6 means &ldquo;the one here in the folder&rdquo;, and not the one that you installed at the beginning. If you leave out the dot, you start the old one and wonder why it does not know the extension.</p>
<p>And if you do not have Go on your computer, the last command does the same thing in a box, with Docker.</p>
{table(['Fact', 'Detail'], [
    ['Automatic resolution needs', 'k6 v1.2 or newer, an official or community extension, a .js, .ts or .tar file (not stdin)'],
    ['Not covered by it', 'Output extensions, private extensions, scripts piped from stdin'],
    ['Turn it off', '<code>K6_AUTO_EXTENSION_RESOLUTION=false</code>'],
    ['Subcommands (k6 2.0)', '<code>k6 x &lt;name&gt;</code>, for example <code>k6 x mcp</code> and <code>k6 x agent</code>'],
    ['Write your own', '<code>xk6 new</code> starts a project, <code>xk6 lint</code> and <code>xk6 test</code> check it (k6 2.0 era xk6)']])}
<h3>Do you need this</h3>
<p>Most people never need it. A load test should come in where the users come in, and users do not talk to the database. They talk to the website. If you hit the database directly, you are testing something that never happens in this way, since in between there are the caches, the connection pool and the rules of the application.</p>
<p>There are good reasons all the same. Your service has no website at all but takes its work from Kafka. Or you want to prepare 10,000 orders before the test, and through the website this would take an hour. Or you want to look into the database afterwards to count whether everything has arrived. If none of these three applies to you, you may close this lesson with a clear conscience.</p>
''', kw=['extensions', 'xk6', 'automatic extension resolution', 'k6/x/faker', 'xk6-sql', 'custom binary', 'k6 x subcommands'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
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
<h3>A hint for the exercise</h3>
<p>A helper has three tasks here: fetch, check, hand back. The last one is easily forgotten. If the total is NaN in the end, &ldquo;not a number&rdquo;, then your function did not return anything. For the sum you begin with 0 and add one price after another. Calculate beforehand what has to come out, it is in the task: 490.</p>
{grow('Import modules.', 'Write and share helpers.', 'Extend k6 itself.')}
<h3>A wrong belief</h3>
<p>&ldquo;The more libraries I use, the more professional my test is.&rdquo; With load tests it is the other way round. Every virtual user gets their own copy of everything that is imported. A library of 2 megabytes times 2,000 users is 4 gigabytes. Your computer then has no more air to make load. The best test suites consist of a few short files, use what is built in, and have one or two small helpers. Whoever opens them understands them in five minutes.</p>
''', kw=['beginner to expert', 'challenge', 'helper function'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go into your kitchen and choose a dish that you like. Write down where each ingredient comes from: always there, made by yourself, from the shop, or from somebody special. Then ask yourself for each one what you would do if it were missing tomorrow. For the last two groups the answer is the most uncomfortable, and it is precisely the same with imports.</p>
<p>Then type three lines into the animation that you have seen in this subject so far, for example k6/metrics and k6/execution. And one that you invent yourself. Say each time beforehand which of the sources it is. You will notice that the first two characters are almost always enough.</p>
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
