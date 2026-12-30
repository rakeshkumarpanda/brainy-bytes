# Chapter 5.3: good practices and things to avoid. Sources: selenium.dev documentation, Test practices: Overview,
# Testing types, Encouraged behaviours (Generating application state, Mock external services, Improved reporting,
# Avoid sharing state, Test independency, Fresh browser per test, Locators, Consider using a fluent API) and
# Discouraged behaviours (Captchas, File downloads, HTTP response codes, Gmail email and Facebook logins, Test
# dependency, Performance testing, Link spidering, Two factor authentication), with real runs of the two examples.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

FRESH = tri('fresh', 'A new driver starts with a clean profile', java=r'''
import org.openqa.selenium.Cookie;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class FreshBrowser {
    static final String PAGE = "https://www.selenium.dev/selenium/web/blank.html";

    public static void main(String[] args) {
        WebDriver first = new ChromeDriver();
        first.get(PAGE);
        first.manage().addCookie(new Cookie("cart", "3 items"));  ## State a first test leaves behind: a cookie
        ((JavascriptExecutor) first).executeScript("localStorage.setItem('theme', 'dark')");  ## and a value in local storage.
        System.out.println("first browser: " + first.manage().getCookies().size() + " cookie, storage " + ((JavascriptExecutor) first).executeScript("return localStorage.length"));
        first.quit();

        WebDriver second = new ChromeDriver();  ## A new driver gets a new, empty profile by default.
        second.get(PAGE);
        System.out.println("second browser: " + second.manage().getCookies().size() + " cookies, storage " + ((JavascriptExecutor) second).executeScript("return localStorage.length"));
        second.quit();
    }
}
''', py=r'''
from selenium import webdriver

PAGE = "https://www.selenium.dev/selenium/web/blank.html"

first = webdriver.Chrome()
first.get(PAGE)
first.add_cookie({"name": "cart", "value": "3 items"})  ## State a first test leaves behind: a cookie
first.execute_script("localStorage.setItem('theme', 'dark')")  ## and a value in local storage.
print("first browser:", len(first.get_cookies()), "cookie, storage", first.execute_script("return localStorage.length"))
first.quit()

second = webdriver.Chrome()  ## A new driver gets a new, empty profile by default.
second.get(PAGE)
print("second browser:", len(second.get_cookies()), "cookies, storage", second.execute_script("return localStorage.length"))
second.quit()
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');

const PAGE = 'https://www.selenium.dev/selenium/web/blank.html';
(async function freshBrowser() {
  const first = await new Builder().forBrowser(Browser.CHROME).build();
  await first.get(PAGE);
  await first.manage().addCookie({ name: 'cart', value: '3 items' });  ## State a first test leaves behind: a cookie
  await first.executeScript("localStorage.setItem('theme', 'dark')");  ## and a value in local storage.
  console.log('first browser: ' + (await first.manage().getCookies()).length + ' cookie, storage ' + await first.executeScript('return localStorage.length'));
  await first.quit();

  const second = await new Builder().forBrowser(Browser.CHROME).build();  ## A new driver gets a new, empty profile by default.
  await second.get(PAGE);
  console.log('second browser: ' + (await second.manage().getCookies()).length + ' cookies, storage ' + await second.executeScript('return localStorage.length'));
  await second.quit();
})();
''', expect='second browser: 0 cookies, storage 0')

