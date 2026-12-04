# Browser testing 10.1: the k6 browser module. Facts from the Grafana k6 documentation (using-k6-browser: the browser
# module drives Chromium through the Chrome DevTools Protocol, a scenario must set options.browser.type 'chromium',
# the default function is async, browser.newPage() opens a page in its own incognito context, await page.close() in a
# finally block, K6_BROWSER_HEADLESS defaults to true, K6_BROWSER_EXECUTABLE_PATH, K6_BROWSER_ARGS; page methods goto,
# locator, getByRole, getByLabel, getByText, fill, click, waitForNavigation, screenshot, throttleNetwork with
# networkProfiles; recommended practices: robust selectors, page.waitForTimeout instead of sleep; metrics: web vitals
# browser_web_vital_lcp, inp, cls, fcp, ttfb, browser_http_req_duration and browser_http_req_failed; Google
# suggests the 75th percentile), web.dev Web Vitals limits, checked December 2026. Runs use real Chromium.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs

K = Kit()
BR = "options: { browser: { type: 'chromium' } }"

K.lesson('what', 'A real browser inside k6', f'''
{talk('Protocol tests send requests straight to the server, like ordering food by phone. They never see how the page looks. But users feel the page, not the API. A page can get fast answers from the server and still show a blank white screen for three seconds while JavaScript loads. The k6 browser module starts a real Chromium browser, clicks and types like a person, and reports what the user would feel, such as when the biggest picture appeared and how fast a click got a response.')}
{wwh('k6/browser drives Chromium through the Chrome DevTools Protocol, with an API close to Playwright.',
     'Front end time is often most of what a user waits for. Web vitals catch slow rendering, layout jumps and slow clicks that protocol tests cannot see.',
     'Add a scenario with options.browser.type set to chromium, make the default function async, open a page, act on it, and close it in finally.')}
{viz('k6vitals')}
''', kw=['k6 browser', 'k6/browser', 'Chromium', 'front end performance', 'web vitals'])

K.lesson('setup', 'Setting up browser tests', f'''
{talk('The browser module is built into k6, but it needs a Chromium based browser on the machine. On a laptop with Google Chrome installed, k6 finds it on its own. On a server or in CI, either install Chromium or use the k6 Docker image tagged with-browser, which already contains one. These environment variables change how the browser starts.')}
{table(['Variable', 'What it does'], [
    ['<code>K6_BROWSER_HEADLESS</code>', 'true by default, so no window opens. Set false to watch the browser work.'],
    ['<code>K6_BROWSER_EXECUTABLE_PATH</code>', 'the path to a Chrome or Chromium binary when k6 cannot find it.'],
    ['<code>K6_BROWSER_ARGS</code>', 'extra Chromium flags, for example no-sandbox inside a container that runs as root.'],
    ['<code>K6_BROWSER_DEBUG</code>', 'prints the DevTools messages, for hard problems.']])}
{ostabs([
    ('Windows', term('PowerShell: watch the browser while the test runs', '$env:K6_BROWSER_HEADLESS="false"; k6 run browser.js')),
    ('macOS and Linux', term('Terminal: watch the browser while the test runs', 'K6_BROWSER_HEADLESS=false k6 run browser.js')),
    ('Docker', term('Terminal: the with-browser image already has Chromium', 'docker run --rm -i grafana/k6:2.4.0-with-browser run - <browser.js')),
])}
{note('The with-browser image is about 367 MB compressed against about 36 MB for the plain image, as measured on Docker Hub for v2.4.0. Use it only for jobs that run browser tests.', 'tip')}
''', kw=['browser setup', 'K6_BROWSER_HEADLESS', 'K6_BROWSER_EXECUTABLE_PATH', 'with-browser Docker image', 'Chromium install'])

