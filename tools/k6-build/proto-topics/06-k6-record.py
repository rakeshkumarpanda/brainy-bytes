# Browser testing 10.3: creating scripts. Facts from the Grafana k6 documentation (k6-studio: a desktop app that
# records a user flow into a HAR file, generates a script with rules, and debugs scripts; using-k6/test-authoring:
# k6 new with templates minimal (default), protocol and browser, custom templates since v1.0.0-rc1, --project-id;
# the har-to-k6 converter; openapi-to-k6 generating a TypeScript client, installed with npm install -g
# @grafana/openapi-to-k6; create-tests-from-recordings: record realistically and correlate dynamic values;
# using-k6-browser/migrate-from-playwright-to-k6: import browser from k6/browser, no test() framework, the logic goes
# into export default async function, expect from jslib k6-testing, only one browser context at a time),
# checked December 2026. k6 new was run for real with k6 v2.4.0.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import conf, term, see, ostabs

K = Kit()

K.lesson('ways', 'Four ways to get a first script', f'''
{talk('Writing every request by hand is slow for a big website. k6 offers four shortcuts. k6 new writes a starter file. k6 Studio records you clicking through the site and turns it into a script. The HAR converter does the same from a browser recording file. openapi-to-k6 builds a typed client from an API description. Each gives you a first draft that you then clean up.')}
{table(['Tool', 'Starts from', 'Gives you', 'Best for'], [
    ['<code>k6 new</code>', 'nothing', 'a starter script: minimal, protocol or browser', 'learning and new tests'],
    ['k6 Studio', 'you using the site', 'a HAR recording and a generated script with rules', 'long user journeys'],
    ['har-to-k6', 'a HAR file from any browser', 'a script with every recorded request', 'quick conversions'],
    ['openapi-to-k6', 'an OpenAPI file', 'a TypeScript client and a sample script', 'API teams with a spec']])}
''', kw=['create k6 script', 'k6 new', 'k6 Studio', 'HAR', 'OpenAPI'])

K.lesson('new', 'k6 new: a starter in one command', f'''
{talk('k6 new needs k6 v0.57 or newer. With no options it writes script.js from the minimal template. The protocol template adds stages, thresholds, environment variables and setup. The browser template opens a page, checks it and takes a screenshot. Since k6 v1.0 you can also point --template at your own file, so a whole team starts from the same shape.')}
{term('Terminal: this is a real run with k6 v2.4.0', """k6 new
k6 new --template browser checkout.js
k6 new --template protocol api.js""", """New script created: script.js (minimal template).
New script created: checkout.js (browser template).
New script created: api.js (protocol template).""")}
{conf('script.js as written by k6 new (minimal template, k6 v2.4.0)', """import http from 'k6/http';
import { sleep, check } from 'k6';

export const options = {
  vus: 10,
  duration: '30s',
};

export default function() {
  let res = http.get('https://quickpizza.grafana.com');
  check(res, { "status is 200": (res) => res.status === 200 });
  sleep(1);
}""", 'javascript')}
''', kw=['k6 new', 'templates', 'minimal template', 'protocol template', 'browser template', 'custom template'])

K.lesson('studio', 'k6 Studio and HAR recordings', f'''
{talk('k6 Studio is a free desktop app from Grafana for Windows, macOS and Linux. You press record, use the website like a normal customer, and stop. It saves a HAR file, which is a list of every request the browser made. Then you add rules, for example to pull a token out of one response and reuse it in the next, and k6 Studio writes the script. You can run and debug it in the same window.')}
{steps('Record a journey with k6 Studio', [
    'Download k6 Studio from the grafana/k6-studio releases page on GitHub and install it.',
    'Start a new recording, give the start URL and use the site in the browser that opens.',
    'Stop the recording. Studio saves it as a HAR file.',
    'Create a generator from the recording. Filter out third party hosts such as analytics.',
    'Add rules: correlation for tokens and ids, parameterisation for test data, verification for status codes.',
    'Validate the script in Studio, then export it and run it with k6 run.'])}
{ostabs([
    ('Any browser, then har-to-k6', term('Terminal: convert a HAR file saved from browser DevTools', """npm install -g har-to-k6
har-to-k6 checkout.har -o checkout.js
k6 run checkout.js""")),
    ('openapi-to-k6', term('Terminal: build a TypeScript client from an API description', """npm install -g @grafana/openapi-to-k6
openapi-to-k6 --version
openapi-to-k6 ./openapi.yaml ./generated""")),
])}
{viz('k6corr')}
{deep('why recordings need cleaning', '<p>A recording is a photo of one visit. It holds that visit’s session cookie, CSRF token and order id. Replay it 1,000 times and every VU uses the same old token, which the server rejects or, worse, accepts as one user. Correlation, from Scripting 6.3, extracts fresh values from each response. The docs also advise recording realistically, with real think time, and removing third party requests you do not own.</p>')}
''', kw=['k6 Studio', 'HAR file', 'har-to-k6', 'openapi-to-k6', 'record user journey', 'correlation rules'])

