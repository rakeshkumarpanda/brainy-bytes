from pkit import part, say, quiz, calc, panel, four, one, js, ts, py, jv, shown, walk, step, table, tip, by, viz

MODULE = ('🚀', 'Getting started', 'pw-start', 'What Playwright is, how one line of a test travels to the browser, and the tools you get in Java, Python, JavaScript and TypeScript.')

# ---------- code that runs for real when the page is built ----------
FIRST_JS = '''import { chromium } from 'playwright';

const browser = await chromium.launch();          // start a real Chromium, with no window
const page = await browser.newPage();             // open a new tab
await page.goto('http://localhost:4173/products');
console.log('Title:', await page.title());
await page.screenshot({ path: 'products.png' });  // save a picture of the page
await browser.close();'''

FIRST_TS = '''import { chromium, type Browser, type Page } from 'playwright';

const browser: Browser = await chromium.launch();
const page: Page = await browser.newPage();
await page.goto('http://localhost:4173/products');
const title: string = await page.title();
console.log('Title:', title);
await page.screenshot({ path: 'products.png' });
await browser.close();'''

FIRST_PY = '''from playwright.sync_api import sync_playwright

with sync_playwright() as p:                      # start the Playwright driver
    browser = p.chromium.launch()                 # start a real Chromium, with no window
    page = browser.new_page()                     # open a new tab
    page.goto("http://localhost:4173/products")
    print("Title:", page.title())
    page.screenshot(path="products.png")          # save a picture of the page
    browser.close()'''

FIRST_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;

public class FirstScript {
  public static void main(String[] args) {
    try (Playwright playwright = Playwright.create()) {        // start the Playwright driver
      Browser browser = playwright.chromium().launch();         // start a real Chromium, with no window
      Page page = browser.newPage();                             // open a new tab
      page.navigate("http://localhost:4173/products");
      System.out.println("Title: " + page.title());
      page.screenshot(new Page.ScreenshotOptions()
          .setPath(java.nio.file.Paths.get("products.png")));  // save a picture of the page
    }                                                            // closing Playwright closes the browser too
  }
}'''

EXEC_POM = '''<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.brainy</groupId>
  <artifactId>first-script</artifactId>
  <version>1.0.0</version>
  <properties>
    <maven.compiler.release>21</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>
  <dependencies>
    <dependency>
      <groupId>com.microsoft.playwright</groupId>
      <artifactId>playwright</artifactId>
      <version>1.63.0</version>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.codehaus.mojo</groupId>
        <artifactId>exec-maven-plugin</artifactId>
        <version>3.5.1</version>
        <configuration><mainClass>com.brainy.FirstScript</mainClass></configuration>
      </plugin>
    </plugins>
  </build>
</project>'''

# The same sign in, with the debug log on. DEBUG=pw:api prints what Playwright does inside every call.
DBG_JS = '''import { chromium } from 'playwright';

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto('http://localhost:4173/login');
await page.getByLabel('Email').fill('asha@shop.example');
await page.getByRole('button', { name: 'Sign in' }).click();
await browser.close();'''

DBG_TS = '''import { chromium } from 'playwright';

const browser = await chromium.launch();
const page = await browser.newPage();
await page.goto('http://localhost:4173/login');
await page.getByLabel('Email').fill('asha@shop.example');
await page.getByRole('button', { name: 'Sign in' }).click();
await browser.close();'''

DBG_PY = '''from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto("http://localhost:4173/login")
    page.get_by_label("Email").fill("asha@shop.example")
    page.get_by_role("button", name="Sign in").click()
    browser.close()'''

DBG_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import com.microsoft.playwright.options.AriaRole;

public class FirstScript {
  public static void main(String[] args) {
    try (Playwright playwright = Playwright.create()) {
      Browser browser = playwright.chromium().launch();
      Page page = browser.newPage();
      page.navigate("http://localhost:4173/login");
      page.getByLabel("Email").fill("asha@shop.example");
      page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in")).click();
    }
  }
}'''

# Strip the timestamps of the debug log so the page shows what matters.
NO_TIME = [(r'(?m)^\S+Z pw:api ', ''), (r'(?m)^\s*$\n', '')]

CHANNEL_JS = DBG_JS

PROTO_JS = DBG_JS

FIRST_TEST_TS = '''import { test, expect } from '@playwright/test';

test('a customer can sign in', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('asha@shop.example');
  await page.getByLabel('Password').fill('s3cret');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('Hello, Asha')).toBeVisible();
});'''

FIRST_TEST_JS = FIRST_TEST_TS

FIRST_TEST_PY = '''from playwright.sync_api import Page, expect


def test_a_customer_can_sign_in(page: Page):
    page.goto("/login")
    page.get_by_label("Email").fill("asha@shop.example")
    page.get_by_label("Password").fill("s3cret")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_text("Hello, Asha")).to_be_visible()'''

