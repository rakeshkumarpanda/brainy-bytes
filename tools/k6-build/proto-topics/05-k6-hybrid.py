# Browser testing 10.2: hybrid tests. Facts from the Grafana k6 documentation (using-k6-browser/recommended-practices/
# hybrid-approach-to-performance: a few browser VUs plus protocol load in one test with scenarios, measure backend and
# frontend together, browser VUs have extra overhead; metrics.md: thresholds per URL such as
# browser_web_vital_inp{url:...}, group tags are not reliably applied to browser metrics, web vitals across page
# navigations since v2.3.0; prevent-too-many-time-series-error: page.on('metric') with tag and urls to group dynamic
# URLs; page-object-model-pattern), checked December 2026. Runs use real Chromium and the Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf

K = Kit()
BR = "options: { browser: { type: 'chromium' } }"

K.lesson('why', 'Load from the back, eyes at the front', f'''
{talk('Picture a restaurant on its busiest night. The kitchen is flooded with orders from delivery apps. Meanwhile one inspector sits at a table as a normal guest and notes how long the food takes and whether the table wobbles. A hybrid test does exactly this. Many cheap protocol VUs put the real load on the servers, and a few browser VUs act as the inspector, measuring what a person sees while the system is busy. The k6 docs recommend this because browser VUs cost far more CPU and memory.')}
{versus('Three ways to test a website', ['Way', 'Load from', 'You learn', 'Cost'], [
    ['Protocol only', 'HTTP VUs', 'server speed under load', 'low'],
    ['Browser only', 'browser VUs', 'user experience, but limited load', 'high'],
    ['Hybrid', 'many HTTP VUs plus a few browser VUs', 'both at once, under real load', 'medium']],
    'Hybrid gives the most useful picture for most websites.')}
<p>Play with the server time below. When protocol load makes the server slow, the browser VU feels it first as a later TTFB, and every later vital moves with it.</p>
{viz('k6vitals', srv=1200)}
''', kw=['hybrid load test', 'protocol and browser', 'frontend and backend together'])

K.lesson('run', 'A hybrid test of the cafe', f'''
{talk('Here the orders scenario hammers the kitchen with 60 heavy orders a second, close to its limit of 100. After one second, a single browser VU opens the home page twice. The thresholds judge both sides: the API p(95), and the home page LCP at p(75) using a URL tag, because the docs warn that group tags are not reliably applied to browser metrics.')}
{k6('hy-run', 'Kitchen under load while a browser user visits', """
import http from 'k6/http';
import { browser } from 'k6/browser';
import { check } from 'k6';

export const options = {
  scenarios: {
    orders: {                                             ## the load: cheap protocol VUs
      executor: 'constant-arrival-rate',
      rate: 60, timeUnit: '1s', duration: '5s',
      preAllocatedVUs: 10, maxVUs: 30,
      exec: 'orders',
    },
    visitor: {                                            ## the inspector: one browser VU
      executor: 'per-vu-iterations',
      vus: 1, iterations: 2,
      startTime: '1s',
      exec: 'visit',
      """ + BR + """,
    },
  },
  thresholds: {
    'http_req_duration{scenario:orders}': ['p(95)<300'],
    'browser_web_vital_lcp{url:http://localhost:3333/}': ['p(75)<2500'],   ## one page, by its URL
  },
};

export function orders() {
  http.get('http://localhost:3333/api/heavy');
}

export async function visit() {
  const page = await browser.newPage();
  try {
    await page.goto('http://localhost:3333/');
    check(await page.locator('#menu li').count(), { 'six dishes shown': (n) => n === 6 });
    await page.waitForTimeout(500);                       ## the visitor reads the menu
  } finally {
    await page.close();
  }
}
""", cut='summary', expect='browser_web_vital_lcp', lab=False)}
{note('The home page is plain HTML, so its LCP stays low even while the kitchen is busy. On a real site the page also calls the same busy APIs, and the hybrid test shows how much of the server slowdown reaches the screen.', 'tip')}
''', kw=['hybrid test example', 'browser scenario', 'thresholds per URL', 'scenario tag threshold'])

