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
<h3>The food critic and the kitchen inspector</h3>
<p>A restaurant gets two visitors on the same evening. The first is from the authorities. He goes straight into the kitchen, looks at the clock and writes: soup ready after 4 minutes, meat after 11, fridge at 5 degrees. Everything is in order. He never saw the dining room.</p>
<p>The second is a food critic. She sits at a table by the window and writes something quite different. &ldquo;I was given the menu after six minutes. The light was so dim that I could not read it. When I wanted to put my glass down, the waiter pushed the table to one side, and the wine ran over my dress. The soup was excellent, by the way.&rdquo;</p>
<p>Both have told the truth about the same restaurant. If you only read the first report, you will never understand why nobody comes back.</p>
<h3>What the tests up to now did not see</h3>
<p>All our tests so far were the man from the authorities. k6 asked for something, the server answered, and the time was stopped. This is the kitchen. What your visitor sees in the browser is the dining room, and there a great deal happens after the answer from the server.</p>
<p>The browser gets a text. It reads it and notices that it needs a file with colours, two fonts, eight pictures and a large piece of JavaScript. It fetches all of them. Then it runs the JavaScript, which perhaps fetches further things. Only then does it draw. The server may have answered after 80 milliseconds, and your visitor looks at a white page for four seconds. In the report by k6 it says 80. In the diary of the visitor it says, &ldquo;Slow.&rdquo;</p>
{wwh('k6/browser drives Chromium through the Chrome DevTools Protocol, with an API close to Playwright.',
     'Front end time is often most of what a user waits for. Web vitals catch slow rendering, layout jumps and slow clicks that protocol tests cannot see.',
     'Add a scenario with options.browser.type set to chromium, make the default function async, open a page, act on it, and close it in finally.')}
<h3>A real browser</h3>
<p>The browser module of k6 starts a real Chromium, the same program that is inside Chrome. It opens the page, waits, clicks, types. And afterwards it reports what a person would have felt. For this there are a few measurements that Google has laid down and that the whole world uses. They are called web vitals, the vital signs of a page.</p>
{viz('k6vitals')}
<h3>The vital signs one after another</h3>
<p>Follow the animation, and imagine that you are sitting in front of the screen.</p>
<p>After 300 milliseconds the first byte arrives. This is TTFB, time to first byte. The screen is still white. The waiter has just taken your order into the kitchen and come back.</p>
<p>After 700 milliseconds there is something to see for the first time, a heading perhaps. FCP, first contentful paint. You know: something is happening here, the page is not broken.</p>
<p>After 1,300 milliseconds the largest thing is there, usually a picture or the main text. LCP, largest contentful paint. Now you feel, &ldquo;The page is there.&rdquo; This is the most important of the four. Up to 2.5 seconds is considered good.</p>
<p>Then you click on something. 96 milliseconds later the screen reacts. INP, interaction to next paint. Up to 200 milliseconds is good. Above this you have the feeling that the button is stuck, and you press again.</p>
<p>There is a fifth one, which the critic with the wine on her dress knows well: CLS. It measures how much things jump around. You want to press &ldquo;Cancel&rdquo;, at this moment an advertisement pushes in at the top, everything slides down, and you press &ldquo;Buy&rdquo;.</p>
<p>Now take the second suggestion, a slow server. Everything moves backwards, since all the others come after the first. Then the third one, heavy JavaScript. TTFB, FCP and LCP remain the same, and only INP becomes bad. Remember this pattern. It tells you which department to go to. If TTFB is already late, go to the kitchen. If TTFB is good and LCP is bad, look at the pictures. If everything is good and INP is bad, look at the program in the browser.</p>
''', kw=['k6 browser', 'k6/browser', 'Chromium', 'front end performance', 'web vitals'])

K.lesson('setup', 'Setting up browser tests', f'''
<h3>The inspector needs a car</h3>
<p>Somebody who is to test how a car drives needs a car. So the browser module needs a browser. If Chrome is installed on your computer, k6 finds it by itself, and you do not have to do anything. On a server, on which nobody ever sits, there usually is none. Then you have to install one, or you take the box from Docker in which one is already included.</p>
{table(['Variable', 'What it does'], [
    ['<code>K6_BROWSER_HEADLESS</code>', 'true by default, so no window opens. Set false to watch the browser work.'],
    ['<code>K6_BROWSER_EXECUTABLE_PATH</code>', 'the path to a Chrome or Chromium binary when k6 cannot find it.'],
    ['<code>K6_BROWSER_ARGS</code>', 'extra Chromium flags, for example no-sandbox inside a container that runs as root.'],
    ['<code>K6_BROWSER_DEBUG</code>', 'prints the DevTools messages, for hard problems.']])}