STATE = tri('appstate', 'Prepare the state without clicking through the user interface', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.Cookie;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class AppState {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        String session = "abc123";  ## In a real suite this value comes from a login API call, not from the login form.
        driver.get("https://www.selenium.dev/selenium/web/blank.html");  ## A small page on the domain, only to be allowed to set the cookie.
        driver.manage().addCookie(new Cookie("session", session));
        driver.get("https://www.selenium.dev/selenium/web/cookies.html");  ## Now open the page under test. It reads its cookies on load.
        System.out.println("page shows: " + driver.findElement(By.id("result")).getText());
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
session = "abc123"  ## In a real suite this value comes from a login API call, not from the login form.
driver.get("https://www.selenium.dev/selenium/web/blank.html")  ## A small page on the domain, only to be allowed to set the cookie.
driver.add_cookie({"name": "session", "value": session})
driver.get("https://www.selenium.dev/selenium/web/cookies.html")  ## Now open the page under test. It reads its cookies on load.
print("page shows:", driver.find_element(By.ID, "result").text)
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

(async function appState() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  const session = 'abc123';  ## In a real suite this value comes from a login API call, not from the login form.
  await driver.get('https://www.selenium.dev/selenium/web/blank.html');  ## A small page on the domain, only to be allowed to set the cookie.
  await driver.manage().addCookie({ name: 'session', value: session });
  await driver.get('https://www.selenium.dev/selenium/web/cookies.html');  ## Now open the page under test. It reads its cookies on load.
  console.log('page shows: ' + await driver.findElement(By.id('result')).getText());
  await driver.quit();
})();
''', expect='page shows: session=abc123')

K.lesson('shape', 'The shape of a good browser test', f'''
<h3>One dress rehearsal and many small ones</h3>
<p>A theatre group is rehearsing a play with five acts. In the last week there is a dress rehearsal: everything from beginning to end, with costumes, light and music. It takes three hours and is indispensable, since only there do you notice that the actor can&rsquo;t get out of the armour in time for act four.</p>
<p>But nobody rehearses only like that. If the duel in act three doesn&rsquo;t work, the two of them come on Tuesday afternoon and practise the duel, for twenty minutes, without costumes. If they had to begin with act one each time, they would have a chance to do the duel three times before the first night. And if in the dress rehearsal somebody forgets their lines in act two, nobody learns on that evening whether the duel is any good.</p>
<p>A test through the browser from beginning to end is a dress rehearsal. It is the most expensive test that you have. A browser has to be started, pages have to be loaded, a database has to answer. It takes seconds, where a test of a single function takes thousandths of one. In return you get something that no small test can give you: you see the whole thing as a customer sees it.</p>
<p>That is why the documentation puts a question at the beginning, and it is good to ask it every single time: do I need a browser for this at all. Whether the discount is calculated correctly can be tested without one. Whether the customer sees the discount and can then pay can&rsquo;t.</p>
<h3>Set up, do, check</h3>
<p>A look at the last test you wrote is enough to see whether it keeps to this. Leave an empty line between the three parts. If you can&rsquo;t say where the empty line should go because everything alternates, the test has more than one thought. If the first part is by far the longest, you are clicking the preparation together. If the third part is missing, it isn&rsquo;t a test at all.</p>
<p>If you do need a browser, let the test have three parts and no more. First you prepare what is needed. Then you do one or two things. Then you look whether what was expected has happened. If in a test you find that you are doing, checking, doing again, checking again, it is really two.</p>
{viz('se-split')}
<p>The animation shows the shop from the documentation, with five steps from the account to the feedback. In the upper row it is one long test, in the lower one there are five. Set &ldquo;Really broken step&rdquo; to 3 and go to the end. Above it stops at the third, and nobody learns anything about the fourth and fifth. Below, one is red and four are green, and you know where to go.</p>
<p>Then set &ldquo;Really broken step&rdquo; to 0 and &ldquo;Random failure per step&rdquo; to 5 %. Now nothing is broken, only every step stumbles now and then, because a network is slow or a window comes late. For the long test this means it only passes if all five go well: 0.95 times 0.95, five times over, which makes about 77 %. So more than one run in five is red although everything is in order. After two weeks of this nobody looks up any more when it is red. That is the real damage.</p>
{table(['Testing type', 'Question it answers', 'Selenium fits?'], [
    ['Acceptance', 'Are we building the right product?', 'Yes, by simulating what the user expects'],
    ['Functional', 'Are we building the product right?', 'Yes'],
    ['Integration', 'Do the modules work together, for example order plus payment?', 'Yes, for flows through the UI'],
    ['System', 'Does the whole product work end to end, in an environment like production?', 'Yes, a few journeys'],
    ['Performance (load and stress)', 'How fast is it, and does it survive a peak?', 'Not as the measuring tool. The documentation points to tools such as JMeter'],
    ['Regression', 'Did a change break what worked?', 'Yes, by running the existing tests again']])}
<p>How many journeys are a few. Think of what would make the telephone ring if it were broken tomorrow morning. Registering, logging in, searching, buying, paying, getting your money back. With most shops there are between five and fifteen. These you test through the browser, from beginning to end, and with care. Everything else, the forty combinations of a discount, the postcodes of eleven countries, you test further down, where a thousand cases take one second.</p>
<p>Go through the table with a finger on the last column. Most rows say yes, but look at how: &ldquo;a few journeys&rdquo;. And one row says no. How fast a page is under heavy load can&rsquo;t be measured with a browser that itself needs a second to start. For this there are other tools, and this site has separate courses for them, k6 and JMeter.</p>
''', kw=['test design', 'set up act evaluate', 'small tests', 'happy path', 'testing types', 'acceptance', 'functional', 'regression', 'unicorn'])

K.lesson('encouraged', 'Encouraged practices', f'''
<h3>A clean chopping board</h3>
<p>You cut onions, and afterwards strawberries on the same board. Everybody knows how the strawberries will taste. The strawberries were fine. The knife was fine. It was the board. In a kitchen a clean one is taken for each, and nobody discusses whether that wastes time.</p>
<p>For a test the browser is the board. Cookies, saved settings, a login, an open window: all of it remains on it if you go on using it.</p>
{FRESH}
<p>The first browser leaves behind two things, a cookie and an entry in the memory of the page. Then it is closed, and a second one starts. It opens the same page and finds nothing: 0 cookies, 0 entries. You didn&rsquo;t have to wash anything. Each new driver begins with an empty profile. So the cleanest board is simply a new one.</p>
<h3>The flight simulator begins in the air</h3>
<p>A pilot is practising landing in the simulator. The instructor doesn&rsquo;t have her take off in Lisbon every time and fly for two hours until she is at last above the runway in Oslo. He presses a button, and the aircraft is three kilometres from the runway, at the right height, with the right speed. She lands. Again. She lands. In an hour she lands twelve times.</p>
<p>That is how you should start your tests. If it is about cancelling an order, then a cancelled order needs an order. You could click it together: log in, search, basket, address, pay. That is taking off in Lisbon. It takes half a minute, and it can go wrong at five places that have nothing to do with cancelling. Create it in a different way instead, through the interface that the program offers to other programs, the API, or directly in the test database. Then you begin at the approach.</p>
{STATE}
<p>The login is the most frequent flight from Lisbon. Here nobody logs in. The session, a string that in reality would come from a call to the login API, is put into the browser as a cookie, and straight after that the page to be tested opens. It reads the cookie and shows it. First a small page of the same site is opened, because a cookie can only be added where it belongs. You know this from chapter 4.4.</p>
{table(['Practice', 'What the documentation says'], [
    ['Avoid sharing state', 'Do not share test data, clean up stale data, and create a new WebDriver per test'],
    ['Test independency', 'Write each test as its own unit, not relying on another test to complete'],
    ['Mock external services', 'Removing dependencies on external services improves speed and stability'],
    ['Improved reporting', 'Selenium does not report. Use the reports of your test framework, such as xUnit XML or HTML'],
    ['Locators', 'Unique ids first, then a well written CSS selector. XPath is flexible but harder to debug and often slower'],
    ['Page objects and a fluent API', 'Chapter 5.2. Methods can return the page for chained calls'],
    ['Domain specific language', 'Business level methods on top of page objects']])}
<p>The one about cleaning up has a catch as well. Many people tidy up at the end of the test: delete the order, delete the user. But if the test breaks off halfway, the end is never reached, and the leftovers stay. After a year there are 11,000 test users in the database. It is more robust if each test creates something new with a name of its own, and a small program clears away everything at night that is older than a day and bears a test name. Then nobody relies on somebody else having washed the board.</p>
<p>Of the rows, I would like to put the second into your hands, &ldquo;test independency&rdquo;. It is easy to check. Let your tests run in a random order once. If some turn red that are otherwise green, there are two that know each other, and one has left something for the other on the table.</p>
<p>The third row is about strangers. If your shop asks a parcel service for the price, then your test hangs on that service. If it has a bad day, your tests are red. For most of them, replace it by a small stand-in that always gives the same answer. Keep one test that talks to the real one, and run it on its own, so that everybody knows what a red light there means.</p>
{scene('one order, two tests', '<p>Two tests each query the database for a valid order and act on the first one they find. On a busy night both pick order 1042, one cancels it, and the other fails because the order is gone. The fix from the documentation: each test creates its own order through the API and cleans it up afterwards.</p>')}
<p>Two people go to the fridge at night, and each believes that the last yoghurt is theirs. The solution is not to be quicker. The solution is that each brings their own. An order that a test has created itself, with a name that nobody else uses, can&rsquo;t be taken away from it by anybody. Put the time or a random number into the name, and clear it away afterwards.</p>
''', kw=['fresh browser', 'clean state', 'application state', 'api login', 'cookie', 'independent tests', 'shared state', 'mock services', 'reporting'])

K.lesson('discouraged', 'Things to avoid', f'''
<h3>Weighing flour on the bathroom scales</h3>
<p>You want to weigh out 80 grams of flour and have only the bathroom scales. You put the bowl on it, and they show 0. You stand on it yourself, with and without the bowl, and take one number from the other. The result is somewhere between nothing and half a kilo. Nobody would say that the scales are bad. They are good at what they were built for.</p>
<p>Selenium has been built for one thing: doing in a browser what a person does in a browser. For many neighbouring tasks it can be bent into shape, and each time it is flour on the bathroom scales. The documentation keeps a list of these, and it has come about because somebody has tried every single one.</p>
{table(['Avoid', 'Why', 'Do instead'], [
    ['CAPTCHAs', 'They are built to stop automation', 'Disable them in the test environment, or add a hook that lets tests bypass them'],
    ['File downloads', 'The API does not expose download progress', 'Find the link with Selenium and fetch it with an HTTP library such as curl, using any cookies it needs'],
    ['HTTP status codes', 'WebDriver acts like a user, and a status code is rarely the useful detail of a failure', 'Check what the user sees, such as an error page. Chapter 6.2 shows BiDi network events if you really need codes'],
    ['Logging in to Gmail or Facebook', 'Against their terms, slow and unreliable', 'Use the APIs or test account tools they provide'],
    ['Test dependency', 'Tests must run in any order', 'Make each test set up its own state'],
    ['Performance testing', 'Browser start, servers and third parties add noise to every number', 'Use performance tools, and keep Selenium for function'],
    ['Link spidering', 'A browser takes seconds per page', 'Use curl or a library such as BeautifulSoup'],
    ['Two factor authentication', 'Automating it is hard and less secure', 'A test only token, or 2FA turned off for test users, test IPs or the test environment']])}
<p>Three rows are worth a closer look.</p>
<p>The pictures with traffic lights and buses, the CAPTCHAs, are there to keep out programs. Your test is a program. If you find a way past it, you have built a tool for exactly the people whom the picture is supposed to keep out. In the test environment, switch it off. Nobody needs protection from your tests there.</p>
<p>The one with the status codes surprises many people. A page can report 200, so &ldquo;all is well&rdquo;, and yet show only the sentence &ldquo;Something went wrong&rdquo;. Conversely, there are pages that report an error in the background which no person ever notices. What counts for the customer is what is there to be seen. So check that. If you are testing the interface behind the page, you do want to see the code, but for that you don&rsquo;t need a browser either.</p>
<p>The second factor for logging in, the number on the telephone, is built so that it can&rsquo;t be done without a person. Leave it like that in the real system. In the test system have a fixed number that is valid only for test users, and make sure that this number doesn&rsquo;t exist in the real one. It is worth writing a test for precisely that.</p>
<p>For downloads the difficulty is that nobody tells you when the file has arrived in full. If you want to know whether the invoice is right, read the address of the link with Selenium and fetch the file with an ordinary HTTP library, with the same cookies. Then you have the answer in your hand, with its length and its content.</p>
<p>And logging in with a large provider. It is against their rules, they recognise automatic logins and block them, and when they change the page, your tests are red. You also wouldn&rsquo;t be testing your program but theirs. They have people for that.</p>
{note('Every row has the same shape: Selenium is a tool for what a user does in a browser. When the job is not that, a lighter tool is faster and more reliable.', 'tip')}
<p>You can turn this sentence into a question to put to yourself before every new test. If a person sat down in front of the browser now, would they do this? Would they check a status code? Would they click on 4,000 links one after the other? If the answer is no, look for the kitchen scales.</p>
{ladder(
    '<p>Use a browser test only when you need one, keep it short, start it clean, and do not make Selenium do jobs other tools do better.</p>',
    '<p>Each test sets up its data, performs a few actions and checks the result. Fresh browser per test, no shared data, state prepared through APIs and cookies, reports from the framework.</p>',
    '<p>The encouraged and discouraged lists in the documentation all serve two goals: tests that are independent, so they can run in any order and in parallel, and tests that fail for one clear reason.</p>',
    '<p>Large suites add test data factories, service mocks at the network edge, contract tests for APIs and a small set of end to end browser journeys on top of many fast lower level tests.</p>')}
<h3>A second example: the surf school in Muizenberg</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Thandi runs a surf school on the beach at Muizenberg near Cape Town. You book a course, choose a wetsuit in your size and pay a deposit. Her colleague Pieter is responsible for the page and has a test that he is proud of. It creates an account, books a course, chooses a suit, pays, changes the date, cancels and gives a review. It takes four minutes. &ldquo;If that&rsquo;s green,&rdquo; he says, &ldquo;everything&rsquo;s all right.&rdquo;</p>
<p>In October it is red every other day, each time somewhere else. Once the bank&rsquo;s test page is slow. Once the course is full, because the test itself has booked it twenty times and never cancelled when it broke off beforehand. Once there are no suits in size M any more. Pieter starts it again until it&rsquo;s green. Thandi asks what the point is of a test that you repeat until it says what you want to hear.</p>
<p>They write the seven parts of it on seven cards and lay them on the counter. Then they ask of each card what it needs in order to begin. &ldquo;Change the date&rdquo; needs a booking. It does not need to have been made by clicking. &ldquo;Review&rdquo; needs a course that is over. That was the reason why the review was never really tested: in the long test the course is always in the future, and the page had simply shown an empty form.</p>
<p>Out of the one come seven, each with its own booking, its own guest and its own course which it creates beforehand and clears away afterwards. The bank is replaced by a stand-in in six of them. In one it is the real one, and this one has its own line in the report, &ldquo;Talks to the bank&rdquo;. All of them together take a minute and a half, because they can run side by side.</p>
<p>The following week &ldquo;Review&rdquo; is red. It is red on Monday, on Tuesday and on Wednesday, always with the same message. It is the first time that Pieter does not start a test again. After a course nobody has been able to give a review since August. &ldquo;I thought they were just not very enthusiastic,&rdquo; says Thandi.</p>
<p>Pieter hangs the seven cards on the wall behind the counter. When a new idea comes up, such as vouchers, they write a new card and ask the same two questions: what does it need to begin, and what would be the one sentence if it were red. Twice it has turned out that the idea itself wasn&rsquo;t finished. For &ldquo;voucher for two&rdquo; nobody could say what should happen if one of the two is ill. They settled that at the counter, before a line had been written.</p>
<h3>A wrong belief: the more browser tests, the safer</h3>
<p>It seems obvious. If a test through the browser checks everything at once, then a thousand of them check everything a thousand times. But each brings a little unreliability with it and a few seconds. At some point the run takes longer than the lunch break, two or three are always red, and people begin to live with it. Then a thousand tests protect less than thirty. Take many small and fast ones for the rules, a middle layer for the interfaces, and a small number of journeys through the browser for whatever would cost you customers on the very same day if it were broken.</p>
<h3>What you should take with you</h3>
<p>Ask first whether you need a browser at all. If you do, prepare, do one thing, check one thing. Each test gets a clean board, that is, a new browser, and its own data, which nobody else touches. Don&rsquo;t begin in Lisbon if you want to practise the landing. And what a person wouldn&rsquo;t do in front of a browser, do with a different tool.</p>
<p>Something for today: take the longest test that you have or can imagine, and write its parts on cards. Write on each what it needs so that it can begin. The cards on which it says &ldquo;nothing but a login&rdquo; or &ldquo;one order&rdquo; are your new tests.</p>
''', kw=['captcha', 'file download', 'status code', 'gmail', 'facebook login', 'test dependency', 'performance testing', 'link spidering', 'two factor authentication', '2fa'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does the documentation ask first, before writing a Selenium test?', ['Which browser to use', 'Whether you really need a browser for it', 'How many locators you need', 'Which Grid to use'], 1,
       'Browser tests are expensive.', 'Always ask whether a lighter test, such as a unit test, can do the job.')
K.quiz('e', 'What are the three steps of a browser test?', ['Open, wait, close', 'Set up the data, perform the actions, evaluate the results', 'Find, click, type', 'Build, run, report'], 1,
       'Arrange, act, assert.', 'The documentation names set up, perform and evaluate, each kept short.')
K.quiz('e', 'How should a test deal with a CAPTCHA?', ['Solve it with OCR', 'Disable it in the test environment or add a bypass hook', 'Click it many times', 'Wait for it to disappear'], 1,
       'It is built to stop automation.', 'The documentation says do not try. Disable it or bypass it in test.')
K.quiz('m', 'Why prefer several small tests over one grand journey?', ['Fewer files', 'They are faster, less exposed to timing issues, and a failure points to one cause', 'Grid requires it', 'Reports are shorter'], 1,
       'Larry and the unicorns.', 'Small independent tests fail for one clear reason.')
K.quiz('m', 'A new ChromeDriver session starts. What does it know about cookies from an earlier session?', ['Everything', 'Nothing, it starts with a new profile', 'Only secure cookies', 'Only localStorage'], 1,
       'Look at the second browser line.', 'A new driver gets a new, empty user profile by default.')
K.quiz('m', 'How does the documentation suggest preparing a logged in state?', ['Click through the login form each time', 'Log in through an API and set a cookie', 'Share one browser', 'Use the Remember me box'], 1,
       'Generating application state.', 'Selenium should not prepare a test. Use an API and a cookie.')
K.quiz('m', 'How should a test check a file download?', ['Watch the progress bar', 'Read the link with Selenium and fetch it with an HTTP library', 'Take a screenshot', 'It cannot be tested'], 1,
       'The API has no progress.', 'Get the URL and cookies, then download outside the browser.')
K.quiz('h', 'Why is Selenium a poor tool for performance numbers?', ['It cannot measure time', 'Browser start, servers, third party files and the driver itself add variation', 'It is too fast', 'It blocks images'], 1,
       'Noise.', 'Many points of fragility outside your control change the results.')
K.quiz('h', 'Two tests pick the same order from the database. What does the documentation advise?', ['Run them one after the other', 'Do not share test data, each test creates its own', 'Retry on failure', 'Use a longer wait'], 1,
       'Avoid sharing state.', 'Shared data makes tests interfere, so each creates its own.')
K.quiz('x', 'Each of 5 steps in a journey fails randomly 2 % of the time. Roughly how often does the whole journey pass?', ['98 %', 'About 90 %', '50 %', '10 %'], 1,
       'Multiply the pass chances.', '0.98 to the power 5 is about 0.904, so about 90 %.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A unit test takes 5 ms and a browser test 4 s. How many unit tests run in the time of one browser test?', '800', 'Same units first.',
       ['4 s is 4,000 ms.', 'Divide by 5 ms.', eq('4,000 ÷ 5 = 800 unit tests')], check=800)
K.calc('e', 'A login through the form takes 3 s and through an API 0.3 s. How many seconds does a test save?', '2.7', 'Subtract.',
       ['Form: 3 s.', 'API: 0.3 s.', eq('3 − 0.3 = 2.7 s')], check=2.7, unit='s')
K.calc('m', 'A journey has 5 steps and each passes 98 % of the time. What is the chance, in percent to one decimal, that the whole journey passes?', '90.4', 'Multiply.',
       ['Pass chance per step: 0.98.', '0.98<sup>5</sup> ≈ 0.904.', eq('About 90.4 %')], check=90.4, unit='%')
K.calc('m', 'With the same steps as 5 separate tests, how many tests fail on average per 100 runs of the set?', '10', 'Each test fails 2 %.',
       ['Each test fails 2 times per 100 runs.', 'There are 5 tests.', eq('5 × 2 = 10 failures per 100 runs of the set, each naming its step')], check=10)
K.calc('h', 'A suite of 400 tests logs in through the form at 3 s each. Switching to API login at 0.3 s, how many minutes does a run save?', '18', 'Saving per test times tests.',
       ['Saving per test: 2.7 s.', '400 × 2.7 = 1,080 s.', eq('1,080 ÷ 60 = 18 minutes')], check=18, unit='min')
K.calc('x', 'A spider must visit 600 pages. A browser needs 2.5 s per page, curl needs 0.1 s. How many minutes does curl save?', '24', 'Time each, then subtract.',
       ['Browser: 600 × 2.5 = 1,500 s.', 'curl: 600 × 0.1 = 60 s.', eq('1,440 s saved, which is 24 minutes')], check=24, unit='min')

# ---------------------------------------------------------------- assignments
K.assign('journey', 'e', 'Chance that a journey passes',
         '<p>Write <code>pass_chance(steps, flake)</code>. Each of <code>steps</code> steps fails at random with probability <code>flake</code> (for example 0.02). Return the chance that all steps pass, rounded to 3 decimals.</p>',
         '''
def pass_chance(steps, flake):
    # your code here
    pass
''', [('pass_chance(5, 0.02)', 0.904), ('pass_chance(1, 0.1)', 0.9), ('pass_chance(10, 0.0)', 1.0)],
         '''
def pass_chance(steps, flake):
    return round((1 - flake) ** steps, 3)
''', 'Multiply the pass chance of each step.', '<p>This is why the documentation warns about one grand test: the chances multiply, so a long journey fails more often than any of its steps.</p>')
K.assign('ordercheck', 'm', 'Do the tests depend on their order?',
         '<p>Write <code>order_independent(results_a, results_b)</code>. Each argument maps test names to "pass" or "fail" from one run, the two runs used different orders. Return True if every test has the same result in both runs.</p>',
         '''
def order_independent(results_a, results_b):
    # your code here
    pass
''', [('order_independent({"a": "pass", "b": "pass"}, {"b": "pass", "a": "pass"})', True), ('order_independent({"a": "pass", "b": "pass"}, {"b": "fail", "a": "pass"})', False), ('order_independent({}, {})', True)],
         '''
def order_independent(results_a, results_b):
    if results_a.keys() != results_b.keys():
        return False
    for name in results_a:
        if results_a[name] != results_b[name]:
            return False
    return True
''', 'Compare result by result.', '<p>Plugins such as pytest-randomly run tests in a random order on purpose, to find this kind of hidden dependency early.</p>')

K.must('Need a browser?', 'Ask first whether a lighter test can do the job. Browser tests are the most expensive kind.')
K.must('Short and focused', 'Set up the data, perform a few actions, evaluate the result. Many small independent tests beat one grand journey.')
K.must('Clean start', 'A new driver starts with a new profile. Use a fresh browser per test and never share test data.')
K.must('Prepare state outside the UI', 'Log in and create data through APIs, then set cookies, instead of clicking through forms.')
K.must('Avoid', 'CAPTCHAs, download progress, status codes, third party logins, test order, performance numbers, spidering and 2FA are jobs for other tools or test hooks.')

T = K.topic(
    slug='practices', topic='practices',
    step=(5, 'Build a test suite', 'se-suite', 'Test frameworks, page objects, good practices and the errors you will meet.', 'Intermediate'),
    title='Good practices and things to avoid', short='Good practices', badge='5.3', minutes=40, added='2026-10-29',
    lead='Design browser tests the way the Selenium documentation recommends: short, independent and starting clean, with state prepared through APIs, and without the jobs Selenium is not made for.',
    desc='When to use a browser test, set up, perform and evaluate, an animation of one grand test against small tests, testing types, a real run proving a new driver starts clean, application state through cookies, and the encouraged and discouraged practices from the documentation.',
    summary='Test design, encouraged practices and the things the documentation says to avoid.',
    keywords=['best practices', 'test design', 'fresh browser', 'application state', 'shared state', 'test independence', 'captcha', 'file download', 'performance testing', '2fa'],
    recap='<p>Use a browser only when you need one. Keep each test to set up, a few actions and a check. Start every test with a fresh browser, never share data, prepare state through APIs and cookies, and leave CAPTCHAs, downloads, status codes, performance numbers and 2FA to other tools or test hooks.</p>')
