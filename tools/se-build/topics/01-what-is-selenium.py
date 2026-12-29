# Chapter 1.1: what Selenium is. Sources: selenium.dev documentation (Overview, Components, Details, WebDriver,
# Getting started, Using Selenium), selenium.dev/history, the release posts for Selenium 2.0 (2011-07-08), 3.0
# (2016-10-13) and 4.0 (2021-10-13), and the W3C WebDriver Recommendation of 5 June 2018.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, shell, flow

K = Kit()

HELLO = tri('hello', 'A first look: open a page, read its title, close the browser', java=r'''
import org.openqa.selenium.WebDriver;  ## Bring in the WebDriver interface. Every browser driver in Java speaks through it.
import org.openqa.selenium.chrome.ChromeDriver;  ## ChromeDriver is the class that starts and talks to Chrome.

public class FirstLook {  ## A plain Java class. Java runs the main method below.
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();  ## Start Chrome. Selenium Manager finds a matching chromedriver for you, then a new browser session begins.
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");  ## Ask the browser to open the page and wait until it has loaded.
        System.out.println("Title: " + driver.getTitle());  ## Ask the browser for the page title and print it.
        System.out.println("URL: " + driver.getCurrentUrl());  ## Ask which address the browser is showing now.
        driver.quit();  ## End the session. This closes every window and stops the driver process.
    }
}
''', py=r'''
from selenium import webdriver  ## Import the webdriver package, which holds one class per browser.

driver = webdriver.Chrome()  ## Start Chrome. Selenium Manager finds a matching chromedriver, then a new session begins.
driver.get("https://www.selenium.dev/selenium/web/web-form.html")  ## Open the page and wait until it has loaded.
print("Title:", driver.title)  ## driver.title asks the browser for the page title.
print("URL:", driver.current_url)  ## current_url asks which address the browser is showing.
driver.quit()  ## End the session, close every window and stop chromedriver.
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');  ## Load the two pieces we need from the selenium-webdriver package.

(async function firstLook() {  ## Every Selenium call in JavaScript returns a promise, so we work inside an async function.
  const driver = await new Builder().forBrowser(Browser.CHROME).build();  ## Build a driver for Chrome. Selenium Manager finds chromedriver and a session starts.
  await driver.get('https://www.selenium.dev/selenium/web/web-form.html');  ## Open the page and wait for it to load.
  console.log('Title: ' + await driver.getTitle());  ## Ask for the title. await waits for the browser to answer.
  console.log('URL: ' + await driver.getCurrentUrl());  ## Ask which address the browser shows.
  await driver.quit();  ## End the session and close the browser.
})();
''', expect='Title: Web form')