K.lesson('tidy', 'Keeping browser metrics tidy', f'''
{talk('Real pages load images and scripts with changing URLs, for example /product/123 and /product/124, or URLs with a cache buster. Each unique URL becomes its own time series, and a big test can hit a too many time series error. page.on(&#39;metric&#39;) lets you group URLs that match a pattern under one name.')}
{conf('Group dynamic URLs under one name (from the k6 docs pattern)', """page.on('metric', (metric) => {
  metric.tag({
    name: 'product page',
    matches: [
      { url: /^https:\\/\\/shop\\.example\\.com\\/product\\/\\d+$/, method: 'GET' },
    ],
  });
});""", 'javascript')}
{steps('Habits that keep browser tests stable', [
    'Few browser VUs, usually 1 to 10, and many protocol VUs.',
    'Thresholds on web vitals per URL, judged at p(75).',
    'Page objects: a class per page with its locators and actions, so a UI change is fixed in one place.',
    'Take a screenshot in a catch block when a step fails, and save it with the run.',
    'Close every page in finally, so the last page reports its vitals.'])}
''', kw=["page.on('metric')", 'too many time series', 'page object model', 'stable browser tests'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Run one browser scenario next to one protocol scenario.</p>',
    '<p>Set thresholds per scenario and per URL, and keep browser VUs few.</p>',
    '<p>Use page objects, metric grouping and screenshots on failure.</p>',
    '<p>Make hybrid tests the standard release gate, with web vital SLOs agreed with the front end team.</p>')}
