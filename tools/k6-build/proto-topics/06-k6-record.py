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
<h3>Four ways to a dress</h3>
<p>You need a dress for a wedding. You can buy a pattern and sew it yourself. Then you know every seam. You can take one that fits you to a tailor and say, &ldquo;One like this, please.&rdquo; You can photograph a dress and have somebody turn the photo into a pattern. Or you know the exact measurements, give them to a machine, and it cuts the parts.</p>
<p>None of the four ways gives you a finished dress on which nothing has to be done any more. A sleeve is always too long. But with three of them you do not begin with a bare piece of cloth.</p>
<p>With scripts it is the same. Until now you have written everything by hand. That was right, since this is how you learn it. With a real shop in which a visit consists of 80 requests, nobody does this. There are four shortcuts, and each begins with something different.</p>
{table(['Tool', 'Starts from', 'Gives you', 'Best for'], [
    ['<code>k6 new</code>', 'nothing', 'a starter script: minimal, protocol or browser', 'learning and new tests'],
    ['k6 Studio', 'you using the site', 'a HAR recording and a generated script with rules', 'long user journeys'],
    ['har-to-k6', 'a HAR file from any browser', 'a script with every recorded request', 'quick conversions'],
    ['openapi-to-k6', 'an OpenAPI file', 'a TypeScript client and a sample script', 'API teams with a spec']])}
<h3>Which one begins where</h3>
<p>Look at the second column of the table, &ldquo;Starts from&rdquo;. It is the key. You have nothing at all: k6 new gives you a form. You have the page and a mouse: k6 Studio watches you. You have a recording that somebody else made: har-to-k6 converts it. You have a description of the interface, written by the developers: openapi-to-k6 makes building blocks from it.</p>
<p>And look at what they all have in common. Each gives you a first draft. The word &ldquo;draft&rdquo; is meant seriously. A recorded script contains the slip from yesterday. A form contains the address of a pizza shop. The building blocks do not know in which order a person uses them. The work that remains is what this whole subject has been about up to now: goals, pauses, mixes, checks, test data. No tool can take this off your hands, since it would have to know what your business is about.</p>
<h3>When you should still write it by hand</h3>
<p>If it is about an interface with five addresses, you are quicker by hand than with any recorder. You then have 20 lines that you understand, instead of 300 that you first have to clear out. As a rule of thumb: up to ten requests by hand, above that with a recording. And in both cases read every line before you start it with many users.</p>
''', kw=['create k6 script', 'k6 new', 'k6 Studio', 'HAR', 'OpenAPI'])

K.lesson('new', 'k6 new: a starter in one command', f'''
<h3>The form at the office</h3>
<p>You know this one already, it was in the second chapter of the section on getting started. k6 new writes a small, working script. Here we look at what else it can do, since for a team it is more than a help for beginners.</p>
{term('Terminal: this is a real run with k6 v2.4.0', """k6 new
k6 new --template browser checkout.js
k6 new --template protocol api.js""", """New script created: script.js (minimal template).
New script created: checkout.js (browser template).
New script created: api.js (protocol template).""")}
<h3>Three forms</h3>
<p>The first, without any addition, is the small one. One request, one check, one pause. The second, protocol, is for grown-ups. In it there are already stages, thresholds, the address from outside and a setup function. So it shows you all the things that a real test needs, and you only have to fill them in. The third, browser, opens a page, looks at whether something is there, and takes a picture.</p>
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
<p>A good exercise is to have the protocol form written once and to go through it line by line. You should understand every one of them by now. If you come across one that says nothing to you, you know which chapter to look at again.</p>
<h3>A form of your own for the whole team</h3>
<p>Now comes the part that is worth something in a company. You can use a file of your own as a template: k6 new --template our-template.js. In it is what every test in your team should have: the import of your own helpers, the login, the name badge for the server, the usual rules, a comment at the top with &ldquo;Who wrote this? What question does it answer? When does it run?&rdquo;</p>
<p>This sounds like bureaucracy. But think of a hospital, where every patient&rsquo;s file looks the same. A doctor who has never seen the patient finds the allergies within five seconds, since they are always in the same place. If somebody is ill in your team and you have to repair their test, you will be grateful for the same reason. And a new colleague does not begin by asking how you do it here. She types one line and has it in front of her.</p>
''', kw=['k6 new', 'templates', 'minimal template', 'protocol template', 'browser template', 'custom template'])

K.lesson('studio', 'k6 Studio and HAR recordings', f'''
<h3>The dance teacher and the camera</h3>
<p>A dance teacher does not want to write down the steps. &ldquo;Left, right, quarter turn, arms up,&rdquo; this would become a book. So she puts up a camera, dances it once, and says, &ldquo;Like this.&rdquo; The film is complete. Nothing is missing.</p>
<p>But everything else is on it as well. How she scratches her nose. How the cat walks through the picture. How she stumbles for a moment at the end. If somebody now copies the film exactly, they will scratch their nose too. So somebody has to go through the film and say, &ldquo;This belongs to the dance, and this does not.&rdquo;</p>
<p>k6 Studio is this camera. It is a program with windows and buttons, for Windows, macOS and Linux. You press &ldquo;record&rdquo;, use your shop as a customer does, and press &ldquo;stop&rdquo;. What it has seen is saved in a HAR file. This is a list of every single request that your browser made, with everything in it.</p>
{steps('Record a journey with k6 Studio', [
    'Download k6 Studio from the grafana/k6-studio releases page on GitHub and install it.',
    'Start a new recording, give the start URL and use the site in the browser that opens.',
    'Stop the recording. Studio saves it as a HAR file.',
    'Create a generator from the recording. Filter out third party hosts such as analytics.',
    'Add rules: correlation for tokens and ids, parameterisation for test data, verification for status codes.',
    'Validate the script in Studio, then export it and run it with k6 run.'])}