FIRST_TEST_JAVA = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class SignInTest {
  @Test
  void aCustomerCanSignIn(Page page) {
    page.navigate("/login");
    page.getByLabel("Email").fill("asha@shop.example");
    page.getByLabel("Password").fill("s3cret");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in")).click();
    assertThat(page.getByText("Hello, Asha")).isVisible();
  }
}'''

CODES = {
    'first': four('Your first Playwright script',
                  java=jv({'src/main/java/com/brainy/FirstScript.java': FIRST_JAVA}, cmd='mvn -q compile exec:java', pom_xml=EXEC_POM, options=False,
                          replace=[(r'(?m)^\[INFO\].*\n', '')]),
                  py=py({'first.py': FIRST_PY}, ini=None, cmd='python first.py && ls *.png'),
                  js=js({'first.mjs': FIRST_JS}, config=None, cmd='node first.mjs && ls *.png'),
                  ts=ts({'first.ts': FIRST_TS}, cmd='node first.ts && ls *.png', shown_cmd='npx tsc -p . && node first.ts && ls *.png'),
                  result='Each version starts a real Chromium without a window, opens the products page, prints its title and saves <code>products.png</code>. Node.js 22.18 and later can run a <code>.ts</code> file directly, and the build checks the types with <code>tsc</code> first.'),
    'debug': four('Watch what Playwright does inside each call',
                  java=jv({'src/main/java/com/brainy/FirstScript.java': DBG_JAVA}, cmd='DEBUG=pw:api mvn -q compile exec:java 2>&1', pom_xml=EXEC_POM, options=False,
                          shown_cmd='DEBUG=pw:api mvn -q compile exec:java', replace=NO_TIME + [(r'(?m)^\[INFO\].*\n', '')]),
                  py=py({'first.py': DBG_PY}, ini=None, cmd='DEBUG=pw:api python first.py 2>&1', shown_cmd='DEBUG=pw:api python first.py', replace=NO_TIME),
                  js=js({'first.mjs': DBG_JS}, config=None, cmd='DEBUG=pw:api node first.mjs 2>&1', shown_cmd='DEBUG=pw:api node first.mjs', replace=NO_TIME),
                  ts=ts({'first.ts': DBG_TS}, cmd='DEBUG=pw:api node first.ts 2>&1', shown_cmd='DEBUG=pw:api node first.ts', replace=NO_TIME),
                  result='The log is written by the driver, which is the same program in every language. Look at how it names the locator in your own language, for example <code>get_by_label("Email")</code> in Python and <code>getByLabel(\'Email\')</code> in JavaScript. Before the click it waits until the button is visible, enabled and stable. You will meet these checks again in the chapter on auto waiting.'),
    'channel': one('The messages your code sends to the driver',
                   js({'first.mjs': CHANNEL_JS}, config=None, cmd='DEBUG=pw:channel node first.mjs 2>&1 | grep "SEND>"', shown_cmd='DEBUG=pw:channel node first.mjs',
                      replace=[(r'(?m)^\S+Z pw:channel ', ''), (r'@[0-9a-f]{32}', '@…')]),
                   result='Every line is one JSON message. <code>guid</code> names the object the call is for, such as one browser or one frame, and <code>method</code> is what to do. The locator <code>getByRole(\'button\', { name: \'Sign in\' })</code> has become the selector <code>internal:role=button[name="Sign in"i]</code>, and <code>strict: true</code> means the call fails if more than one element matches.'),
    'proto': one('The messages the driver sends to Chromium',
                 js({'first.mjs': PROTO_JS}, config=None, cmd='DEBUG=pw:protocol node first.mjs 2>&1 | grep "SEND ►" | grep -E "createBrowserContext|createTarget|Page.navigate|Input\\.(insertText|dispatchMouseEvent)"',
                    shown_cmd='DEBUG=pw:protocol node first.mjs',
                    replace=[(r'(?m)^\S+Z pw:protocol ', ''), (r'"(sessionId|frameId|browserContextId)":"[0-9A-F]+"', r'"\1":"…"')]),
                 result='These are Chrome DevTools Protocol messages. <code>Target.createBrowserContext</code> is the fresh context, <code>Page.navigate</code> is the <code>goto</code>, <code>Input.insertText</code> types the email in one go, and three <code>Input.dispatchMouseEvent</code> messages move the mouse to the middle of the button, press it and release it. The browser cannot tell these from a real person.'),
    'firsttest': four('Your first test, in four languages',
                      java=jv({'SignInTest.java': FIRST_TEST_JAVA}),
                      py=py({'test_sign_in.py': FIRST_TEST_PY}),
                      js=js({'sign-in.spec.js': FIRST_TEST_JS}),
                      ts=ts({'sign-in.spec.ts': FIRST_TEST_TS}),
                      result='All four are the same test. Each test runner gives the test a fresh page, opens the shop, signs in and checks the greeting. Java uses JUnit 5 with the <code>@UsePlaywright</code> annotation, Python uses pytest with the pytest-playwright plugin, and JavaScript and TypeScript use Playwright Test, the runner made by the Playwright team.'),
    'walk1': walk('A customer signs in', [
        step('Open the sign in page.', "await page.goto('http://localhost:4173/login');", 'page.goto("http://localhost:4173/login")', 'page.navigate("http://localhost:4173/login");'),
        step('Type the email into the box labelled Email.', "await page.getByLabel('Email').fill('asha@shop.example');", 'page.get_by_label("Email").fill("asha@shop.example")', 'page.getByLabel("Email").fill("asha@shop.example");'),
        step('Type the password.', "await page.getByLabel('Password').fill('s3cret');", 'page.get_by_label("Password").fill("s3cret")', 'page.getByLabel("Password").fill("s3cret");'),
        step('Click the button called Sign in. The shop signs Asha in and opens the products page.', "await page.getByRole('button', { name: 'Sign in' }).click();",
             'page.get_by_role("button", name="Sign in").click()', 'page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in")).click();'),
        step('Check that the greeting says Hello, Asha. The check waits until it appears.', "await expect(page.getByText('Hello, Asha')).toBeVisible();",
             'expect(page.get_by_text("Hello, Asha")).to_be_visible()', 'assertThat(page.getByText("Hello, Asha")).isVisible();'),
    ]),
}

DG = {
    'arch': {'t': 'The pieces of Playwright', 'w': 900, 'h': 330,
             'n': [['java', 20, 20, 170, 54, 'Java test', {'c': 1, 'sh': 'doc'}], ['py', 20, 95, 170, 54, 'Python test', {'c': 0, 'sh': 'doc'}],
                   ['js', 20, 170, 170, 54, 'JavaScript test', {'c': 5, 'sh': 'doc'}], ['ts', 20, 245, 170, 54, 'TypeScript test', {'c': 2, 'sh': 'doc'}],
                   ['cl', 250, 95, 170, 130, 'client library', {'c': 3, 'sub': 'jar, pip package or npm package', 'i': 'Turns each call such as click() into a JSON message.'}],
                   ['dr', 480, 95, 170, 130, 'Playwright driver', {'c': 4, 'sub': 'a Node.js program', 'i': 'Finds elements, waits for them and talks to the browser. It is the same program for every language.'}],
                   ['cr', 720, 20, 160, 70, 'Chromium', {'c': 2, 'sub': 'Chrome, Edge', 'i': 'Spoken to with the Chrome DevTools Protocol.'}],
                   ['ff', 720, 125, 160, 70, 'Firefox', {'c': 1, 'sub': 'patched build', 'i': 'Spoken to with Juggler, a protocol the Playwright team added to Firefox.'}],
                   ['wk', 720, 230, 160, 70, 'WebKit', {'c': 0, 'sub': 'engine of Safari', 'i': 'Spoken to with the WebKit inspector protocol, extended by Playwright.'}]],
             'e': [['java', 'cl'], ['py', 'cl'], ['js', 'cl'], ['ts', 'cl'], ['cl', 'dr', {'t': 'JSON messages'}], ['dr', 'cr', {'t': 'CDP'}], ['dr', 'ff'], ['dr', 'wk']],
             'st': [[['java', 'py', 'js', 'ts'], 'You write the test in the language your team already uses.'],
                    [['cl', 'java>cl', 'py>cl', 'js>cl', 'ts>cl'], 'The client library of that language turns every call into a small message.'],
                    [['dr', 'cl>dr'], 'The driver receives the message. In Java and Python it is a separate Node.js process. In JavaScript and TypeScript it runs inside the same process.'],
                    [['cr', 'ff', 'wk', 'dr>cr', 'dr>ff', 'dr>wk'], 'The driver speaks each browser\'s own debugging protocol. No browser plug in and no separate WebDriver server is needed.']]},
    'run': {'t': 'What happens when you run a test', 'w': 900, 'h': 250,
            'n': [['cmd', 20, 90, 130, 60, 'you run the tests', {'c': 5, 'sh': 'pill'}], ['cfg', 180, 90, 120, 60, 'read the config', {'c': 3, 'i': 'playwright.config.ts, pytest.ini or the options class in Java.'}],
                  ['br', 330, 20, 140, 60, 'launch browser', {'c': 2, 'sub': 'once per worker', 'i': 'Starting a browser takes about half a second, so it is shared by many tests.'}],
                  ['ctx', 330, 160, 140, 60, 'new context', {'c': 1, 'sub': 'for every test', 'i': 'A context is like a fresh incognito window. It takes a few milliseconds.'}],
                  ['body', 500, 90, 130, 60, 'run the test body', {'c': 4}], ['close', 660, 90, 110, 60, 'close context', {'c': 0}],
                  ['rep', 790, 90, 100, 60, 'report', {'c': 3, 'sh': 'doc'}]],
            'e': [['cmd', 'cfg'], ['cfg', 'br'], ['br', 'ctx'], ['ctx', 'body'], ['body', 'close'], ['close', 'rep'], ['close', 'ctx', {'t': 'next test', 'd': 1, 'cv': 40}]],
            'st': [[['cmd', 'cfg', 'cmd>cfg'], 'The runner reads the settings first: base address, browser, timeouts and reporters.'],
                   [['br', 'cfg>br'], 'It starts the browser once for each worker process.'],
                   [['ctx', 'br>ctx'], 'Every test gets a brand new browser context and page, so no cookie or login leaks from one test to the next.'],
                   [['body', 'ctx>body'], 'Your test body runs line by line.'],
                   [['close', 'body>close', 'close>ctx'], 'The context is thrown away and the next test gets a fresh one, while the browser keeps running.'],
                   [['rep', 'close>rep'], 'When all tests are done, the reporters write the results.']]},
}

PARTS = [
    part('what', '🎭', 'What Playwright is', '''
<h3>The aunt who checks the holiday flat</h3>
<p>A family rents out a holiday flat by the sea. Before every new guest arrives, Aunt Trudi walks through it with a list. Does the key turn? Is there hot water? Does the light in the hall come on? Is the Wi-Fi password on the card still the right one? It takes her twenty minutes, and she does exactly the same thing each time. The guests never notice her. They only notice when she didn&rsquo;t come.</p>
<p>A website needs an Aunt Trudi as well. Somebody has to open the shop, sign in, put something in the cart and look at whether the sum is right. Once would be easy. But the programmers change something every day, and each change can break something that has nothing to do with it. So somebody would have to walk through every day, in three different browsers, and with two hundred lines on the list.</p>
<p>Playwright is a program that does this for you. It is free, it was made by Microsoft, and it operates a real browser. Real means: not an imitation. It opens the same engine that is inside Google Chrome and Microsoft Edge, the one inside Firefox and the one inside Safari on the iPhone. You write down what it should do, and it opens pages, clicks, types, waits and looks.</p>
''' + str(tip('Think of a shop that hires a careful helper. Every morning the helper opens the shop website, signs in, adds a pen to the cart and checks that the total is right. Playwright is that helper, written in code. It never gets bored, it checks the same steps in three browsers, and it finishes in seconds.', 'kid')) + '''
<p>Notice the last word in that box, seconds. What takes a person ten minutes takes Playwright about two seconds. This changes more than the speed. Something that takes ten minutes you do before a big release. Something that takes two seconds you do after every single change, and then you know straight away which change broke it.</p>
<h3>Three jobs for the same helper</h3>
<ul>
<li><b>End to end tests.</b> A test acts like a user, from opening the site to placing an order, and checks every important step.</li>
<li><b>API tests.</b> Playwright can also send HTTP requests without a browser, so the same project can test the server directly.</li>
<li><b>Automation.</b> Filling forms, taking screenshots, making PDFs and collecting data from pages.</li>
</ul>
<p>The first is the most common one, and it has a name that you will hear every day: end to end test. It means that the whole path is walked, from the first page to the order confirmation, just as a customer walks it. The second job skips the browser and talks to the server directly. This is like phoning the kitchen instead of ordering from the waiter. It is quicker, but you don&rsquo;t see whether the menu is readable. The third has nothing to do with testing. If you have to take a screenshot of forty pages every Monday, Playwright will do that for you too.</p>
''' + str(table(['Language', 'Package', 'Usual test runner', 'Version used on this page'], [
    ['☕ Java', '<code>com.microsoft.playwright:playwright</code> on Maven Central', 'JUnit 5 or TestNG', '1.63.0'],
    ['🐍 Python', '<code>playwright</code> and <code>pytest-playwright</code> on PyPI', 'pytest', '1.63.0'],
    ['🟨 JavaScript and 🔷 TypeScript', '<code>@playwright/test</code> on npm', 'Playwright Test (built in)', '1.63.0'],
    ['🟪 C# and .NET', '<code>Microsoft.Playwright</code> on NuGet', 'NUnit, MSTest or xUnit', 'shown in the playground only'],
])) + '''
<p>The table says in which languages you can write. It is the same helper each time. Only the language in which you give it instructions is different. Pick yours at the top of the page, and all the examples in this subject will follow you.</p>
''' + str(tip('People often ask for Playwright in C, C++ or Go. There is no official Playwright for C or C++. For Go there is a community project, playwright-go, which is not made by the Playwright team. This subject sticks to the official languages so that every example is supported and up to date.', 'warn')) + '''
<p>A program that hasn&rsquo;t been made by the original team isn&rsquo;t bad because of that. But it may lag behind, and when something doesn&rsquo;t work, you don&rsquo;t know whether it is your mistake or its. For the beginning take one of the official ones.</p>
<p class="key">Playwright is a free tool from Microsoft that operates real browsers from code. It opens pages, clicks, types, waits and checks, in Chromium, Firefox and WebKit.</p>
''', easy=True, kw=['playwright', 'what is playwright', 'browser automation', 'end to end testing']),

    part('why', '⚖️', 'Why teams pick Playwright', '''