K.lesson('pw', 'Moving a Playwright test to k6', f'''
{talk('Many teams already have Playwright tests. The k6 browser API was designed to be close to Playwright, so most page code moves over almost unchanged. What changes is the frame around it. k6 has no test() function or fixtures. The steps go into an async default function, options pick the browser, and k6 adds VUs, scenarios, thresholds and metrics.')}
{conf('Playwright test (before)', """import { test, expect } from '@playwright/test';

test('menu shows six dishes', async ({ page }) => {
  await page.goto('http://localhost:3333/');
  await expect(page.locator('#menu li')).toHaveCount(6);
});""", 'javascript')}
{conf('The same check in k6 (after)', """import { browser } from 'k6/browser';
import { check } from 'k6';

export const options = {
  scenarios: {
    ui: { executor: 'shared-iterations', options: { browser: { type: 'chromium' } } },
  },
  thresholds: { checks: ['rate==1'] },
};

export default async function () {
  const page = await browser.newPage();      // no fixtures: ask the browser for a page
  try {
    await page.goto('http://localhost:3333/');
    check(await page.locator('#menu li').count(), { 'six dishes': (n) => n === 6 });
  } finally {
    await page.close();
  }
}""", 'javascript')}
{table(['Playwright', 'k6 browser'], [
    ["<code>test('name', async ({ page }) =&gt; ...)</code>", '<code>export default async function ()</code> with <code>browser.newPage()</code>'],
    ['<code>expect(...)</code> from @playwright/test', '<code>check()</code>, or expect from the jslib k6-testing library'],
    ['projects for browsers', 'Chromium only'],
    ['several browser contexts at once', 'one context at a time, close it before opening the next'],
    ['playwright.config workers', 'VUs, scenarios and executors'],
    ['pass or fail per test', 'thresholds on checks and web vitals']])}
{see('playwright', 'pw-locators', 'Playwright subject: locators and web first assertions', 'The getByRole and getByLabel ideas used by k6 browser come from Playwright. Learn them in depth there.')}
''', kw=['Playwright to k6', 'migrate Playwright', 'k6 browser vs Playwright', 'browser context limit'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Create a starter with k6 new and run it.</p>',
    '<p>Record a journey in k6 Studio or convert a HAR file, then remove third party requests.</p>',
    '<p>Add correlation and data rules, generate API clients with openapi-to-k6, migrate Playwright tests.</p>',
    '<p>Keep a team template for k6 new and a shared library of page objects and API clients.</p>')}
