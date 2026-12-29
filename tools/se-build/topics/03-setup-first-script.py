# Chapter 1.3: installing Selenium, Selenium Manager and the eight basic components of a script. Sources:
# selenium.dev documentation (Install a Selenium library, Write your first Selenium script, Selenium Manager, Service,
# Quitting sessions), the package metadata of Selenium 4.51.0 (Python requires >=3.10, selenium-webdriver engines
# node >=22, Java jars built for Java 11), and real runs of selenium-manager 0.4.51 recorded when the page was built.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

EIGHT = tri('eight', 'The eight basic components of a Selenium script', java=r'''
import java.time.Duration;  ## Duration describes a length of time, used for the wait below.
import org.openqa.selenium.By;  ## By holds the ways to locate an element: by name, by CSS selector and more.
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;  ## A WebElement is your handle on one element of the page.
import org.openqa.selenium.chrome.ChromeDriver;

public class FirstScript {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();  ## 1. Start the session. Chrome opens with a fresh profile.
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");  ## 2. Take action on the browser: go to the practice form.
        String title = driver.getTitle();  ## 3. Request browser information: the page title.
        System.out.println("Title: " + title);
        driver.manage().timeouts().implicitlyWait(Duration.ofMillis(500));  ## 4. Establish a waiting strategy. Find calls will now retry for up to half a second.
        WebElement textBox = driver.findElement(By.name("my-text"));  ## 5. Find an element: the text box whose name attribute is my-text.
        WebElement submitButton = driver.findElement(By.cssSelector("button"));  ## 5. Find another: the first button on the page.
        textBox.sendKeys("Selenium");  ## 6. Take action on an element: type into the box.
        submitButton.click();  ## 6. Click Submit. The browser loads the next page.
        WebElement message = driver.findElement(By.id("message"));  ## Find the message on the new page. The implicit wait gives it time to appear.
        String value = message.getText();  ## 7. Request element information: its visible text.
        System.out.println("Message: " + value);
        driver.quit();  ## 8. End the session. The browser and the driver both close.
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By  ## By holds the locator strategies: By.NAME, By.CSS_SELECTOR and more.

driver = webdriver.Chrome()  ## 1. Start the session. Chrome opens with a fresh profile.
driver.get("https://www.selenium.dev/selenium/web/web-form.html")  ## 2. Take action on the browser: go to the practice form.
title = driver.title  ## 3. Request browser information: the page title.
print("Title:", title)
driver.implicitly_wait(0.5)  ## 4. Establish a waiting strategy. Python takes seconds, so 0.5 means half a second.
text_box = driver.find_element(by=By.NAME, value="my-text")  ## 5. Find an element by its name attribute.
submit_button = driver.find_element(by=By.CSS_SELECTOR, value="button")  ## 5. Find the first button with a CSS selector.
text_box.send_keys("Selenium")  ## 6. Take action on an element: type into the box.
submit_button.click()  ## 6. Click Submit. The browser loads the next page.
message = driver.find_element(by=By.ID, value="message")  ## Find the message on the new page.
value = message.text  ## 7. Request element information: its visible text.
print("Message:", value)
driver.quit()  ## 8. End the session. The browser and the driver both close.
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');  ## Builder makes drivers, Browser names browsers, By builds locators.

(async function firstScript() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();  ## 1. Start the session. Chrome opens with a fresh profile.
  await driver.get('https://www.selenium.dev/selenium/web/web-form.html');  ## 2. Take action on the browser: go to the practice form.
  const title = await driver.getTitle();  ## 3. Request browser information: the page title.
  console.log('Title: ' + title);
  await driver.manage().setTimeouts({ implicit: 500 });  ## 4. Establish a waiting strategy. JavaScript takes milliseconds.
  const textBox = await driver.findElement(By.name('my-text'));  ## 5. Find an element by its name attribute.
  const submitButton = await driver.findElement(By.css('button'));  ## 5. Find the first button with a CSS selector.
  await textBox.sendKeys('Selenium');  ## 6. Take action on an element: type into the box.
  await submitButton.click();  ## 6. Click Submit. The browser loads the next page.
  const message = await driver.findElement(By.id('message'));  ## Find the message on the new page.
  const value = await message.getText();  ## 7. Request element information: its visible text.
  console.log('Message: ' + value);
  await driver.quit();  ## 8. End the session. The browser and the driver both close.
})();
''', expect='Message: Received!')