K.lesson('what', 'What Selenium is', f'''
<h3>The arm that presses the light switch</h3>
<p>In a factory for light switches there is a mechanical arm. A new switch is screwed to a board in front of it, and the arm presses it. On, off, on, off, forty thousand times. A person could do that too, for perhaps ten minutes. Then the finger would hurt, the thoughts would wander off, and at press number 312 nobody could say for certain whether the lamp had really gone on.</p>
<p>The arm does not know what a lamp is. It does not know whether the switch is a good one. It presses where it is told to press, and beside it stands a sensor that looks at the lamp and a book in which the result is written.</p>
<p>Selenium is such an arm for web pages. It opens a real browser, types into real fields and presses real buttons, exactly as a person at the keyboard would. It does this as often as you like and always in the same way.</p>
<p>Think of buying a train ticket online. You open a page, type in two station names, choose a date, press Search, take a seat and pay. Each of these steps is something that a person does with a browser, and each of them can be written down as one line of a program. That is really all that Selenium is about.</p>
<p>The project&rsquo;s own description says it more formally. Selenium is an umbrella project, a roof over several tools and libraries that serve to automate web browsers. At its core lies a browser user agent library. A library is a collection of ready-made commands that you call from your own program. User agent is the old word for a program that visits web pages on behalf of a person, which is what a browser is. So it is a set of commands with which your program takes the place of the person at the browser.</p>
{table(['What people use Selenium for', 'An everyday example'], [
    ['Testing web applications', 'Before a bank releases a new version of its login page, a test opens the page in Chrome, Firefox and Edge, logs in with a test account and checks the balance appears.'],
    ['Repetitive tasks', 'A script logs into a supplier portal every morning at 6 and downloads the order report for the day.'],
    ['Collecting data from pages', 'A researcher reads prices from a site that has no API. The docs ask you to check the terms of service of the site first, because some sites forbid it and some block Selenium.']])}
<p>The three lines of the table have one thing in common. In each of them a person used to sit and click, and in each of them the clicking was not the interesting part. Most people use Selenium for the first line, testing, and this subject is mainly about that. The commands are the same in all three cases.</p>
<p>Take the last line seriously, though. Not every website wants to be visited by programs. Read the conditions of use first, and if there is a proper interface for the data, use that.</p>
<h3>Why somebody pays for such an arm</h3>
{scene('a shopping site on sale day', '<p>A shop changes its checkout page on Friday. On Saturday thousands of people buy during a sale. If the Pay button stopped working in Firefox, the shop loses money every minute. A Selenium test that runs on every change opens the checkout in each browser, fills the form and presses Pay, so the broken button is caught on Friday afternoon instead of by customers on Saturday.</p>')}
<p>Look at what is decisive in this story. The mistake would have been found in either case. The only question is when, and by whom. On Friday it costs the shop a quarter of an hour. On Saturday it costs a day of sales. A machine that checks the same boring path after each change moves the discovery from Saturday to Friday.</p>
<h3>One way of speaking for every browser</h3>
<p>Chrome, Firefox, Edge and Safari look alike on the outside and are built quite differently inside. If you had to learn a language of its own for each, you would give up after the second. A guiding idea of the project is therefore a common interface for all of them. You write &ldquo;find this field, type this word&rdquo;, and the differences are dealt with somewhere below. The same few lines run in each browser, and only the first line, which says which one is to be started, changes.</p>
<h3>What the arm does not do</h3>
{note('Selenium only controls the browser. It does not decide whether a test passed, it does not write reports and it does not give you Given, When, Then syntax. Those come from a test framework such as JUnit, pytest or Mocha. Chapter 5.1 joins the two.', 'warn')}
<p>This warning belongs right at the beginning, as many people are disappointed here. The arm presses. Whether the lamp should have gone on is something that you must say. In a program this is done by a test framework, which compares what is there with what should be there and writes the result into a book. Selenium supplies the hands and the eyes. The judgement comes from you.</p>
''', kw=['what is selenium', 'browser automation', 'user agent library', 'umbrella project', 'open source', 'testing', 'web scraping', 'repetitive tasks', 'cross browser'])

