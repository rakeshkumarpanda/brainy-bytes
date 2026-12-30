# Chapter 2.1: sessions, options, capabilities, page load strategy, timeouts and the driver service. Sources:
# selenium.dev documentation (Driver sessions, Browser options, Chrome specific functionality, Driver service,
# Remote WebDriver, Upgrade to Selenium 4), the W3C WebDriver specification (capabilities, timeouts, the Status
# endpoint) and real runs against Chrome 153 recorded when the page was built.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

CAPS = tri('caps', 'Ask for a session with options, then read what the browser agreed to', java=r'''
import org.openqa.selenium.Capabilities;
import org.openqa.selenium.PageLoadStrategy;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;

public class SessionCaps {
    public static void main(String[] args) {
        ChromeOptions options = new ChromeOptions();  ## An Options object describes the session you want. browserName is already set to chrome.
        options.addArguments("--headless=new");  ## A Chrome command line switch: run without a visible window.
        options.addArguments("--window-size=1280,800");  ## Another switch: the size of the browser window.
        options.setPageLoadStrategy(PageLoadStrategy.EAGER);  ## A W3C capability: get() returns at DOMContentLoaded.
        ChromeDriver driver = new ChromeDriver(options);  ## New Session is sent with these capabilities.
        Capabilities caps = driver.getCapabilities();  ## The capabilities the driver actually granted.
        System.out.println("browserName: " + caps.getBrowserName());
        System.out.println("browserVersion: " + caps.getBrowserVersion());  ## The exact version of the browser that started.
        System.out.println("platformName: " + caps.getPlatformName());  ## The operating system at the remote end.
        System.out.println("pageLoadStrategy: " + caps.getCapability("pageLoadStrategy"));  ## Our request was honoured.
        System.out.println("unhandledPromptBehavior: " + caps.getCapability("unhandledPromptBehavior"));  ## A default we did not set.
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver

options = webdriver.ChromeOptions()  ## An Options object describes the session you want. browserName is already chrome.
options.add_argument("--headless=new")  ## A Chrome command line switch: run without a visible window.
options.add_argument("--window-size=1280,800")  ## Another switch: the size of the browser window.
options.page_load_strategy = "eager"  ## A W3C capability: get() returns at DOMContentLoaded.
driver = webdriver.Chrome(options=options)  ## New Session is sent with these capabilities.
caps = driver.capabilities  ## A plain dict of what the driver actually granted.
for key in ("browserName", "browserVersion", "platformName", "pageLoadStrategy", "unhandledPromptBehavior"):  ## Print a few of the standard keys.
    print(key + ":", caps[key])
driver.quit()
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');  ## The Chrome module holds chrome.Options.

(async function sessionCaps() {
  const options = new chrome.Options();  ## An Options object describes the session you want.
  options.addArguments('--headless=new', '--window-size=1280,800');  ## Chrome command line switches: no window, and a fixed size.
  options.setPageLoadStrategy('eager');  ## A W3C capability: get() returns at DOMContentLoaded.
  const driver = await new Builder().forBrowser(Browser.CHROME).setChromeOptions(options).build();  ## New Session is sent with these capabilities.
  const caps = await driver.getCapabilities();  ## The capabilities the driver actually granted.
  for (const key of ['browserName', 'browserVersion', 'platformName', 'pageLoadStrategy', 'unhandledPromptBehavior']) {
    console.log(key + ': ' + caps.get(key));  ## caps.get reads one capability by name.
  }
  await driver.quit();
})();
''', expect='pageLoadStrategy: eager')