<h3>The toast that isn&rsquo;t ready yet</h3>
<p>You put two slices of bread in the toaster. After ten seconds you reach in, because you are hungry. The bread is white and you burn your fingers. The next day you decide to wait exactly three minutes, always. Now it works, mostly. Sometimes the toast is black, and on most days you stand there for a whole minute although it popped up long ago.</p>
<p>Both are silly, and nobody does it like that. You wait until it pops up.</p>
<p>Websites are toasters. You click on &ldquo;Products&rdquo;, and the list comes when it comes. After half a second, after two, when the network is slow after five. The first tools for testing did what you told them and nothing more. If the button wasn&rsquo;t there yet, the test failed. So people wrote pauses into their tests, three seconds here, five seconds there. The tests became slow, and on a bad day they still failed.</p>
<p>Playwright waits for the pop. Before each click it looks: is the button there, does it stand still, can you press it? As soon as the answer is yes, it clicks. Not a moment earlier and hardly a moment later. This is the difference that you will notice most in your daily work.</p>
<h3>Tests that sometimes fail</h3>
<p>There is a word for tests that pass today and fail tomorrow although nobody has changed anything: flaky. They are worse than no tests at all. Think of a smoke alarm that goes off each time somebody makes toast. After two weeks you take out the battery. In a team the same thing happens. &ldquo;It&rsquo;s red again. Just start it once more.&rdquo; And then one day it is red because something is really broken, and nobody looks.</p>
<p>Most flaky tests come from waiting at the wrong moment. So a tool that takes care of the waiting removes most of them.</p>
''' + str(table(['', 'Playwright', 'Selenium WebDriver', 'Cypress'], [
    ['Languages', 'Java, Python, JavaScript, TypeScript, C#', 'Java, Python, JavaScript, C#, Ruby', 'JavaScript and TypeScript'],
    ['Browsers', 'Chromium, Firefox, WebKit', 'Chrome, Firefox, Edge, Safari through their drivers', 'Chromium family, Firefox, WebKit (experimental)'],
    ['How it talks to the browser', 'Browser debugging protocols, through one driver process', 'The W3C WebDriver protocol, through a driver per browser', 'Runs inside the browser next to your app'],
    ['Waiting', 'Automatic before every action and in every check', 'You add waits yourself', 'Automatic retries for commands and checks'],
    ['Several tabs, windows and domains in one test', 'Yes', 'Yes', 'Limited'],
    ['Parallel runs', 'Built in, free', 'With Selenium Grid or a test runner', 'Paid cloud service, or plugins'],
    ['Debugging', 'Trace viewer, UI mode, inspector, codegen', 'Logs and screenshots you add', 'Time travel in the runner'],
])) + '''
<p>Read the table row by row and not column by column. The third row explains many of the others. Selenium speaks an official language that all browser makers have agreed on, and there is a small interpreter for each browser. This is why it works nearly everywhere, even on real phones and old machines. Cypress sits inside the browser, right next to your page. It sees everything there immediately, but it finds it hard to look into a second window. Playwright has a direct line to the browser from outside and stays connected the whole time, so the browser can also call back: &ldquo;The page has just opened a new tab.&rdquo;</p>
<p>None of the three is bad. If your company has three thousand Selenium tests that work, nobody will throw them away because of a table. If you begin from nothing today, there is a lot to be said for Playwright.</p>
''' + str(tip('In many companies you will join a project that already uses Selenium. Knowing both is useful. Many teams move to Playwright one test suite at a time, because the ideas are close: find an element, act on it, check the result.', 'pro')) + '''
<p>This is good advice for an interview as well. If somebody asks you which is better, don&rsquo;t say a name. Say what each one is good at, and for which team you would choose which.</p>
<p class="key">The biggest difference is the waiting. Playwright checks before each action that the element is ready, and each check keeps trying until it is right, so most tests that fail at random disappear.</p>
''', easy=True, kw=['selenium', 'cypress', 'comparison', 'webdriver']),

    part('first-look', '👀', 'Your first script', '''
<h3>A note for the neighbour</h3>
<p>You are going away for a week, and you write a note for the neighbour. &ldquo;Go into the house. Go to the kitchen. Water the plant on the window sill. Take a photo and send it to me. Lock up again.&rdquo; Five lines, one after another. Nobody has to be a poet for that. It only has to be in the right order, and nothing may be missing. If you forget the last line, the door stays open.</p>
<p>This is exactly what a first script looks like.</p>
[[first]]
<p>Go through it with the note in your other hand. The browser is started, that is going into the house. A page is opened, that is the kitchen. It goes to the address of the shop. It reads out the title. It takes a photo and saves it. Then the browser is closed.</p>
<p>Below it you see what really happened: &ldquo;Title: Products · Brainy Shop&rdquo;, and the photo is in the folder. You didn&rsquo;t see a window. That is on purpose. A browser that is operated by a program doesn&rsquo;t need one, and without it everything is quicker. This is called headless. If you want to watch, there is a switch for that, and you will get to know it in chapter 3.</p>
<p>The address <code>localhost:4173</code> is the practice shop that belongs to this subject. Localhost means &ldquo;this computer here&rdquo;. So it is a shop that runs on the same machine, and you can&rsquo;t break anything there.</p>
<h3>Who is who</h3>
<ul>
<li><b>Browser</b>: one running browser program. Starting it takes about half a second.</li>
<li><b>Page</b>: one tab inside the browser. Almost everything you do, such as <code>goto</code>, <code>click</code> and <code>fill</code>, is done on a page.</li>
<li>''' + str(by(java='<b>Playwright</b>: the object you create with <code>Playwright.create()</code>. It starts the driver. Closing it with try with resources closes everything.',
          py='<b>sync_playwright()</b>: starts the driver. The <code>with</code> block stops it at the end, even after an error.',
          js='<b>chromium</b>: the browser type you import. <code>firefox</code> and <code>webkit</code> are imported the same way.')) + '''</li>
</ul>
<p>Browser and page are often mixed up at the beginning. The browser is the house. It takes a while to unlock it, about half a second. The page is a room in it, and going into another room takes no time at all. This is why one browser is started for many tests, and each test gets a room of its own.</p>
<h3>What is different in your language</h3>
<p><div class="only-java"><p>In Java the method for opening an address is called <code>navigate</code>. In the other languages it is <code>goto</code>. In Java that word is reserved, it was kept free in the language from the very beginning, and so nobody may use it as a name. Otherwise the examples look alike line for line. The round brackets after <code>try</code> make sure that everything is closed at the end, even if something goes wrong in the middle.</p></div></p>
<p><div class="only-py"><p>In Python names are written with an underscore, so <code>new_page</code> and <code>get_by_role</code>. In JavaScript the same thing is called <code>newPage</code> and <code>getByRole</code>. If you find an example on the internet in the other language, you can translate it in your head. The <code>with</code> block makes sure that everything is closed at the end, even if something goes wrong in the middle.</p></div></p>
<p><div class="only-js only-ts"><p>In JavaScript and TypeScript there is the word <code>await</code> in front of every line. It means: wait here until the answer is back. Each call sends a message to the browser, and the browser needs a moment. If you leave out <code>await</code>, your program runs on as if the neighbour had watered the plant before going into the house. This is the most frequent mistake at the beginning. When something seems to happen in the wrong order, look first for a missing <code>await</code>.</p></div></p>
<p class="key">A script starts a browser, opens a page, does something and closes the browser. The browser is started once and is slow to start, and pages are quick.</p>
''', easy=True, kw=['first script', 'launch', 'newPage', 'goto', 'screenshot']),

    part('inside', '🔍', 'How one line travels to the browser', '''