K.lesson('family', 'WebDriver, IDE and Grid', f'''
<h3>A violinist, a tape recorder and an orchestra</h3>
<p>There are three ways of getting a piece of music played. You can write down the notes and give them to a violinist, who plays them exactly as they are written, and if you want a passage to be different, you change the notes. You can hum it to a tape recorder, which plays back precisely what you hummed, including the cough in the middle. And if the piece has to be played in forty villages on the same evening, you need an orchestra office that sends out forty violinists.</p>
<p>Selenium has these three as well, and the word Selenium is used for all of them. That is why beginners get confused when somebody says &ldquo;we use Selenium&rdquo;. It is worth asking which part they mean.</p>
{table(['Part', 'What it is', 'Use it when'], [
    ['<b>WebDriver</b>', 'A library for your programming language plus a driver for each browser. Your code sends commands, the driver makes the browser carry them out.', 'You write automated tests or scripts in Java, Python, JavaScript, C# or Ruby. This is what most of this subject teaches.'],
    ['<b>IDE</b>', 'A Chrome and Firefox extension that records what you do in the browser and plays it back as Selenium commands.', 'You want a quick recording, or you are learning which command matches which action.'],
    ['<b>Grid</b>', 'A server that spreads WebDriver sessions over many machines, browsers and operating systems.', 'One machine is too slow, or you must test on browser and operating system pairs you do not have.']])}
<p>WebDriver is the violinist with the notes. You write a program, and it is played. IDE is the tape recorder. It is a small addition to the browser that writes down what you click and can repeat it. This is nice for getting to know the commands and for a quick sketch. But as with the tape, everything that happened by chance is on it, and if the page changes, you usually have to record again from the beginning. Grid is the orchestra office. It does not play a single note itself. It distributes the violinists.</p>
<p>This subject is almost entirely about the violinist. Towards the end we visit the orchestra office.</p>
<h3>Four words that sound alike</h3>
<p>When people talk about this at work, the same four words keep coming up, and they are often mixed up. In a kitchen everybody knows the difference between a recipe, a cookbook, a cook and the opening hours. Here it is just as clear, once somebody has said it.</p>
{table(['Word', 'Meaning in the Selenium documentation'], [
    ['API', 'The set of commands you use to control WebDriver, such as get, findElement and click.'],
    ['Library', 'The code module that holds those commands for one language: a .jar file for Java, a pip package for Python, an npm package for JavaScript.'],
    ['Driver', 'The program that controls one browser, such as chromedriver for Chrome and geckodriver for Firefox. Browser vendors write most of them. It usually runs on the same machine as the browser.'],
    ['Framework', 'An extra library that supports a test suite: test runners such as JUnit, pytest or Mocha, or tools such as Cucumber.']])}
<p>The API is the list of what you can ask for. The library is the package in which these commands come to you, one for each language. The driver is a separate program that belongs to a certain browser and really makes it move. And the framework is what runs your tests one after the other and tells you at the end how many have failed. When an error message contains the word driver, it is about the third and not about your code. This alone saves many a beginner an hour.</p>
{flow(('Your code', 'Calls the WebDriver API in your language.'), ('Language binding', 'The Selenium library turns each call into a command.'), ('Driver', 'chromedriver receives the command.'), ('Browser', 'Chrome does the work and the answer travels back.'))}
<p>Read the row from left to right. Your code says something. The library puts it into a form that everybody understands. The driver takes it and passes it to its browser. The browser does the work, and the answer comes back the same way. In chapter 1.2 we open up this chain and read the real messages that travel along it.</p>
{ladder(
    '<p>Selenium is a remote control for a web browser. Your program presses the buttons, the browser does what a person would do.</p>',
    '<p>WebDriver is a library plus a browser specific driver. The library sends commands, the driver executes them in the browser, and results come back. IDE records and replays, and Grid runs many sessions on many machines.</p>',
    '<p>WebDriver is a client and server design: the language binding is the local end and the driver is the remote end of the W3C WebDriver protocol. Because the browser is driven through vendor automation APIs and not through code compiled into the app, the build you test is the build you ship.</p>',
    '<p>The W3C protocol separates intent from mechanism. Ongoing work in WebDriver BiDi adds a two way event channel over WebSocket, so a client can listen to console logs, network traffic and DOM changes as they happen, which the request and response design of classic WebDriver cannot do.</p>')}
<p>The four steps of the box say the same thing four times, each time a little more precisely. If you understand only the first one today, that is quite enough for the coming chapters. Come back later and read the third.</p>
''', kw=['WebDriver', 'Selenium IDE', 'Selenium Grid', 'API', 'library', 'driver', 'framework', 'chromedriver', 'geckodriver', 'components'])