TIMEOUTS = tri('timeouts', 'Read the three session timeouts, then trip one on purpose', java=r'''
import java.time.Duration;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.ScriptTimeoutException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class SessionTimeouts {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        WebDriver.Timeouts t = driver.manage().timeouts();  ## The timeouts of this session.
        System.out.println("implicit: " + t.getImplicitWaitTimeout());  ## Java prints a Duration. PT0S means zero seconds.
        System.out.println("pageLoad: " + t.getPageLoadTimeout());  ## PT5M is five minutes, which is 300,000 ms.
        System.out.println("script: " + t.getScriptTimeout());  ## PT30S is thirty seconds.
        t.scriptTimeout(Duration.ofSeconds(1));  ## Allow scripts only one second from now on.
        driver.get("https://www.selenium.dev/selenium/web/blank.html");
        try {
            ((JavascriptExecutor) driver).executeAsyncScript("/* never calls its callback */");  ## An async script must call its callback. This one never does.
        } catch (ScriptTimeoutException e) {  ## After one second the driver gives up with the W3C error script timeout.
            System.out.println("Caught " + e.getClass().getSimpleName());
        } finally {
            driver.quit();
        }
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import TimeoutException

driver = webdriver.Chrome()
t = driver.timeouts  ## The timeouts of this session. Python reports them in seconds.
print("implicit:", t.implicit_wait)  ## 0: find_element does not wait at all unless you ask.
print("pageLoad:", t.page_load)  ## 300 seconds, which is 300,000 ms.
print("script:", t.script)  ## 30 seconds.
driver.set_script_timeout(1)  ## Allow scripts only one second from now on.
driver.get("https://www.selenium.dev/selenium/web/blank.html")
try:
    driver.execute_async_script("/* never calls its callback */")  ## An async script must call its callback. This one never does.
except TimeoutException as e:  ## Python raises TimeoutException for the W3C error script timeout.
    print("Caught", type(e).__name__)
finally:
    driver.quit()
''', js=r'''
const { Builder, Browser, error } = require('selenium-webdriver');

(async function sessionTimeouts() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  try {
    console.log(await driver.manage().getTimeouts());  ## One object with all three timeouts, in milliseconds.
    await driver.manage().setTimeouts({ script: 1000 });  ## Allow scripts only one second from now on.
    await driver.get('https://www.selenium.dev/selenium/web/blank.html');
    await driver.executeAsyncScript('/* never calls its callback */');  ## An async script must call its callback. This one never does.
  } catch (e) {
    if (!(e instanceof error.ScriptTimeoutError)) throw e;  ## The W3C error script timeout becomes ScriptTimeoutError.
    console.log('Caught ' + e.name);
  } finally {
    await driver.quit();
  }
})();
''', expect='Caught')

SERVICE = tri('service', 'Start the driver on a port you choose and ask if it is ready', java=r'''
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeDriverService;

public class DriverService {
    public static void main(String[] args) throws Exception {
        ChromeDriverService service = new ChromeDriverService.Builder().usingPort(9600).build();  ## A Service describes how to start chromedriver: here, on port 9600.
        ChromeDriver driver = new ChromeDriver(service);  ## Selenium starts chromedriver on that port, then opens a session.
        System.out.println("Driver URL: " + service.getUrl());  ## The address the binding sends its HTTP commands to.
        HttpRequest status = HttpRequest.newBuilder(URI.create("http://localhost:9600/status")).build();  ## GET /status is a W3C command that needs no session.
        String body = HttpClient.newHttpClient().send(status, HttpResponse.BodyHandlers.ofString()).body();
        System.out.println("ready: " + body.contains("\"ready\":true"));  ## The driver says whether it can start new sessions.
        driver.quit();  ## Ends the session and stops the service.
    }
}
''', py=r'''
import json
import urllib.request

from selenium import webdriver
from selenium.webdriver.chrome.service import Service

service = Service(port=9600)  ## A Service describes how to start chromedriver: here, on port 9600.
driver = webdriver.Chrome(service=service)  ## Selenium starts chromedriver on that port, then opens a session.
print("Driver URL:", service.service_url)  ## The address the binding sends its HTTP commands to.
with urllib.request.urlopen("http://localhost:9600/status") as reply:  ## GET /status is a W3C command that needs no session.
    status = json.load(reply)["value"]
print("ready:", status["ready"])  ## The driver says whether it can start new sessions.
driver.quit()  ## Ends the session and stops the service.
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

(async function driverService() {
  const service = new chrome.ServiceBuilder().setPort(9600);  ## A ServiceBuilder describes how to start chromedriver: here, on port 9600.
  const driver = await new Builder().forBrowser(Browser.CHROME).setChromeService(service).build();  ## Selenium starts chromedriver on that port, then opens a session.
  console.log('Driver URL: http://localhost:9600');
  const reply = await fetch('http://localhost:9600/status');  ## GET /status is a W3C command that needs no session. fetch is built into Node.
  const status = (await reply.json()).value;
  console.log('ready: ' + status.ready);  ## The driver says whether it can start new sessions.
  await driver.quit();  ## Ends the session and stops the service.
})();
''', expect='ready:')