<h3>The six steps with a real shop</h3>
<p>You record a purchase: start page, search for shoes, choose a pair, basket, pay. This takes you two minutes. In the list there are 214 requests. You look at them and are astonished. 60 are pictures. 40 go to companies whose names you have never heard. 12 are for statistics.</p>
<p>Step four is the clearing out. Everything that does not go to your own address is removed. You are not allowed to load test those, and you do not want to. Now there are 95 left. Perhaps you also leave out the pictures, if they come from a different server that has nothing to do with your question.</p>
<p>Step five is the actual art. You tell the program, &ldquo;This number here in the answer is a slip from the machine. Look for it in all the requests after it and replace it with the new one each time.&rdquo; This is correlation. Then, &ldquo;Here it says asha. Take a different name from this list for each user.&rdquo; This is parameterisation. And, &ldquo;After paying there has to be the word &rsquo;Thank you&rsquo;.&rdquo; This is a check.</p>
<p>Step six is trying it out with one user. Only when it works with one do you take it out and make a load test out of it.</p>
{ostabs([
    ('Any browser, then har-to-k6', term('Terminal: convert a HAR file saved from browser DevTools', """npm install -g har-to-k6
har-to-k6 checkout.har -o checkout.js
k6 run checkout.js""")),
    ('openapi-to-k6', term('Terminal: build a TypeScript client from an API description', """npm install -g @grafana/openapi-to-k6
openapi-to-k6 --version
openapi-to-k6 ./openapi.yaml ./generated""")),
])}
<h3>The same thing without the program</h3>
<p>The first tab shows the way for those who do not want to install anything. Every browser can save a HAR file. Press F12, choose &ldquo;Network&rdquo;, tick &ldquo;Preserve log&rdquo;, click through the page, and then save. har-to-k6 turns it into a script. It contains everything, including the cat. You do the clearing out by hand in the text.</p>
<p>Careful with one thing: in a HAR file there is really everything. Your password too, and your session cookie. If you send it to a colleague or attach it to a message, you are handing over the key. Record with a test account, and delete the file when you no longer need it.</p>
<p>The second tab is for something else. If the developers have a description of their interface in the OpenAPI format, then openapi-to-k6 builds a small library from it. For each address there is then a function with a name, for example getMenuItem(3), and your editor knows what goes in and what comes out. This is not a recording. It does not know what a visitor does. It gives you the building blocks, and you write the story.</p>
{viz('k6corr')}
<h3>Why the slip has to be exchanged</h3>
<p>You know this animation from the chapter on logging in. Look at it once more with new eyes. The setting &ldquo;paste the recorded value&rdquo; is exactly what an uncleaned recording does. Yesterday it worked. Today the server says no.</p>
{deep('why recordings need cleaning', '<p>A recording is a photo of one visit. It holds that visit’s session cookie, CSRF token and order id. Replay it 1,000 times and every VU uses the same old token, which the server rejects or, worse, accepts as one user. Correlation, from Scripting 6.3, extracts fresh values from each response. The docs also advise recording realistically, with real think time, and removing third party requests you do not own.</p>')}
<h3>How do you find all the slips</h3>
<p>There is a method with which you find them without having to think. Record the same purchase twice, with the same clicks. Then compare the two scripts, for this there are programs that show differences in colour. Everything that is coloured is different from visit to visit. For each coloured place there are only three possibilities: it is a slip from the server and has to be fetched anew. It is a time stamp that your browser made. Or it is random and does not matter. With this list in your hand the cleaning is half an hour of work and not a day.</p>
<h3>Cleaning a recording by hand, step by step</h3>
<p>Let us clean a small recording together, so that you have done it once in your head. You recorded the purchase of a book: open the page, log in, put it into the basket, pay. In the list there are 38 requests. Take a pencil and go through it four times, each time with a single question.</p>
<p>First pass: whose is it? Behind each request is an address. 14 go to shop.example. 9 go to a service that counts visitors. 6 to one that delivers fonts. 5 to an advertising network, 4 to a map. You cross out the 24 that do not belong to you. You have no permission to test those, and their speed is not your subject. 14 are left.</p>
<p>Second pass: what kind of thing is it? Of the 14, 8 are pictures and styles. Do they come from the same server as the shop? In this case yes, so they stay, but you put them together in one batch, as the browser does. If they came from a different server for files, you would leave them out. What remains are 6 real steps: page, login form, login, book, basket, payment.</p>
<p>Third pass: what is from yesterday? You look at what is being sent in the 6 steps. In the login there is csrf=9f2c, in the basket there is cartId=88213, in the payment there is a time, 1796329827. The first two came from an answer beforehand. You look for 9f2c in the answers above it and find it in the login form. You look for 88213 and find it in the answer to the basket. Each gets a line that fetches it anew. The time was made by the browser itself. You replace it with Date.now().</p>
<p>Fourth pass: what is only from me? asha, pass123, book number 17. If 200 users all buy book 17 as asha, the server has the answer ready after the second one, and your test is far too easy. So there is a list of customers and a list of books.</p>
<p>At the end you put in what a camera cannot know: pauses between the steps, a check after each one, a goal. From 38 requests there are now 6 steps with about 60 lines, and you can explain each of them. It took perhaps 40 minutes. Without the recording it would have been three hours, since you would have had to find out each address yourself. Without the cleaning it would have been five minutes, and worth nothing.</p>
''', kw=['k6 Studio', 'HAR file', 'har-to-k6', 'openapi-to-k6', 'record user journey', 'correlation rules'])

K.lesson('pw', 'Moving a Playwright test to k6', f'''
<h3>The recipe in another kitchen</h3>
<p>You move to a different country and take your favourite recipe with you. The dish remains the same. The steps are the same. But the oven has different numbers, the flour is called something else, and the pan is in a different cupboard. After an evening you have got used to it.</p>
<p>Playwright is a tool with which people test whether a page works. Many teams have hundreds of such tests. The browser module of k6 was deliberately built so that the commands are nearly the same. So you do not have to throw anything away. You take the recipe with you into the other kitchen.</p>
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
<h3>Comparing the two line by line</h3>
<p>Put them next to each other. page.goto is the same in both. page.locator(&rsquo;#menu li&rsquo;) is the same. That is the dish.</p>
<p>What is different is the kitchen round it. With Playwright it says test(&rsquo;...&rsquo;, async ({{ page }}) => ...). Somebody hands you a finished page. With k6 you get it yourself, <code>browser.newPage()</code>, and you clean up yourself, page.close() in finally. With Playwright the options are in a separate file. Here they are in the script, and there is the note about the browser.</p>
<p>And the most important difference is in the last line. With Playwright it says expect(...).toHaveCount(6). If there are only five, the test is over, red. With k6 it says check(...). If there are only five, a cross is made, and it goes on. You know why: with one visitor you want to know whether it is right. With 1,000 you want to know how often.</p>
<p>There is one trap in it. expect in Playwright waits. It looks again and again for a few seconds, until there are six. count() in k6 looks once, right now. If the list is still being built up, it says 4. So wait for the last element first, for example with locator.waitFor(), and count only then.</p>
{table(['Playwright', 'k6 browser'], [
    ["<code>test('name', async ({ page }) =&gt; ...)</code>", '<code>export default async function ()</code> with <code>browser.newPage()</code>'],
    ['<code>expect(...)</code> from @playwright/test', '<code>check()</code>, or expect from the jslib k6-testing library'],
    ['projects for browsers', 'Chromium only'],
    ['several browser contexts at once', 'one context at a time, close it before opening the next'],
    ['playwright.config workers', 'VUs, scenarios and executors'],
    ['pass or fail per test', 'thresholds on checks and web vitals']])}
<h3>Which of the tests should you take with you</h3>
<p>Not all of them. You have 300 Playwright tests, and most of them check small things: whether the error message is in red, whether the date is in the right format. For these questions you do not need any load. Choose the three to five journeys with which your company earns its money, or because of which the telephone rings when they do not work. Take these with you.</p>
<p>And leave the others where they are. The two tools have different tasks. Playwright asks with every change, &ldquo;Does it still work?&rdquo;, with one visitor, in three browsers. k6 asks, &ldquo;Does it still work when it is full?&rdquo; Whoever wants to do everything with one of the two usually does both badly.</p>
{see('playwright', 'pw-locators', 'Playwright subject: locators and web first assertions', 'The getByRole and getByLabel ideas used by k6 browser come from Playwright. Learn them in depth there.')}
''', kw=['Playwright to k6', 'migrate Playwright', 'k6 browser vs Playwright', 'browser context limit'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Create a starter with k6 new and run it.</p>',
    '<p>Record a journey in k6 Studio or convert a HAR file, then remove third party requests.</p>',
    '<p>Add correlation and data rules, generate API clients with openapi-to-k6, migrate Playwright tests.</p>',
    '<p>Keep a team template for k6 new and a shared library of page objects and API clients.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We have recorded it, so the test is ready.&rdquo; This sentence is the reason for a large part of all the useless load tests in the world. A recording that has not been cleaned up measures how quickly your server refuses 500 people with the same old slip. It has no goal, since a camera does not know what it is supposed to find out. It has pauses that suit exactly one person on one day. And it has no check, so nobody notices.</p>
<p>The recording is the raw material. It saves you typing. It does not save you thinking.</p>
<h3>A second example: the recipe from a cookery programme</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>You watch a cook on television and want to cook the same thing. You film the programme. In the film he puts in the onions at 4:12, and at 4:30 he takes a finished dish out of the oven. Nobody can do this in 18 seconds. They had prepared one.</p>
<p>If you copied the film exactly, you would put your onions in and take them out again after 18 seconds, raw. This happens with recordings too. You recorded the purchase, and in your browser the pictures were already in the cache from the day before. So the recording does not contain any requests for them. The script therefore plays a visitor who has been here before. If most of your visitors are new, you are missing 60 requests per visit, and your test is far too easy.</p>
<p>So always record in a private window, in which nothing has been saved. And ask yourself about each part of the recording, &ldquo;Was this really so, or was it prepared?&rdquo; This applies to television programmes, and it applies to HAR files.</p>
''', kw=['beginner to expert', 'script creation skills'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a journey through any shop that you like, up to but not including the payment. Open the network view of your browser in a private window and watch how many requests are made with each click. Write down four numbers: how many altogether, how many to the shop itself, how many to others, how many pictures. Do not send any load anywhere, you are only looking.</p>
<p>Then think about which of the four ways from the first table you would choose for this shop, and why. And for one of the requests find out where a value in it comes from that looks like a slip from the machine. If you have found it, set the animation once to the right way and once to the wrong one, and say aloud which of the two a raw recording is.</p>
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