<h3>The invisible browser</h3>
<p>The first line in the table confuses many. By default the browser runs without a window. This is called headless, without a head. It opens the page, it draws it, it clicks, and you see nothing at all of this. For a server this is right, since there is no screen there. For you, when building the script, it is like driving with a blindfold.</p>
<p>So while you are writing, set K6_BROWSER_HEADLESS to false. A window opens, and you see how the mouse clicks by itself. If the script gets stuck, you see at once why. Perhaps there is a banner with cookies in front of the button. You would have searched for this for an hour in the log.</p>
{ostabs([
    ('Windows', term('PowerShell: watch the browser while the test runs', '$env:K6_BROWSER_HEADLESS="false"; k6 run browser.js')),
    ('macOS and Linux', term('Terminal: watch the browser while the test runs', 'K6_BROWSER_HEADLESS=false k6 run browser.js')),
    ('Docker', term('Terminal: the with-browser image already has Chromium', 'docker run --rm -i grafana/k6:2.4.0-with-browser run - <browser.js')),
])}
<p>The lines look different on each system, since each has its own way of setting such a value. In PowerShell the value stays for as long as the window is open. If you later wonder why a browser keeps popping up, that is the reason.</p>
{note('The with-browser image is about 367 MB compressed against about 36 MB for the plain image, as measured on Docker Hub for v2.4.0. Use it only for jobs that run browser tests.', 'tip')}
<h3>A small word about the security flag</h3>
<p>Under K6_BROWSER_ARGS &ldquo;no-sandbox&rdquo; is mentioned as an example. Chromium normally runs in a kind of playpen, so that a malicious page cannot do anything to the computer. In a Docker box that runs as administrator the playpen sometimes does not work, and then one switches it off. Do this only in such a box and only with your own pages. Never on your own computer because somebody on the internet writes that it &ldquo;helps with an error&rdquo;.</p>
''', kw=['browser setup', 'K6_BROWSER_HEADLESS', 'K6_BROWSER_EXECUTABLE_PATH', 'with-browser Docker image', 'Chromium install'])

K.lesson('first', 'Your first browser test', f'''
<h3>Giving instructions over the telephone</h3>
<p>You are talking to an elderly neighbour on the telephone, and he is sitting in front of his computer. &ldquo;Open the page. Is it there? Good. Do you see the button with &rsquo;Say hello&rsquo;? Click on it. What does it say now?&rdquo; You always wait until he has said &ldquo;Yes&rdquo; before you say the next thing. If you gave all the instructions in one breath, he would be clicking on a button that is not there yet.</p>
<p>The word await in the script is this waiting. &ldquo;Open the page, and I will wait until you have it.&rdquo; In the earlier scripts this was not needed, since http.get waited by itself. With a browser there is so much going on at the same time that you have to say it.</p>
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
<h3>Going through the script like the conversation</h3>
<p>At first there are the options. A browser test needs a scenario, and in it there has to be a note that a browser is wanted. The short form with vus: 1 does not work here. If you forget the note, k6 says that it cannot find a browser.</p>
<p>Then a new page is opened, a tab. It goes to the start page of the cafe. It looks for a button with the name &ldquo;Say hello&rdquo; and clicks on it. It reads what is written in the field and compares it with &ldquo;Welcome to Bytes Cafe&rdquo;.</p>
<p>Then it goes to the login page. getByLabel(&rsquo;Username&rsquo;) means, &ldquo;the field next to which it says Username.&rdquo; This is how a person looks for it too. fill types something in.</p>
<p>The line with Promise.all needs an explanation. After the click a new page is loaded. If you first clicked and then said, &ldquo;Now wait until a new page comes,&rdquo; it might already be there, and you would be waiting for a second one that never comes. So both are started at the same time: &ldquo;Watch out for a new page, and then click.&rdquo; This is like at the bus stop. You put out your hand before the bus is there.</p>
<p>And at the end is finally. This means, &ldquo;No matter what has happened, do this last.&rdquo; The page is closed even if something has gone wrong in the middle. Otherwise open browser windows would remain, and after 50 rounds the memory would be full.</p>
<h3>A surprise in the report</h3>
<p>Let us look at the numbers. FCP and LCP are around 27 milliseconds, since everything is on your own computer. The check is green, and at the end it says &ldquo;Signed in as asha&rdquo;. So it worked, exactly as with the form in the chapter on logging in, only that this time we did not have to do anything about the hidden csrf value. The browser sent it along, as it does with every person.</p>
<p>But look at browser_http_req_failed: 20 per cent, one out of five. What is going on?</p>
{deep('why browser_http_req_failed is not 0 here', '<p>Look at browser_http_req_failed in the summary. One request failed, yet the test passed. A real browser asks for /favicon.ico on its own, and the cafe has none, so it gets a 404. Protocol tests never send that request. This is a small taste of what a browser test shows: the requests the page really makes, including ones nobody wrote in a script.</p>')}
<p>This is a pleasant surprise. We found something that nobody was looking for. It is only a small picture that is missing. But in a real page it could be a script that has not existed for months, and because of which every visitor waits for an additional 300 milliseconds. A protocol test could never have found this, since it only asks for what you tell it to ask for.</p>
''', kw=['browser test example', 'browser.newPage', 'page.goto', 'getByRole', 'getByLabel', 'page.close finally'])

K.lesson('select', 'Finding elements the robust way', f'''
<h3>&ldquo;The blue house next to the bakery&rdquo;</h3>
<p>You are explaining to somebody how to get to you. You can say, &ldquo;The third house on the left, second door.&rdquo; Next year a new house is built, and now your guests ring the neighbour&rsquo;s bell. Or you say, &ldquo;The house with the name plate &rsquo;Panda&rsquo;.&rdquo; This is still right even if they build ten new houses.</p>
<p>With pages it is the same. In order to click a button, the browser has to find it. You can describe where it is: the third button in the second box. Or you can say what it is: the button on which it says &ldquo;Order&rdquo;. Designers move boxes around every week. The word on the button changes once in three years.</p>
{table(['Way to find', 'Example', 'Strength'], [
    ['getByRole', "<code>page.getByRole('button', { name: 'Say hello' })</code>", 'matches what the user sees and what screen readers use'],
    ['getByLabel', "<code>page.getByLabel('Username')</code>", 'form fields by their label text'],
    ['getByText', "<code>page.getByText('Welcome')</code>", 'visible text'],
    ['getByTestId', "<code>page.getByTestId('order-btn')</code>", 'a data-testid attribute made for tests'],
    ['locator with CSS', "<code>page.locator('#go')</code>", 'ids that do not change are fine'],
    ['locator with XPath', "<code>page.locator('//button[text()=\"Log in\"]')</code>", 'works, but long XPath paths break easily']])}