K.lesson('options', 'Options and capabilities', f'''
<h3>Hiring the village hall</h3>
<p>Somebody wants to celebrate a birthday and hires the village hall. On the form they tick: chairs for sixty, no stage, kitchen yes. They do not write anything about the heating, as they do not think of it. A few days later the confirmation arrives. On it stands everything that has been agreed. The sixty chairs. The kitchen. And also: heating is set to 19 degrees, doors are locked at midnight. Nobody had asked for that. It is simply what applies if you say nothing.</p>
<p>A sensible person reads the confirmation and not just their own form. Because what is on it is what will really be the case.</p>
<p>If your program starts a browser, it fills in such a form. It is called options, and each browser has a form of its own: <code>ChromeOptions</code>, <code>FirefoxOptions</code>, <code>EdgeOptions</code>, <code>SafariOptions</code>. The single points on it are called capabilities, the abilities that the session should have. The driver answers with a confirmation in which it says what it has granted.</p>
{scene('one test suite, two needs', '<p>On a laptop, a tester wants to watch Chrome click through the checkout. On the build server there is no screen, the window should be a fixed size so screenshots line up, and slow product images should not delay the tests. The test code is the same in both places. Only the Options object changes.</p>')}
<p>That is the most important advantage. What the test does stands in the test. What surroundings it runs in stands on the form. If you separate the two, the same test runs on your laptop with a window and at night on a machine without a screen.</p>
<p>In older projects you will come across a different form with the name <code>DesiredCapabilities</code>. There everything was written down as text, and whoever misspelled a word did not find out. Since version 4 it is no longer used. With the new forms your editor offers the points for selection.</p>
<h3>What is on every form</h3>
{table(['Capability', 'What it controls', 'Default'], [
    ['<code>browserName</code>', 'Which browser. Set for you by each Options class.', 'set by the class'],
    ['<code>browserVersion</code>', 'Which version. Selenium Manager can download it if missing.', 'whatever is installed'],
    ['<code>platformName</code>', 'The operating system at the remote end. Matters most on Grid and in the cloud.', 'the local OS'],
    ['<code>pageLoadStrategy</code>', 'When navigation commands return: normal, eager or none.', 'normal'],
    ['<code>acceptInsecureCerts</code>', 'Trust expired or self signed TLS certificates.', 'false'],
    ['<code>timeouts</code>', 'Script, page load and implicit wait.', '30 s, 300 s, 0'],
    ['<code>unhandledPromptBehavior</code>', 'What happens to an alert your code did not handle.', 'dismiss and notify'],
    ['<code>proxy</code>', 'Send browser traffic through a proxy server.', 'none'],
    ['<code>setWindowRect</code>', 'Whether the browser supports resizing and moving windows.', 'reported by the driver'],
    ['<code>strictFileInteractability</code>', 'Strict checks for hidden file inputs.', 'off']])}
<p>These points come from the standard and exist in every browser. Do not learn them by heart, but read the right-hand column carefully. It tells you what applies if you say nothing. The page load strategy has a lesson of its own right after this one, and so do the timeouts. <code>acceptInsecureCerts</code> you will need as soon as you test an application on a computer of your own whose certificate nobody has signed. <code>platformName</code> and <code>browserVersion</code> become important only when somebody else chooses the machine for you, with the Grid.</p>
<p>Apart from this, every maker has points of their own. So that they do not get mixed up, they carry a prefix like a family name: <code>goog:</code> for Chrome, <code>moz:</code> for Firefox.</p>
{CAPS}
<p>On the form stand three wishes. No visible window, a size of 1280 by 800, and the strategy <code>eager</code>. Then the confirmation is read. &ldquo;pageLoadStrategy: eager&rdquo;, granted. &ldquo;browserVersion: 153.0.8010.12&rdquo;, so this is what really started. And then the heating: <code>unhandledPromptBehavior</code> is &ldquo;dismiss and notify&rdquo;. We had not asked for that. It means that a message box nobody deals with is closed, and that you are told about it. In chapter 4.2 this will be important.</p>
<p>Make it a habit to write the confirmed version into the log of a test run. If a test is green at your place and red at night, the first question is always whether both had the same browser.</p>
{table(['Chrome switch', 'What it does'], [
    ['<code>--headless=new</code>', 'No visible window. Common on build servers.'],
    ['<code>--start-maximized</code>', 'Open the window maximised.'],
    ['<code>--window-size=1280,800</code>', 'A fixed window size, so pages lay out the same on every machine.'],
    ['<code>--user-data-dir=...</code>', 'Use a chosen profile folder instead of a fresh temporary one.']])}
<p>These are switches for Chrome itself. The first one is the one you will use most. <code>--headless=new</code> means that Chrome does all the work but does not show it. It really draws the page, only not on a screen. That is why you should always set the size of the window along with it. Otherwise the page is laid out for a different width than the one you tested at home, and suddenly a button has slipped into a menu.</p>
<p>There is one more point that surprises beginners: the profile. Unless you say otherwise, every session gets a fresh one, without cookies, without saved logins and without extensions. That is why a page on which you have long been logged in greets your program like a stranger. This is intended. With <code>--user-data-dir</code> you could give it a folder of your own with everything in it. For tests this is usually a bad idea, because then today&rsquo;s result depends on what somebody did in this folder yesterday. In addition Chrome does not allow two running browsers to share one folder, and the second one refuses to start.</p>
<p>If you want to change something for one single run only, for example to watch the browser at work for once, do not change the code. Let the form be filled in from an environment variable: if <code>HEADLESS</code> is set to 1, the switch is added, otherwise not. Then the same program stands in the drawer for both occasions, and nobody commits a line by mistake that was only meant for this afternoon.</p>
{note('Each Options class can also take the binary path of a Chromium based browser, extensions, and excludeSwitches to turn off a default switch of chromedriver. The documentation lists them on the Chrome page. Use them only when you need them, because every extra setting is one more difference from what real users run.', 'tip')}
''', kw=['options', 'capabilities', 'ChromeOptions', 'DesiredCapabilities', 'browserName', 'browserVersion', 'platformName', 'acceptInsecureCerts', 'vendor prefix', 'goog:chromeOptions', 'headless', 'arguments'])