K.lesson('first', 'Your first browser test', f'''
{talk('This test opens the Bytes Cafe home page, clicks the Say hello button, checks the greeting, then logs in through the real form. Every browser call returns a promise, so each one is awaited. The page is closed in a finally block, which the docs recommend so the last page can finish reporting its web vitals even when a step fails.')}
{k6('br-first', 'Open the cafe, click a button, log in', """
import { browser } from 'k6/browser';
import { check } from 'k6';

export const options = {
  scenarios: {
    ui: {
      executor: 'shared-iterations',
      """ + BR + """,          ## required: this scenario uses a browser
    },
  },
};

export default async function () {                       ## async, because every page call is awaited
  const page = await browser.newPage();
  try {
    await page.goto('http://localhost:3333/');
    await page.getByRole('button', { name: 'Say hello' }).click();
    const msg = await page.locator('#msg').textContent();
    check(msg, { 'greeting shown': (t) => t === 'Welcome to Bytes Cafe' });

    await page.goto('http://localhost:3333/login');
    await page.getByLabel('Username').fill('asha');       ## find inputs by their label, like a person
    await page.getByLabel('Password').fill('pass123');
    await Promise.all([page.waitForNavigation(), page.locator('#go').click()]);
    console.log(await page.locator('#who').textContent());
  } finally {
    await page.close();                                   ## always close, even after an error
  }
}
""", cut=None, expect='Signed in as asha', lab=False)}
{deep('why browser_http_req_failed is not 0 here', '<p>Look at browser_http_req_failed in the summary. One request failed, yet the test passed. A real browser asks for /favicon.ico on its own, and the cafe has none, so it gets a 404. Protocol tests never send that request. This is a small taste of what a browser test shows: the requests the page really makes, including ones nobody wrote in a script.</p>')}
''', kw=['browser test example', 'browser.newPage', 'page.goto', 'getByRole', 'getByLabel', 'page.close finally'])

K.lesson('select', 'Finding elements the robust way', f'''
{talk('A selector tells the browser which element to use. A selector like div > div:nth-child(3) > button breaks the day a designer adds a banner. The docs recommend user facing attributes such as roles, labels and ARIA names, or a data-test attribute that exists only for tests. These rarely change when the page is restyled.')}
{table(['Way to find', 'Example', 'Strength'], [
    ['getByRole', "<code>page.getByRole('button', { name: 'Say hello' })</code>", 'matches what the user sees and what screen readers use'],
    ['getByLabel', "<code>page.getByLabel('Username')</code>", 'form fields by their label text'],
    ['getByText', "<code>page.getByText('Welcome')</code>", 'visible text'],
    ['getByTestId', "<code>page.getByTestId('order-btn')</code>", 'a data-testid attribute made for tests'],
    ['locator with CSS', "<code>page.locator('#go')</code>", 'ids that do not change are fine'],
    ['locator with XPath', "<code>page.locator('//button[text()=\"Log in\"]')</code>", 'works, but long XPath paths break easily']])}
{steps('Waiting the right way', [
    'Locators wait for the element to be ready before click or fill, so you rarely need manual waits.',
    'Wrap a click that changes the page in Promise.all with page.waitForNavigation().',
    'Use page.waitForTimeout() for think time. sleep() blocks the whole browser event loop.',
    'Use page.waitForSelector() or locator.waitFor() when something appears later.'])}
''', kw=['selectors', 'locators', 'getByRole', 'getByTestId', 'waitForNavigation', 'waitForTimeout vs sleep'])

