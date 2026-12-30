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
<h3>A full house and one honest guest</h3>
<p>A new theatre is to be opened. The manager wants to know what it feels like to be a visitor when it is sold out. She has two ideas, and both have a catch.</p>
<p>The first: she invites one friend, puts her in row 8, and asks what it was like. &ldquo;Wonderful! I got my drink at once, and in the toilets there was nobody at all.&rdquo; Of course. She was alone.</p>
<p>The second: she hires 900 critics, and each one is to write a detailed report. This would give a true picture. It would cost a fortune, and nobody could read 900 reports.</p>
<p>The third idea is the right one. She fills the theatre with 899 people who are given a free ticket. They do not have to write anything. They only have to be there, queue, order drinks, go to the toilet. And in row 8 sits one friend with a notebook. Now she writes, &ldquo;I waited for 14 minutes for a drink, and when I came back, the second act had already begun.&rdquo;</p>
<h3>The two kinds of user</h3>
<p>In k6 the 899 are the protocol users. They are cheap. Each only sends requests and needs hardly any memory. They provide the crowd. The friend with the notebook is a browser user. He is expensive, and there are only one or two of them. He does not provide any load. He is there to feel something.</p>
<p>Such a test is called a hybrid test, a mixture of both. It answers a question that neither of the two can answer alone: what does a person see on their screen while 5,000 others are using the system?</p>
{versus('Three ways to test a website', ['Way', 'Load from', 'You learn', 'Cost'], [
    ['Protocol only', 'HTTP VUs', 'server speed under load', 'low'],
    ['Browser only', 'browser VUs', 'user experience, but limited load', 'high'],
    ['Hybrid', 'many HTTP VUs plus a few browser VUs', 'both at once, under real load', 'medium']],
    'Hybrid gives the most useful picture for most websites.')}