K.lesson('loading', 'Page load strategy', f'''
<h3>When has somebody moved in</h3>
<p>A friend moves into a new flat and says: &ldquo;Come over as soon as I&rsquo;ve moved in.&rdquo; When is that. When she has the key. When the bed and the table are standing there. Or when all the pictures are hanging and the last box has been unpacked. She means one of them, you understand another, and then you are standing between boxes with a cake in your hand.</p>
<p>A web page also moves in bit by bit. First comes the bare text of the page. Then it is taken apart, and all the elements stand in their places, although some pictures are still missing. Then come pictures, fonts and colours. When your program says <code>get</code>, it has to know when it is allowed to go on. This is what the page load strategy decides.</p>
<p>The browser itself reports how far it has got. It has a small sign for this called <code>document.readyState</code>. First it says &ldquo;loading&rdquo;, then &ldquo;interactive&rdquo;, then &ldquo;complete&rdquo;.</p>
{table(['Strategy', 'Waits until readyState is', 'Browser event', 'Use it when'], [
    ['<b>normal</b> (default)', 'complete', 'load: every image, font and style sheet is in', 'You want the safest behaviour'],
    ['<b>eager</b>', 'interactive', 'DOMContentLoaded: the HTML is parsed, images may still load', 'Large images or ads slow the page and the test does not need them'],
    ['<b>none</b>', 'any', 'only the first download of the page', 'You control every wait yourself']])}
<p>With <code>normal</code> you wait for the pictures on the wall. With <code>eager</code> you come when the table and the bed are there. With <code>none</code> you are given the key, and you see for yourself.</p>
{viz('se-loadstrategy')}
<p>In the animation you can set how long each part takes. Leave the strategy on &ldquo;normal&rdquo; and drag &ldquo;Images, fonts and styles&rdquo; up to 6,000 milliseconds. Your program stands in front of the door for all that time, although it perhaps only wants to read a heading. Then change to &ldquo;eager&rdquo; and watch how much earlier it is let in. At last choose &ldquo;none&rdquo; and think about what would happen if the next line looked for a button.</p>
<h3>Even the last picture does not mean finished</h3>
<p>Two things are nearly always misunderstood here, and the documentation points out both.</p>
<p>The first: &ldquo;complete&rdquo; means only that everything has arrived that belonged to the page from the beginning. Many pages today start almost empty and then fetch their contents with JavaScript. The flat is furnished, the sign on the door says &ldquo;complete&rdquo;, and only then does the lorry with the rest arrive. Of that, <code>get</code> knows nothing. If you look for a list of products that is fetched afterwards, you need a wait of your own, regardless of the strategy.</p>
<p>The second: the strategy applies when you go to an address. If you click on a link and a new page comes, nobody waits for you. This is why many tests fail at precisely this point, right after a click.</p>
<p>You choose the strategy once on the form, and it applies to the whole session.</p>
{note('Switching to eager or none to make tests faster is a trade. Every element that arrives later now needs an explicit wait, or the test becomes flaky. Chapter 4.1 shows how to write those waits.', 'warn')}
<p>You can also turn the question round. Not &ldquo;when is the page finished&rdquo;, but &ldquo;what do I need first&rdquo;. If the first thing your test does is to read the price of a product, then the price is what matters, and the picture of the product is not. With <code>normal</code> you wait for both. With <code>eager</code> and a wait for the price you wait for exactly what you need. Tests written like this are fast without anybody having hurried them.</p>
<p>A piece of advice for the beginning: leave it at <code>normal</code>. If your tests later turn out to be waiting mostly for advertising pictures, then try <code>eager</code> and measure what it brings. But do not begin with it. A test that is two seconds faster and fails once a week is not a faster test.</p>
''', kw=['page load strategy', 'normal', 'eager', 'none', 'document.readyState', 'complete', 'interactive', 'DOMContentLoaded', 'load event', 'single page application'])