<h3>Ordering in the restaurant</h3>
<p>You are sitting in a restaurant and say: &ldquo;The soup, please.&rdquo; The waiter writes something on a slip. In the kitchen they call it &ldquo;one times 14&rdquo;. The cook puts a pot on the flame. Three people, three languages, and in the end there is a bowl of soup in front of you. You don&rsquo;t have to know how it works in the kitchen. But when the soup doesn&rsquo;t come, it helps to know where it could have got stuck.</p>
<p>When your test says &ldquo;click&rdquo;, there are also several people in between.</p>
<div class="viz" data-viz="flow" data-k="arch"></div>
<p>Press Play and look from left to right. On the left are the four languages. Each has a small library that turns your line into a message. It is always the same kind of message, no matter which language it came from. In the middle is the driver. That is the waiter and the head of the kitchen in one: it looks for the button, waits until it is ready, and knows how to talk to each browser. On the right are the browsers.</p>
''' + str(viz('pwarch')) + '''
<p>Now the same thing in slow motion with a single click. Choose your language and a browser and press Play. Pay attention to where the waiting happens. It isn&rsquo;t in your test and not in the browser. It is in the driver.</p>
<h3>The logbook of the kitchen</h3>
<p>You don&rsquo;t have to believe any of this. Playwright can write down what it is doing, and all you need is one word in front of the command.</p>
[[debug]]
<p>Read the lines about the click. &ldquo;Waiting for the button Sign in.&rdquo; Then &ldquo;resolved to&rdquo;, so it has found it, and it says which one. Then &ldquo;waiting for element to be visible, enabled and stable&rdquo;. Then &ldquo;scrolling into view if needed&rdquo;. Then &ldquo;performing click action&rdquo;. So one single line in your test becomes about ten small steps. When a test gets stuck one day, you will read exactly these lines, and the last one says what it was waiting for.</p>
<p>Two further words let you look even deeper into the kitchen.</p>
[[channel]]
<p>These are the slips from the waiter. Look at number 6. Your friendly line about the button with the name &ldquo;Sign in&rdquo; has become <code>internal:role=button[name="Sign in"i]</code>. The small i at the end means that capital and small letters don&rsquo;t matter. And <code>strict: true</code> means: if there are two buttons with this name, then stop and complain. We will come to that in chapter 5, and it will save you from many a wrong click.</p>
[[proto]]
<p>And this is what arrives at the browser. The last three lines are one click: the mouse moves to a point, the button is pressed, the button is released. Exactly what happens with your hand. This is why the website can&rsquo;t tell the difference. It gets the same events as from a real person, in the same order.</p>
''' + str(tip('The driver is the same Node.js program for every language. The Java jar and the Python package carry a copy of it and start it for you. This is why a new feature arrives in Java, Python, JavaScript and C# in the same release.', 'tip')) + '''
<p>This explains something practical. If you switch from Python to Java in your next job, you don&rsquo;t have to learn how Playwright waits, finds and clicks all over again. All of that is in the driver, and it is the same one.</p>
<p class="key">Your line becomes a message to the driver, and the driver looks for the element, waits until it is ready and gives the browser real mouse and key events. The driver is the same for every language.</p>
''', kw=['architecture', 'driver', 'cdp', 'protocol', 'debug', 'pw:api', 'internals']),

    part('first-test', '✅', 'From a script to a test', '''
<h3>Doing something and checking something</h3>
<p>Two people fix the same bicycle light. The first screws it on and goes home. The second screws it on, switches it on and looks at whether it is shining. The first has done something. The second knows something.</p>
<p>This is the difference between a script and a test. A script does things. A test does things and then looks at whether what should have happened has happened. And because it looks, it can say one of two words at the end: passed or failed.</p>
[[firsttest]]
<p>It is the same sign in as before, but something has been added and something is missing. Added is the last line: expect that the text &ldquo;Hello, Asha&rdquo; is visible. This is switching on the light. Without it the test would also be green if the shop said &ldquo;Wrong password&rdquo;, because typing and clicking would have worked.</p>
<p>And what is missing is everything to do with starting and closing the browser. Somebody else does that now, the test runner. It hands your test a fresh page, and when the test is finished, it clears it away. You only write what is special about this test.</p>
<p>Look at the output below. There is the name of the test, a tick, and how long it took, less than a second. Give your tests names that are whole sentences. &ldquo;A customer can sign in&rdquo; is a good one. If it is red one day, everybody in the team knows what no longer works, without opening the file.</p>
[[walk1]]
<p>Here you can walk through it line by line, with a real photo after each. Stop at the fourth step. The button has been clicked, and the shop shows another page. At this moment a hasty test would already look for the greeting. In the fifth step you see that the check waits until it is there.</p>
''' + str(tip(by(java='The test method receives a <code>Page</code> because of <code>@UsePlaywright(ShopOptions.class)</code>. JUnit creates a fresh context and page for each test. ShopOptions sets the base address, so <code>navigate("/login")</code> means http://localhost:4173/login.',
        py='The test asks for a <code>page</code> argument. pytest-playwright sees the name and gives the test a fresh page. The <code>--base-url</code> option in pytest.ini makes <code>/login</code> mean http://localhost:4173/login.',
        js='The test asks for <code>{ page }</code>. Playwright Test sees the name, makes a fresh context and page for this test and closes them afterwards. The <code>baseURL</code> in playwright.config makes <code>/login</code> mean http://localhost:4173/login.'), 'tip')) + '''
<h3>What isn&rsquo;t in there</h3>
<p>Go through the test once more and look for two things that you won&rsquo;t find. There is no line that says &ldquo;wait for three seconds&rdquo;. And there is no line that says &ldquo;click at the point 440 across and 358 down&rdquo; or &ldquo;take the second button&rdquo;. It says &ldquo;the field with the label Email&rdquo; and &ldquo;the button called Sign in&rdquo;. This is how you would explain it to a person on the phone. If somebody moves the button to the other side tomorrow and paints it green, the test still finds it. Only if somebody takes away its name does it fail. And then it is right to do so.</p>
<p class="key">A test does something and then checks the result, so it can pass or fail. The test runner gives it a fresh page, and it finds elements by what a person sees.</p>
''', easy=True, kw=['first test', 'test runner', 'expect', 'pytest', 'junit', 'playwright test']),

    part('runner', '🏃', 'What the test runner does for you', '''
<h3>The organiser of the sports day</h3>
<p>At a school sports day the children only run. Somebody else has everything around it in hand. They read the plan. They open the gym. They make sure that every child gets a clean lane. They let several groups run at the same time, so that it doesn&rsquo;t take until the evening. If a starting pistol fails, they let the race be repeated. And at the end they hang up a list with the results.</p>
<p>For tests this is the job of the test runner. You type one command, and it does the rest.</p>
<div class="viz" data-viz="flow" data-k="run"></div>
<p>Press Play and follow the order. First it reads the settings. Then it starts the browser, that takes half a second and happens only once for many tests. Then there comes a step that is easy to overlook: for every test it makes a new context. A context is like a fresh private window. No cookies, nobody signed in, an empty cart. It takes a few thousandths of a second. Then your test runs. Then the context is thrown away.</p>
<p>Why so much trouble? Imagine test number one puts a pen in the cart, and test number two checks that the cart is empty at the beginning. If the two share a window, number two fails, but only when number one ran before it. You would look for this mistake for hours. With a fresh window for each it can&rsquo;t happen.</p>
''' + str(table(['Job', '☕ Java', '🐍 Python', '🟨 JavaScript and 🔷 TypeScript'], [
    ['Run the tests', '<code>mvn test</code>', '<code>pytest</code>', '<code>npx playwright test</code>'],
    ['Where settings live', 'an options class, or your own base class', '<code>pytest.ini</code> and <code>conftest.py</code>', '<code>playwright.config.ts</code>'],
    ['A fresh page for each test', '<code>@UsePlaywright</code>, or your own setup methods', 'the <code>page</code> fixture', 'the <code>page</code> fixture'],
    ['Checks that wait', '<code>assertThat(...)</code>', '<code>expect(...)</code>', '<code>expect(...)</code>'],
    ['Run in parallel', 'JUnit or TestNG parallel settings', '<code>pytest -n 4</code> with pytest-xdist', 'built in, one worker per CPU core by default'],
    ['HTML report', 'Allure or ExtentReports', 'pytest-html or Allure', 'built in, plus Allure'],
])) + '''
<p>The table tells you where to find the same thing in your language. JavaScript and TypeScript have an advantage: their test runner was made by the Playwright team itself, so everything fits together. In Java and Python Playwright moves in as a guest with test runners that people there have known for years, JUnit, TestNG and pytest. This also has an advantage. If your company already has a thousand pytest tests, the new ones fit straight in.</p>
<p>If one language can do something that the others can&rsquo;t, this subject will say so each time.</p>
<p class="key">The test runner reads the settings, starts the browser once, gives each test a fresh private window, runs several tests at the same time and reports the result.</p>
''', kw=['test runner', 'mvn test', 'pytest', 'npx playwright test', 'context per test']),

    part('roadmap', '🗺️', 'What this subject covers', '''