<h3>Where the two worlds meet</h3>
{viz('k6vitals', srv=1200)}
<p>You know this animation from the last chapter. This time the server time is set to 1,200 milliseconds, since there is a crowd. Look at what happens. The first byte comes at 1.2 seconds, and this alone is rated as &ldquo;needs improvement&rdquo;. The heading comes at 1.6, the picture at 2.2. The limit for LCP is 2.5. So there are still 0.3 seconds left.</p>
<p>Now move the server time up further, to 1,600. LCP jumps over the limit, although nobody has changed anything about the page. The pictures are just as large, and the program is the same. Every millisecond that the server needs longer is added to everything that comes after it. This is how load on the server turns into a feeling for the visitor.</p>
<p>And the other way round it is just as instructive. If the page is slim, with 200 for the text and 200 for the picture, then the server may take up to 2.1 seconds, and it is still good. A heavy page has no reserves. A slim one forgives the server a bad evening.</p>
''', kw=['hybrid load test', 'protocol and browser', 'frontend and backend together'])

K.lesson('run', 'A hybrid test of the cafe', f'''
<h3>The evening on which everything comes together</h3>
<p>At Bytes Cafe we now do exactly that. In the kitchen 60 heavy dishes per second are ordered. The kitchen can manage 100, so it is 60 per cent busy. After one second a visitor comes in, sits down by the window and looks at the page twice.</p>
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
<h3>Two scenarios, two functions</h3>
<p>You know everything in this script already. The first scenario, orders, is an arrival rate with protocol users. The second, visitor, has one user with two rounds, begins after one second and has the note about the browser. Each one has its own function.</p>
<p>The start after one second has a reason. The crowd should be there first. If the visitor came at second zero, he would be entering an empty restaurant and would write a report about it.</p>
<p>And there are two rules, one for each side. The orders have to be finished within 300 milliseconds, in 95 out of 100 cases. And for the visitor the page has to be there within 2.5 seconds, in three out of four cases. Only if both are green is the evening a success.</p>
<h3>Reading the double report</h3>
<p>First the kitchen: 301 orders, 59.5 per second, p(95) is 61.32 milliseconds. A dish takes 60. So hardly anybody had to wait. At 60 per cent the kitchen is relaxed.</p>
<p>Then the visitor: LCP 30 milliseconds. Exactly as quick as in the last chapter, when he was alone. So the crowd in the kitchen did not disturb him. In both rounds he saw six dishes.</p>
<p>Is this a good result? For the cafe, yes. But go one step further and ask why it is so. The start page of the cafe does not need a cook. It is handed over the counter as a finished text. The orders occupy the cooks. The two do not get in each other&rsquo;s way at all. If the start page had to ask the kitchen for the menu, it would look different.</p>
<p>So try it for yourself. Set the rate to 110. Then the kitchen is full, the orders pile up, and the first rule goes red. And the visitor? He will presumably still be quick, since he does not need the kitchen. Then change the address of the visitor to one that has to be cooked, and he will suddenly be standing in the queue along with the others. With these two small changes you learn more about how a system is connected than from any drawing.</p>
<p>There is again a &ldquo;failed&rdquo; of 50 per cent in the browser block. You know why: the small picture for the tab that does not exist.</p>
{note('The home page is plain HTML, so its LCP stays low even while the kitchen is busy. On a real site the page also calls the same busy APIs, and the hybrid test shows how much of the server slowdown reaches the screen.', 'tip')}
<h3>Where you put your own computer</h3>
<p>One practical point. The crowd and the visitor are running on the same machine here. With 60 requests per second this does not matter. With 5,000 it does: the machine is busy with making load, and the browser on it becomes slow, not because of the server but because of its neighbours. Then you write in your report that the page takes four seconds, and it is not true. For large tests put the visitor on a computer of its own. This is like in the theatre: the friend with the notebook should not also have to sell the drinks.</p>
<h3>Calculate what the visitor will feel</h3>
<p>Before you change the rate yourself, let us calculate what should happen. With this the experiment turns into a check, and you learn more.</p>
<p>The kitchen can do 100 per second. With a rate of 60 it is 60 per cent busy, and the orders take 60 milliseconds, as you have seen. Now set the rate to 110. Every second ten orders too many come. After five seconds 50 are waiting. Whoever comes last has to wait until 50 dishes have been cooked, and that takes half a second. So p(95) for the orders should be around 500 milliseconds, and the rule of 300 is broken.</p>
<p>Now the visitor. As long as he only looks at the start page, he waits in front of the counter and not in front of the kitchen. LCP remains at about 30 milliseconds. Suppose that you now change the page so that it asks the kitchen for the dish of the day before it shows anything. Then his first byte comes after his own dish has been cooked, and he has to queue like everybody else: 30 + 500 = 530 milliseconds. That is still far below 2.5 seconds. He would hardly notice it.</p>
<p>And with a page that asks the kitchen five times, one after the other? 5 × 500 = 2,500, plus 30. Now the second rule is broken too, and with the same kitchen and the same crowd. The only difference is how the page was built.</p>
<p>This is a small calculation with a great consequence. The same slowness of the server is multiplied by the number of questions that a page asks one after the other. This is why two pages of the same shop react so differently on the same evening. One asks once and is a little slower. The other asks twelve times and is dead. A protocol test that only measures the individual question would report the same 500 milliseconds for both.</p>
<p>If you now carry out the experiment, compare your number with the calculated one. If they are close together, you have understood how the kitchen, the counter and the window belong together. If they are not, look for what you left out. Usually it is a second queue that you did not know about.</p>
''', kw=['hybrid test example', 'browser scenario', 'thresholds per URL', 'scenario tag threshold'])

K.lesson('tidy', 'Keeping browser metrics tidy', f'''
<h3>The guest book with a million pages</h3>
<p>A hotel keeps a guest book. For each room there is one page on which the guests write whether they liked it. This works well with 80 rooms. Then somebody has the idea of starting a new page for each stay. After one year there are 25,000 pages with one sentence each. Nobody can say any more how the guests like room 12.</p>
<p>A real page fetches many files. /product/123, /product/124, picture.jpg?v=8837261. Each address is a little different. k6 keeps a page of its own for each one. After an hour there are 50,000 pages with one number each, the memory fills up, and k6 says, &ldquo;too many time series&rdquo;.</p>
<p>You know this problem from the chapter on requests. There you were able to put a name on each request yourself. Here you cannot do so, since it is not you who sends the requests but the browser. So you need somebody at the door who looks at every address and says, &ldquo;This belongs on the page &rsquo;product page&rsquo;.&rdquo;</p>
{conf('Group dynamic URLs under one name (from the k6 docs pattern)', """page.on('metric', (metric) => {
  metric.tag({
    name: 'product page',
    matches: [
      { url: /^https:\\/\\/shop\\.example\\.com\\/product\\/\\d+$/, method: 'GET' },
    ],
  });
});""", 'javascript')}
<h3>Reading the rule</h3>
<p>page.on(&rsquo;metric&rsquo;, ...) means, &ldquo;Every time a measurement comes in, ask me first.&rdquo; Then there is a pattern. It looks frightening, so let us take it apart. <code>^</code> means &ldquo;beginning&rdquo;. Then comes the address, in which every dot and every slash has a backslash in front of it, since they would mean something else otherwise. <code>\\d+</code> means &ldquo;one or more digits&rdquo;. <code>$</code> means &ldquo;end&rdquo;. So: an address that begins with shop.example.com/product/ and then consists only of digits. Everything that fits is put on one page with the name &ldquo;product page&rdquo;.</p>
<p>Try your patterns out before the test. Write three real addresses underneath each other and look at whether they are recognised, and one that should not be. If a pattern does not fit, nothing bad happens at first. It only has no effect, and you notice it an hour later when the memory is full.</p>
{steps('Habits that keep browser tests stable', [
    'Few browser VUs, usually 1 to 10, and many protocol VUs.',
    'Thresholds on web vitals per URL, judged at p(75).',
    'Page objects: a class per page with its locators and actions, so a UI change is fixed in one place.',
    'Take a screenshot in a catch block when a step fails, and save it with the run.',
    'Close every page in finally, so the last page reports its vitals.'])}