K.lesson('timeouts', 'The three session timeouts', f'''
<h3>Three kinds of patience</h3>
<p>You ask somebody at the next table for the salt. If there is none, they say so at once. You are waiting for a train that is late. After five minutes you go to the information desk. And if somebody begins to tell a joke, you listen for perhaps half a minute before you look at the clock.</p>
<p>For different things people have different patience, and nobody writes it down. A program has to have it written down, for otherwise it waits forever. Every session therefore has three limits, and they are the same in each browser.</p>
{fxs(fx('Implicit wait', '0', 'How long Find Element keeps looking before it gives up with no such element. Zero means it checks once.'),
     fx('Page load', '300,000 ms', 'Five minutes. How long a navigation may take before a timeout error.', key=True),
     fx('Script', '30,000 ms', 'Thirty seconds. How long an injected script may run before the script timeout error.'))}
<p>The first is for searching. It stands at zero. If an element is not there, the answer comes at once, as with the salt. The second is for loading a page. Five minutes, which is a lot. The third is for pieces of JavaScript that you have carried out in the page. Thirty seconds.</p>
{TIMEOUTS}
<p>First the three limits are read, and it is quite amusing to compare the languages. Java writes <code>PT0S</code>, <code>PT5M</code> and <code>PT30S</code>. That is a notation for lengths of time from an international standard: PT for a period of time, then the number, then the unit. Python says 0.0, 300.0 and 30.0, which is seconds. JavaScript says 0, 300000 and 30000, which is milliseconds. In the browser there is the same number each time.</p>
<p>This is the source of a mistake that is as old as programming. Somebody takes over a line from Java into Python and writes <code>30000</code>, meaning thirty seconds. In Python that is more than eight hours. If a test seems to hang, look at the unit first.</p>
<p>After that the program sets the third limit to one second and has a piece of JavaScript carried out that never reports back. After a second the driver loses patience. The error is caught, and the program continues in an orderly way. That is what a limit is for: it turns &ldquo;hangs&rdquo; into &ldquo;has failed, and here is the reason&rdquo;.</p>
{table(['Language', 'Set the page load timeout to 30 s'], [
    ['Java', '<code>driver.manage().timeouts().pageLoadTimeout(Duration.ofSeconds(30))</code>'],
    ['Python', '<code>driver.set_page_load_timeout(30)</code>'],
    ['JavaScript', '<code>await driver.manage().setTimeouts({{ pageLoad: 30000 }})</code>']])}
<p>What does it look like when the second limit is reached. The error is called <code>TimeoutException</code>, and it comes from the line with <code>get</code>. The browser is still there afterwards and has loaded as much as it could. Take a screenshot at this moment. You will often see a complete page on which one single foreign script, a counter for visitors or an advertisement, is still being waited for. In this case it is not your page that is slow but a guest on it.</p>
<p>For the page load, five minutes are usually much too generous. If your page is not there after thirty seconds, it will not be there after five minutes either. In a suite with 200 tests it makes a great difference whether each broken one takes half a minute or five minutes until it gives up. With 200 of them it would be 100 minutes against nearly 17 hours.</p>
{note('These timeouts belong to the browser session. Explicit waits such as WebDriverWait are different: they run in your code and poll the browser. Mixing an implicit wait with explicit waits can give surprising wait times, which chapter 4.1 explains.', 'exam')}
''', kw=['timeouts', 'implicit wait', 'page load timeout', 'script timeout', '300000', '30000', 'ScriptTimeoutException', 'TimeoutException', 'Duration'])