K.lesson('history', 'How Selenium grew', f'''
<h3>The monitor who was also a pupil</h3>
<p>In an old school one of the pupils was appointed to keep order in the class. She sat among the others. She could see a lot, but she had to obey the same rules as everybody else. She was not allowed to leave the room during the lesson, she could not look into the class next door, and if the teacher forbade something, it was forbidden for her too. For small things that was enough. For anything bigger the school needed somebody with a bunch of keys who came in from outside.</p>
<p>The first Selenium was such a pupil. It was a piece of JavaScript that ran inside the page to be tested. It could press buttons there and read texts. But a script inside a page is bound by the rules for pages. The most important of them says that a page from one address may not look into a page from another. So the script stood in front of a locked door whenever a login or a payment took place at another address.</p>
<p>People found tricks for it. A program in between pretended to the browser that everything came from the same address. That worked, and it was laborious. In the end the project took the other way. WebDriver comes from outside with the keys. It steers the browser itself and not the page.</p>
{viz('se-timeline')}
<p>Go through the animation step by step, and leave the tick beside &ldquo;Show the reason for each change&rdquo; in place. Do not try to learn the dates by heart. Watch one thing only: how the place from which the page is operated moves from the inside to the outside.</p>
{table(['Version', 'Released', 'What changed'], [
    ['Selenium 2.0', '8 July 2011', 'The WebDriver APIs became the heart of Selenium. Selenium 1 code still ran.'],
    ['Selenium 3.0', '13 October 2016', 'The original Selenium Core implementation was removed. Every major browser vendor now ships its own driver.'],
    ['W3C WebDriver', '5 June 2018', 'WebDriver became a W3C Recommendation, a standard every browser can implement the same way.'],
    ['Selenium 4.0', '13 October 2021', 'Support for the old JSON Wire Protocol was removed. Only the W3C protocol is used. Relative locators and a rebuilt Grid arrived.']])}
<p>Four stages are worth remembering. With version 2 the way from outside became the heart of the project. With version 3 the old way was thrown out for good, and from then on the makers of the browsers looked after their drivers themselves. In 2018 a standard was made of it. A standard is an agreement on paper that everybody can read and build to, like the shape of a socket. And since version 4 Selenium speaks only this standard.</p>
<p>This is the reason why today a test in Chrome and one in Firefox behave so much alike. It was not always like this. Older people in the trade can tell stories about tests that ran in only one browser.</p>
{deep('Why driving from outside the page matters', '<p>A script running inside the page follows the same rules as the page. The browser same origin policy stops a page from one site touching another, so Selenium Core needed a proxy server to pretend every page came from the same place. Events made by JavaScript are also not the same as real ones: the Selenium 2 release notes describe how native events, sent at the operating system level, avoid browser quirks of JavaScript made events. WebDriver lets the browser vendor build the automation into the browser itself, which is why the vendors write the drivers today.</p>')}
<p>The box contains one more point that is easily overlooked: real events. If a script inside the page says &ldquo;this button has been clicked&rdquo;, then that is a claim. If the browser is steered from outside, it does what it also does with a real mouse. It checks whether the button can be seen at all and whether something is lying on top of it. A test that comes in from outside therefore notices mistakes that the pupil in the classroom would never have reported.</p>
{note('Interviewers like to ask what changed in Selenium 4. The short answer: W3C protocol only, so capabilities must follow the W3C names (browserVersion, platformName) or carry a vendor prefix such as goog:chromeOptions. Options classes replaced DesiredCapabilities, Java lost the findElementById style helpers, and relative locators and Grid 4 arrived. Selenium Manager came later, in 4.6.', 'exam')}
<p>If you have an interview soon, read this box twice. The rest of the history is nice to know. The change between 3 and 4 is asked about again and again, because in many companies there are still tests that were written before it.</p>
''', kw=['history', 'Jason Huggins', 'Selenium RC', 'Selenium Core', 'Simon Stewart', 'Selenium 2', 'Selenium 3', 'Selenium 4', 'W3C Recommendation', 'JSON Wire Protocol'])

