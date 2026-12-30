# Chapter 9: ES modules and CommonJS, npm and package.json, TypeScript, ESLint and Prettier, environment config, a test project layout.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🏗️', 'Structure and tooling', 'js-structure', 'Classes, modules, packages, TypeScript and the tools that keep a growing codebase and test suite in order.')

NODE_TEST_TIMES = [(r'duration_ms [\d.]+', 'duration_ms 0.5'), (r'\(\d+(\.\d+)?ms\)', '(0.5ms)')]

CODES = {
    'esm': run('''
import formatPrice, { TAX_RATE, addTax, Cart as ShoppingCart } from "./money.mjs";
import * as money from "./money.mjs";       // everything, as one object

console.log(TAX_RATE, addTax(100));
console.log(formatPrice(2695));
const cart = new ShoppingCart();
console.log(cart.add(500).add(250).total);
console.log(Object.keys(money));
''', 'Named and default exports', play=False, extra={'money.mjs': '''
export const TAX_RATE = 0.18;

export function addTax(amount) {
  return Math.round(amount * (1 + TAX_RATE));
}

export class Cart {
  total = 0;
  add(price) { this.total += price; return this; }
}

export default function formatPrice(amount) {
  return `₹${amount.toLocaleString("en-IN")}`;
}
'''}),
    'dynamic': run('''
// Top level await: modules may await without an async function
const lang = process.env.APP_LANG ?? "hi";

// Dynamic import loads a module only when it is needed
const { default: messages } = await import(`./messages/${lang}.mjs`);
console.log(messages.welcome);

// JSON can be imported with an import attribute
import settings from "./settings.json" with { type: "json" };
console.log(settings.retries, settings.baseURL);

console.log(import.meta.filename.split("/").at(-1));
''', 'Dynamic import, JSON modules and import.meta', play=False, extra={
        'messages/hi.mjs': 'export default { welcome: "नमस्ते" };',
        'settings.json': '{ "baseURL": "https://staging.shop.example", "retries": 2 }'}),
    'cjs': run('''
const { slugify } = require("./text.cjs");     // CommonJS: require and module.exports
const path = require("node:path");

console.log(slugify("Add to Cart Button"));
console.log(path.join("tests", "e2e", "login.spec.js"));
console.log(typeof module.exports, typeof __dirname);

// Since Node 22, require() can also load an ES module that has no top level await
const { addTax } = require("./money.mjs");
console.log(addTax(100));
''', 'CommonJS: require and module.exports', play=False, file='main.cjs', extra={
        'text.cjs': '''
function slugify(text) {
  return text.toLowerCase().trim().replace(/[^a-z0-9]+/g, "-");
}
module.exports = { slugify };
''',
        'money.mjs': 'export const addTax = amount => Math.round(amount * 1.18);'}),
    'package-json': show('''
{
  "name": "shop-tests",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "engines": { "node": ">=22" },
  "scripts": {
    "test": "npm run test:unit && npm run test:api",
    "test:unit": "vitest run",
    "test:api": "node --test tests/api/",
    "test:e2e": "playwright test",
    "lint": "eslint .",
    "format": "prettier --write ."
  },
  "dependencies": {
    "ajv": "^8.17.1"
  },
  "devDependencies": {
    "@playwright/test": "~1.56.0",
    "vitest": "^5.0.0",
    "eslint": "10.13.0"
  }
}
''', 'A package.json for a test project', lang='json', note='Reference', result='"type": "module" makes .js files ES modules. Scripts run with npm run test:unit. devDependencies are tools only needed to build and test.'),
    'npm-cmds': show('''
npm init -y                      # create package.json
npm install ajv                  # add a dependency (writes package.json and package-lock.json)
npm install -D @playwright/test  # add a dev dependency
npm ci                           # clean install exactly what the lock file says (use this in CI)
npm run test:unit                # run a script from package.json
npm test -- --reporter=verbose   # pass extra options to the script after --
npx playwright test --headed     # run a tool from node_modules/.bin
npm outdated                     # what has newer versions
npm audit                        # known security problems in dependencies
''', 'The npm commands you use every week', lang='bash', note='Reference'),
    'semver': run('''
import semver from "semver";            // a package from node_modules

const checks = [
  ["^1.56.0", "1.58.2"], ["^1.56.0", "2.0.0"],
  ["~1.56.0", "1.56.9"], ["~1.56.0", "1.57.0"],
  ["1.56.1", "1.56.2"], ["^0.4.2", "0.5.0"],
];
for (const [range, version] of checks) {
  console.log(range.padEnd(8), version.padEnd(7), semver.satisfies(version, range) ? "allowed" : "not allowed");
}
console.log(semver.maxSatisfying(["1.55.0", "1.56.4", "1.60.1", "2.1.0"], "^1.56.0"));
''', 'What ^ and ~ allow', play=False),
    'ts-run': run('''
type Status = "passed" | "failed" | "skipped";

interface TestResult {
  name: string;
  status: Status;
  durationMs: number;
  retries?: number;              // optional
}

function slowest<T extends { durationMs: number }>(items: T[], count = 1): T[] {
  return items.toSorted((a, b) => b.durationMs - a.durationMs).slice(0, count);
}

const results: TestResult[] = [
  { name: "login", status: "passed", durationMs: 840 },
  { name: "checkout", status: "failed", durationMs: 2310, retries: 2 },
  { name: "search", status: "passed", durationMs: 120 },
];

const failed = results.filter(r => r.status === "failed").map(r => r.name);
console.log(failed, slowest(results)[0].name);
''', 'TypeScript runs directly in Node.js', file='report.ts', play=False),
    'tsc': test({
        'package.json': pkg('typed', 'module', {'typecheck': 'tsc'}),
        'tsconfig.json': '''
{
  "compilerOptions": {
    "target": "es2024",
    "module": "nodenext",
    "strict": true,
    "noEmit": true,
    "erasableSyntaxOnly": true
  },
  "include": ["src"]
}
''',
        'src/order.ts': '''
interface Order {
  id: number;
  total: number;
  coupon?: string;
}

export function discount(order: Order): number {
  return order.coupon.length > 0 ? order.total * 0.9 : order.total;
}

discount({ id: 7, total: "499" });
''',
    }, 'npx tsc', 'The type checker finds bugs before any test runs', show=['tsconfig.json', 'src/order.ts'], expect='fail', badge='🔎 Type check, finds 2 errors'),
    'eslint': test({
        'package.json': pkg('linted', 'module', {'lint': 'eslint .'}),
        'eslint.config.js': '''
import js from "@eslint/js";
import globals from "globals";

export default [
  js.configs.recommended,
  {
    languageOptions: { globals: { ...globals.node } },
    rules: {
      eqeqeq: "error",
      "no-unused-vars": "error",
      "require-await": "error",
    },
  },
];
''',
        'tests/cart.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";

test("cart total", async () => {
  const items = [{ price: 100 }, { price: "50" }];
  const unused = 3;
  let total = 0;
  for (const i of items) total += Number(i.price);
  assert.ok(total == 150);
  assert.equal(totl, 150);
});
''',
    }, 'npx eslint .', 'ESLint reads the code and reports problems', expect='fail', badge='🔎 Lint, finds problems'),
    'prettier': test({
        'package.json': pkg('pretty', 'module'),
        'messy.js': '''
const user={name:"Asha",roles:[ 'admin','qa' ],active:true}
function greet( u ){return `Hello, ${u.name}`}
''',
    }, 'npx prettier messy.js', 'Prettier rewrites the layout, never the meaning', badge='✨ Formatter runs'),
    'env': run('''
// Values come from .env, which Node.js loads with --env-file
const config = {
  env: process.env.TEST_ENV,
  baseURL: process.env.BASE_URL,
  user: process.env.TEST_USER,
  headless: process.env.HEADLESS !== "false",
  workers: Number(process.env.WORKERS ?? 2),
};
console.log(config);
console.log("password loaded:", Boolean(process.env.TEST_PASSWORD), "| length:", process.env.TEST_PASSWORD.length);
''', 'Configuration from environment variables', play=False, flags=['--env-file=.env'], extra={'.env': '''
# Never commit real secrets. Keep .env in .gitignore and use CI secrets instead.
TEST_ENV=staging
BASE_URL=https://staging.shop.example
TEST_USER=qa.bot@shop.example
TEST_PASSWORD=not-a-real-password
HEADLESS=true
'''}),
    'project': test({
        'package.json': pkg('shop-tests', 'module', {'test:unit': 'node --test --test-reporter=spec tests/unit/', 'test:api': 'node --test --test-reporter=spec tests/api/'}),
        'src/price.js': '''
export function addTax(amount, rate = 0.18) {
  return Math.round(amount * (1 + rate) * 100) / 100;
}
''',
        'src/api.js': '''
export function buildQuery(params) {
  return new URLSearchParams(Object.entries(params).filter(([, v]) => v != null)).toString();
}
''',
        'tests/unit/price.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";
import { addTax } from "../../src/price.js";

test("adds 18% by default", () => assert.equal(addTax(100), 118));
test("rounds to paise", () => assert.equal(addTax(9.99), 11.79));
''',
        'tests/api/query.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";
import { buildQuery } from "../../src/api.js";

test("drops empty filters", () => {
  assert.equal(buildQuery({ q: "pen", page: 2, sort: null }), "q=pen&page=2");
});
''',
    }, 'npm run -s test:unit && npm run -s test:api', 'Separate scripts for each kind of test', replace=NODE_TEST_TIMES),
}

DG = {
    'resolve': {'t': 'How Node.js finds import "zod"', 'w': 940, 'h': 250, 'n': [['imp', 20, 95, 140, 56, 'import "zod"', {'c': 5, 'sh': 'doc'}], ['kind', 200, 95, 150, 56, 'what kind of name', {'c': 3, 'sh': 'diamond'}], ['core', 200, 10, 150, 46, 'node:fs, node:path', {'c': 1, 'sub': 'built in, done'}], ['rel', 200, 190, 150, 46, './cart.js', {'c': 1, 'sub': 'a path, read that file'}], ['nm', 400, 95, 160, 56, 'node_modules/zod', {'c': 0, 'sub': 'this folder, then parents', 'i': 'Node.js looks in ./node_modules, then ../node_modules, and so on up to the root of the disk.'}], ['pkg', 600, 95, 150, 56, 'package.json', {'c': 2, 'sub': '"exports" field', 'i': 'The exports map lists which files outsiders may import, with different files for import and require.'}], ['file', 790, 95, 130, 56, 'index.js', {'c': 4, 'sub': 'loaded once'}]], 'e': [['imp', 'kind'], ['kind', 'core', {'t': 'node:'}], ['kind', 'rel', {'t': './ or ../'}], ['kind', 'nm', {'t': 'bare name'}], ['nm', 'pkg'], ['pkg', 'file', {'t': 'import condition'}]], 'st': [[['imp', 'kind', 'imp>kind'], 'Node.js first looks at the shape of the name.'], [['core', 'kind>core'], 'A name starting with node: is a built in module. Nothing is read from disk.'], [['rel', 'kind>rel'], 'A name starting with ./ or ../ is a file path, relative to the importing file.'], [['nm', 'kind>nm'], 'A bare name such as zod is a package. Node.js looks in node_modules, then in each parent folder.'], [['pkg', 'nm>pkg'], 'Inside the package, the "exports" field of package.json says which file to use for import and which for require.'], [['file', 'pkg>file'], 'That file is loaded and cached. Every later import of "zod" gets the same module.']]},
}

PARTS = [
    part('esm', '📦', 'ES modules: import and export', '''
<h3>The toolbox with labelled drawers</h3>
<p>In a workshop in Hoorn there is one large crate. Screws, saws, sandpaper, three pencils and a sandwich from last Tuesday all lie in it. Whoever needs a screw empties the crate onto the floor. Next door hangs a cabinet with drawers. On each drawer is written what is in it. You open one, take out what you need, and nobody has to know what the others contain.</p>
<p>A program in a single file is the crate. Modules are the drawers. Every file is a drawer with an inside that nobody can see. With <code>export</code> you put a label on the front: this can be taken out. With <code>import</code> another file says: I need exactly this.</p>
[[esm]]
<p>The file <code>money.mjs</code> offers four things. Three have a name: <code>TAX_RATE</code>, <code>addTax</code> and <code>Cart</code>. The fourth one is the main thing, marked with <code>default</code>. The main thing you may call what you like when you import it. The named ones stand in curly brackets and keep their name, unless you rename them with <code>as</code>, as happened here with the cart. With <code>* as money</code> you take out the whole drawer.</p>
<p>In the output you see the tax, a price with the rupee sign, the total 750, and finally the list of the four labels.</p>
<div class="tw"><table class="jt"><tr><th>Syntax</th><th>Meaning</th></tr>
<tr><td><code>export const x</code>, <code>export function f</code></td><td>named export, imported with the same name in braces</td></tr>
<tr><td><code>export default ...</code></td><td>one main value per file, imported with any name</td></tr>
<tr><td><code>import { a as b }</code></td><td>rename while importing</td></tr>
<tr><td><code>import * as ns</code></td><td>every export as one object</td></tr>
<tr><td><code>await import("./x.js")</code></td><td>load later, only when needed</td></tr>
</table></div>
<p>How large should such a drawer be? There is no number for this, but there is a test. Say in one sentence what is in the file, without using the word &ldquo;and&rdquo;. &ldquo;Everything about money.&rdquo; Good. &ldquo;Money and the menu and a bit of login.&rdquo; That is three drawers. And if a file is called <code>utils</code>, look inside now and then. That is the drawer in every kitchen that holds rubber bands, batteries and a key nobody recognises.</p>
<p>How large should such a drawer be? There is no number for this, but there is a test. Say in one sentence what is in the file, without using the word &ldquo;and&rdquo;. &ldquo;Everything about money.&rdquo; Good. &ldquo;Money and the menu and a bit of login.&rdquo; That is three drawers. And if a file is called <code>utils</code>, look inside now and then. That is the drawer in every kitchen that holds rubber bands, batteries and a key nobody recognises.</p>
<p class="key">A module is a file with its own inside. export says what others may use, import says what this file needs, and everything else stays hidden.</p>
<h3>Opened once, and only when needed</h3>
<p>A module runs only once, no matter how many files import it. If ten files need the price list, it is read once and all ten look at the same one.</p>
[[dynamic]]
<p>Usually all imports are fetched at the start. With <code>await import(...)</code> you fetch one in the middle of the program. Here the language decides which file is needed. Nobody carries the texts of forty languages around if only one is read. In the browser this saves real time, because every file has to travel through the network.</p>
<p>The word <code>await</code> stands at the outermost level here, without a function around it. That is allowed in modules. The second part reads a JSON file directly, and <code>import.meta</code> knows the name of the present file.</p>
<div class="tip">Many teams avoid default exports: named exports keep the same name in every file, which makes search and automatic refactoring reliable.</div>
''', qa=True, qa_why='Every test file imports a runner, page objects and helpers. Playwright, Vitest and WebdriverIO projects are ES modules by default.',
        kw=['module', 'ES modules', 'ESM', 'import', 'export', 'default export', 'named export', 'dynamic import', 'top level await', 'import attributes', 'JSON modules', 'import.meta']),
    part('cjs', '🧱', 'CommonJS and how the two mix', '''
<h3>Two kinds of plugs</h3>
<p>You travel abroad, and the plug of your hairdryer does not fit. The electricity is the same, the socket is different. An adapter helps, and you have to know which country you are in.</p>
<p>Before there were ES modules, Node.js had invented a way of its own, CommonJS. There you write <code>require</code> instead of <code>import</code> and <code>module.exports</code> instead of <code>export</code>. Millions of files are written like this, and they will not disappear for a long time. So you should be able to read both.</p>
[[cjs]]
<p><code>require</code> is an ordinary function. It opens the file, runs it and gives back what lies in <code>module.exports</code>. In the last two lines something happens that did not work for many years: an old file fetches a new one. This is possible as long as the new one does not use <code>await</code> at the outermost level.</p>
<div class="tw"><table class="jt"><tr><th></th><th>ES modules</th><th>CommonJS</th></tr>
<tr><td>Load</td><td><code>import</code>, loaded before the code runs</td><td><code>require()</code>, a normal function call</td></tr>
<tr><td>Share</td><td><code>export</code></td><td><code>module.exports</code></td></tr>
<tr><td>Chosen by</td><td><code>.mjs</code>, or <code>.js</code> with <code>"type": "module"</code></td><td><code>.cjs</code>, or <code>.js</code> without it</td></tr>
<tr><td>Top level await</td><td>yes</td><td>no</td></tr>
<tr><td>Where you see it</td><td>Playwright, Vitest, browsers, new code</td><td>older Node.js code, Jest by default, Mocha</td></tr>
</table></div>
<p class="key">CommonJS uses require and module.exports, ES modules use import and export. The file ending or the &ldquo;type&rdquo; field in package.json decides which rules apply.</p>
<h3>Which country am I in</h3>
<p>Node.js decides by three things. The ending <code>.mjs</code> always means new. The ending <code>.cjs</code> always means old. With <code>.js</code> it looks into the nearest <code>package.json</code>. If it says <code>"type": "module"</code>, the file is new, otherwise old.</p>
<div class="warn">The error <code>Cannot use import statement outside a module</code> means a file with <code>import</code> is being treated as CommonJS. Add <code>"type": "module"</code> to package.json or rename the file to <code>.mjs</code>.</div>
<p>The message in the box is probably the most searched sentence in the entire Node.js world. Now you know what it means. Somebody has put a new plug into an old socket. And if you read &ldquo;require is not defined&rdquo;, it is the other way round.</p>
''', qa=['Jest', 'Mocha', 'Selenium'], qa_why='Jest, Mocha and many Selenium projects are CommonJS, and mixing the two styles causes the most common set up errors.',
        kw=['CommonJS', 'require', 'module.exports', '.cjs', '.mjs', 'type module', 'Cannot use import statement outside a module', '__dirname', 'require esm']),
    part('npm', '📥', 'npm and package.json', '''
<h3>The shopping list and the receipt</h3>
<p>You bake for a school party together with two other families. On the list stands &ldquo;flour, about a kilo&rdquo;. One buys a kilo of wheat flour, the other one rye flour, the third one a mixture. All three have kept to the list, and the three cakes taste different. Next time you put the receipt next to it, with the exact brand and the exact size.</p>
<p>npm is the shop for ready-made JavaScript. A package is something that somebody else has written and that you may use. Your list is called <code>package.json</code>. The receipt is called <code>package-lock.json</code>.</p>
[[package-json]]
<p>At the top are the name and the type. Then <code>engines</code> says which Node.js is needed. <code>scripts</code> are short names for long commands, so that nobody has to remember them. <code>dependencies</code> are the packages the program needs in order to run. <code>devDependencies</code> are the tools for building and testing, which the finished product does not need. You take the baking tin home with you, only the cake goes to the party.</p>
<div class="viz" data-viz="flow" data-k="resolve"></div>
<p>The animation shows what happens at <code>import ... from "zod"</code>. First the question is what kind of name it is. If it begins with <code>node:</code>, it is built in. If it begins with a dot, it is a file next door. Otherwise Node.js looks into the folder <code>node_modules</code>, first here, then one floor up, then another one up, until it finds it or stands in front of the house door.</p>
<p>The folder <code>node_modules</code> can become astonishingly large, because each package brings its own packages along. You never send it to anybody and never put it under version control. It can be rebuilt at any time from the list and the receipt, just as you do not send your friend the whole supermarket when you want to pass on a recipe. If something behaves strangely, you delete the folder and run <code>npm ci</code>. Surprisingly often that is the end of the matter.</p>
<p>The folder <code>node_modules</code> can become astonishingly large, because each package brings its own packages along. You never send it to anybody and never put it under version control. It can be rebuilt at any time from the list and the receipt, just as you do not send your friend the whole supermarket when you want to pass on a recipe. If something behaves strangely, you delete the folder and run <code>npm ci</code>. Surprisingly often that is the end of the matter.</p>
<p class="key">package.json says which packages you want, the lock file says exactly which versions you got, and npm ci installs precisely those.</p>
<h3>What the numbers mean</h3>
<p>A version consists of three numbers, such as 1.56.0. The last one goes up when an error is repaired. The middle one goes up when something new is added that does not disturb the old. The first one goes up when something existing has changed and your program may break. This agreement is called semantic versioning.</p>
[[semver]]
<p><code>^1.56.0</code> means: everything from here on, as long as the first number remains 1. So 1.58.2 is allowed and 2.0.0 is not. <code>~1.56.0</code> is more careful and allows only repairs. Without a sign only exactly this version is allowed. Below 1.0.0 the caret is stricter too, because in this early phase anything can still change.</p>
<p>It is an agreement between people, though, and no law of nature. Sometimes a small version breaks something after all. That is what the receipt is for.</p>
[[npm-cmds]]
<p>The two that people like to confuse are <code>npm install</code> and <code>npm ci</code>. The first looks at the list and may bring something newer. The second looks at the receipt and brings exactly that.</p>
<div class="qa-box">Use <code>npm ci</code> in pipelines, not <code>npm install</code>. It fails if package.json and the lock file disagree, and it never changes the lock file. Pin browser automation tools such as Playwright exactly or with <code>~</code>, because a new version also brings new browser builds.</div>
<p>Before you add a package, ask yourself whether you really need it. Each one brings friends along, and you are letting all of them into your house. For three lines of code nobody needs a stranger.</p>
''', qa=True, qa_why='Installing, pinning and updating test tools, and running them through npm scripts, is part of every automation project.',
        kw=['npm', 'package.json', 'package-lock.json', 'node_modules', 'dependencies', 'devDependencies', 'scripts', 'npm ci', 'npx', 'semver', 'caret', 'tilde', 'npm audit']),
    part('typescript', '🔷', 'TypeScript', '''
<h3>The form that will not accept a wrong entry</h3>
<p>Two offices accept applications. In one you write on a blank sheet, and three weeks later you get a letter: the date of birth is missing. In the other there is a form with fields. If you leave out the date of birth or write &ldquo;yes&rdquo; in it, the clerk says so at once, while you are still standing there.</p>
<p>JavaScript is the blank sheet. TypeScript is the form. You describe once what a thing looks like, and from then on a checker watches while you type.</p>
[[ts-run]]
<p><code>Status</code> may be only one of three words. <code>TestResult</code> describes a record: a name, a status, a duration, and perhaps a number of retries. The question mark means that this field may be missing. The function <code>slowest</code> accepts any kind of list, as long as each entry has a <code>durationMs</code>. Such a placeholder <code>T</code> is called a generic.</p>
<p>Then comes ordinary JavaScript. That is the pleasant thing. TypeScript adds only the descriptions, and when the program runs they are removed.</p>
[[tsc]]
<p>Here you see the clerk at work. Two mistakes are reported without the program having run at all. In line 8 the coupon is used although it may be missing. In line 11 somebody passes the total as a text, <code>"499"</code>, although a number is required. In JavaScript the first mistake would have come to light only when a customer without a coupon ordered something.</p>
<p>You do not have to describe everything. TypeScript works out most of it by itself. If you write <code>const total = 5</code>, it knows that this is a number. It makes sense to add types at the borders: what goes into a function, what comes out, what a server delivers. In between the checker follows the trail on its own. Many people are afraid that they will have to write twice as much. In practice it is a few lines at the places where misunderstandings arise anyway.</p>
<p>You do not have to describe everything. TypeScript works out most of it by itself. If you write <code>const total = 5</code>, it knows that this is a number. It makes sense to add types at the borders: what goes into a function, what comes out, what a server delivers. In between the checker follows the trail on its own. Many people are afraid that they will have to write twice as much. In practice it is a few lines at the places where misunderstandings arise anyway.</p>
<p class="key">TypeScript describes the shape of your data and finds wrong names, missing fields and wrong types before anything runs. Node.js only removes the types, tsc checks them.</p>
<div class="tw"><table class="jt"><tr><th>Syntax</th><th>Meaning</th></tr>
<tr><td><code>let n: number</code></td><td>a type annotation</td></tr>
<tr><td><code>interface User { name: string; age?: number }</code></td><td>the shape of an object, <code>?</code> marks optional</td></tr>
<tr><td><code>type Status = "passed" | "failed"</code></td><td>a union: one of these values</td></tr>
<tr><td><code>function first&lt;T&gt;(list: T[]): T</code></td><td>a generic: works for any type T</td></tr>
<tr><td><code>value as string</code></td><td>tell the checker you know better (use rarely)</td></tr>
</table></div>
<p>One point is often misunderstood. Node.js runs TypeScript files directly by now, but it does not check them. It tears off the form and works with what is underneath. The checking is done by <code>tsc</code>, and you have to call it as a step of its own.</p>
<div class="modern">The <code>erasableSyntaxOnly</code> option (TypeScript 5.8) keeps you to type syntax that Node.js can simply remove, which is what makes running .ts files without a build step work.</div>
<div class="tip">This is a first look. The TypeScript module, chapters {{n:ts-basics}} to {{n:ts-testing}}, goes much further: narrowing and generics, mapped and conditional types, classes and decorators in real projects, and test automation written in TypeScript.</div>
''', qa=['Playwright', 'Cypress', 'WebdriverIO'], qa_why='Playwright and most modern frameworks generate TypeScript projects, and typed page objects catch broken locators and data at edit time.',
        kw=['TypeScript', 'types', 'interface', 'type alias', 'union', 'generics', 'tsc', 'tsconfig', 'type stripping', 'strict', 'erasableSyntaxOnly', 'optional property']),
    part('lint', '🧹', 'ESLint and Prettier', '''
<h3>The second pair of eyes</h3>
<p>A baker reads his notice aloud before he hangs it on the door: &ldquo;Tommorow closed.&rdquo; He has read it four times and has not noticed anything. His daughter looks at it once and says: &ldquo;One m too many, and one r too few.&rdquo; People do not see their own mistakes well, because they read what they meant.</p>
<p>ESLint is this second pair of eyes for code. It reads your files without running them and reports what looks suspicious.</p>
[[eslint]]
<p>There are four findings in ten lines. A function is marked <code>async</code> and never waits for anything. A variable is created and never used. Two equals signs stand where three were meant. And <code>totl</code> does not exist, somebody forgot an a. The last one would have been noticed when the test ran. The other three would not. They would have stayed there and confused the next reader.</p>
<p>Every finding names line, column and the name of the rule. If a rule does not suit your team, you switch it off in the configuration. But do this after a conversation and not out of annoyance at half past five in the evening.</p>
<p class="key">ESLint reads the code and reports likely mistakes. Prettier puts the layout in order. Neither of them runs the program.</p>
<h3>Nobody argues about spaces any more</h3>
[[prettier]]
<p>Prettier is no critic, it is a tidy flatmate. It puts everything where it belongs. Whether you write <code>{name:"Asha"}</code> or <code>{ name: "Asha" }</code> does not matter to the computer. In teams, however, people can talk about it for hours. Prettier ends the discussion by leaving nobody a choice.</p>
<p>Most people set their editor so that it tidies up on saving. After a week you no longer think about it.</p>
<div class="qa-box">Lint test code too. Plugins such as <code>eslint-plugin-playwright</code>, <code>eslint-plugin-jest</code> and <code>eslint-plugin-cypress</code> catch a missing <code>await</code> before an action, a forgotten <code>test.only</code> and conditionals inside tests. With TypeScript, the <code>@typescript-eslint/no-floating-promises</code> rule finds the missing <code>await</code> that causes most flaky Playwright tests.</div>
''', qa=['Playwright', 'Jest', 'Cypress'], qa_why='A missing await or a forgotten test.only is caught by the linter before it reaches CI.',
        kw=['ESLint', 'lint', 'eslint.config.js', 'flat config', 'rules', 'Prettier', 'format', 'no-unused-vars', 'eqeqeq', 'no-floating-promises', 'eslint-plugin-playwright']),
    part('env', '🔐', 'Environment variables and config', '''
<h3>The same van, a different key</h3>
<p>A courier drives the same van every day. The route is on a slip of paper that lies on the passenger seat in the morning. Nobody would paint the address of today&rsquo;s customer on the van. And nobody would tape the key of the garage to the outside of the door.</p>
<p>A program has things of this kind too. The address of the server is one thing on your laptop and another on the test machine. The password must never stand in the code, because the code is read by many people. Such values come from outside, from environment variables. In Node.js they are in <code>process.env</code>.</p>
[[env]]
<p>The file <code>.env</code> is the slip on the passenger seat. Node.js reads it when it starts. The program collects everything in one place in an object <code>config</code>, and from then on nobody else needs to look at the slip. This is a good habit. If a value is missing, you notice it at the start and not in the middle of the third test.</p>
<p>Note that the password itself is never printed. The program only says that there is one and that it has 19 characters. That is enough to find an error, and nothing ends up in a log file that does not belong there.</p>
<div class="warn">Everything in <code>process.env</code> is a string. <code>"false"</code> is truthy, so compare with <code>=== "true"</code> or <code>!== "false"</code>, and turn numbers into numbers. Never commit passwords or tokens: add <code>.env</code> to <code>.gitignore</code> and use your CI tool's secret store.</div>
<p class="key">Whatever changes between machines comes from environment variables, read once into one config object. Secrets never stand in the code.</p>
<p>The number of workers shows once more why you should convert at once. <code>process.env.WORKERS</code> would be the text &ldquo;4&rdquo;, and &ldquo;4&rdquo; plus 1 is &ldquo;41&rdquo;. Whoever wants to start five helpers suddenly has forty-one of them.</p>
''', qa=True, qa_why='Choosing the target environment, test users and secrets through variables is how one suite runs against every environment.',
        kw=['environment variables', 'process.env', '.env', '--env-file', 'dotenv', 'secrets', 'config', 'baseURL', 'staging']),
    part('scenario', '🎬', 'Real world scenario: lay out a test project', '''
<h3>A kitchen that others can use too</h3>
<p>You lend your holiday flat to friends. If the cups are above the sink and the bin bags under it, they get by. If the cups are in the wardrobe, the telephone rings five times on the first evening. A project folder is such a flat. The people who use it later have not seen how you furnished it.</p>
<div class="scenario"><b>The situation</b>You are starting the automation project for a shop. Unit tests, API tests and end to end tests must be runnable on their own, and CI must be able to run each of them as a separate job.</div>
[[project]]
<p>The files are sorted by purpose. In <code>src</code> stands the actual code. In <code>tests/unit</code> stand the quick checks, in <code>tests/api</code> those that talk to an interface. In <code>package.json</code> each kind has a short command. A developer runs the quick ones after every change and needs only a second for it. The machine in the evening runs all of them.</p>
<p>In the output you see the two groups one after the other. Look at the second test: 9.99 plus 18 percent is 11.7882, rounded 11.79. A test with a crooked number like this finds rounding errors that a smooth 100 would never show.</p>
<div class="tip"><b>A typical layout</b><pre class="tree">shop-tests/
  package.json, package-lock.json, tsconfig.json, eslint.config.js
  .env.example        names of the variables, no real values
  src/                helpers, API clients, test data builders
  pages/              page objects
  tests/unit/         fast checks of pure functions
  tests/api/          HTTP requests against a running server
  tests/e2e/          browser tests with Playwright or Cypress
  playwright.config.ts</pre></div>
<p>The file <code>.env.example</code> in this list is easily forgotten and very helpful. It names all the variables that are needed, without their values. Whoever is new copies it, fills it in and can begin.</p>
<h3>A second example: the choir website in Kamnik</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tjaša and Blaž look after the website of a choir in Kamnik. It consists of one file with 2,400 lines. When Tjaša changes the concert dates, the photo gallery sometimes breaks. Nobody knows why. Both use a variable called <code>list</code>.</p>
<p>One rainy Sunday they split the file up. Dates, gallery, contact form, four small helpers. Each file exports only what the others need. During the work they find the reason for the trouble: there really were two <code>list</code> variables, and the gallery had been sorting the concerts.</p>
<p>On Monday Blaž tries it on his computer, and nothing works. Tjaša has version 5 of a package, he has version 4. She had installed it on Sunday and had not sent the lock file along, &ldquo;because it is so long and I did not write it&rdquo;. She sends it. He types <code>npm ci</code>, waits half a minute, and everything runs.</p>
<p>On the same evening they set up ESLint. It reports 61 things. Fifty-eight are unused variables, two are missing equals signs, and one is the reason why the contact form has not sent a message since March.</p>
<h3>A wrong belief: tools are for large teams</h3>
<p>It sounds sensible to say: there are two of us, we do not need all this. But the smaller the team, the fewer people there are to notice a mistake. A checker, a tidying tool and a lock file take an hour to set up. After that they work every day, even when both of you are on holiday.</p>
<p class="key">Sort files by purpose, give every kind of test its own command, and write down the names of the settings that are needed.</p>
<h3>What you should take with you</h3>
<p>Modules are drawers with labels, and there are two kinds of plugs that you can now tell apart. <code>package.json</code> is the list and the lock file the receipt. TypeScript checks the form, ESLint reads along, and Prettier tidies up. What differs from machine to machine comes from outside. None of this makes your program do anything new. But it makes sure that it still does the same tomorrow, on somebody else&rsquo;s computer.</p>
<p>Something for today: take a small program of yours and split it into two files. In one there is only calculating, in the other only printing. Then try to import a name that does not exist, and look at whether the program starts at all.</p>
''', qa=True, kw=['project structure', 'folder layout', 'npm scripts', 'test:unit', 'test:api', 'test:e2e', 'node --test', 'CI jobs']),
]

INFO = {'title': 'From one file to a real project', 'panels': [
    panel([['e', '📦'], ['t', 'import { addTax } from "./money.js"', {'b': 1, 'size': 11}]], 'Modules', 'Each file shares only what it exports.', 'ES modules in new code, CommonJS in older code.'),
    panel([['e', '📥'], ['t', 'npm ci', {'b': 1}]], 'Packages', 'npm installs tools and records exact versions.', 'The lock file makes every machine install the same thing.'),
    panel([['e', '🔷'], ['t', 'total: number', {'b': 1}]], 'Types', 'TypeScript catches wrong data while you type.', 'Node.js runs .ts files, tsc checks them.'),
    panel([['e', '🧹'], ['t', 'eslint . && prettier --check .', {'b': 1, 'size': 11}]], 'Quality gates', 'Lint finds risky code, Prettier fixes layout.', 'Both run in CI before the tests.')],
    'remember': 'Modules split the code, npm brings the tools, TypeScript and ESLint catch mistakes before tests run.'}

REAL = [
    ['🏭', 'A monorepo', 'A company keeps its web app, its API and its Playwright suite in one repository with npm workspaces, so a change and its tests land in one pull request.'],
    ['🔒', 'A supply chain alert', 'npm audit flags a vulnerable package in the test tools. The team updates it in the lock file and CI confirms nothing broke.'],
    ['🌍', 'One suite, three environments', 'The same Playwright tests run against dev, staging and pre-production by changing BASE_URL and the test user in the CI job.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers modules, npm and package.json, TypeScript, ESLint and Prettier, environment variables and the layout of a test project.',
        'यह अध्याय modules, npm और package.json, TypeScript, ESLint और Prettier, environment variables और test project का ढांचा सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ modules, npm ಮತ್ತು package.json, TypeScript, ESLint ಮತ್ತು Prettier, environment variables ಮತ್ತು test project ರಚನೆ ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ modules, npm ଓ package.json, TypeScript, ESLint ଓ Prettier, environment variables ଓ test project ର ଗଠନ ଶିଖାଏ।',
        'يتناول هذا الفصل الوحدات وnpm وملف package.json وTypeScript وESLint وPrettier ومتغيرات البيئة وتنظيم مشروع الاختبار.',
        'Dieses Kapitel behandelt Module, npm und package.json, TypeScript, ESLint und Prettier, Umgebungsvariablen und den Aufbau eines Testprojekts.'),
    say('esm', 'ES modules', 'Each module shares only what it exports. Import named values in braces, a default value with any name, or load a module later with dynamic import.',
        'हर module सिर्फ वही share करता है जो वह export करता है। Named values braces में import करें, default किसी भी नाम से।',
        'ಪ್ರತಿ module ತಾನು export ಮಾಡಿದ್ದನ್ನು ಮಾತ್ರ ಹಂಚುತ್ತದೆ. Named values braces ನಲ್ಲಿ, default ಯಾವುದೇ ಹೆಸರಿನಲ್ಲಿ import ಮಾಡಿ.',
        'ପ୍ରତ୍ୟେକ module କେବଳ ଯାହା export କରେ ତାହା share କରେ। Named values braces ରେ, default ଯେକୌଣସି ନାମରେ import କରନ୍ତୁ।',
        'تشارك كل وحدة ما تصدره فقط. استورد القيم المسماة بين أقواس، والقيمة الافتراضية بأي اسم، أو حمّل وحدة لاحقًا بالاستيراد الديناميكي.',
        'Jedes Modul teilt nur, was es exportiert. Benannte Werte in Klammern importieren, den Standardwert unter beliebigem Namen.'),
    say('cjs', 'CommonJS', 'Older code uses require and module exports. The file extension or the type field in package json decides which style a file uses.',
        'पुराना code require और module.exports इस्तेमाल करता है। File extension या package.json का type तय करता है कि कौन सा style है।',
        'ಹಳೆಯ code require ಮತ್ತು module.exports ಬಳಸುತ್ತದೆ. File extension ಅಥವಾ package.json ನ type style ನಿರ್ಧರಿಸುತ್ತದೆ.',
        'ପୁରୁଣା code require ଓ module.exports ବ୍ୟବହାର କରେ। File extension କିମ୍ବା package.json ର type style ସ୍ଥିର କରେ।',
        'يستخدم الكود القديم require وmodule.exports. يحدد امتداد الملف أو حقل type في package.json النمط المستخدم.',
        'Älterer Code nutzt require und module.exports. Die Dateiendung oder das type-Feld in package.json entscheidet den Stil.'),
    say('npm', 'npm', 'npm installs packages and records them in package json. The lock file pins exact versions, and npm ci installs exactly those in CI.',
        'npm packages install करता है और package.json में लिखता है। Lock file exact versions तय करती है, और CI में npm ci वही install करता है।',
        'npm packages install ಮಾಡಿ package.json ನಲ್ಲಿ ಬರೆಯುತ್ತದೆ. Lock file exact versions ಸ್ಥಿರಗೊಳಿಸುತ್ತದೆ, CI ನಲ್ಲಿ npm ci ಅವನ್ನೇ install ಮಾಡುತ್ತದೆ.',
        'npm packages install କରି package.json ରେ ଲେଖେ। Lock file exact versions ସ୍ଥିର କରେ, CI ରେ npm ci ସେଗୁଡ଼ିକୁ install କରେ।',
        'يثبت npm الحزم ويسجلها في package.json. يثبت ملف القفل الإصدارات بدقة، ويثبتها npm ci كما هي في CI.',
        'npm installiert Pakete und trägt sie in package.json ein. Die Lock-Datei fixiert Versionen, npm ci installiert genau diese im CI.'),
    say('typescript', 'TypeScript', 'TypeScript adds types to JavaScript. Node runs ts files by removing the types, and tsc checks them for mistakes.',
        'TypeScript JavaScript में types जोड़ता है। Node types हटाकर ts files चलाता है, और tsc गलतियां जांचता है।',
        'TypeScript JavaScript ಗೆ types ಸೇರಿಸುತ್ತದೆ. Node types ತೆಗೆದು ts files ಓಡಿಸುತ್ತದೆ, tsc ತಪ್ಪುಗಳನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        'TypeScript JavaScript ରେ types ଯୋଡ଼େ। Node types ହଟାଇ ts files ଚଲାଏ, ଏବଂ tsc ଭୁଲ ଯାଞ୍ଚ କରେ।',
        'يضيف TypeScript الأنواع إلى JavaScript. يشغل Node ملفات ts بإزالة الأنواع، ويتحقق tsc من الأخطاء.',
        'TypeScript ergänzt JavaScript um Typen. Node führt ts-Dateien ohne Typen aus, tsc prüft sie auf Fehler.'),
    say('lint', 'Lint and format', 'ESLint finds risky code without running it. Prettier formats code the same way for everyone. Lint your tests too.',
        'ESLint code चलाए बिना जोखिम भरा code ढूंढता है। Prettier सबका code एक जैसा format करता है। Tests को भी lint करें।',
        'ESLint code ಓಡಿಸದೆ ಅಪಾಯಕಾರಿ code ಹುಡುಕುತ್ತದೆ. Prettier ಎಲ್ಲರ code ಒಂದೇ ರೀತಿ format ಮಾಡುತ್ತದೆ. Tests ಅನ್ನೂ lint ಮಾಡಿ.',
        'ESLint code ନ ଚଲାଇ ବିପଦଜନକ code ଖୋଜେ। Prettier ସମସ୍ତଙ୍କ code ଏକା ପରି format କରେ। Tests କୁ ମଧ୍ୟ lint କରନ୍ତୁ।',
        'يجد ESLint الكود الخطر دون تشغيله. ينسق Prettier الكود بالطريقة نفسها للجميع. افحص اختباراتك أيضًا.',
        'ESLint findet riskanten Code, ohne ihn auszuführen. Prettier formatiert für alle gleich. Prüfe auch deine Tests.'),
    say('env', 'Environment', 'Settings that change between environments come from process env. Everything there is a string, and secrets never go into git.',
        'Environments के बीच बदलने वाली settings process.env से आती हैं। वहां सब string है, और secrets कभी git में न डालें।',
        'Environments ನಡುವೆ ಬದಲಾಗುವ settings process.env ನಿಂದ ಬರುತ್ತವೆ. ಅಲ್ಲಿ ಎಲ್ಲವೂ string, secrets git ಗೆ ಹಾಕಬೇಡಿ.',
        'Environments ମଧ୍ୟରେ ବଦଳୁଥିବା settings process.env ରୁ ଆସେ। ସେଠାରେ ସବୁ string, ଏବଂ secrets git ରେ ରଖନ୍ତୁ ନାହିଁ।',
        'تأتي الإعدادات التي تتغير بين البيئات من process.env. كل ما فيها نص، ولا تضع الأسرار في git أبدًا.',
        'Einstellungen, die sich je Umgebung ändern, kommen aus process.env. Alles dort ist Text, Geheimnisse gehören nie ins Git.'),
    say('scenario', 'Scenario', 'A test project keeps source, page objects and each kind of test in its own folder, with one npm script per kind.',
        'Test project source, page objects और हर तरह के test को अलग folder में रखता है, हर तरह के लिए एक npm script के साथ।',
        'Test project source, page objects ಮತ್ತು ಪ್ರತಿ ರೀತಿಯ test ಅನ್ನು ಬೇರೆ folder ನಲ್ಲಿ ಇಡುತ್ತದೆ, ಪ್ರತಿಯೊಂದಕ್ಕೂ ಒಂದು npm script.',
        'Test project source, page objects ଓ ପ୍ରତ୍ୟେକ ପ୍ରକାର test କୁ ଅଲଗା folder ରେ ରଖେ, ପ୍ରତ୍ୟେକ ପାଇଁ ଗୋଟିଏ npm script।',
        'يحفظ مشروع الاختبار الكود وكائنات الصفحات وكل نوع من الاختبارات في مجلد خاص، مع سكربت npm لكل نوع.',
        'Ein Testprojekt hält Quellcode, Page Objects und jede Testart in eigenen Ordnern, mit einem npm-Skript pro Art.'),
    say('practice', 'Hands-on', 'Practise reading configuration, checking version ranges, parsing an env file and resolving import paths.',
        'Configuration पढ़ना, version ranges जांचना, env file parse करना और import paths निकालने का अभ्यास करें।',
        'Configuration ಓದುವುದು, version ranges ಪರಿಶೀಲಿಸುವುದು, env file parse ಮಾಡುವುದು ಮತ್ತು import paths ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Configuration ପଢ଼ିବା, version ranges ଯାଞ୍ଚ, env file parse ଓ import paths ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على قراءة الإعدادات وفحص نطاقات الإصدارات وتحليل ملف env وحل مسارات الاستيراد.',
        'Übe das Lesen von Konfiguration, Versionsbereiche, das Parsen einer env-Datei und das Auflösen von Importpfaden.'),
]

QUIZ = [
    quiz('e', 'Which line imports a named export called addTax?', ['import { addTax } from "./money.js"', 'import addTax from "./money.js"', 'require addTax from "./money.js"', 'import "./money.js" as addTax'], 0, 'Named exports go in braces.', 'Without braces you would get the default export instead.'),
    quiz('e', 'Which command should CI use to install dependencies?', ['npm ci', 'npm install', 'npm update', 'npx install'], 0, 'Clean and exact.', '<code>npm ci</code> installs exactly what the lock file says and fails if it is out of date.'),
    quiz('e', 'Where do test tools such as Playwright and Jest usually go?', ['devDependencies', 'dependencies', 'scripts', 'engines'], 0, 'Needed only to build and test.', 'devDependencies are not installed when the app itself is deployed.'),
    quiz('m', 'What does "^1.56.0" allow?', ['1.56.0 up to, but not including, 2.0.0', 'Only 1.56.x', 'Only 1.56.0', 'Any version'], 0, 'Caret: same major.', 'A caret allows new minor and patch versions within major version 1.'),
    quiz('m', 'You see "Cannot use import statement outside a module". What is the usual fix?', ['Add "type": "module" to package.json or use .mjs', 'Install the import package', 'Use var instead of const', 'Restart the computer'], 0, 'The file is being treated as CommonJS.', 'Node.js decides the module system from the extension and the type field.'),
    quiz('m', 'process.env.HEADLESS is "false". What is Boolean(process.env.HEADLESS)?', ['true', 'false', 'undefined', 'It throws'], 0, 'Every non empty string is truthy.', 'Environment values are strings, so compare them as text.'),
    quiz('h', 'What does Node.js do with type annotations in a .ts file?', ['Removes them and runs the code without checking them', 'Checks them and refuses to run', 'Converts them to JSDoc', 'Ignores the whole file'], 0, 'Type stripping.', 'Checking is done separately by <code>tsc</code>.'),
    quiz('h', 'Which tool would report total == 150 when the rule eqeqeq is on?', ['ESLint', 'Prettier', 'npm', 'tsc'], 0, 'A rule about code quality.', 'Prettier only changes layout. ESLint enforces rules like using ===.'),
    quiz('h', 'A module is imported by five test files. How many times does its top level code run?', ['Once', 'Five times', 'Never', 'Once per test'], 0, 'Modules are cached.', 'A module is evaluated once, and every importer shares the same exports.'),
    quiz('x', 'Why might a team avoid export default?', ['Named exports keep one name everywhere, which helps search and refactoring', 'Default exports are slower', 'Default exports are not standard', 'Default exports cannot be functions'], 0, 'import Foo vs import Bar of the same thing.', 'Each importer can call a default export by a different name, which makes code harder to search.'),
    quiz('x', 'What does a lock file protect you from?', ['A dependency getting a new version between two installs and changing behaviour', 'Viruses', 'Running out of disk', 'Syntax errors'], 0, 'Reproducible installs.', 'Without a lock file, a range like ^1.2.0 can resolve to a different version tomorrow.'),
    quiz('x', 'Which TypeScript error did tsc report first for discount({ id: 7, total: "499" })?', ['order.coupon is possibly undefined', 'id must be a string', 'discount is not exported', 'interface is a reserved word'], 0, 'coupon has a question mark.', 'An optional property may be undefined, so calling <code>.length</code> on it is flagged. The string total is the second error.'),
]

CALC = [
    calc('e', 'A project has 3 dependencies and 5 devDependencies. How many packages does package.json list?', '8', 'Add both lists.', ['<span class="eq">3 + 5 = 8</span>']),
    calc('e', 'What is the MAJOR number in version 4.12.7?', '4', 'MAJOR.MINOR.PATCH.', ['The first number is the major version.']),
    calc('m', 'Which of 1.56.9, 1.57.0, 2.0.0 does "~1.56.0" allow? Answer with how many.', '1', 'Tilde: same minor.', ['Only 1.56.9 keeps minor version 56.']),
    calc('m', 'Unit tests take 20 s, API tests 90 s, e2e tests 6 minutes. In seconds, how long is the whole run one after another?', '470', 'Turn minutes into seconds.', ['<span class="eq">6 × 60 = 360</span>', '<span class="eq">20 + 90 + 360 = 470</span>']),
    calc('h', 'The same three jobs run in parallel CI jobs. In seconds, how long until all are done?', '360', 'The slowest job decides.', ['Parallel jobs finish when the longest one ends: 360 s.']),
    calc('h', 'WORKERS is "4" in .env. What is process.env.WORKERS + 1?', '41', 'A string plus a number.', ['Environment values are strings.', '<span class="eq">"4" + 1 = "41"</span>'], alt=['"41"']),
    calc('x', 'How many errors did tsc report for src/order.ts?', '2', 'Read the output.', ['coupon is possibly undefined.', 'The string "499" is not a number.']),
    calc('x', 'semver.maxSatisfying(["1.55.0", "1.56.4", "1.60.1", "2.1.0"], "^1.56.0") returned what?', '1.60.1', 'The highest version inside the range.', ['1.55.0 is too low and 2.1.0 is a new major.', 'Of 1.56.4 and 1.60.1, the higher is 1.60.1.']),
]

EX = [
    ex('env-parse', 'e', 'Parse an env file', '<p>Write <code>parseEnv(text)</code> that turns lines like <code>KEY=value</code> into an object. Skip empty lines and lines starting with <code>#</code>. Values may contain <code>=</code>, so split only at the first one.</p>',
       'function parseEnv(text) {\n  \n}\n',
       [('parseEnv("A=1\\nB=two")', {'A': '1', 'B': 'two'}), ('parseEnv("# comment\\n\\nURL=https://x.example/?a=b")', {'URL': 'https://x.example/?a=b'}), ('parseEnv("")', {})],
       'function parseEnv(text) {\n  const out = {};\n  for (const line of text.split("\\n")) {\n    const t = line.trim();\n    if (!t || t.startsWith("#")) continue;\n    const i = t.indexOf("=");\n    out[t.slice(0, i)] = t.slice(i + 1);\n  }\n  return out;\n}',
       hint='Use <code>indexOf("=")</code> and <code>slice</code>, not <code>split("=")</code>.', why='URLs and tokens often contain <code>=</code>, so splitting at every one would cut them apart.'),
    ex('config', 'm', 'Typed config from strings', '<p>Write <code>loadConfig(env)</code> that reads a plain object of strings and returns <code>{ baseURL, headless, workers }</code>. <code>baseURL</code> defaults to <code>"http://localhost:3000"</code>. <code>headless</code> is false only when the value is exactly <code>"false"</code>. <code>workers</code> is a number, default 2.</p>',
       'function loadConfig(env) {\n  \n}\n',
       [('loadConfig({})', {'baseURL': 'http://localhost:3000', 'headless': True, 'workers': 2}),
        ('loadConfig({ BASE_URL: "https://staging.example", HEADLESS: "false", WORKERS: "4" })', {'baseURL': 'https://staging.example', 'headless': False, 'workers': 4})],
       'function loadConfig(env) {\n  return {\n    baseURL: env.BASE_URL ?? "http://localhost:3000",\n    headless: env.HEADLESS !== "false",\n    workers: Number(env.WORKERS ?? 2),\n  };\n}',
       hint='<code>??</code> gives defaults, <code>Number()</code> converts the text.', why='Turning strings into real types in one place means the rest of the suite never has to remember that env values are text.'),
    ex('caret', 'h', 'Does ^ allow it?', '<p>Write <code>caretAllows(range, version)</code> for ranges like <code>"^1.4.2"</code> and versions like <code>"1.9.0"</code>. Return true when the major numbers match and the version is not lower than the range. To keep it short, ignore the stricter rule for major version 0.</p>',
       'function caretAllows(range, version) {\n  \n}\n',
       [('caretAllows("^1.4.2", "1.9.0")', True), ('caretAllows("^1.4.2", "1.4.1")', False), ('caretAllows("^1.4.2", "2.0.0")', False), ('caretAllows("^1.4.2", "1.4.10")', True)],
       'function caretAllows(range, version) {\n  const [a1, a2, a3] = range.slice(1).split(".").map(Number);\n  const [b1, b2, b3] = version.split(".").map(Number);\n  if (a1 !== b1) return false;\n  if (b2 !== a2) return b2 > a2;\n  return b3 >= a3;\n}',
       hint='Turn both into three numbers. Compare minor first, then patch.', why='Comparing as numbers matters: as text, "1.4.10" would sort before "1.4.2".'),
    ex('resolve', 'x', 'Resolve an import path', '<p>Write <code>resolveImport(fromFile, spec)</code>. For a relative <code>spec</code> starting with <code>./</code> or <code>../</code>, return the path of the imported file relative to the project root, as Node.js would. For anything else (a package name), return <code>"node_modules/" + spec</code>.</p>',
       'function resolveImport(fromFile, spec) {\n  \n}\n',
       [('resolveImport("tests/unit/price.test.js", "../../src/price.js")', 'src/price.js'), ('resolveImport("tests/e2e/login.spec.js", "./helpers.js")', 'tests/e2e/helpers.js'),
        ('resolveImport("tests/a.js", "vitest")', 'node_modules/vitest')],
       'function resolveImport(fromFile, spec) {\n  if (!spec.startsWith("./") && !spec.startsWith("../")) return "node_modules/" + spec;\n  const parts = fromFile.split("/").slice(0, -1);\n  for (const piece of spec.split("/")) {\n    if (piece === "..") parts.pop();\n    else if (piece !== ".") parts.push(piece);\n  }\n  return parts.join("/");\n}',
       hint='Start from the folder of <code>fromFile</code>. <code>..</code> removes a folder, <code>.</code> does nothing, any other piece is added.', why='This is what happens every time a test imports a page object, and getting it wrong is the cause of most "Cannot find module" errors.'),
]

T = {
    'slug': 'js-modules-tooling', 'title': 'Modules, npm, TypeScript and Tooling', 'short': 'Modules and tooling', 'emoji': '📦', 'module': MODULE, 'minutes': 16,
    'lead': 'ES modules and CommonJS, npm with package.json and version ranges, TypeScript run straight in Node.js and checked with tsc, ESLint and Prettier, configuration from environment variables, and how a real test project is laid out.',
    'desc': 'import and export, CommonJS, npm, package.json, semver, lock files, TypeScript, tsc, ESLint, Prettier, .env files and test project structure.',
    'summary': 'Named and default exports, dynamic import, JSON modules, CommonJS and how it mixes with ES modules, package.json scripts and dependencies, semantic version ranges, npm ci and the lock file, TypeScript types and the type checker, ESLint and Prettier on real code, environment variables with --env-file, and a test project with separate unit and API scripts.',
    'keywords': ['import', 'export', 'ES modules', 'CommonJS', 'require', 'npm', 'package.json', 'semver', 'package-lock.json', 'npm ci', 'TypeScript', 'tsc', 'ESLint', 'Prettier', 'process.env', '.env', 'project structure'],
    'qa_intro': 'Every automation framework is a Node.js project: modules, npm scripts, TypeScript, lint rules and environment config are what you touch on day one.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