K.lesson('service', 'The driver service', f'''
<h3>The generator behind the market stall</h3>
<p>At a market in the evening there is a stall with coloured lamps. Customers see the lamps. Behind the stall stands a small generator that nobody pays attention to as long as it hums. The stallholder has to know three things about it: where it stands, which socket he has to plug into, and where the little book is in which it is written down when it stuttered.</p>
<p>With a session on your own computer there is also something humming in the background: the driver. The service describes how it is started. Where is the file. On which port, that is the socket, does it listen. Where does it write its log.</p>
{SERVICE}
<p>In the example the driver is started on port 9600, and the library prints the address at which it can be reached. Then the program asks this address directly, past Selenium: <code>GET /status</code>. It is one of the few postcards that do not need the number of a game, as the question is whether a new game is possible at all. &ldquo;ready: true&rdquo;. The Grid asks its machines the same question all the time.</p>
{table(['Service setting', 'Why you would change it'], [
    ['Driver location', 'Only with Selenium older than 4.6 or a special setup. Otherwise let Selenium Manager find it.'],
    ['Port', 'A firewall allows only certain ports, or you want to talk to the driver yourself.'],
    ['Log output and level', 'Driver logs are thrown away unless you send them somewhere. Levels are ALL, DEBUG, INFO, WARNING, SEVERE and OFF.'],
    ['Arguments', 'Pass chromedriver switches, such as appending to a log file.']])}
<p>You will rarely have to touch any of this. If you do, it will most likely be the third line. By default everything that the driver has to say is thrown away. If a browser does not start on a build machine and nobody knows why, have the log written to a file and read the last twenty lines. In most cases there is an answer there, for example that a system library is missing.</p>
{flow(('Options', 'What session you want: browser, version, strategy, timeouts, switches.'), ('Service', 'How to start the local driver: file, port, logs.'), ('Driver class', 'new ChromeDriver(service, options) puts both together and sends New Session.'))}
<p>One more practical use of the log: if you have to report a problem to the people who build the browser, they will ask for it first. In it stands every postcard with the time in front. Look through it before you send it off, though. Everything that has been typed is in there too, including passwords.</p>
<p>This row shows how the three fit together. The form says what kind of browser you would like. The service says how the generator is started. The driver class takes both and sends the first postcard. If you give neither, both have sensible defaults, and that is why <code>webdriver.Chrome()</code> works without anything in the brackets.</p>
<p>With a remote session there is no service. The generator then stands with somebody else, and you only need the address.</p>
{ladder(
    '<p>Options say what kind of browser you want. Service says how to start the little driver program. The driver class uses both.</p>',
    '<p>Options become the capabilities of New Session. Service starts chromedriver on a port and the binding sends HTTP there. For a remote session you pass a URL instead of a Service.</p>',
    '<p>Capability matching happens in two passes in W3C: alwaysMatch must hold, and one of the firstMatch entries is chosen. The Python binding, for example, sends your Options as alwaysMatch next to an empty firstMatch, as the real log in chapter 1.2 shows. The granted capabilities are the truth about the session, which is why logging them helps when a test passes locally and fails in CI.</p>',
    '<p>The intermediary design means a Grid Router accepts New Session, picks a node whose stereotype matches the capabilities, and forwards the request. Chapter 6.1 follows that path, including the se: prefixed capabilities Grid adds.</p>')}
<h3>A second example: the bath house on the coast of Sligo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Siobhán and Declan run a small bath house with warm seaweed baths on the coast of Sligo in the west of Ireland. A cousin has written eleven tests for their booking page. On her laptop they are green. On the machine that runs them every night, four of them have been red since the day they were set up.</p>
<p>The cousin&rsquo;s first thought is to put in longer waits. Seven of the tests get slower, and the four stay red. Then she does what one does with a confirmation. She prints out what the browser has granted, on both machines, and lays the two lists side by side.</p>
<p>The version of Chrome is the same. The strategy is the same. But she had put <code>--headless=new</code> on the form for the night and had not said anything about the window. She has a picture taken in the middle of a test. The booking page is there, only narrower, and in place of the row &ldquo;Morning, Afternoon, Evening&rdquo; there is a menu with three lines. The three buttons for which four tests look have moved into the menu. She sets the size of the window to the one of her laptop. All eleven are green.</p>
<p>Declan asks whether that means that the page is broken in a narrow window. She thinks about it. No, it works, you just have to open the menu first. But that is a path of its own, and nobody tests it. So a twelfth test comes about, on purpose with a narrow window.</p>
<p>One thing still annoys her. The tests need almost four minutes, and three of these are spent waiting for a video of the sea on the front page. With <code>eager</code> it would be done in one. She tries it out for a week. Twice a test fails because the calendar is not there yet. She adds a wait for exactly this calendar, and then it is quiet. A line about it goes into the form: &ldquo;eager because of the video, so always wait for the calendar&rdquo;. Whoever reads it in two years will be thankful.</p>
<h3>A wrong belief: the more settings, the better</h3>
<p>On the internet there are lists with thirty switches for Chrome that are said to make tests &ldquo;stable&rdquo;. People copy them without knowing what half of them do. Each switch makes your browser a bit less like the one your customers use. A test that is only green because the security checks have been switched off proves little. Start with an empty form. Write down only what you need, and beside each point why. If nobody knows the reason any more, delete it and see what happens.</p>
<h3>What you should take with you</h3>
<p>Fill in the form, and then read the confirmation. What the test does and where it runs are two separate things. A page moves in bit by bit, and &ldquo;complete&rdquo; does not mean that nothing more is coming. There are three kinds of patience, with zero, five minutes and thirty seconds, and each language writes them down in its own unit. And behind the stall there is a generator with a little book that you should be able to find when the lamps go out.</p>
<p>Something for today: start a browser with an empty form and print all the capabilities that you get back, not just five of them. Go through the list and mark each point that you did not ask for. Then set the size of the window and <code>--headless=new</code>, take the list once more and compare.</p>
''', kw=['service', 'driver service', 'port', 'status endpoint', 'log output', 'ChromeDriverService', 'ServiceBuilder', 'local driver', 'remote driver'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Since Selenium 4, how should you describe the session you want?', ['DesiredCapabilities only', 'Browser Options classes such as ChromeOptions', 'A properties file', 'Environment variables'], 1,
       'Selenium 4 changed this.', 'As of Selenium 4 you must use the browser Options classes.')
K.quiz('e', 'What is the default page load strategy?', ['eager', 'none', 'normal', 'lazy'], 2,
       'The safest one.', 'normal is the default and waits for readyState complete.')
K.quiz('e', 'What is the default implicit wait of a new session?', ['0', '500 ms', '30 s', '5 minutes'], 0,
       'It does not wait unless asked.', 'The implicit wait timeout starts at 0.')
K.quiz('m', 'With eager, what readyState does get() wait for?', ['loading', 'interactive', 'complete', 'none'], 1,
       'DOMContentLoaded.', 'eager waits for interactive, which is when DOMContentLoaded fires.')
K.quiz('m', 'Chrome specific settings such as switches travel in which capability?', ['chrome', 'goog:chromeOptions', 'moz:chromeOptions', 'se:options'], 1,
       'A vendor prefix.', 'Browser specific options use a vendor prefix: goog for Chrome, moz for Firefox.')
K.quiz('m', 'What is the default page load timeout?', ['30 seconds', '60 seconds', '300 seconds', 'No limit'], 2,
       'Five minutes.', 'The default page load timeout is 300,000 ms.')
K.quiz('m', 'Which object is NOT used for a Remote WebDriver session?', ['Options', 'Service', 'The remote URL', 'Capabilities'], 1,
       'It starts a local program.', 'Service classes manage local drivers and cannot be used with a Remote WebDriver session.')
K.quiz('h', 'A click opens a new page. Does pageLoadStrategy normal make WebDriver wait for it to load?', ['Yes, always', 'No, the strategy applies to navigation by address, not to clicks', 'Only in Firefox', 'Only with eager'], 1,
       'Read the documentation note.', 'The documentation says the behaviour does not apply to navigation that results from clicking an element or submitting a form.')
K.quiz('h', 'You did not set unhandledPromptBehavior. What does the session report?', ['accept', 'ignore', 'dismiss and notify', 'nothing'], 2,
       'A W3C default.', 'The default user prompt handler is dismiss and notify, as the real run on this page shows.')
K.quiz('x', 'The tests pass locally and fail in CI. Which quick step tells you whether CI ran a different browser version?', ['Add sleeps', 'Print the granted capabilities, such as browserVersion', 'Switch to eager', 'Use DesiredCapabilities'], 1,
       'The session tells you the truth.', 'The capabilities returned by New Session record the browser version and platform that really ran.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'The default page load timeout is 300,000 ms. How many minutes is that?', '5', 'ms to seconds to minutes.',
       ['300,000 ms ÷ 1000 = 300 seconds.', '300 seconds ÷ 60 = 5 minutes.', eq('5 minutes')], check=5)
K.calc('e', 'Java printed the script timeout as PT30S. How many milliseconds is that?', '30000', 'PT30S means 30 seconds.',
       ['PT starts an ISO time duration, 30S is 30 seconds.', '1 second = 1000 ms.', eq('30 × 1000 = 30,000 ms')], check=30000)
K.calc('m', 'A page needs 400 ms for HTML, 300 ms to parse and 2,500 ms for images. When does get() return with eager?', '700', 'eager waits for DOMContentLoaded.',
       ['HTML arrives at 400 ms.', 'DOMContentLoaded at 400 + 300 = 700 ms.', eq('eager returns at 700 ms')], check=700, unit='ms')
K.calc('m', 'Same page. How many ms does eager save on each get() compared with normal?', '2500', 'normal also waits for the images.',
       ['normal returns at 400 + 300 + 2,500 = 3,200 ms.', 'eager returns at 700 ms.', eq('3,200 − 700 = 2,500 ms')], check=2500, unit='ms')
K.calc('h', 'A suite calls get() 600 times on that page. How many minutes does eager save in total?', '25', 'Multiply, then convert.',
       ['Each call saves 2,500 ms.', '600 × 2,500 = 1,500,000 ms = 1,500 s.', eq('1,500 ÷ 60 = 25 minutes')], check=25)
K.calc('x', 'A navigation hangs. With the default page load timeout, how long until the error, and how many hung navigations fit into a 1 hour CI limit?', '12', 'Five minutes each.',
       ['Each hung navigation waits 300 s = 5 minutes.', 'One hour is 60 minutes.', eq('60 ÷ 5 = 12 hung navigations, which is why many teams lower the page load timeout')], check=12)

# ---------------------------------------------------------------- assignments
K.assign('strategy', 'e', 'When does get() return?',
         '<p>Write <code>returns_at(strategy, html, dom, images)</code>. The page needs <code>html</code> ms to download, then <code>dom</code> ms to parse, then <code>images</code> ms for its resources. Return the time in ms when get() returns for <code>"normal"</code>, <code>"eager"</code> or <code>"none"</code>.</p>',
         '''
def returns_at(strategy, html, dom, images):
    # your code here
    pass
''', [('returns_at("normal", 400, 300, 2500)', 3200), ('returns_at("eager", 400, 300, 2500)', 700), ('returns_at("none", 400, 300, 2500)', 400)],
         '''
def returns_at(strategy, html, dom, images):
    if strategy == "none":
        return html
    if strategy == "eager":
        return html + dom
    return html + dom + images
''', 'none stops after the HTML, eager after parsing, normal after everything.', '<p>The three strategies are three points on the same timeline, which is why the stages simply add up.</p>')
K.assign('isodur', 'm', 'Read a Java duration',
         '<p>Java prints timeouts as ISO durations such as <code>PT0S</code>, <code>PT30S</code>, <code>PT5M</code> or <code>PT1M30S</code>. Write <code>to_ms(text)</code> that returns the number of milliseconds. Only minutes (M) and whole seconds (S) appear.</p>',
         '''
def to_ms(text):
    # your code here
    pass
''', [('to_ms("PT0S")', 0), ('to_ms("PT30S")', 30000), ('to_ms("PT5M")', 300000), ('to_ms("PT1M30S")', 90000)],
         '''
def to_ms(text):
    body = text[2:]
    total, number = 0, ""
    for ch in body:
        if ch.isdigit():
            number += ch
        elif ch == "M":
            total += int(number) * 60
            number = ""
        elif ch == "S":
            total += int(number)
            number = ""
    return total * 1000
''', 'Skip PT, collect digits, and add them up when you meet M or S.', '<p>Reading one character at a time and remembering the digits seen so far handles every combination of minutes and seconds.</p>')

K.must('Options', 'Since Selenium 4, describe sessions with Options classes. They become W3C capabilities, and browser specific ones carry a prefix such as goog:chromeOptions.')
K.must('Page load strategy', 'normal waits for complete (load), eager for interactive (DOMContentLoaded), none for the first download. It covers navigation by address, not clicks.')
K.must('Default timeouts', 'Implicit 0, page load 300,000 ms, script 30,000 ms. Java prints PT0S, PT5M and PT30S.')
K.must('Service', 'Starts and stops a local driver: file, port, arguments and logs. Not used for remote sessions.')
K.must('Granted capabilities', 'Read them after New Session to learn the real browser version, platform and defaults such as dismiss and notify.')

T = K.topic(
    slug='sessions-options', topic='sessions-options',
    step=(2, 'Control the browser', 'se-browser', 'Options, capabilities, page load strategy, timeouts, the driver service, navigation, windows and screenshots.', 'Beginner'),
    title='Sessions, options and timeouts', short='Sessions and options', badge='2.1', minutes=45, added='2026-10-29',
    lead='Describe the session you want with Options, see what the browser agrees to, choose when navigation returns, and know the three timeouts every session has.',
    desc='Options classes and W3C capabilities, vendor prefixes, Chrome switches, the granted capabilities, page load strategies normal, eager and none, the implicit, page load and script timeouts with their defaults, and the driver Service with port, logs and the Status endpoint, run in Java, Python and JavaScript.',
    summary='Options and capabilities, page load strategy, the three session timeouts and the driver service, shown with real runs.',
    keywords=['session', 'options', 'capabilities', 'page load strategy', 'timeouts', 'service', 'headless', 'chromeoptions'],
    recap='<p>Options describe the session and become W3C capabilities. The page load strategy decides when navigation returns. Each session has implicit, page load and script timeouts with fixed defaults. A Service starts the local driver, and the granted capabilities tell you what really ran.</p>')