K.lesson('slow', 'What a slow network does to users', f'''
{talk('Your office Wi-Fi is fast. Many users are on a crowded train with a weak mobile signal. page.throttleNetwork() slows the browser down to a known profile, and page.throttleCPU() copies a cheaper phone. Run the same page with Slow 3G and watch the web vitals move.')}
{k6('br-slow', 'The cafe home page on Slow 3G', """
import { browser, networkProfiles } from 'k6/browser';

export const options = {
  scenarios: {
    ui: { executor: 'shared-iterations', """ + BR + """ },
  },
  thresholds: {
    browser_web_vital_lcp: ['p(75)<2500'],               ## the web.dev limit for a good LCP
  },
};

export default async function () {
  const page = await browser.newPage();
  try {
    await page.throttleNetwork(networkProfiles['Slow 3G']);   ## a weak mobile signal
    await page.goto('http://localhost:3333/');
  } finally {
    await page.close();
  }
}
""", cut='summary', expect='browser_web_vital_lcp', lab=False, why='On the local network the cafe page paints in tens of milliseconds. With Slow 3G, TTFB alone is about 2 seconds, because the profile adds delay to every round trip.')}
''', kw=['throttleNetwork', 'networkProfiles', 'Slow 3G', 'throttleCPU', 'mobile users'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Open a page, click, fill and check text in an async default function.</p>',
    '<p>Use robust locators, waitForNavigation, finally with page.close, and read the web vitals.</p>',
    '<p>Throttle network and CPU, set thresholds on p(75) web vitals per URL, take screenshots on failure.</p>',
    '<p>Build page objects for a large app, mix browser and protocol scenarios, and run browser checks as synthetic monitoring.</p>')}