<h3>The hiking map at the car park</h3>
<p>At the car park below a mountain there is usually a large board. You stand in front of it for a minute before setting off. You don&rsquo;t memorise every bend. You only want to know: how long is it, where does it get steep, where is there something to eat?</p>
''' + str(table(['Module', 'You will learn'], [
    ['🚀 Getting started', 'what Playwright is, how it works inside, installing it in four languages, codegen and VS Code'],
    ['🌐 Browser handling', 'browsers, contexts, pages, devices, tabs, pop ups, frames, dialogs, downloads and uploads'],
    ['🎯 Finding and using elements', 'locators, actions and auto waiting, and checks that wait'],
    ['🏃 The test runner', 'configuration, tags, data driven tests, fixtures, hooks, parallel runs, retries and timeouts'],
    ['🔌 Network and API', 'mocking the server, recording traffic, API tests and signing in once'],
    ['🐞 Debugging and quality', 'trace viewer, UI mode, screenshots, videos, visual and accessibility tests, the clock'],
    ['🏗️ Framework design', 'page objects, a real company framework built step by step in each language, CI and Docker'],
    ['📊 Reporting labs', 'the built in reporters, HTML report, Allure, pytest-html, ExtentReports and your own reporter'],
    ['🆕 New and AI features', 'what changed from version 1.45 to 1.64, the Playwright MCP server and test agents'],
])) + '''
<p>This is the board. At the beginning it is flat: install, open, click, check. After the first four modules you can write tests that a team would be happy with. In the middle come the things that make the difference between a hobby and a job: running at the same time, imitating the server, finding mistakes. At the top it is about building something for a whole team that still works in two years. If you are in a hurry, do the first four and then the one about debugging. You will need that one sooner than you think.</p>
<p>At the end of each chapter there is a small practice place. There you write a real test in your language and let it run against a copy of the shop, here on this page, without installing anything. Don&rsquo;t skip this. Reading about swimming is pleasant, but it doesn&rsquo;t make you wet.</p>
<h3>A second example: the bakery&rsquo;s new order page</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Isle of Seil off the west coast of Scotland, Catriona has a bakery. For a few months now people have been able to order bread on the internet and pick it up in the morning. Her nephew Lachlan built the page. He is studying in Glasgow and changes something on it every few weeks.</p>
<p>One Saturday nobody comes to fetch anything. That is unusual. Around ten Catriona calls three regular customers. All three say: &ldquo;I did want to order. But when I pressed the button, nothing happened.&rdquo; Lachlan looks at it. On Thursday he had made the field for the phone number prettier. Since then the button had been underneath it, invisible to him, because he only looks at it on his large screen.</p>
<p>After this Catriona tries it out herself every evening. One loaf, one phone number, press the button, then delete the order. For a week. Then she forgets it. Then it is a Friday again.</p>
<p>Lachlan writes down what she does. Open the page. Choose a loaf called &ldquo;Oat&rdquo;. Fill in the phone number. Press the button that says &ldquo;Order&rdquo;. Then there has to be &ldquo;See you tomorrow&rdquo;. Five lines. He gives them to Playwright, once as a large screen and once as a phone. It takes four seconds. From now on it runs each time he changes something, before the new version goes to the bakery.</p>
<p>Two weeks later he wants to show his aunt how well it works. He takes out the button on purpose. The test turns red. It says: &ldquo;Waiting for the button called Order.&rdquo; &ldquo;That&rsquo;s what they said on the phone too,&rdquo; says Catriona.</p>
<p>In March it turns red again, and this time nobody had done it on purpose. Lachlan had changed &ldquo;Order&rdquo; to &ldquo;Send order&rdquo; because it sounds friendlier. At first he is annoyed. The page works. Then he remembers that there is a note on the counter in the bakery: &ldquo;Press ORDER at the bottom.&rdquo; His aunt&rsquo;s older customers go by it. He rings her up. &ldquo;Which one do you want?&rdquo; he asks. She thinks about it. &ldquo;Leave it at Order,&rdquo; she says. &ldquo;They&rsquo;ve just got used to it.&rdquo;</p>
<h3>A wrong belief: with automated tests nobody has to look any more</h3>
<p>A test only checks what is written in it. If it says that the button works, it won&rsquo;t notice that the photo of the bread is upside down, that the text can&rsquo;t be read, or that the price is an insult. Aunt Trudi with her list would have smelled that the drain is blocked, although that wasn&rsquo;t on the list. Leave the boring and always identical things to the program. Then you have time for looking at it with your own eyes, and that is what people are good at.</p>
<h3>What you should take with you</h3>
<p>Playwright operates real browsers and waits for the right moment by itself. Your line goes to a driver that is the same for all languages, and it does with the browser what a hand would do. A test is a script that looks at the end whether it is right. The runner takes care of everything around it and gives each test a clean window. And good tests describe things in the way a person would.</p>
<p>Something for today: take a website that you use every day and write down in five to eight lines how you would explain one thing on it to somebody on the phone. No positions, no colours, only names. This is already the outline of your first test.</p>
<p class="key">The first modules bring you to useful tests, the middle ones to reliable ones, and the last ones to a framework for a whole team.</p>
''', easy=True, kw=['roadmap', 'syllabus', 'modules']),
]

INFO = {'title': 'A helper that uses the website for you', 'panels': [
    panel([['e', '🧑‍💻'], ['t', 'your test', {'b': 1}]], 'You write steps', 'Open, type, click, check.', 'In Java, Python, JavaScript or TypeScript.'),
    panel([['e', '📨'], ['t', 'JSON message', {'b': 1}]], 'Messages', 'Each call becomes a small message.', 'The driver is the same for every language.'),
    panel([['e', '🌐'], ['t', 'Chromium · Firefox · WebKit', {'b': 1}]], 'Real browsers', 'Real clicks and real typing.', 'The page cannot tell it apart from a person.'),
    panel([['e', '⏳'], ['t', 'wait until ready', {'b': 1}]], 'It waits', 'Visible, stable, enabled.', 'No fixed sleeps, so far fewer flaky tests.')],
    'remember': 'Playwright drives real browsers through one driver, waits for elements before it acts, and works the same way in Java, Python, JavaScript and TypeScript.'}

REAL = [
    ['🛒', 'An online store before a sale', 'Before a big sale, a test suite places orders in Chromium, Firefox and WebKit every hour, so a broken checkout is found by a test and not by a customer.'],
    ['🏦', 'A bank moving from Selenium', 'A bank team rewrites its slowest Selenium suite in Playwright Java. The suite keeps its JUnit structure, and the waits they used to write by hand disappear.'],
    ['📰', 'A news site with daily screenshots', 'A small Python script opens the home page on a phone size screen every morning and saves a screenshot, so the editors can see the layout without a phone.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter explains what Playwright is, why teams choose it, how one line of a test reaches the browser, and how a test runner runs your tests.',
        'यह अध्याय बताता है कि Playwright क्या है, टीमें इसे क्यों चुनती हैं, टेस्ट की एक लाइन ब्राउज़र तक कैसे पहुँचती है, और test runner टेस्ट कैसे चलाता है।',
        'ಈ ಅಧ್ಯಾಯ Playwright ಎಂದರೇನು, ತಂಡಗಳು ಅದನ್ನು ಏಕೆ ಆಯ್ಕೆ ಮಾಡುತ್ತವೆ, ಟೆಸ್ಟ್‌ನ ಒಂದು ಸಾಲು ಬ್ರೌಸರ್‌ಗೆ ಹೇಗೆ ತಲುಪುತ್ತದೆ ಮತ್ತು test runner ಟೆಸ್ಟ್‌ಗಳನ್ನು ಹೇಗೆ ನಡೆಸುತ್ತದೆ ಎಂದು ವಿವರಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ Playwright କଣ, ଦଳମାନେ ଏହାକୁ କାହିଁକି ବାଛନ୍ତି, ଟେଷ୍ଟର ଗୋଟିଏ ଧାଡ଼ି ବ୍ରାଉଜର ପାଖରେ କିପରି ପହଞ୍ଚେ ଏବଂ test runner ଟେଷ୍ଟ କିପରି ଚଳାଏ ତାହା ବୁଝାଏ।',
        'يشرح هذا الفصل ما هو Playwright ولماذا تختاره الفرق وكيف يصل سطر واحد من الاختبار إلى المتصفح وكيف يشغّل مشغّل الاختبارات اختباراتك.',
        'Dieses Kapitel erklärt, was Playwright ist, warum Teams es wählen, wie eine Zeile eines Tests den Browser erreicht und wie ein Test Runner deine Tests ausführt.'),
    say('what', 'What Playwright is', 'Playwright is a free tool from Microsoft that controls real Chromium, Firefox and WebKit browsers from code. It has official versions for Java, Python, JavaScript, TypeScript and C sharp.',
        'Playwright Microsoft का एक मुफ़्त टूल है जो कोड से असली Chromium, Firefox और WebKit ब्राउज़र चलाता है। इसके आधिकारिक संस्करण Java, Python, JavaScript, TypeScript और C sharp के लिए हैं।',
        'Playwright ಎಂಬುದು Microsoft ನ ಉಚಿತ ಸಾಧನ. ಇದು ಕೋಡ್‌ನಿಂದ ನಿಜವಾದ Chromium, Firefox ಮತ್ತು WebKit ಬ್ರೌಸರ್‌ಗಳನ್ನು ನಿಯಂತ್ರಿಸುತ್ತದೆ. Java, Python, JavaScript, TypeScript ಮತ್ತು C sharp ಗೆ ಅಧಿಕೃತ ಆವೃತ್ತಿಗಳಿವೆ.',
        'Playwright ହେଉଛି Microsoft ର ଏକ ମାଗଣା ଟୁଲ୍, ଯାହା କୋଡ୍ ଦ୍ୱାରା ପ୍ରକୃତ Chromium, Firefox ଓ WebKit ବ୍ରାଉଜର ଚଳାଏ। Java, Python, JavaScript, TypeScript ଓ C sharp ପାଇଁ ଏହାର ସରକାରୀ ସଂସ୍କରଣ ଅଛି।',
        'Playwright أداة مجانية من Microsoft تتحكم بمتصفحات Chromium وFirefox وWebKit الحقيقية من خلال الشيفرة. لها إصدارات رسمية للغات Java وPython وJavaScript وTypeScript وC sharp.',
        'Playwright ist ein kostenloses Werkzeug von Microsoft, das echte Chromium-, Firefox- und WebKit-Browser per Code steuert. Es gibt offizielle Versionen für Java, Python, JavaScript, TypeScript und C sharp.'),
    say('why', 'Why teams pick it', 'Compared with Selenium and Cypress, Playwright waits automatically before every action and check, supports many tabs and domains in one test, and runs tests in parallel for free.',
        'Selenium और Cypress की तुलना में Playwright हर action और check से पहले अपने आप इंतज़ार करता है, एक टेस्ट में कई tabs और domains संभालता है, और मुफ़्त में parallel टेस्ट चलाता है।',
        'Selenium ಮತ್ತು Cypress ಗೆ ಹೋಲಿಸಿದರೆ Playwright ಪ್ರತಿಯೊಂದು action ಮತ್ತು check ಗೆ ಮೊದಲು ತಾನಾಗಿಯೇ ಕಾಯುತ್ತದೆ, ಒಂದೇ ಟೆಸ್ಟ್‌ನಲ್ಲಿ ಹಲವು tabs ಮತ್ತು domains ಬೆಂಬಲಿಸುತ್ತದೆ ಮತ್ತು ಉಚಿತವಾಗಿ parallel ಆಗಿ ನಡೆಸುತ್ತದೆ.',
        'Selenium ଓ Cypress ତୁଳନାରେ Playwright ପ୍ରତ୍ୟେକ action ଓ check ପୂର୍ବରୁ ନିଜେ ଅପେକ୍ଷା କରେ, ଗୋଟିଏ ଟେଷ୍ଟରେ ଅନେକ tabs ଓ domains ସମ୍ଭାଳେ ଏବଂ ମାଗଣାରେ parallel ଟେଷ୍ଟ ଚଳାଏ।',
        'مقارنة بـ Selenium وCypress ينتظر Playwright تلقائيًا قبل كل إجراء وكل تحقق، ويدعم عدة تبويبات ونطاقات في اختبار واحد، ويشغّل الاختبارات بالتوازي مجانًا.',
        'Im Vergleich zu Selenium und Cypress wartet Playwright vor jeder Aktion und jeder Prüfung automatisch, unterstützt mehrere Tabs und Domains in einem Test und führt Tests kostenlos parallel aus.'),
    say('first-look', 'Your first script', 'A script starts a browser, opens a page, prints its title, saves a screenshot and closes the browser. The three main objects are the browser, the page and the Playwright object that starts the driver.',
        'एक script ब्राउज़र शुरू करती है, पेज खोलती है, उसका title छापती है, screenshot सेव करती है और ब्राउज़र बंद करती है। तीन मुख्य objects हैं browser, page और driver शुरू करने वाला Playwright object।',
        'ಒಂದು script ಬ್ರೌಸರ್ ಆರಂಭಿಸಿ, ಪುಟ ತೆರೆದು, ಅದರ title ಮುದ್ರಿಸಿ, screenshot ಉಳಿಸಿ, ಬ್ರೌಸರ್ ಮುಚ್ಚುತ್ತದೆ. ಮೂರು ಮುಖ್ಯ objects ಎಂದರೆ browser, page ಮತ್ತು driver ಆರಂಭಿಸುವ Playwright object.',
        'ଗୋଟିଏ script ବ୍ରାଉଜର ଆରମ୍ଭ କରେ, ପେଜ୍ ଖୋଲେ, ତାହାର title ଛାପେ, screenshot ସେଭ୍ କରେ ଏବଂ ବ୍ରାଉଜର ବନ୍ଦ କରେ। ତିନୋଟି ମୁଖ୍ୟ objects ହେଲା browser, page ଓ driver ଆରମ୍ଭ କରୁଥିବା Playwright object।',
        'يبدأ السكربت متصفحًا ويفتح صفحة ويطبع عنوانها ويحفظ لقطة شاشة ثم يغلق المتصفح. الكائنات الثلاثة الأساسية هي المتصفح والصفحة وكائن Playwright الذي يشغّل المشغّل.',
        'Ein Skript startet einen Browser, öffnet eine Seite, gibt ihren Titel aus, speichert einen Screenshot und schließt den Browser. Die drei wichtigsten Objekte sind Browser, Page und das Playwright-Objekt, das den Treiber startet.'),
    say('inside', 'How one line travels', 'Your call goes to the client library, which sends a JSON message to the Playwright driver. The driver finds the element, waits until it is ready, and sends real input events to the browser through its debugging protocol.',
        'आपकी call client library तक जाती है, जो Playwright driver को एक JSON संदेश भेजती है। Driver element ढूँढता है, उसके तैयार होने तक रुकता है, और debugging protocol से ब्राउज़र को असली input events भेजता है।',
        'ನಿಮ್ಮ call client library ಗೆ ಹೋಗುತ್ತದೆ, ಅದು Playwright driver ಗೆ JSON ಸಂದೇಶ ಕಳುಹಿಸುತ್ತದೆ. Driver element ಹುಡುಕಿ, ಅದು ಸಿದ್ಧವಾಗುವವರೆಗೆ ಕಾಯುತ್ತದೆ ಮತ್ತು debugging protocol ಮೂಲಕ ಬ್ರೌಸರ್‌ಗೆ ನಿಜವಾದ input events ಕಳುಹಿಸುತ್ತದೆ.',
        'ଆପଣଙ୍କ call client library କୁ ଯାଏ, ଯାହା Playwright driver କୁ ଏକ JSON ସନ୍ଦେଶ ପଠାଏ। Driver element ଖୋଜେ, ତାହା ପ୍ରସ୍ତୁତ ହେବା ପର୍ଯ୍ୟନ୍ତ ଅପେକ୍ଷା କରେ ଏବଂ debugging protocol ଦ୍ୱାରା ବ୍ରାଉଜରକୁ ପ୍ରକୃତ input events ପଠାଏ।',
        'يذهب استدعاؤك إلى مكتبة العميل التي ترسل رسالة JSON إلى مشغّل Playwright. يجد المشغّل العنصر وينتظر حتى يصبح جاهزًا ثم يرسل أحداث إدخال حقيقية إلى المتصفح عبر بروتوكول التصحيح.',
        'Dein Aufruf geht an die Client-Bibliothek, die eine JSON-Nachricht an den Playwright-Treiber schickt. Der Treiber findet das Element, wartet, bis es bereit ist, und sendet über das Debugging-Protokoll echte Eingabeereignisse an den Browser.'),
    say('first-test', 'From a script to a test', 'A test does the steps and then checks the result. The test runner gives every test a fresh page. The same sign in test is shown in Java with JUnit, Python with pytest, and JavaScript and TypeScript with Playwright Test.',
        'टेस्ट steps करता है और फिर नतीजा जाँचता है। Test runner हर टेस्ट को नया page देता है। यही sign in टेस्ट Java में JUnit, Python में pytest और JavaScript व TypeScript में Playwright Test के साथ दिखाया गया है।',
        'ಟೆಸ್ಟ್ steps ಮಾಡಿ ನಂತರ ಫಲಿತಾಂಶ ಪರಿಶೀಲಿಸುತ್ತದೆ. Test runner ಪ್ರತಿ ಟೆಸ್ಟ್‌ಗೆ ಹೊಸ page ನೀಡುತ್ತದೆ. ಅದೇ sign in ಟೆಸ್ಟ್ Java ದಲ್ಲಿ JUnit, Python ನಲ್ಲಿ pytest ಮತ್ತು JavaScript, TypeScript ನಲ್ಲಿ Playwright Test ಜೊತೆ ತೋರಿಸಲಾಗಿದೆ.',
        'ଟେଷ୍ଟ steps କରେ ଏବଂ ପରେ ଫଳାଫଳ ଯାଞ୍ଚ କରେ। Test runner ପ୍ରତ୍ୟେକ ଟେଷ୍ଟକୁ ନୂଆ page ଦିଏ। ସେହି sign in ଟେଷ୍ଟ Java ରେ JUnit, Python ରେ pytest ଏବଂ JavaScript ଓ TypeScript ରେ Playwright Test ସହ ଦେଖାଯାଇଛି।',
        'ينفّذ الاختبار الخطوات ثم يتحقق من النتيجة. يعطي مشغّل الاختبارات كل اختبار صفحة جديدة. يظهر اختبار تسجيل الدخول نفسه في Java مع JUnit وفي Python مع pytest وفي JavaScript وTypeScript مع Playwright Test.',
        'Ein Test führt die Schritte aus und prüft dann das Ergebnis. Der Test Runner gibt jedem Test eine frische Seite. Derselbe Anmeldetest wird in Java mit JUnit, in Python mit pytest und in JavaScript und TypeScript mit Playwright Test gezeigt.'),
    say('runner', 'What the runner does', 'The runner reads the settings, starts the browser once per worker, gives every test a new context and page, runs the test, throws the context away and finally writes the report.',
        'Runner settings पढ़ता है, हर worker के लिए एक बार ब्राउज़र शुरू करता है, हर टेस्ट को नया context और page देता है, टेस्ट चलाता है, context हटाता है और अंत में report लिखता है।',
        'Runner settings ಓದಿ, ಪ್ರತಿ worker ಗೆ ಒಮ್ಮೆ ಬ್ರೌಸರ್ ಆರಂಭಿಸಿ, ಪ್ರತಿ ಟೆಸ್ಟ್‌ಗೆ ಹೊಸ context ಮತ್ತು page ನೀಡಿ, ಟೆಸ್ಟ್ ನಡೆಸಿ, context ತೆಗೆದು, ಕೊನೆಗೆ report ಬರೆಯುತ್ತದೆ.',
        'Runner settings ପଢ଼େ, ପ୍ରତ୍ୟେକ worker ପାଇଁ ଥରେ ବ୍ରାଉଜର ଆରମ୍ଭ କରେ, ପ୍ରତ୍ୟେକ ଟେଷ୍ଟକୁ ନୂଆ context ଓ page ଦିଏ, ଟେଷ୍ଟ ଚଳାଏ, context ହଟାଏ ଏବଂ ଶେଷରେ report ଲେଖେ।',
        'يقرأ المشغّل الإعدادات ويشغّل المتصفح مرة لكل عامل ويعطي كل اختبار سياقًا وصفحة جديدين ويشغّل الاختبار ثم يتخلص من السياق ويكتب التقرير في النهاية.',
        'Der Runner liest die Einstellungen, startet den Browser einmal pro Worker, gibt jedem Test einen neuen Kontext und eine neue Seite, führt den Test aus, verwirft den Kontext und schreibt am Ende den Bericht.'),
    say('roadmap', 'What this subject covers', 'The subject goes from installing Playwright and handling browsers, through locators, checks, the test runner, network and API tests and debugging, to framework design, CI, reporting labs and the newest features.',
        'यह विषय Playwright install करने और ब्राउज़र संभालने से शुरू होकर locators, checks, test runner, network और API टेस्ट, debugging से होते हुए framework design, CI, reporting labs और नई सुविधाओं तक जाता है।',
        'ಈ ವಿಷಯ Playwright install ಮತ್ತು ಬ್ರೌಸರ್ ನಿರ್ವಹಣೆಯಿಂದ ಆರಂಭಿಸಿ locators, checks, test runner, network ಮತ್ತು API ಟೆಸ್ಟ್, debugging ಮೂಲಕ framework design, CI, reporting labs ಮತ್ತು ಹೊಸ ವೈಶಿಷ್ಟ್ಯಗಳವರೆಗೆ ಹೋಗುತ್ತದೆ.',
        'ଏହି ବିଷୟ Playwright install ଓ ବ୍ରାଉଜର ସମ୍ଭାଳିବାରୁ ଆରମ୍ଭ କରି locators, checks, test runner, network ଓ API ଟେଷ୍ଟ, debugging ଦେଇ framework design, CI, reporting labs ଓ ନୂଆ ସୁବିଧା ପର୍ଯ୍ୟନ୍ତ ଯାଏ।',
        'يبدأ هذا الموضوع بتثبيت Playwright والتعامل مع المتصفحات، ثم المحددات والتحققات ومشغّل الاختبارات واختبارات الشبكة وAPI والتصحيح، وصولًا إلى تصميم إطار العمل وCI ومختبرات التقارير وأحدث الميزات.',
        'Das Fach führt von der Installation und dem Umgang mit Browsern über Locators, Prüfungen, den Test Runner, Netzwerk- und API-Tests und Debugging bis zu Framework-Design, CI, Reporting-Labs und den neuesten Funktionen.'),
    say('practice', 'Playground labs', 'In the labs you write a real Playwright test in your language and run it against the practice shop inside this page, all at once or one line at a time.',
        'Labs में आप अपनी भाषा में असली Playwright टेस्ट लिखते हैं और इसे इस पेज के अंदर की practice shop पर एक साथ या एक-एक लाइन करके चलाते हैं।',
        'Labs ನಲ್ಲಿ ನೀವು ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ ನಿಜವಾದ Playwright ಟೆಸ್ಟ್ ಬರೆದು ಈ ಪುಟದೊಳಗಿನ practice shop ಮೇಲೆ ಒಮ್ಮೆಗೇ ಅಥವಾ ಒಂದೊಂದು ಸಾಲಾಗಿ ನಡೆಸುತ್ತೀರಿ.',
        'Labs ରେ ଆପଣ ନିଜ ଭାଷାରେ ପ୍ରକୃତ Playwright ଟେଷ୍ଟ ଲେଖନ୍ତି ଏବଂ ଏହି ପେଜ୍ ଭିତରର practice shop ଉପରେ ଏକାଥରେ କିମ୍ବା ଗୋଟିଏ ଗୋଟିଏ ଧାଡ଼ି କରି ଚଳାନ୍ତି।',
        'في المختبرات تكتب اختبار Playwright حقيقيًا بلغتك وتشغّله على متجر التدريب داخل هذه الصفحة دفعة واحدة أو سطرًا بعد سطر.',
        'In den Labs schreibst du einen echten Playwright-Test in deiner Sprache und führst ihn gegen den Übungsshop auf dieser Seite aus, auf einmal oder Zeile für Zeile.'),
]

QUIZ = [
    quiz(1, 'Which browser engines can Playwright drive?', ['Only Chrome', 'Chromium, Firefox and WebKit', 'Only browsers with a WebDriver server', 'Internet Explorer and Edge'], 1,
         'Think of the three engines behind most browsers today.', 'Playwright drives Chromium (Chrome and Edge), Firefox and WebKit (the engine of Safari).'),
    quiz(1, 'Which of these languages has an official Playwright from the Playwright team?', ['Go', 'C++', 'Python', 'Ruby'], 2,
         'The official list is Java, Python, JavaScript, TypeScript and C#.', 'Python is official. Go has only a community project, and C++ and Ruby have no official version.'),
    quiz(1, 'In Java, which method opens a web address?', ['page.goto()', 'page.open()', 'page.navigate()', 'page.get()'], 2,
         'goto is a reserved word in Java.', 'Java uses <code>page.navigate(url)</code>. The other languages use <code>goto</code>.'),
    quiz(1, 'What is the difference between a script and a test?', ['A test is longer', 'A test checks the result, and a runner reports pass or fail', 'A script cannot click', 'There is none'], 1,
         'What does expect add?', 'A test does the steps and then checks the result. A test runner runs many tests and reports which ones passed.'),
    quiz(2, 'In JavaScript, what goes wrong if you forget await before page.click()?', ['Nothing', 'The click runs twice', 'The next line may run before the click finishes, and the test can end early', 'TypeScript adds it for you'], 2,
         'Every Playwright call returns a promise.', 'Without await the test does not wait for the click. Lines run too early and errors can go unnoticed.'),
    quiz(2, 'What does the Playwright driver do?', ['It stores test results', 'It finds elements, waits for them and speaks the browser protocol', 'It compiles Java code', 'It is a browser plug in'], 1,
         'It sits between the client library and the browser.', 'The driver receives messages from your language, finds elements, runs the waiting checks and sends protocol messages to the browser.'),
    quiz(2, 'Why does a new Playwright feature arrive in Java and Python at the same time as in JavaScript?', ['Different teams copy each other', 'All languages share the same driver program', 'Java and Python run JavaScript code directly', 'They do not'], 1,
         'Which part does the real work?', 'The jar and the Python package carry the same Node.js driver. Each language only needs a thin client to call it.'),
    quiz(2, 'What does <code>strict: true</code> in the click message mean?', ['Click only once', 'Fail if the locator matches more than one element', 'Click with the left button', 'Wait for the network'], 1,
         'Look at the channel log.', 'Strict mode makes an action fail when the locator matches several elements, so you never click the wrong one by accident.'),
    quiz(2, 'A test runner gives each test a new browser context. Why?', ['To save memory', 'So cookies, storage and logins never leak from one test to the next', 'Because browsers crash', 'To make tests slower'], 1,
         'A context is like a fresh incognito window.', 'A fresh context keeps tests independent. Any order of tests gives the same results.'),
    quiz(3, 'With DEBUG=pw:protocol in Chromium, which message types the email address into the box?', ['Page.navigate', 'Input.insertText', 'Runtime.evaluate', 'Target.createTarget'], 1,
         'Look at the protocol log.', '<code>fill</code> focuses the box and sends <code>Input.insertText</code> with the whole value at once.'),
    quiz(3, 'In Java and Python, how does the client talk to the driver?', ['Over HTTP to a WebDriver server', 'Over a pipe to a separate Node.js process', 'Through a browser plug in', 'Through a database'], 1,
         'In JavaScript it is the same process.', 'Java and Python start the driver as a child process and send JSON messages over a pipe.'),
    quiz(3, 'Which runner do JavaScript and TypeScript tests usually use with Playwright?', ['Jest', 'Mocha', 'Playwright Test, from @playwright/test', 'Karma'], 2,
         'It is made by the same team.', 'Playwright Test comes in the <code>@playwright/test</code> package and has fixtures, parallel runs, retries, reporters and the trace viewer built in.'),
]

CALC = [
    calc(1, 'A suite has 3 tests and each one runs in Chromium, Firefox and WebKit. How many test runs is that?', 9, 'tests times browsers',
         ['3 tests × 3 browsers', '= 9 runs']),
    calc(1, 'Starting a browser takes about 500 ms and a new context about 10 ms. How many milliseconds do 20 tests spend on setup if they share one browser and each gets its own context?', 700,
         'one browser start plus one context per test', ['500 ms for the browser', '20 × 10 ms = 200 ms for contexts', '500 + 200 = 700 ms']),
    calc(2, 'The same 20 tests start a fresh browser each time, at 500 ms each. How many milliseconds of setup is that?', 10000, '20 × 500',
         ['20 × 500 ms = 10000 ms', 'That is 10 seconds, against 0.7 seconds when the browser is shared']),
    calc(2, 'A manual tester needs 6 minutes to check the checkout in one browser. The team checks 3 browsers every day for 5 working days. How many minutes a week is that?', 90,
         '6 × 3 × 5', ['6 minutes × 3 browsers = 18 minutes a day', '18 × 5 days = 90 minutes a week']),
    calc(2, 'A test has 4 actions. Each one sends 1 message to the driver and gets 1 answer. How many messages travel between the client and the driver?', 8,
         'one message out and one answer back for each action', ['4 actions × 2 messages', '= 8 messages']),
    calc(3, 'A click sent three mouse events in the protocol log: move, press and release. A test clicks 15 times. How many mouse events reach the browser?', 45,
         '3 events per click', ['15 clicks × 3 events', '= 45 mouse events']),
    calc(3, 'A flaky Selenium suite fails at random 1 time in 20 runs. The team runs it 200 times a month. How many random failures is that each month?', 10,
         '200 ÷ 20', ['200 runs ÷ 20', '= 10 random failures to look at, which is why automatic waiting matters']),
    calc(3, 'Playwright Test uses half the CPU cores as workers by default. A laptop has 8 cores. How many workers run at once?', 4, '8 ÷ 2',
         ['8 cores ÷ 2', '= 4 workers']),
]

LABS = [
    {'id': 'title', 'title': 'Open a page and check its title', 'name': 'products page has a title',
     'task': 'Open the products page at <code>/products</code> and check that the page title is <b>Products · Brainy Shop</b>.',
     'goal': 'The test opens the products page and checks the title.', 'start': '',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('products page has a title', async ({ page }) => {
  // 1. go to /products
  // 2. check the title
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('products page has a title', async ({ page }) => {
  await page.goto('/products');
  await expect(page).toHaveTitle('Products · Brainy Shop');
});'''},
     'hint': 'Use <code>page.goto</code> with the path, then <code>expect(page).toHaveTitle(...)</code>. In Java the check is <code>assertThat(page).hasTitle(...)</code>.',
     'why': 'A title check is the smallest useful test. It proves that the page loaded and that it is the right page.',
     'check': [["ctx.url.includes('/products')", 'The test opened the products page'], ["/toHaveTitle|hasTitle|to_have_title|ToHaveTitleAsync/.test(ctx.code)", 'The test checks the title']]},
    {'id': 'signin', 'title': 'Sign in and check the greeting', 'name': 'a customer can sign in',
     'task': 'Sign in as <code>asha@shop.example</code> with the password <code>s3cret</code>, then check that <b>Hello, Asha</b> is visible. Run it one line at a time and watch the shop.',
     'goal': 'Asha is signed in and the test checks the greeting.', 'start': '/login',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('a customer can sign in', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('asha@shop.example');
  // fill the password, click Sign in, then check the greeting
});'''},
     'answer': {'ts': FIRST_TEST_TS.replace('a customer can sign in', 'a customer can sign in')},
     'hint': 'The password box has the label <b>Password</b>. The button has the role <b>button</b> and the name <b>Sign in</b>.',
     'why': 'Labels and roles are what a person sees, so the test keeps working when the page layout or CSS classes change.',
     'check': [['ctx.loggedIn', 'Asha is signed in'], ["/Hello, Asha/.test(ctx.code)", 'The test checks the greeting']]},
]

T = {
    'slug': 'pw-intro', 'title': 'What Playwright is and how it works', 'short': 'What Playwright is', 'emoji': '🎭', 'module': MODULE, 'minutes': 16,
    'lead': 'Meet Playwright, the free tool that drives real Chromium, Firefox and WebKit browsers from Java, Python, JavaScript and TypeScript. See how one line of a test travels to the browser, with real logs from a real run.',
    'desc': 'What Playwright is, how it compares with Selenium and Cypress, its architecture with the client, driver and browser protocols, a first script and a first test in Java, Python, JavaScript and TypeScript.',
    'summary': 'What Playwright is and the jobs teams use it for, the official languages, a fact based comparison with Selenium and Cypress, a first script in four languages, how one call travels through the client library, the driver and the browser protocol with real DEBUG=pw:api, pw:channel and pw:protocol logs, a first test with JUnit, pytest and Playwright Test, a recorded sign in walk, and what a test runner does for every test.',
    'keywords': ['playwright', 'introduction', 'architecture', 'driver', 'cdp', 'selenium', 'cypress', 'first test', 'junit', 'pytest', 'playwright test', 'debug log'],
    'plain': 'Playwright is code that uses a website the way a person does. It opens real browsers, clicks and types, waits until things are ready and checks that the page shows the right result.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'labs': LABS,
}