K.lesson('look', 'A first look at real code', f'''
<h3>A telephone call to the station</h3>
<p>You want to know when the last train leaves. You dial the number, somebody answers. You ask your question, you get an answer. You ask a second question. Then you say goodbye and hang up. Every such call has the same shape, whether you ask about a train or a dentist&rsquo;s appointment. And if you forget to hang up, the line stays engaged.</p>
<p>Every Selenium program has this shape too. Start, ask or do something, end. Here is the smallest one that does something sensible, three times over. Choose your language with the buttons.</p>
{HELLO}
<p>Read it like the call. The first real line, <code>webdriver.Chrome()</code> in Python, dials. A browser window opens, and from this moment on there is a connection. The object that you get back is usually called <code>driver</code>, and everything that follows goes through it. The line with <code>get</code> says to which page the browser should go. Then come two questions, for the title and for the address. The last line hangs up.</p>
<p>Press &ldquo;Explain line by line&rdquo; if you want to know what each line does. The output below the code was not typed in by hand. When this page was made, each of the three programs was started, a real Chrome opened, and what you read there is what it answered. All three languages gave the same two lines.</p>
<p>Do not worry if you know only one of the three languages, or none very well. Pick one and stay with it. What you learn about the browser is the same in all of them.</p>
{steps('What happened when the Python version ran', [
    '<code>webdriver.Chrome()</code> asked Selenium Manager for a chromedriver that matches the installed Chrome, started it, and sent it a New Session request.',
    'chromedriver launched Chrome with a fresh, empty profile and replied with a session id.',
    '<code>get</code> sent the address. The driver waited until the page reported it had finished loading, then answered.',
    '<code>title</code> and <code>current_url</code> were two more small questions, each with an answer.',
    '<code>quit</code> sent Delete Session. Chrome and chromedriver both closed.'])}
<p>Five short lines of code, and quite a lot happens behind them. A matching driver is looked for. A browser starts, and with a fresh, empty profile. That means nobody is logged in, there are no saved passwords and no old cookies. It is like a hotel room that has just been cleaned. For a test this is exactly right, since what somebody did yesterday should not have any influence today.</p>
{note('Always end with quit. If a program stops without it, the driver process and the browser keep running in the background and hold memory and ports. On a busy test machine those leftovers pile up quickly.', 'tip')}
<h3>A second example: the sauna on the river Venta</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ilze and Andris rent out a small floating sauna on the river Venta near Kuldīga in Latvia. Guests book on their website. In April a friend changes the calendar for them so that weekends cost more. He clicks through it once, and everything works.</p>
<p>Three weeks later Ilze notices that there are hardly any bookings from telephones. She tries it herself and gets as far as the date. The button &ldquo;Next&rdquo; is there, but it does not react. On the big screen it does. It had been like this for three weeks, and in this time about forty people must have given up.</p>
<p>The friend is embarrassed and wants to do better. He writes down what he had clicked back then, and it is nine steps. Then he turns the list into a program. Open the page. Choose a Saturday. Press &ldquo;Next&rdquo;. Enter a name and an email address. Press &ldquo;Book&rdquo;. Look whether the words &ldquo;See you on the river&rdquo; appear. The first version takes him an evening, mostly because he keeps looking for the names of the fields.</p>
<p>After this he lets the same program run three times, in Chrome, in Firefox and in Chrome with a narrow window like that of a phone. It takes a minute and ten seconds. He had clicked by hand for twenty minutes and had left out the phone, because it was late.</p>
<p>In May he changes the calendar again. This time the program stops at step three, in the narrow window. The banner with the opening hours has slipped over the button. He moves it by a few lines and starts again. Nobody has noticed anything, and this is the nicest thing one can say about a test.</p>
<p>Andris asks whether the program also knows whether the sauna is warm. No. It does not know whether the price is right either, until somebody writes down what it ought to be. That is what they do next.</p>
<h3>A wrong belief: Selenium finds the mistakes</h3>
<p>In conversations people often say &ldquo;Selenium has found a bug&rdquo;. It sounds as if it went looking for trouble by itself. In fact it walks along a path that somebody has laid out and looks at the points where somebody has said that it should look. If nobody has thought about the narrow window, it will not check the narrow window. The arm presses the switch forty thousand times and never wonders whether it might be the wrong colour.</p>
<p>This does not make it less useful. It takes over the part at which people are bad, the hundredth repetition. The part at which people are good, thinking up what might go wrong, stays with you.</p>
<h3>What you should take with you</h3>
<p>Selenium is an arm that presses and an eye that looks, for every browser in the same way. The judgement comes from you and a test framework. There are three parts under one name: the violinist with the notes, the tape recorder and the orchestra office. It once sat inside the page and now comes in from outside with the keys. And each program is a call: dial, ask, hang up.</p>
<p>Something for today: choose a page that you use often, and write down every click of one path on paper, from opening the page to the moment when you know that it has worked. Write the last line particularly carefully: by what exactly do you recognise it? This sheet is your first test. In chapter 1.3 it becomes a program.</p>
''', kw=['first program', 'quit', 'session', 'get', 'title', 'current url', 'Java', 'Python', 'JavaScript'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What is Selenium at its core, according to its documentation?', ['A test framework with assertions', 'A browser user agent library that automates browsers', 'A load testing tool', 'A programming language'], 1,
       'It controls something. What?', 'Selenium is a library that drives a real browser the way a user would. Assertions and reports come from a test framework.')
K.quiz('e', 'Which Selenium part records your clicks in the browser and plays them back?', ['WebDriver', 'Grid', 'IDE', 'Selenium Manager'], 2,
       'It is a browser extension.', 'Selenium IDE is a Chrome and Firefox extension that records and replays actions.')
K.quiz('e', 'Which part runs many sessions across many machines?', ['IDE', 'Grid', 'chromedriver', 'pytest'], 1,
       'Think of scale.', 'Selenium Grid routes sessions to nodes on other machines so tests run in parallel and on more browser and OS pairs.')
K.quiz('e', 'Who writes most browser drivers such as chromedriver and geckodriver today?', ['The Selenium project only', 'The browser vendors', 'Test framework authors', 'Cloud providers'], 1,
       'Who knows the browser best?', 'Since Selenium 3, every major browser vendor ships its own driver, built close to the browser.')
K.quiz('m', 'Which of these does Selenium itself NOT do?', ['Click a button', 'Type into a field', 'Decide whether a test passed and write a report', 'Run JavaScript in the page'], 2,
       'Where do assertions come from?', 'Pass or fail, assertions and reports come from the test framework, such as JUnit, pytest or Mocha.')
K.quiz('m', 'Which protocol does Selenium 4 use to talk to drivers?', ['The JSON Wire Protocol only', 'Both JSON Wire and W3C, chosen at random', 'The W3C WebDriver protocol only', 'SOAP'], 2,
       'Selenium 4 removed something.', 'Selenium 4 removed support for the legacy JSON Wire Protocol and uses the W3C standard.')
K.quiz('m', 'When did WebDriver become a W3C Recommendation?', ['July 2011', 'October 2016', 'June 2018', 'October 2021'], 2,
       'Between Selenium 3 and 4.', 'The W3C published WebDriver as a Recommendation on 5 June 2018.')
K.quiz('m', 'What did Selenium 3.0 remove?', ['WebDriver', 'The original Selenium Core implementation', 'Python support', 'Grid'], 1,
       'The oldest piece.', 'The Selenium 3.0 post says the original Selenium Core implementation was removed and replaced by one backed by WebDriver.')
K.quiz('h', 'A tester says: we test the same build we ship, because WebDriver does not need to be compiled into the application. Why is that true?', ['WebDriver patches the app at run time', 'WebDriver drives the browser through vendor automation APIs, outside the app', 'The app must import Selenium', 'It is not true'], 1,
       'Where does the automation live?', 'WebDriver uses browser automation APIs from the vendors, so nothing is added to your app. The docs call this non intrusive.')
K.quiz('x', 'Why did early Selenium need a proxy server to test sites on other domains?', ['To speed pages up', 'Because JavaScript inside a page is bound by the same origin policy', 'Because browsers had no JavaScript', 'To record videos'], 1,
       'Selenium Core ran inside the page.', 'Code inside a page cannot touch pages of other origins. Selenium RC worked around the policy, and WebDriver later removed the need by driving from outside.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Selenium Manager versions use major version 0 and follow Selenium, so Selenium 4.12.0 ships Selenium Manager 0.4.12. Which Selenium Manager version ships with Selenium 4.51.0?', '0.4.51', 'Keep the 0, then the Selenium minor numbers.',
       ['The rule from the docs: Selenium 4.12.0 ships 0.4.12.', 'So the pattern is 0, then the major 4, then the minor.', eq('Selenium 4.51.0 ships Selenium Manager 0.4.51')], check='0.4.51')
K.calc('e', 'How many years passed between Selenium 2.0 (2011) and Selenium 3.0 (2016)?', '5', 'Subtract the years.',
       ['Selenium 2.0: 8 July 2011.', 'Selenium 3.0: 13 October 2016.', eq('2016 − 2011 = 5 years, as the Selenium 3 post itself says')], check=5)
K.calc('m', 'A manual regression check has 40 steps per browser and takes 3 minutes per step. You check 3 browsers. How many minutes is that by hand?', '360', 'Steps × minutes × browsers.',
       ['Per browser: 40 × 3 = 120 minutes.', 'Three browsers: 120 × 3.', eq('360 minutes, which is 6 hours')], check=360)
K.calc('m', 'The same 40 steps run in Selenium at 20 seconds each, one browser after another. How many minutes do the 3 browsers take?', '40', 'Convert seconds to minutes at the end.',
       ['Per browser: 40 × 20 = 800 seconds.', 'Three browsers: 2,400 seconds.', eq('2,400 ÷ 60 = 40 minutes')], check=40)
K.calc('h', 'A suite has 200 tests. Each test opens a fresh browser (2 seconds) and then runs its steps (6 seconds). What percentage of the total time is spent starting browsers?', '25', 'Start time divided by start plus steps.',
       ['Each test takes 2 + 6 = 8 seconds.', 'The share of starting is 2 ÷ 8 for every test, so the number of tests does not change it.', eq('2 ÷ 8 = 0.25 = 25 %')], check=25, unit='%')
K.calc('x', 'The Grid documentation gives total time = tests × average test time ÷ nodes. How many seconds do 15 tests of 45 seconds take on 15 nodes?', '45', 'Every node runs one test at the same time.',
       ['On one machine: 15 × 45 = 675 seconds, which is 11 minutes 15 seconds.', 'Divide by 15 nodes.', eq('675 ÷ 15 = 45 seconds')], check=45)

# ---------------------------------------------------------------- assignments
K.assign('smver', 'e', 'Which Selenium Manager comes with this Selenium?',
         '<p>Write <code>manager_version(selenium)</code>. It takes a Selenium version such as <code>"4.12.0"</code> and returns the Selenium Manager version that ships with it, such as <code>"0.4.12"</code>. The rule from the docs: major version 0, then the Selenium major and minor numbers.</p>',
         '''
def manager_version(selenium):
    # your code here
    pass
''', [('manager_version("4.12.0")', '0.4.12'), ('manager_version("4.51.0")', '0.4.51'), ('manager_version("4.6.0")', '0.4.6')],
         '''
def manager_version(selenium):
    major, minor = selenium.split(".")[:2]
    return "0." + major + "." + minor
''', 'Split the string on dots and keep the first two parts.', '<p>Splitting on dots gives the parts as strings, so no number conversion is needed. The patch number is not used.</p>')
K.assign('era', 'm', 'Which Selenium was current on a date?',
         '<p>Write <code>selenium_major(date)</code>. date is a string <code>"YYYY-MM-DD"</code>. Return the major version of the newest Selenium released on or before that date: 1 before 2011-07-08, 2 from 2011-07-08, 3 from 2016-10-13 and 4 from 2021-10-13.</p>',
         '''
def selenium_major(date):
    # your code here
    pass
''', [('selenium_major("2010-01-01")', 1), ('selenium_major("2011-07-08")', 2), ('selenium_major("2018-06-05")', 3), ('selenium_major("2026-10-29")', 4)],
         '''
def selenium_major(date):
    releases = [("2011-07-08", 2), ("2016-10-13", 3), ("2021-10-13", 4)]
    major = 1
    for day, version in releases:
        if date >= day:
            major = version
    return major
''', 'Dates written as YYYY-MM-DD sort correctly as plain strings.', '<p>Because the year comes first and every part has a fixed width, comparing the strings compares the dates. The W3C Recommendation date falls in the Selenium 3 era.</p>')

K.must('What Selenium is', 'An umbrella project of tools and libraries that automate real browsers the way a user would. At its core, a browser user agent library.')
K.must('Three parts', 'WebDriver (library plus browser driver, for code), IDE (record and play back extension), Grid (many sessions on many machines).')
K.must('Not a test framework', 'Selenium drives the browser. Assertions, test structure and reports come from JUnit, pytest, Mocha and similar tools.')
K.must('Key dates', 'Selenium 2.0 on 8 July 2011, 3.0 on 13 October 2016, W3C Recommendation on 5 June 2018, Selenium 4.0 on 13 October 2021.')
K.must('Program shape', 'Start a session, send the browser somewhere, ask or act, and always quit at the end.')

T = K.topic(
    slug='what-is-selenium', topic='what-is-selenium',
    step=(1, 'Meet Selenium', 'se-meet', 'What Selenium is, how it talks to a browser through the W3C WebDriver protocol, and your first script in Java, Python and JavaScript.', 'Beginner'),
    title='What Selenium is and where it came from', short='What Selenium is', badge='1.1', minutes=30, added='2026-10-29',
    lead='Meet the tools that let a program use a real browser the way you do, see the three parts of the project, and follow twenty years of history to the W3C standard.',
    desc='What Selenium is, its uses, WebDriver, IDE and Grid, the words API, library, driver and framework, the history from JavaScriptTestRunner to Selenium 4 and the W3C Recommendation, and a first program in Java, Python and JavaScript run for real.',
    summary='What Selenium does, its three parts, the key words, its history to the W3C standard and a first real program.',
    keywords=['selenium', 'what is selenium', 'webdriver', 'selenium ide', 'selenium grid', 'history', 'selenium 4', 'w3c'],
    recap='<p>Selenium automates real browsers. WebDriver is the library you call plus a driver per browser, IDE records and replays, and Grid scales out. It started as JavaScript inside the page, moved outside the page with WebDriver, and became a W3C standard in 2018. Selenium 4 speaks only that standard.</p>')