''', kw=['beginner to expert', 'browser skills'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Scenario</b>: options.browser.type: &#39;chromium&#39; is required. The default function is async.',
    '<b>Page</b>: browser.newPage(), goto, getByRole, getByLabel, locator, fill, click, close in finally.',
    '<b>Setup</b>: Chrome or Chromium on the machine, or grafana/k6:*-with-browser. K6_BROWSER_HEADLESS=false to watch.',
    '<b>Web vitals</b>: LCP, INP, CLS, plus FCP and TTFB. Judge p(75). Good: LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1.',
    '<b>Waits</b>: locators wait on their own. Use page.waitForTimeout for pauses, not sleep.'],
    'Browser testing 10.2: hybrid tests and browser thresholds.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does the k6 browser module control?', ['Firefox', 'A Chromium based browser', 'Safari', 'Node.js'], 1, 'Chromium.', 'Through the Chrome DevTools Protocol.')
K.quiz('e', 'Which option is required in a browser scenario?', ["options.browser.type: 'chromium'", 'vus: 1', 'headless: true', 'exec: browser'], 0, 'Type.', 'Without it, browser.newPage fails.')
K.quiz('e', 'Why is the default function async in a browser test?', ['For speed', 'Browser calls return promises that must be awaited', 'k6 requires it everywhere', 'To use more VUs'], 1, 'Promises.', 'goto, click and fill are awaited.')
K.quiz('m', 'Where should page.close() go?', ['At the top', 'In a finally block', 'In setup()', 'Nowhere'], 1, 'Always runs.', 'So the last page can report its metrics.')
K.quiz('m', 'Which web vital measures how fast the page reacts to a click?', ['LCP', 'CLS', 'INP', 'TTFB'], 2, 'Interaction.', 'Interaction to Next Paint.')
K.quiz('m', 'Which percentile does Google suggest for web vitals?', ['p(50)', 'p(75)', 'p(95)', 'p(99)'], 1, 'Three quarters.', 'So thresholds look like p(75)<2500.')
K.quiz('m', 'Which selector is most robust?', ["page.locator('div > div:nth-child(3) > button')", "page.getByRole('button', { name: 'Log in' })", "page.locator('.btn-x7')", 'The first button on the page'], 1, 'User facing.', 'It survives restyling.')
K.quiz('h', 'Why use page.waitForTimeout instead of sleep in browser tests?', ['It is shorter', 'sleep blocks the event loop, so rendering and network events stop during the pause', 'sleep is removed', 'For thresholds'], 1, 'Async pause.', 'The docs recommend waitForTimeout.')
K.quiz('h', 'A browser test shows browser_http_req_failed above 0, but your script makes no failing request. A likely cause?', ['k6 bug', 'The page itself requests something that fails, such as a missing favicon or a third party script', 'Wrong threshold', 'Headless mode'], 1, 'Real browsers.', 'Check which URL failed.')
K.quiz('x', 'Interview: when would you use the k6 browser module instead of protocol tests?', ['Always', 'To measure what users see and feel, such as web vitals and front end regressions, usually with a few browser VUs alongside protocol load', 'Never', 'Only for API tests'], 1, 'User experience.', 'Browser VUs are expensive, so keep them few.')

K.calc('e', 'LCP samples p(75) = 2.1 s. Is it good by the web.dev limit of 2.5 s? Give the margin in ms.', '400', 'Limit minus value.', ['2.5 s = 2500 ms.', '2.1 s = 2100 ms.', eq('2500 − 2100 = 400 ms to spare')], check=400)
K.calc('e', 'TTFB 300 ms, then 400 ms to draw the first text. When is FCP, in ms?', '700', 'Add.', ['First byte at 300 ms.', 'Plus 400 ms.', eq('700 ms')], check=700)
K.calc('m', 'A browser VU uses about 300 MB of memory. How many fit in 12 GB? Use 1 GB = 1000 MB.', '40', 'Divide.', ['12 GB = 12000 MB.', '÷ 300.', eq('40 browser VUs')], check=40)
K.calc('m', 'A protocol VU uses about 3 MB. How many protocol VUs use the same 12 GB?', '4000', 'Divide.', ['12000 MB.', '÷ 3.', eq('4000')], check=4000)
K.calc('h', 'Slow 3G adds about 2,000 ms to TTFB. A page had LCP 600 ms on fast Wi-Fi. Rough LCP on Slow 3G, assuming only TTFB changes?', '2600', 'Add the delay.', ['600 ms.', '+ 2000 ms.', eq('≈ 2600 ms, now above 2.5 s')], check=2600)
K.calc('h', '20 LCP samples. p(75) by nearest rank is which sample in sorted order?', '15', '0.75 × n.', ['0.75 × 20 = 15.', 'Nearest rank takes the 15th.', eq('15th value')], check=15)

K.must('Scenario', "options.scenarios.ui.options.browser.type = 'chromium'. The default function is async.")
K.must('Page flow', 'browser.newPage(), await goto, getByRole or getByLabel, fill, click, then await page.close() in finally.')
K.must('Setup', 'Chrome or Chromium installed, or grafana/k6:2.4.0-with-browser. K6_BROWSER_HEADLESS=false shows the window.')
K.must('Web vitals', 'LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1 are good (web.dev). FCP and TTFB too. Judge p(75).')
K.must('Waits', 'Locators auto wait. Promise.all with waitForNavigation for page changes. waitForTimeout, not sleep.')

T = K.topic(
    slug='k6-browser', topic='k6-browser', step=(10, 'Browser testing', 'k6-p10', 'Measure what users see with a real browser, mix it with protocol load, and create scripts from recordings.', 'Advanced'),
    title='The k6 browser module', short='Browser module', badge='10.1', minutes=50,
    lead='Drive a real Chromium browser from k6: set up the browser on every OS and in Docker, write async page flows with robust locators, read the web vitals LCP, INP, CLS, FCP and TTFB, and see what a slow network does to users.',
    desc='k6 browser module, k6/browser, Chromium, web vitals, LCP, INP, CLS, getByRole, page.goto, K6_BROWSER_HEADLESS, throttleNetwork, front end performance testing',
    summary='Real browser tests with k6/browser, locators and web vitals.',
    keywords=['k6 browser', 'web vitals', 'LCP', 'INP', 'Chromium'],
    recap='<p>The browser module runs Chromium inside k6 and reports what users feel through web vitals. Keep pages closed in finally, use robust locators, and judge vitals at p(75).</p>',
    added='2026-12-03')