''', kw=['beginner to expert', 'script creation skills'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>k6 new</b>: templates minimal, protocol, browser or your own file (v1.0+).',
    '<b>k6 Studio</b>: record, generate with rules, validate, export. Free desktop app.',
    '<b>har-to-k6</b> converts a browser HAR file. <b>openapi-to-k6</b> builds a TypeScript client from a spec.',
    '<b>Clean recordings</b>: correlate tokens and ids, add data, drop third party hosts, keep realistic pauses.',
    '<b>From Playwright</b>: same page API, async default function, check or k6-testing expect, one context at a time.'],
    'Results and observability 11.1: the end of test summary and handleSummary.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which command creates a starter script?', ['k6 init', 'k6 new', 'k6 create', 'k6 start'], 1, 'New.', 'Needs k6 v0.57 or newer.')
K.quiz('e', 'Which template does k6 new use by default?', ['browser', 'protocol', 'minimal', 'cloud'], 2, 'Small.', 'Use --template for the others.')
K.quiz('e', 'What is a HAR file?', ['A k6 result', 'A recording of every request a browser made', 'A config file', 'A Docker image'], 1, 'HTTP Archive.', 'All major browsers can save one.')
K.quiz('m', 'What does k6 Studio do?', ['Runs cloud tests', 'Records a journey, generates a script with rules, and helps debug it', 'Draws dashboards', 'Replaces k6'], 1, 'Desktop recorder.', 'Free from Grafana.')
K.quiz('m', 'Why must recorded scripts be correlated?', ['For speed', 'They hold one visit’s tokens and ids, which must be fresh for every VU', 'To add VUs', 'For TypeScript'], 1, 'Dynamic values.', 'See Scripting 6.3.')
K.quiz('m', 'What does openapi-to-k6 generate?', ['A dashboard', 'A TypeScript client for the API and a sample script', 'A HAR file', 'Thresholds'], 1, 'From the spec.', 'Install with npm.')
K.quiz('m', 'In k6, where does the body of a Playwright test() go?', ['In setup()', 'In export default async function', 'In options', 'In a fixture'], 1, 'Default function.', 'k6 has no test() framework.')
K.quiz('h', 'A migrated script opens a second browser context while the first is open. What happens?', ['It works', 'k6 errors: the existing context must be closed first', 'It opens a new browser', 'It is ignored'], 1, 'One at a time.', 'This differs from Playwright.')
K.quiz('h', 'Why remove third party requests from a recording?', ['They are slow', 'You must not load servers you do not own, and they add noise', 'k6 cannot send them', 'They break HAR'], 1, 'Not yours.', 'Analytics and ads are common examples.')
K.quiz('x', 'Interview: your team has 200 Playwright tests. How would you add performance testing?', ['Rewrite everything', 'Pick the key journeys, migrate them to k6 browser with check or k6-testing expect, run them as a few browser VUs alongside protocol load, and keep Playwright for functional coverage', 'Run Playwright with 1,000 workers', 'Skip performance'], 1, 'Reuse key journeys.', 'Functional and performance tools work together.')

K.calc('e', 'A HAR recording has 140 requests and 95 go to third party hosts. How many are left after filtering?', '45', 'Subtract.', ['140 total.', '− 95 third party.', eq('45 own requests')], check=45)
K.calc('e', '3 templates are run with k6 new. Each writes one file. How many files?', '3', 'One each.', ['minimal, protocol, browser.', 'one file each.', eq('3')], check=3)
K.calc('m', 'A recorded journey has 6 pauses of 4 s, but you want 1 to 2 s random pauses. Average journey time saved?', '15', 'Old minus new pauses.', ['Old: 6 × 4 = 24 s.', 'New average 1.5 s: 6 × 1.5 = 9 s.', eq('24 − 9 = 15 s')], check=15)
K.calc('m', 'Migrating 1 Playwright test takes 20 minutes. How many hours for 12 key journeys?', '4', 'Multiply then divide.', ['12 × 20 = 240 min.', '÷ 60.', eq('4 hours')], check=4)
K.calc('h', 'A recording replays the same session token for 500 VUs. The server allows 5 requests per second per token. Requests per second the server accepts?', '5', 'One token.', ['All VUs share one token.', 'Limit is per token.', eq('5 per second, the rest are rejected')], check=5)
K.calc('h', 'A spec has 48 endpoints. You generate a client and write tests for the 25 percent on the critical path. How many endpoints?', '12', 'Share.', ['25 percent.', 'of 48.', eq('12')], check=12)

K.must('k6 new', 'k6 new [file] --template minimal|protocol|browser|./my-template.js (custom templates since v1.0).')
K.must('k6 Studio', 'Record a journey to HAR, build a script with correlation, parameter and verification rules, validate, export.')
K.must('Converters', 'har-to-k6 file.har -o script.js. openapi-to-k6 spec.yaml outdir gives a TypeScript client.')
K.must('Clean up', 'Correlate tokens, add test data, drop third party hosts, keep realistic think time.')
K.must('From Playwright', 'Same page API, no test() or fixtures, async default function, one browser context at a time.')

T = K.topic(
    slug='k6-record', topic='k6-record', step=(10, 'Browser testing', 'k6-p10', 'Measure what users see with a real browser, mix it with protocol load, and create scripts from recordings.', 'Advanced'),
    title='Create scripts: k6 new, k6 Studio, HAR and Playwright', short='Create scripts', badge='10.3', minutes=35,
    lead='Get a first script fast with k6 new templates, record journeys in k6 Studio, convert HAR files, generate API clients with openapi-to-k6, and move Playwright tests into k6 browser.',
    desc='k6 new templates, k6 Studio recorder, HAR to k6, har-to-k6, openapi-to-k6, migrate Playwright to k6, correlation, test recording',
    summary='Script creation with k6 new, k6 Studio, HAR, OpenAPI and Playwright migration.',
    keywords=['k6 new', 'k6 Studio', 'HAR', 'openapi-to-k6', 'Playwright migration'],
    recap='<p>Start from a template, a recording or an API spec, then clean the draft with correlation, data and realistic pauses. Playwright page code moves over with small changes.</p>',
    added='2026-12-03')