TIDY = tri('tidy', 'Quit even when something fails', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.NoSuchElementException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class AlwaysQuit {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();  ## Start the session outside the try, so driver is known in finally.
        try {  ## Everything that might fail goes inside try.
            driver.get("https://www.selenium.dev/selenium/web/web-form.html");
            driver.findElement(By.id("no-such-id"));  ## This element does not exist, so this line throws.
            System.out.println("never printed");  ## Java jumps straight to catch and never reaches this line.
        } catch (NoSuchElementException e) {  ## Catch the error so we can report it.
            System.out.println("Failed: " + e.getMessage().split("\n")[0]);  ## Print only the first line of the message.
        } finally {  ## finally runs whether the try worked or failed.
            driver.quit();  ## So the browser always closes.
            System.out.println("Browser closed");
        }
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By

with webdriver.Chrome() as driver:  ## A with block calls driver.quit() for you when the block ends, even after an error.
    driver.get("https://www.selenium.dev/selenium/web/web-form.html")
    try:
        driver.find_element(By.ID, "no-such-id")  ## This element does not exist, so this line raises.
        print("never printed")
    except NoSuchElementException as e:  ## Catch the error so we can report it.
        print("Failed:", e.msg.split("\n")[0])  ## e.msg is the message from the driver. Keep its first line.
print("Browser closed")  ## We are outside the with block, so quit has already run.
''', js=r'''
const { Builder, Browser, By, error } = require('selenium-webdriver');  ## error holds the exception classes.

(async function alwaysQuit() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  try {  ## Everything that might fail goes inside try.
    await driver.get('https://www.selenium.dev/selenium/web/web-form.html');
    await driver.findElement(By.id('no-such-id'));  ## This element does not exist, so the promise rejects.
    console.log('never printed');
  } catch (e) {
    if (!(e instanceof error.NoSuchElementError)) throw e;  ## Only swallow the error we expected. Anything else is a real bug.
    console.log('Failed: ' + e.message.split('\n')[0]);
  } finally {  ## finally runs whether the try worked or failed.
    await driver.quit();  ## So the browser always closes.
    console.log('Browser closed');
  }
})();
''', expect='Browser closed')

MISMATCH = solo('mismatch', 'What an old driver on a new browser looks like', 'py', r'''
from selenium import webdriver
from selenium.common.exceptions import SessionNotCreatedException
from selenium.webdriver.chrome.service import Service  ## Service describes how to start the driver program.

service = Service(executable_path="/opt/drivers/chromedriver-147")  ## Point Selenium at an old chromedriver 147 on purpose. Selenium Manager is now skipped.
try:
    driver = webdriver.Chrome(service=service)  ## Chrome on this machine is version 153, so New Session fails.
    driver.quit()
except SessionNotCreatedException as e:  ## The driver answered with the W3C error code session not created.
    print(e.msg.split("\n")[0])  ## Print the first line of the driver's message.
''', expect='only supports Chrome version 147', why='Python only, because the error comes from chromedriver and reads the same in every language. The driver path is given by hand, so Selenium Manager never gets the chance to fix it.')

K.lesson('install', 'Install Selenium for your language', f'''
<h3>A choir that sings from the same edition</h3>
<p>At the first rehearsal of a village choir the conductor says: &ldquo;Page 14, second line.&rdquo; Half of the singers turn to page 14. The other half have an older edition from the attic, and there the second line on page 14 belongs to a different song. Nobody is doing anything wrong. They simply do not have the same book. From the second rehearsal on the edition is written on the notice board, and whoever is new gets it handed to them at the door.</p>
<p>A program that uses other people&rsquo;s work also has such a book: the library. If two people in a team have different editions of it, the same test does one thing here and another thing there. So the first question when setting up is not only &ldquo;how do I get Selenium&rdquo; but also &ldquo;how do I make sure that everybody has the same one&rdquo;.</p>
<p>There are two things you need on your computer. The Selenium library for your language, and a browser. The third, the driver that you know from the last chapter, you no longer have to fetch yourself. That is what the next lesson is about.</p>
{table(['Language', 'Minimum version for Selenium 4.51', 'How you add Selenium'], [
    ['Java', 'Java 11 (the jars are built for Java 11)', 'A build tool. Add <code>org.seleniumhq.selenium:selenium-java</code> to Maven or Gradle.'],
    ['Python', 'Python 3.10', '<code>pip install selenium</code>, or a line <code>selenium==4.51.0</code> in requirements.txt'],
    ['JavaScript', 'Node.js 22', '<code>npm install selenium-webdriver</code>']])}
<p>The middle column names the oldest version of your language with which the library still works. Look at what is installed on your computer before you begin, with <code>java -version</code>, <code>python3 --version</code> or <code>node --version</code>. If the number is lower than the one in the table, renew this first. Otherwise you will get error messages that seem to have nothing to do with the cause. With a later version of Selenium the numbers can rise, and the page of the package always shows the current ones.</p>
<h3>Java</h3>
<p>In Java nobody downloads the files by hand any more. A build tool does it. You write into a file which books you need, and it fetches them and everything that they refer to in turn.</p>
{src('java', """<dependency>
  <groupId>org.seleniumhq.selenium</groupId>
  <artifactId>selenium-java</artifactId>
  <version>4.51.0</version>
</dependency>""", 'pom.xml')}
<p>Three lines name the publisher, the title and the edition. If somebody else copies the project, Maven reads the same three lines and gets the same book. With Gradle, the other widespread tool, the same three pieces stand in one line: <code>testImplementation 'org.seleniumhq.selenium:selenium-java:4.51.0'</code>.</p>
<h3>Python and JavaScript</h3>
{shell('Install in a fresh project', """python3 -m venv .venv
source .venv/bin/activate
pip install selenium
npm init -y
npm install selenium-webdriver""")}
<p>In Python the first two lines create a place of its own for this project and step into it. This is called a virtual environment. Think of a shelf for each choir instead of one big pile for all of them. On a Windows computer the second line is different: there it reads <code>.venv\\Scripts\\activate</code>. If you see the name of the environment in brackets at the beginning of the line, you are standing in front of the right shelf.</p>
<p>In JavaScript <code>npm init -y</code> creates the file <code>package.json</code>, and <code>npm install</code> adds the library to it. That is the notice board.</p>
{note('Use a virtual environment in Python and a package.json in JavaScript. Each project then pins its own Selenium version, so upgrading one project never breaks another.', 'tip')}
<p>In Python too you should write the edition down, in a file called <code>requirements.txt</code> with the line <code>selenium==4.51.0</code>. The two equals signs mean exactly this one and no other. Then whoever joins gets the same book with <code>pip install -r requirements.txt</code>.</p>
{scene('a new tester joins the team', '<p>Priya clones the test project on her first day. She runs <code>mvn test</code>, Maven reads the version from pom.xml and fetches selenium-java 4.51.0. She already has Chrome. She does not download chromedriver at all: the first test run asks Selenium Manager for it. Her setup takes minutes, and her machine runs the same Selenium version as everyone else.</p>')}
<p>What took minutes in this story used to take half a day and sometimes a whole one. It is not because Priya is so quick. It is because everything she needs is written down in a file and nobody has to remember it.</p>
''', kw=['install', 'maven', 'gradle', 'pip install selenium', 'npm install selenium-webdriver', 'requirements', 'java 11', 'python 3.10', 'node 22', 'virtual environment'])

K.lesson('manager', 'Selenium Manager finds the driver', f'''
<h3>Ski boots and bindings</h3>
<p>In a ski hire shop a technician adjusts the binding to the boot. The boot must sit firmly, and in a fall the binding must open. If you come back next year with new boots that are two centimetres longer, the old setting no longer fits. The ski is in order and the boot is too. But the two do not belong together any more, and nobody can ski with them.</p>
<p>The browser is the boot. It grows. Every few weeks Chrome renews itself, quietly and without asking. The driver is the binding. It has been made for a certain version of the browser.</p>
<p>In the past everybody had to be their own technician. You looked up which Chrome you had, searched for the matching driver on a page, unpacked it and put it into a folder where the system would find it. That went well until the next night in which Chrome grew. In the morning all the tests were red.</p>
<p>Since version 4.6 the technician comes with the skis. He is called Selenium Manager, a small program that is inside the library. If you start a browser and have not said anything about a driver, he gets to work.</p>
{viz('se-manager')}
<p>Play with this animation for a few minutes, it is worth it. Begin with everything as it is. No driver given, none on the computer, Chrome installed, internet available. That is the situation of a new computer. Then tick &ldquo;A chromedriver is on PATH&rdquo; and take away the tick beside &ldquo;That driver matches the browser&rdquo;. You are looking at the most common cause of a red Tuesday morning. After that switch off the internet with an empty cache and see where the path ends.</p>
<p>PATH, by the way, is a list of folders in which your computer looks when a program is called by name. If something old lies there, it is found before anybody asks about something new.</p>
{steps('Automated driver management, as the documentation lists it', [
    '<b>Browser version discovery.</b> It runs a shell command such as <code>google-chrome --version</code> to learn which browser version is installed.',
    '<b>Driver version discovery.</b> It asks the browser vendor which driver version fits that browser.',
    '<b>Driver download.</b> It downloads the driver archive, unpacks it and stores it.',
    '<b>Driver cache.</b> Drivers live in <code>~/.cache/selenium</code>. Next time the same driver is taken from there.'])}
<p>Four steps, and the fourth is the reason why only the first start takes longer. What has been fetched once stays in a cupboard, the cache. If the right driver is in there, nobody goes out again. If even the browser itself is missing, the technician can fetch that too. It is then called Chrome for Testing, an edition of Chrome that does not renew itself overnight.</p>
<h3>Watching the technician at work</h3>
<p>You can call Selenium Manager yourself and have it told to you what it is doing.</p>
{shell('Ask Selenium Manager what it would use', 'selenium-manager --browser chrome --offline --debug', out="""
[DEBUG] Offline flag set, but also asked not to avoid browser downloads. Honouring offline flag
[DEBUG] Using Selenium Manager in offline mode
[DEBUG] Found chromedriver 153.0.8010.12 in PATH: /usr/local/bin/chromedriver
[DEBUG] chrome detected at /opt/google/chrome/chrome
[DEBUG] Running command: /opt/google/chrome/chrome --version
[DEBUG] Output: "Google Chrome for Testing 153.0.8010.12 "
[DEBUG] Detected browser: chrome 153.0.8010.12
[DEBUG] Exception managing chrome: Unable to discover proper chromedriver version in offline mode
[INFO ] Driver path: /usr/local/bin/chromedriver
[INFO ] Browser path: /opt/google/chrome/chrome""", cap='Recorded with selenium-manager 0.4.51 on Linux (timestamps removed, folder names shortened)')}
<p>Read the lines like a diary. There is a driver in a folder. There is a browser. It is asked for its version. The two numbers are the same, 153.0.8010.12. At the end stand the two paths that are handed to the library. The network had been switched off for this recording, hence the remarks about offline mode.</p>
{shell('An old driver on PATH', 'selenium-manager --browser chrome --offline --debug', out="""
[DEBUG] Found chromedriver 147.0.7727.24 in PATH: /opt/drivers/chromedriver
[DEBUG] Detected browser: chrome 153.0.8010.12
[WARN ] The chromedriver version (147.0.7727.24) detected in PATH at /opt/drivers/chromedriver might not be compatible with the detected chrome version (153.0.8010.12) ... so it is advised to delete the driver in PATH and retry
[INFO ] Driver path: /opt/drivers/chromedriver""", cap='Recorded with selenium-manager 0.4.51 on Linux (timestamps removed, folder names and one line shortened)')}
<p>And here is the same computer with an old binding. Look at the numbers: 147 for the driver, 153 for the browser. The technician sees it, and he says so. But he does not throw away your things. If you have put a driver there yourself, he assumes that you had a reason.</p>
{MISMATCH}
<p>This is what it looks like in the program afterwards. The message is short and names the number that the driver can handle. If you ever see it, you do not need to search in your code. Look for an old chromedriver on the computer and delete it.</p>
{note('If you pass a driver path yourself, Selenium trusts you and never calls Selenium Manager. The documentation says that with Selenium 4.6 or newer you should not need to set a driver location at all. Delete old drivers from PATH and let Selenium Manager do the job.', 'warn')}
<h3>If something has to be set after all</h3>
<p>Most people never have to set anything. It is different in a company in which every connection to the outside goes through a gate, a proxy. Then the technician has to know where the gate is.</p>
{flow(('Command line arguments', 'What the binding passes, built from your browser options, such as --browser-version.'), ('se-config.toml', 'A file in the cache folder, for example proxy = "myproxy:8080".'), ('Environment variables', 'The same key in capitals with SE_ in front, for example SE_PROXY or SE_OFFLINE.'))}
<p>There are three places, and the first one in which something is written counts. For a single computer an environment variable is the simplest. For a build machine on which several projects run, the file is better.</p>
{table(['Setting', 'Default', 'What it does'], [
    ['<code>cache-path</code>', '<code>~/.cache/selenium</code>', 'Where drivers, browsers and metadata are stored'],
    ['<code>ttl</code>', '3600 seconds', 'How long resolved versions are trusted before asking the vendor again'],
    ['<code>offline</code>', 'false', 'No network requests or downloads at all'],
    ['<code>avoid-stats</code>', 'false', 'Selenium Manager sends anonymous usage numbers to Plausible once a day. Set SE_AVOID_STATS=true to stop it.'],
    ['<code>proxy</code>', 'none', 'An HTTP proxy for the downloads']])}
<p>The setting <code>ttl</code> is worth a word. For one hour the technician remembers what he has found out and does not ask again. That saves time. The other one is <code>avoid-stats</code>. By default anonymous figures about usage are reported once a day. If that is not wanted in your company, you now know the switch.</p>
{deep('Why Rust and why a separate program', '<p>The same driver logic is needed by five bindings. Writing it once as a separate program, compiled for each operating system, means Java, Python, JavaScript, C# and Ruby all behave the same way, and a fix lands in every language at once. Selenium Manager versions mirror Selenium: Selenium 4.51.0 ships Selenium Manager 0.4.51.</p>')}
''', kw=['selenium manager', 'driver management', 'chromedriver', 'evergreen', 'session not created', 'cache', 'se-config.toml', 'SE_OFFLINE', 'chrome for testing', 'browserVersion', 'PATH'])

K.lesson('eight', 'The eight steps of a first script', f'''
<h3>A visit to the library</h3>
<p>You go into a library. You step up to the desk. You ask whether they are open until six. You wait until the person in front of you has finished. You look for the shelf. You take out the book and open it. You read the sentence you came for. And you leave and close the door behind you.</p>
<p>That is eight steps, and nearly every errand can be broken down like this. The Selenium documentation does the same with a first script. It says that almost everything is one of two things. Either you tell the browser to do something, or you ask it something.</p>
{table(['Step', 'What it means', 'In this example'], [
    ['1. Start the session', 'Create a driver. A browser opens.', 'Chrome'],
    ['2. Take action on the browser', 'Navigate, go back, resize and so on.', 'Open the web form'],
    ['3. Request browser information', 'Title, address, window handles, cookies.', 'Read the title'],
    ['4. Establish a waiting strategy', 'Make sure an element is present before you look for it.', 'Implicit wait of 500 ms'],
    ['5. Find an element', 'Most commands are about elements.', 'The text box and the button'],
    ['6. Take action on an element', 'Type, click, clear.', 'Type Selenium, click Submit'],
    ['7. Request element information', 'Text, attributes, size, state.', 'Read the message'],
    ['8. End the session', 'Quit the driver and close the browser.', 'quit']])}
<p>Read the table once from top to bottom and tell yourself the visit to the library while doing so. You will meet these eight steps in every test that you read from now on. They are not always in this order, and some appear several times. But if you look at an unfamiliar test and ask of each line which of the eight it is, it loses its terror.</p>
{EIGHT}
<p>Now with the browser. The page is a practice form that the Selenium project keeps for exactly this purpose. You may try out whatever you like there.</p>
<p>First the session. Then the page. The title is asked for and printed, &ldquo;Web form&rdquo;. Then comes the waiting rule: if something is not there at once, keep looking for it for up to half a second. After that two elements are looked for, a text field with the name <code>my-text</code> and the first button. Something is typed in, the button is pressed. The browser loads a new page. On it an element with the id <code>message</code> is looked for and its text is read: &ldquo;Received!&rdquo;.</p>
<p>Notice the moment after the click. The old page has gone, the new one is on its way. If the next line looks at once, it may find nothing. The half second in step four is what makes it work. Take the line out once and start the program ten times. Perhaps it goes well every time. Perhaps it fails once. This &ldquo;perhaps&rdquo; will occupy us in chapter 4.1.</p>
{note('The documentation itself warns that an implicit wait is rarely the best solution. It is used here because it is the easiest to show. Chapter 4.1 replaces it with explicit waits.', 'warn')}
<p>In the three languages there are small differences that everybody stumbles over once. Java and JavaScript write <code>findElement</code>, Python writes <code>find_element</code>. The half second is <code>Duration.ofMillis(500)</code> in Java, <code>0.5</code> in Python and <code>500</code> in JavaScript. In JavaScript there is also an <code>await</code> in front of nearly every line, as every answer comes by post and has to be waited for.</p>
<h3>Try it here</h3>
<p>The box below is a practice browser that runs inside this page. It is not the real Selenium, but it understands the same lines in all three languages and shows for each which postcard would be sent. Let it run one line at a time. Then replace the word &ldquo;Selenium&rdquo; by your own name and run it again. And at the end misspell the name of the field on purpose, <code>my-txt</code>, and read what happens. It is better to see your first error message here than on a day when you are in a hurry.</p>
<div class="sp" data-sp="first"></div>
''', kw=['first script', 'eight components', 'start session', 'navigate', 'title', 'implicit wait', 'find element', 'send keys', 'click', 'get text', 'quit', 'playground'])

K.lesson('tidy', 'Always end the session', f'''
<h3>The gas stove on the campsite</h3>
<p>On a campsite somebody is cooking soup on a small gas stove. If everything goes well, they eat, turn off the gas and wash up. But one evening the pot tips over, there is a lot of shouting, everybody runs for cloths, and nobody thinks of the gas. Turning it off belongs to cooking even if there was no soup in the end. Especially then.</p>
<p>The last of the eight steps is the gas tap, and beginners forget it for the same reason. As long as the program runs through to the end, it works. But if something fails in the middle, the program jumps out, and the line with <code>quit</code> at the bottom is never reached. The browser stays open. The driver stays running. You do not notice it with one. On a build machine on which a hundred tests fail every night there are a hundred browsers after one night, and after three nights the machine stands still, and the message then speaks of memory and not of a forgotten line.</p>
<p>The solution is an old one. You write the closing where it is reached in any case.</p>
{TIDY}
<p>In the example an element is looked for that does not exist. This is on purpose. The search fails, the program jumps, and yet at the end &ldquo;Browser closed&rdquo; stands in the output. In Java and JavaScript a block called <code>finally</code> takes care of this. It is run after everything else, whether that went well or not. In Python there is something even shorter. The line <code>with webdriver.Chrome() as driver:</code> says &ldquo;for as long as I am in this block&rdquo;. When you leave it, no matter how, the browser is closed.</p>
<p>Look at the error message as well. It names how the search was done and for what. With this you can almost always see whether there is a typing mistake in the name.</p>
<h3>Closing a window or leaving the house</h3>
{table(['', 'quit', 'close'], [
    ['Closes', 'Every window and tab of the session', 'Only the current window or tab'],
    ['Driver process', 'Stopped', 'Keeps running while other windows are open'],
    ['After it', 'The driver object cannot be used again', 'Switch to another window to carry on']])}
<p>There are two commands that sound alike. <code>close</code> closes the window you are in. If others are still open, the house stays inhabited, and the driver goes on running. <code>quit</code> goes through all the rooms, closes everything and locks the front door. At the end of a test you want <code>quit</code>. You need <code>close</code> only when a page has opened a second window and you want to get rid of just that one.</p>
{note('In a test framework the setup and teardown hooks do this job: start the driver before each test and quit it after each test, pass or fail. Chapter 5.1 shows the hooks in JUnit 5, pytest and Mocha.', 'tip')}
<p>When you write tests in a framework later on, you will no longer write this line into each test. You write it once, in a place that is run after every test. But you should know why it stands there, for otherwise somebody will delete it one day because &ldquo;it works without it too&rdquo;.</p>
{ladder(
    '<p>Open the browser, do your steps, close the browser. Close it even if something goes wrong.</p>',
    '<p>Wrap your steps in try and finally, or use Python with. quit sends Delete Session, the driver closes the browser, and the binding stops the driver process.</p>',
    '<p>Driver processes and browser profiles are operating system resources. A suite that leaks them slows down and then fails with port or memory errors far from the real cause. One driver per test with guaranteed teardown keeps every test independent.</p>',
    '<p>The binding owns the driver process through a Service object. quit both ends the W3C session and stops the service. A remote session on a Grid has no local service, so there quit only ends the session and the Grid frees the slot. Chapter 6.1 covers session timeouts that clean up after clients that never quit.</p>')}
<h3>A second example: the knitting shop in Klaksvík</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Rannvá runs a small shop for wool and jumpers in Klaksvík on the Faroe Islands. Her nephew Jógvan is learning programming and wants to write a test for the online shop as his first real piece of work: search for a jumper in size M, put it into the basket, read the price.</p>
<p>On the first evening he installs everything. He uses a guide from the year 2019 that he has found somewhere. It says that you have to download chromedriver, unpack it and copy it into a certain folder. He does so. It does not fit his Chrome. He looks for an older one. It does not fit either. At eleven he goes to bed.</p>
<p>The next day he deletes everything and begins again. A place of its own for the project, one line to install, no driver. The program with the eight steps runs at the first attempt. &ldquo;What did I do for four hours yesterday?&rdquo; he asks. He had been the technician in the ski shop, although one had been standing beside him all the time.</p>
<p>Then he changes the example to the shop. Address, field, button. The price is read, 895 kroner. He is pleased and builds in two more jumpers. While doing so he keeps making typing mistakes, and each time the program stops in the middle. Towards evening the fan of his laptop is roaring. He opens the list of running programs and counts 23 windows of Chrome that he cannot see and just as many drivers.</p>
<p>He turns off the gas, so to speak, and puts the whole thing into a <code>with</code> block. Since then he can make as many mistakes as he likes. On Sunday he shows his aunt how the browser operates itself as if by magic. She watches the letters appear in the search field. &ldquo;It types faster than I do,&rdquo; she says, &ldquo;but it doesn&rsquo;t ask whether the customer might need a cap as well.&rdquo;</p>
<h3>A wrong belief: first set up everything perfectly, then begin</h3>
<p>Many people spend their first week with setting up, comparing editors and reading about folders for a hundred tests that do not exist yet. All you need is one library, one browser and one file. The first test may look ugly. It must only do two things: come to a clear result, and tidy up after itself. Everything else in this subject is there to make it more beautiful afterwards.</p>
<h3>What you should take with you</h3>
<p>Write down the edition, so that everybody sings from the same book. Leave the binding to the technician, and do not put any old drivers in his way. Nearly every test consists of the same eight steps, of telling and asking. And the gas is turned off even if the soup has tipped over.</p>
<p>Something for today: set up the project on your computer and let the program with the eight steps run in your language. Then break it in three ways, one after the other. Misspell the name of the field. Take out the line for the waiting. Take out <code>quit</code>. Write down for each what you see, and after the third look in the list of running programs.</p>
''', kw=['quit', 'close', 'finally', 'with statement', 'context manager', 'teardown', 'resource leak', 'service'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which command installs Selenium for JavaScript?', ['npm install selenium', 'npm install selenium-webdriver', 'pip install selenium-webdriver', 'npm install webdriver-manager'], 1,
       'The package name has two words.', 'The JavaScript package is selenium-webdriver.')
K.quiz('e', 'Since which Selenium version does Selenium Manager ship with every release?', ['4.0', '4.6', '4.11', '3.141'], 1,
       'It came after Selenium 4.0.', 'The documentation says Selenium Manager is shipped out of the box with each release as of version 4.6.')
K.quiz('e', 'Where does Selenium Manager cache drivers by default?', ['/tmp', 'The project folder', '~/.cache/selenium', 'The Windows folder'], 2,
       'A hidden folder in your home directory.', 'The default cache path is ~/.cache/selenium.')
K.quiz('e', 'Which step of a first script is most often forgotten and leaves browsers running?', ['Start the session', 'Find an element', 'End the session with quit', 'Request the title'], 2,
       'The last one.', 'Without quit the driver and browser keep running. Put it in finally or a with block.')
K.quiz('m', 'Chrome updates itself from 113 to 115 while chromedriver 113 is on PATH, and you passed nothing else. What error do you get?', ['no such element', 'session not created: This version of ChromeDriver only supports Chrome version 113', 'timeout', 'stale element reference'], 1,
       'The browser and driver do not match.', 'The driver refuses to start a session for a browser version it does not support. This is the example in the Selenium Manager documentation.')
K.quiz('m', 'You pass the path of a chromedriver yourself through a Service. When does Selenium Manager run?', ['Always first', 'Never, because a driver was given', 'Only on Windows', 'After the session starts'], 1,
       'It is only a fallback.', 'Selenium Manager only operates as a fallback, when no driver is provided.')
K.quiz('m', 'In Python, driver.implicitly_wait(0.5) waits up to how long?', ['0.5 milliseconds', '0.5 seconds', '5 seconds', '500 seconds'], 1,
       'Python times are in seconds.', 'Python takes seconds, so 0.5 is half a second. Java uses Duration.ofMillis(500) and JavaScript uses implicit: 500.')
K.quiz('m', 'Which order of preference does Selenium Manager use for its configuration?', ['Environment, file, command line', 'Command line, se-config.toml, environment variables', 'File, command line, environment', 'Only environment variables'], 1,
       'The most specific wins.', 'Command line arguments first, then the configuration file, then SE_ environment variables.')
K.quiz('h', 'What is the difference between quit and close?', ['None', 'close ends the session and quit closes one tab', 'quit closes every window and ends the session, close only closes the current window', 'quit only works on Grid'], 2,
       'One of them stops the driver.', 'close closes the current window. quit closes them all, ends the session and stops the driver process.')
K.quiz('x', 'Since 4.11, what does Selenium Manager do when browserVersion is set to 114 and Chrome 114 is not installed?', ['It fails', 'It uses the installed Chrome anyway', 'It downloads Chrome for Testing 114 into the cache and a matching chromedriver', 'It installs Chrome system wide'], 2,
       'Automated browser management.', 'It discovers, downloads and caches Chrome for Testing 114, and manages the matching driver too.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'Selenium Manager trusts resolved versions for its TTL of 3600 seconds. How many hours is that?', '1', 'Divide by 3600 seconds per hour.',
       ['The TTL is given in seconds: 3600.', 'There are 60 × 60 = 3,600 seconds in an hour.', eq('3600 ÷ 3600 = 1 hour')], check=1)
K.calc('e', 'An implicit wait is set to 500 ms. The element appears after 300 ms. About how long does find_element take?', '300', 'It returns as soon as the element is there.',
       ['The implicit wait is the most it will wait, not a fixed delay.', 'The driver keeps looking and finds the element at 300 ms.', eq('About 300 ms')], check=300, unit='ms')
K.calc('m', 'Downloading chromedriver takes 4 seconds the first time. A suite starts 50 sessions. With the cache, how many seconds of download time does the suite spend in total?', '4', 'Only the first one downloads.',
       ['Session 1: not cached, download 4 s.', 'Sessions 2 to 50: the driver is in ~/.cache/selenium.', eq('4 + 49 × 0 = 4 seconds')], check=4)
K.calc('m', 'A failing test leaves its browser open. Each leftover Chrome uses 300 MB. After 40 failing tests, how many GB are wasted? (1 GB = 1000 MB)', '12', 'Multiply, then convert.',
       ['Each failing test leaves one Chrome of 300 MB.', '40 × 300 = 12,000 MB.', eq('12,000 ÷ 1000 = 12 GB')], check=12, unit='GB')
K.calc('h', 'Python waits in seconds, Java in Duration and JavaScript in milliseconds. A Python test uses implicitly_wait(2.5). What number goes in JavaScript setTimeouts({implicit: ?})', '2500', 'Seconds to milliseconds.',
       ['Python reads 2.5 as seconds.', 'JavaScript wants milliseconds, and 1 second = 1000 ms.', eq('2.5 × 1000 = 2500 ms')], check=2500)
K.calc('x', 'A team has 3 browsers and drivers to keep in step. Chrome updates every 4 weeks. Over a 52 week year, how many manual chromedriver updates does Selenium Manager save, if each Chrome update needed one?', '13', 'Updates per year.',
       ['A year has 52 weeks.', 'One Chrome update every 4 weeks means 52 ÷ 4 updates.', eq('52 ÷ 4 = 13 updates a year, each a chance of a broken suite')], check=13)

# ---------------------------------------------------------------- assignments
K.assign('envkey', 'e', 'Turn a configuration key into its environment variable',
         '<p>Write <code>env_name(key)</code>. The documentation says each Selenium Manager key becomes an environment variable by turning it to capitals, replacing every dash with an underscore and adding the prefix <code>SE_</code>. So <code>browser-version</code> becomes <code>SE_BROWSER_VERSION</code>.</p>',
         '''
def env_name(key):
    # your code here
    pass
''', [('env_name("browser-version")', 'SE_BROWSER_VERSION'), ('env_name("offline")', 'SE_OFFLINE'), ('env_name("avoid-stats")', 'SE_AVOID_STATS'), ('env_name("skip-driver-in-path")', 'SE_SKIP_DRIVER_IN_PATH')],
         '''
def env_name(key):
    return "SE_" + key.upper().replace("-", "_")
''', 'upper() and replace() do all the work.', '<p>The order of upper and replace does not matter here because a dash has no capital form.</p>')
K.assign('pick', 'm', 'Which setting wins?',
         '<p>Write <code>setting(cli, toml, env)</code>. Each argument is the value from that place, or <code>None</code> if it was not set there. Return the value Selenium Manager uses: command line first, then the configuration file, then the environment variable. If none is set, return <code>None</code>.</p>',
         '''
def setting(cli, toml, env):
    # your code here
    pass
''', [('setting("120", "118", "117")', '120'), ('setting(None, "118", "117")', '118'), ('setting(None, None, "117")', '117'), ('setting(None, None, None)', None)],
         '''
def setting(cli, toml, env):
    for value in (cli, toml, env):
        if value is not None:
            return value
    return None
''', 'Check the three places in order and return the first one that is set.', '<p>Testing <code>is not None</code> matters: a value such as an empty string or 0 counts as set.</p>')

K.must('Install', 'Java: selenium-java with Maven or Gradle (Java 11+). Python: pip install selenium (3.10+). JavaScript: npm install selenium-webdriver (Node 22+).')
K.must('Selenium Manager', 'Ships with Selenium since 4.6. A fallback that discovers the browser version, resolves, downloads and caches the driver in ~/.cache/selenium, and since 4.11 can download browsers.')
K.must('Driver mismatch', 'An old driver on PATH or given by hand gives session not created. Delete it and let Selenium Manager match the driver.')
K.must('Eight components', 'Start session, act on browser, ask the browser, wait strategy, find element, act on element, ask the element, end session.')
K.must('Always quit', 'Put quit in finally, or use a Python with block. quit closes every window and stops the driver, close only closes one window.')

T = K.topic(
    slug='setup-first-script', topic='setup-first-script',
    step=(1, 'Meet Selenium', 'se-meet', 'What Selenium is, how it talks to a browser through the W3C WebDriver protocol, and your first script in Java, Python and JavaScript.', 'Beginner'),
    title='Setup, Selenium Manager and your first script', short='Setup and first script', badge='1.3', minutes=45, added='2026-10-29',
    lead='Install Selenium in Java, Python or JavaScript, watch Selenium Manager find the right driver, and write the eight steps every Selenium script is made of.',
    desc='Installing Selenium with Maven, pip and npm, minimum versions, Selenium Manager and its four steps, browser management, the cache, configuration order, a real driver mismatch error, the eight basic components of a script in three languages, a practice browser, and quit versus close.',
    summary='Install Selenium, let Selenium Manager match the driver, and write and tidy up your first real script.',
    keywords=['setup', 'install', 'selenium manager', 'first script', 'eight components', 'quit', 'close', 'chromedriver'],
    recap='<p>Add the Selenium library with your build tool, keep a browser installed and let Selenium Manager find, download and cache the matching driver. Every script follows eight steps from starting a session to quitting it, and quit belongs in a finally or with block so it always runs.</p>')