<h3>Three of the habits, explained</h3>
<p>&ldquo;Page objects&rdquo;. If the login appears in five tests and the name of the button changes, you have to change it in five places. So you make a file for the login page. In it is written how one finds the fields and what one can do. The tests only say, <code>loginPage.login('asha')</code>. This is the jar with the tomato sauce again.</p>
<p>&ldquo;A screenshot when something fails&rdquo;. In the report it says, &ldquo;Button not found.&rdquo; And? Was the page blank? Was there an advertisement in front of it? Was it in a different language? A picture answers this within one second. It is the most useful line in a browser test. Put it into the catch block, with the time in the file name.</p>
<p>&ldquo;Close in finally&rdquo;. Some of the vital signs are only finished when somebody leaves the page. INP, for example, is the worst reaction during the whole visit. So the browser can only say it at the end. If you do not close the page, it never says it, and in your report there is a 0.</p>
<h3>What a good report from the window looks like</h3>
<p>At the end of a hybrid test you have two kinds of numbers, and it is worth putting them on one page, next to each other. A small table with three columns is enough: the crowd, the kitchen, the window. In the first row, &ldquo;200 orders per second: orders in 70 milliseconds, page after 0.9 seconds.&rdquo; In the second, &ldquo;400: 95 milliseconds, 1.0 seconds.&rdquo; In the third, &ldquo;600: 480 milliseconds, 3.4 seconds.&rdquo;</p>
<p>From this table everybody can read something, including people who have never heard of a percentile. Up to 400 all is well. Between 400 and 600 something breaks. And at the window it breaks more badly than in the kitchen: 5 times slower there turned into 3.4 seconds here, since the page asks several times.</p>
<p>Write one sentence underneath it: &ldquo;Up to 400 orders per second a visitor sees the page after about one second. At 600 every fourth visitor waits for longer than three.&rdquo; Notice how the sentence is put together: how many others are there, what the one visitor sees, and for how many of them this is true. If one of the three is missing, somebody will ask. If all three are there, somebody can decide.</p>
''', kw=["page.on('metric')", 'too many time series', 'page object model', 'stable browser tests'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run one browser scenario next to one protocol scenario.</p>',
    '<p>Set thresholds per scenario and per URL, and keep browser VUs few.</p>',
    '<p>Use page objects, metric grouping and screenshots on failure.</p>',
    '<p>Make hybrid tests the standard release gate, with web vital SLOs agreed with the front end team.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The server is quick, so the page is quick.&rdquo; You can now take this sentence apart. In the chapter on browsers you saw a page with a quick server that took 40 seconds because of a picture. And the opposite is also wrong: &ldquo;The page is quick, I have just looked.&rdquo; You were alone in the theatre.</p>
<p>The full sentence is, &ldquo;While 2,000 people were ordering, the page was there within 1.8 seconds for three out of four visitors.&rdquo; In it are the crowd, the person and the number. If one of the three is missing, ask about it.</p>
<h3>A second example: the registration for the swimming course</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A town puts its swimming courses online. On Saturday at nine registration opens. There are 200 places, and about 1,500 parents are waiting in front of their screens.</p>
<p>The IT department tested the interface: 100 registrations per second, p(95) 180 milliseconds, no errors. On Saturday at nine the telephones start ringing. &ldquo;The page is white!&rdquo; Nobody understands it. On the server everything looks good.</p>
<p>What had happened? On the page there is a calendar that shows how many places are still free. It is built in the browser. For this it asks the server for each of the 60 courses individually. One visitor therefore causes 60 requests before he sees anything at all. 1,500 parents make 90,000 within the first minute. That is 1,500 per second instead of 100. The interface for the registration was tested, and it would have coped. The calendar was not tested, since nobody knew that it existed.</p>
<p>A hybrid test would have found this. The browser user opens the page as a parent does, and in the list of requests there are suddenly 60 calls instead of one. Even with a single user, on a quiet Tuesday, this would have been noticed. Then you build these 60 calls into the protocol scenario as well, and only now is the crowd a real one.</p>
<p>This is the most valuable service of the critic at the window. She does not only tell you how it feels. She also tells you what the other 899 are really doing.</p>
''', kw=['beginner to expert', 'hybrid skills'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go to an event that is well attended, or remember the last one that you were at. Write two short reports about it. One by the organiser: how many came, how many tickets per minute, how many drinks were sold. One by yourself as a visitor: how long did you wait, what did you see, what annoyed you? Look for a point at which the two contradict each other. There is almost always one. This is where a hybrid test looks.</p>
<p>Then set a page in the animation that is still good at a server time of 1,800 milliseconds. How small do the text and the picture have to be? With this you have worked out how much reserve a slim page gives you for a bad evening.</p>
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