''', kw=['beginner to expert', 'hybrid skills'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Hybrid</b>: many protocol VUs make the load, a few browser VUs measure what users see.',
    '<b>Scenarios</b> hold both, each with its own exec, executor and, for the browser, options.browser.type.',
    '<b>Thresholds</b>: per scenario for HTTP, per URL tag for web vitals. Group tags are not reliable on browser metrics.',
    '<b>Tidy metrics</b>: page.on(&#39;metric&#39;) with metric.tag groups dynamic URLs.',
    '<b>Stable tests</b>: page objects, finally with page.close, screenshots on failure.'],
    'Browser testing 10.3: record scripts and move from Playwright.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is a hybrid test?', ['Two separate tests', 'Many protocol VUs for load plus a few browser VUs to measure the user view', 'A test in two languages', 'A cloud and local test'], 1, 'Both.', 'In one k6 run with scenarios.')
K.quiz('e', 'Why only a few browser VUs?', ['k6 limits them to 1', 'Each browser VU needs much more CPU and memory', 'They are inaccurate', 'They are slow to write'], 1, 'Cost.', 'Protocol VUs are cheap.')
K.quiz('m', 'How do you set a threshold for one page’s LCP?', ["browser_web_vital_lcp{url:https://site/page}", 'lcp_page', "group_duration{group:::page}", 'It is not possible'], 0, 'URL tag.', 'The docs show this form.')
K.quiz('m', 'Why not use group tags for browser thresholds?', ['Groups are removed', 'The docs say group tags are not reliably applied to browser metrics', 'They are slower', 'They need extensions'], 1, 'Reliability.', 'Use URL tags.')
K.quiz('m', 'What does page.on(&#39;metric&#39;) help with?', ['Speed', 'Grouping many dynamic URLs under one name to avoid too many time series', 'Retries', 'Screenshots'], 1, 'Tidy.', 'metric.tag with name and matches.')
K.quiz('m', 'Where do you threshold only the HTTP requests of the orders scenario?', ["'http_req_duration{scenario:orders}'", "'orders_duration'", "'http_req_duration.orders'", "'scenario:orders'"], 0, 'Scenario tag.', 'k6 adds the scenario tag to every metric.')
K.quiz('m', 'What is a page object?', ['A k6 metric', 'A class per page holding its locators and actions', 'A screenshot', 'A JSON file'], 1, 'One place per page.', 'A UI change is fixed once.')
K.quiz('h', 'The API p(95) passes but LCP fails in a hybrid test. What might it mean?', ['k6 is wrong', 'The front end is the bottleneck, for example heavy scripts or images, not the server', 'The thresholds are swapped', 'Nothing'], 1, 'Front end.', 'This is exactly what hybrid tests reveal.')
K.quiz('h', 'Why do web vitals averages change after upgrading to k6 v2.3+ for multi page flows?', ['A bug', 'Intermediate pages in the same tab now add samples too', 'Lower precision', 'Different browser'], 1, 'More samples.', 'Use URL thresholds per page.')
K.quiz('x', 'Interview: design a release gate for an online shop’s checkout.', ['One browser VU', 'A hybrid test: arrival rate HTTP scenarios at peak rates, a few browser VUs running the checkout UI, thresholds on API p(95), errors and checkout page LCP and INP at p(75), run in CI before release', 'Only unit tests', 'Only Lighthouse'], 1, 'Both sides.', 'Agree the numbers with both teams.')

K.calc('e', 'Load generator has 16 GB. Keep 4 GB for the system. A browser VU needs 400 MB. How many browser VUs fit? Use 1 GB = 1000 MB.', '30', 'Free ÷ per VU.', ['16 − 4 = 12 GB = 12000 MB.', '÷ 400.', eq('30')], check=30)
K.calc('e', 'Hybrid test: 500 protocol VUs and 5 browser VUs. What percent of VUs are browsers? 1 decimal.', '1.0', 'Share.', ['505 VUs in total.', '5 ÷ 505.', eq('≈ 1.0%')], check=500 / 505, tol=0.05)
K.calc('m', 'A browser VU visit takes 6 s. With 4 browser VUs for 10 minutes, about how many visits?', '400', 'VUs × time ÷ visit.', ['600 s per VU.', '600 ÷ 6 = 100 visits each.', eq('4 × 100 = 400')], check=400)
K.calc('m', 'The kitchen serves at most 100 a second and the test sends 60. What is the load as a percent of capacity?', '60', 'Divide.', ['60 ÷ 100.', '= 0.6.', eq('60%')], check=60)
K.calc('h', 'LCP p(75) is 2.2 s with no load and 3.1 s under load. How many ms did load add?', '900', 'Subtract.', ['3.1 s = 3100 ms.', '2.2 s = 2200 ms.', eq('900 ms')], check=900)
K.calc('h', 'A product id goes from 1 to 5,000. Without grouping, how many URL series for one metric? With one group?', '5000', 'One per URL.', ['Each id is a new URL.', '5000 series, grouping makes it 1.', eq('5000 versus 1')], check=5000)

K.must('Hybrid', 'Many protocol VUs make the load, 1 to 10 browser VUs measure the user view, in one test.')
K.must('Scenarios', 'One scenario per side, each with exec. The browser one sets options.browser.type.')
K.must('Thresholds', "'http_req_duration{scenario:orders}' and 'browser_web_vital_lcp{url:...}': ['p(75)<2500'].")
K.must('Tidy metrics', "page.on('metric', m => m.tag({ name, matches: [{ url: /regex/ }] })) groups dynamic URLs.")
K.must('Stable tests', 'Page objects, page.close in finally, screenshots on failure.')

T = K.topic(
    slug='k6-hybrid', topic='k6-hybrid', step=(10, 'Browser testing', 'k6-p10', 'Measure what users see with a real browser, mix it with protocol load, and create scripts from recordings.', 'Advanced'),
    title='Hybrid tests: browser plus protocol load', short='Hybrid tests', badge='10.2', minutes=35,
    lead='Combine many cheap protocol VUs with a few browser VUs in one test, judge both sides with thresholds per scenario and per URL, and keep browser metrics tidy and tests stable.',
    desc='k6 hybrid test, browser and HTTP together, web vitals threshold per URL, scenario tag threshold, page.on metric, too many time series, page object model',
    summary='Protocol load plus a few browser VUs, with thresholds for both.',
    keywords=['hybrid test', 'browser VUs', 'web vitals thresholds', 'page objects'],
    recap='<p>A hybrid test loads the servers with protocol VUs and watches the user view with a few browser VUs, judging both with thresholds in one run.</p>',
    added='2026-12-03')