<h3>From the top to the bottom</h3>
<p>The table is sorted by strength. At the top is getByRole. It asks for the role and the name, &ldquo;a button that is called &rsquo;Say hello&rsquo;&rdquo;. This is also how programs that read out a page to blind people find it. If your test cannot find the button in this way, a blind person cannot find it either. So with this you check something else for free.</p>
<p>getByLabel is the right way for input fields. getByText is for everything that one can read. getByTestId is an agreement with the developers: they put a small mark on it which exists only for tests. This is very reliable, and it needs somebody who puts the marks there.</p>
<p>At the bottom are the long paths. They are what you get when you right-click in the browser and choose &ldquo;Copy XPath&rdquo;. It looks precise and works at once. In two weeks it is broken. Whoever has looked after such a test for half a year never does it again.</p>
{steps('Waiting the right way', [
    'Locators wait for the element to be ready before click or fill, so you rarely need manual waits.',
    'Wrap a click that changes the page in Promise.all with page.waitForNavigation().',
    'Use page.waitForTimeout() for think time. sleep() blocks the whole browser event loop.',
    'Use page.waitForSelector() or locator.waitFor() when something appears later.'])}
<h3>Waiting without counting seconds</h3>
<p>Beginners write a pause of three seconds after each click, &ldquo;so that the page has time&rdquo;. If it takes 0.4 seconds, you are wasting 2.6. If it takes 3.1, the test fails. Both are bad. k6 waits by itself until a button is there and can be clicked. So you do not have to guess.</p>
<p>If you want to have a pause because a person would be reading there, take page.waitForTimeout(). Do not take sleep(). sleep puts everything to sleep, the browser too. It is as if the neighbour&rsquo;s telephone, screen and mouse all froze at the same time. The page can then no longer finish drawing, and your measurement is wrong.</p>
''', kw=['selectors', 'locators', 'getByRole', 'getByTestId', 'waitForNavigation', 'waitForTimeout vs sleep'])

K.lesson('slow', 'What a slow network does to users', f'''
<h3>The train through the mountains</h3>
<p>You are sitting in your office, the network is quick, the computer is new. You open the page, and it is there. &ldquo;Everything all right,&rdquo; you say. At the same moment somebody is sitting in a train in the mountains with a four-year-old telephone and one bar of reception. For them it is the same page. They look at a white screen, and then the tunnel comes.</p>
<p>In many countries most of the visitors come with such telephones. If you only test with the office computer, you are testing for yourself.</p>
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
<h3>2.03 seconds instead of 30 milliseconds</h3>
<p>With throttleNetwork the script puts the browser on this train. &ldquo;Slow 3G&rdquo; is a ready-made profile of a bad connection.</p>
<p>Look at the numbers. TTFB is 2 seconds. The cafe answered just as quickly as before, within 3 milliseconds. The remaining 1,997 are the way there and back through bad air. FCP and LCP follow only 30 milliseconds later, at 2.03. So with this small page nearly everything is waiting for the first byte.</p>
<p>The rule is LCP p(75) below 2,500, and it has just been met. But the cafe is a tiny page with a few lines of text. Now imagine that there were a picture of 2 megabytes on it. Slow 3G manages about 50 kilobytes per second. That would be 40 seconds for one single picture. And in your office you would not even have noticed that it is large.</p>
<p>Why p(75) and not p(95) as with the others? Google suggests it like this. With web vitals the visitors are so different, from the office to the train, that there will always be a few very bad ones. With p(75) you say, &ldquo;For three out of four it has to be good.&rdquo;</p>
<h3>What you can do about it</h3>
<p>You cannot improve the mountains. But the number of times that something has to travel back and forth is in your hands. Smaller pictures. Fewer files. The most important things first, so that there is something to read while the rest is still on its way. And do not let JavaScript stand in the way before anything can be seen. Each of these measures hardly makes any difference in the office. On the train they decide whether somebody buys or gives up.</p>
<p>There is also page.throttleCPU(), which makes the computer slower. A cheap telephone calculates about four to six times as slowly as your laptop. A click that takes 60 milliseconds with you takes 300 there. This is the second half of the truth, and it is forgotten even more often than the first.</p>
''', kw=['throttleNetwork', 'networkProfiles', 'Slow 3G', 'throttleCPU', 'mobile users'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Open a page, click, fill and check text in an async default function.</p>',
    '<p>Use robust locators, waitForNavigation, finally with page.close, and read the web vitals.</p>',
    '<p>Throttle network and CPU, set thresholds on p(75) web vitals per URL, take screenshots on failure.</p>',
    '<p>Build page objects for a large app, mix browser and protocol scenarios, and run browser checks as synthetic monitoring.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;If the browser test shows the truth, let us do the whole load test with browsers.&rdquo; A browser is a big eater. One single one takes several hundred megabytes of memory and a good part of a processor. 500 of them would need a hall full of computers. A protocol user makes do with a few megabytes at most.</p>
<p>And there is a second reason. If 50 browsers are running on one computer, they slow each other down. The page then takes four seconds to draw, and this is not because of your server but because of your laptop. You would be measuring yourself. A few browsers, one to ten, are enough. They are the critics. Nobody sends 500 critics to fill a restaurant. You fill it with ordinary guests and put one critic at the window. Precisely this is what the next chapter is about.</p>
<h3>A second example: the ticket machine</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>To see the difference once more, let us leave the web for a moment. At a railway station there is a new ticket machine. The manufacturer says, &ldquo;The ticket is printed in 0.8 seconds.&rdquo; This was measured, and it is right.</p>
<p>Now watch a person. They stand in front of it. The screen shows an advertisement, they touch it, nothing happens for two seconds. They choose the language. The list of towns loads, and the letters appear one after the other. When they want to touch &ldquo;Munich&rdquo;, a further town pushes in at the top, and they hit &ldquo;Münster&rdquo;. Back. After 70 seconds they have put in the money. The ticket comes after 0.8 seconds.</p>
<p>Find the vital signs in it. The advertisement that does not react is INP. The list that builds up slowly is LCP. The town that pushes in is CLS. And the 0.8 seconds that the manufacturer is so proud of are the response time of the server. Improving it to 0.5 would not make a single passenger happier.</p>
''', kw=['beginner to expert', 'browser skills'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take your telephone, switch off the Wi-Fi, go to a place with bad reception and open three pages that you often use. Count aloud: twenty-one, twenty-two. When do you see something for the first time? When is it &ldquo;there&rdquo;? Does anything jump? If you press something, how long does it take until it reacts? Write down four numbers for each page. You have just carried out a browser test by hand.</p>
<p>Then try to rebuild one of the three in the animation. Turn the four sliders until the numbers are about right. Which slider would you hand to the developers first? Try it out: halve one of them after the other, and see which one makes the greatest difference to LCP.</p>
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
