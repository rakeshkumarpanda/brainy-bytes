# Chapter 5.1: Selenium inside a test framework. Sources: selenium.dev documentation (Test runners, Design strategies,
# Encouraged behaviours: Test independency, Fresh browser per test), the JUnit 5 user guide (lifecycle, extensions,
# AfterTestExecutionCallback, parameterized tests), the pytest documentation (fixtures with yield, parametrize,
# making test result information available in fixtures) and the Mocha documentation (hooks, this.currentTest), with real
# runs of every example below.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

SUITE = tri('suite', 'A first test class: a fresh browser for every test', java=r'''
import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class WebFormTest {
    WebDriver driver;  ## A field, so every method of this test can reach the driver.

    @BeforeEach  ## Runs before every test method.
    void startBrowser() {
        driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");
    }

    @Test  ## One test: one behaviour, one reason to fail.
    void pageHasTheRightTitle() {
        assertEquals("Web form", driver.getTitle());  ## Expected value first in JUnit, then the actual one.
    }

    @Test
    void submittingShowsReceived() {
        driver.findElement(By.name("my-text")).sendKeys("Selenium");
        driver.findElement(By.cssSelector("button")).click();
        assertEquals("Received!", driver.findElement(By.id("message")).getText());
    }

    @AfterEach  ## Runs after every test, also when the test failed.
    void quitBrowser() {
        driver.quit();
    }
}
''', py=r'''
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By


@pytest.fixture  ## A fixture is pytest's setup and teardown in one function.
def driver():
    driver = webdriver.Chrome()
    driver.get("https://www.selenium.dev/selenium/web/web-form.html")
    yield driver  ## Everything before yield is setup. The test runs here.
    driver.quit()  ## Everything after yield is teardown, and runs also when the test failed.


def test_page_has_the_right_title(driver):  ## Asking for a parameter called driver makes pytest run the fixture.
    assert driver.title == "Web form"  ## A plain assert. pytest shows both sides when it fails.


def test_submitting_shows_received(driver):
    driver.find_element(By.NAME, "my-text").send_keys("Selenium")
    driver.find_element(By.CSS_SELECTOR, "button").click()
    assert driver.find_element(By.ID, "message").text == "Received!"
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');
const assert = require('assert');

describe('Web form', function () {  ## describe groups tests. Mocha gives every test a name.
  let driver;

  beforeEach(async function () {  ## Runs before every test.
    driver = await new Builder().forBrowser(Browser.CHROME).build();
    await driver.get('https://www.selenium.dev/selenium/web/web-form.html');
  });

  it('has the right title', async function () {  ## One test.
    assert.strictEqual(await driver.getTitle(), 'Web form');  ## Node's own assert module. Actual first, then expected.
  });

  it('shows Received! after submit', async function () {
    await driver.findElement(By.name('my-text')).sendKeys('Selenium');
    await driver.findElement(By.css('button')).click();
    assert.strictEqual(await driver.findElement(By.id('message')).getText(), 'Received!');
  });

  afterEach(async function () {  ## Runs after every test, also when the test failed.
    await driver.quit();
  });
});
''', mode={'java': 'junit', 'py': 'pytest', 'js': 'mocha'})

DATA = tri('datadriven', 'One test, three rows of data', java=r'''
import static org.junit.jupiter.api.Assertions.assertEquals;

import java.time.Duration;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.openqa.selenium.Alert;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

public class LoginTest {
    WebDriver driver;

    @BeforeEach
    void open() {
        driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/login.html");
    }

    @ParameterizedTest(name = "{0} / {1}")  ## The name shows the data of each run in the report.
    @CsvSource({  ## Each line is one run of the test: username, password, expected message.
        "username, password, You have successfully logged in.",
        "username, wrong, Please enter valid credentials",
        "admin, password, Please enter valid credentials"
    })
    void login(String user, String password, String expected) {  ## JUnit passes the columns in as parameters.
        driver.findElement(By.id("username-field")).sendKeys(user);
        driver.findElement(By.id("password-field")).sendKeys(password);
        driver.findElement(By.id("login-form-submit")).click();
        Alert alert = new WebDriverWait(driver, Duration.ofSeconds(2)).until(ExpectedConditions.alertIsPresent());  ## The page answers with an alert.
        assertEquals(expected, alert.getText());
        alert.accept();
    }

    @AfterEach
    void close() {
        driver.quit();
    }
}
''', py=r'''
import pytest
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait


@pytest.fixture
def driver():
    driver = webdriver.Chrome()
    driver.get("https://www.selenium.dev/selenium/web/login.html")
    yield driver
    driver.quit()


@pytest.mark.parametrize("user, password, expected", [  ## Each tuple is one run of the test.
    ("username", "password", "You have successfully logged in."),
    ("username", "wrong", "Please enter valid credentials"),
    ("admin", "password", "Please enter valid credentials"),
])
def test_login(driver, user, password, expected):  ## pytest passes the columns in as parameters, next to the fixture.
    driver.find_element(By.ID, "username-field").send_keys(user)
    driver.find_element(By.ID, "password-field").send_keys(password)
    driver.find_element(By.ID, "login-form-submit").click()
    alert = WebDriverWait(driver, 2).until(EC.alert_is_present())  ## The page answers with an alert.
    assert alert.text == expected
    alert.accept()
''', js=r'''
const { Builder, Browser, By, until } = require('selenium-webdriver');
const assert = require('assert');

const rows = [  ## Each row is one run of the test.
  ['username', 'password', 'You have successfully logged in.'],
  ['username', 'wrong', 'Please enter valid credentials'],
  ['admin', 'password', 'Please enter valid credentials'],
];

describe('Login', function () {
  let driver;
  beforeEach(async function () {
    driver = await new Builder().forBrowser(Browser.CHROME).build();
    await driver.get('https://www.selenium.dev/selenium/web/login.html');
  });

  for (const [user, password, expected] of rows) {  ## Mocha has no data annotation. A loop that calls it() once per row does the same job.
    it(`${user} / ${password}`, async function () {
      await driver.findElement(By.id('username-field')).sendKeys(user);
      await driver.findElement(By.id('password-field')).sendKeys(password);
      await driver.findElement(By.id('login-form-submit')).click();
      const alert = await driver.wait(until.alertIsPresent(), 2000);  ## The page answers with an alert.
      assert.strictEqual(await alert.getText(), expected);
      await alert.accept();
    });
  }

  afterEach(async function () {
    await driver.quit();
  });
});
''', mode={'java': 'junit', 'py': 'pytest', 'js': 'mocha'})

FAILSHOT = tri('failshot', 'A failing test that saves a screenshot before the browser closes', java=r'''
import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

@ExtendWith(ScreenshotOnFailure.class)  ## Plug the extension into this test class.
public class TitleTest {
    WebDriver driver;  ## The extension reads this field.

    @BeforeEach
    void open() {
        driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");
    }

    @Test
    void titleIsWrongOnPurpose() {
        assertEquals("Web form!", driver.getTitle());  ## Wrong on purpose, so the test fails.
    }

    @AfterEach  ## Runs after the extension, so the browser is still open when the screenshot is taken.
    void close() {
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver


def test_title_is_wrong_on_purpose(driver):  ## The driver fixture comes from conftest.py.
    driver.get("https://www.selenium.dev/selenium/web/web-form.html")
    assert driver.title == "Web form!"  ## Wrong on purpose, so the test fails.
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');
const assert = require('assert');
const fs = require('fs');

describe('Title', function () {
  let driver;
  beforeEach(async function () {
    driver = await new Builder().forBrowser(Browser.CHROME).build();
    await driver.get('https://www.selenium.dev/selenium/web/web-form.html');
  });

  it('is wrong on purpose', async function () {
    assert.strictEqual(await driver.getTitle(), 'Web form!');  ## Wrong on purpose, so the test fails.
  });

  afterEach(async function () {
    if (this.currentTest.state === 'failed') {  ## Mocha tells the hook how the test ended.
      const name = 'failure-' + this.currentTest.title.replace(/ /g, '-') + '.png';
      fs.writeFileSync(name, await driver.takeScreenshot(), 'base64');  ## Take the picture before quit.
      console.log('saved ' + name + ' ' + (fs.statSync(name).size > 0));
    }
    await driver.quit();
  });
});
''', mode={'java': 'junit', 'py': 'pytest', 'js': 'mocha'}, fail=True, extra={
    'java': {'ScreenshotOnFailure.java': r'''
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import org.junit.jupiter.api.extension.AfterTestExecutionCallback;
import org.junit.jupiter.api.extension.ExtensionContext;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;

public class ScreenshotOnFailure implements AfterTestExecutionCallback {  ## Called right after the test method, before any AfterEach method.
    @Override
    public void afterTestExecution(ExtensionContext context) throws Exception {
        if (context.getExecutionException().isPresent()) {  ## Present only when the test threw, so only when it failed.
            WebDriver driver = ((TitleTest) context.getRequiredTestInstance()).driver;
            Path shot = ((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE).toPath();
            Path target = Path.of("failure-" + context.getRequiredTestMethod().getName() + ".png");  ## Name the file after the test.
            Files.copy(shot, target, StandardCopyOption.REPLACE_EXISTING);
            System.out.println("saved " + target + " " + (Files.size(target) > 0));
        }
    }
}
'''},
    'py': {'conftest.py': r'''
import os

import pytest
from selenium import webdriver


@pytest.hookimpl(wrapper=True, tryfirst=True)  ## A hook that sees every test report as pytest builds it.
def pytest_runtest_makereport(item, call):
    report = yield
    setattr(item, "rep_" + report.when, report)  ## Keep the report on the test item: rep_setup, rep_call and rep_teardown.
    return report


@pytest.fixture
def driver(request):
    driver = webdriver.Chrome()
    yield driver
    if request.node.rep_call.failed:  ## Did the test body fail?
        name = f"failure-{request.node.name}.png"  ## Name the file after the test.
        driver.save_screenshot(name)  ## Take the picture before quit.
        print("saved", name, os.path.getsize(name) > 0)
    driver.quit()
'''}})

K.lesson('runners', 'Selenium inside a test framework', f'''
<h3>The jumper and the people around the high jump</h3>
<p>A high jump competition. A woman runs up, takes off and flies over the bar. That is what the spectators see. But look at how many people are busy around her. One puts the bar back on its supports before every attempt and measures the height. One smooths the mat. One raises a white flag or a red one. One writes on the sheet: number 14, second attempt, 1.62 metres, failed. And one calls out who is next.</p>
<p>Without the jumper there would be no competition. But without the others there would only be somebody jumping over a bar in a field, and in the evening nobody would know who has won.</p>
<p>Selenium is the jumper. It can open pages, click and read, and up to now that is all it has done. Whether what it reads is right, it does not know. It says &ldquo;Received!&rdquo;, and you have to look at the screen yourself and think: yes, that&rsquo;s correct. With three scripts this is fine. With three hundred it isn&rsquo;t.</p>
<p>The people around it are the test framework. In Java this is mostly JUnit, in Python pytest, in JavaScript Mocha or one of its relatives. It finds your tests, prepares everything before each, tidies up after each, raises the flag and writes the sheet. You only write what is to be jumped.</p>
{viz('se-lifecycle')}
<p>In the animation you see one line per test and the hooks around it, that is, the places at which you can hang something in. Choose your framework, leave three tests and let number 2 fail. Go through with Step. Pay attention to two things. The third test runs although the second has failed. And after the second one the browser is closed all the same, but beforehand a photo is taken. Then change &ldquo;Browser&rdquo; to &ldquo;One browser for all tests&rdquo; and look at what is handed on from one test to the next.</p>
{SUITE}
<p>There are two tests, and each has only one thought. The first asks whether the title is right. The second types something, sends it off and asks whether &ldquo;Received!&rdquo; appears. Above them is what happens before each: a new browser is started and the page is opened. Below is what happens after each: the browser is closed.</p>
<p>The word that makes a test out of a script is the one with <code>assert</code>. It compares what you expect with what is there. If both are equal, nothing happens. If they are not, the test ends at this point, the red flag goes up, and in the report it says what was expected and what was found. Watch the order in JUnit: what you expect comes first. If you swap it, the test works just the same, but on the day of the failure the message will claim the opposite, and you will look for the mistake on the wrong side.</p>
<p>In the output you can see the sheets of the three languages. pytest is taciturn, two dots and &ldquo;2 passed&rdquo;. JUnit draws a tree. Mocha writes sentences: &ldquo;shows Received! after submit&rdquo;. Read this one aloud. If the name of a test is a sentence, somebody who can&rsquo;t program will understand the report too.</p>
{table(['Job', 'JUnit 5', 'pytest', 'Mocha'], [
    ['Before every test', '<code>@BeforeEach</code>', 'fixture code before <code>yield</code>', '<code>beforeEach</code>'],
    ['After every test', '<code>@AfterEach</code>', 'fixture code after <code>yield</code>', '<code>afterEach</code>'],
    ['Once for the class or file', '<code>@BeforeAll</code>, <code>@AfterAll</code>', '<code>scope="module"</code> or <code>"session"</code>', '<code>before</code>, <code>after</code>'],
    ['Check a value', '<code>assertEquals(expected, actual)</code>', '<code>assert actual == expected</code>', '<code>assert.strictEqual(actual, expected)</code>'],
    ['Run it', 'build tool or console launcher', '<code>pytest</code>', '<code>mocha</code> or <code>npx mocha</code>']])}
<p>One row deserves a second look, &ldquo;once for the class or file&rdquo;. There is preparation that is expensive and disturbs nobody, for example starting a small server or creating a test database. This you do once at the very beginning, like building the stand on the sports field. What gets dirty from use, the bar and the mat, you do before each attempt. If you are not sure in which of the two groups something belongs, put it in the second. It is slower, but it never gives you a riddle.</p>
<p>It is the same people with different names. If you know one framework, you can read this table and be at home in the next one in an afternoon.</p>
{note('The Selenium documentation recommends a fresh browser for every test. Then no cookie, login or open dialog can leak from one test into the next, and the tests can run in any order or in parallel. It costs a browser start per test, a price that is almost always worth paying.', 'tip')}
<p>How large should a test be. As a rule of thumb: when it is red, you should be able to say in one sentence what doesn&rsquo;t work, without opening the code. &ldquo;Submitting shows Received&rdquo; is such a sentence. &ldquo;Test 7&rdquo; isn&rsquo;t, and &ldquo;Test of the whole order&rdquo; isn&rsquo;t either. The name is the only thing that everybody reads, including the colleague who looks at the report at night and has to decide whether to wake you.</p>
<h3>Why the bar is put back after every attempt</h3>
<p>You might ask whether that is not wasteful. A new browser for each test costs perhaps a second. With one for all, you would save a minute and a half in a hundred tests.</p>
<p>Think of the high jump. If the bar isn&rsquo;t put back and number 14 has knocked it down, then number 15 jumps over nothing at all, and the white flag goes up. Or number 14 has left a hole in the mat, and number 15 twists an ankle and is given a red one, though the jump was good. In both cases the sheet says something about the wrong person.</p>
{scene('the flaky Friday test', '<p>A team shares one browser across a whole test class to save time. One test logs out at the end, and on Friday the runner orders the tests differently: the logout test runs before the cart test, and the cart test fails with a login page. Nothing in the cart test is wrong. Moving the driver into a before each and after each pair makes the failure disappear for good.</p>')}
<p>That is what happened here. Look at how unfair this mistake is: the test that is red has nothing wrong with it. The one that caused it is green. Whoever starts looking begins with the red one, and there they can look for a long time. One second per test is a cheap price for never having to have this conversation.</p>
''', kw=['test framework', 'junit 5', 'pytest', 'mocha', 'before each', 'after each', 'fixture', 'yield', 'assert', 'assertion', 'test runner', 'fresh browser per test'])

K.lesson('datadriven', 'Data-driven tests', f'''
<h3>One lock and a ring full of keys</h3>
<p>A locksmith is testing a new lock for a school. On a ring there are eight keys, and next to him lies a list: this key must open it, this one must not, this one opens it but only halfway. For each he does precisely the same thing: in, turn, look. Nobody would think of writing eight sets of instructions for this. There is one set of instructions and one list.</p>
<p>If you look at the login of a page, it is the same. Right name, right password: in. Right name, wrong password: out, with a message. Unknown name: out, with the same message. Three keys, one lock. Whoever writes three tests for it by copying the first and changing two words has to change three places if the button gets a new name. And from the tenth copy on, one is always forgotten.</p>
{DATA}
<p>There is one set of instructions and above it the list. In each row there is a name, a password and the sentence that is to appear. The framework takes the first row, starts a browser, runs the steps, compares, tidies up. Then the second, then the third. In the report there are three results and not one. That is the difference between this and a loop within a single test. If in a loop the first row fails, everything stops there, and you don&rsquo;t know what would have become of the others.</p>
<p>Look at the last two rows of the list. For the wrong password and for the unknown name, the same sentence is expected: &ldquo;Please enter valid credentials&rdquo;. That is on purpose. If the page said &ldquo;This user does not exist&rdquo;, a stranger could try out names until they knew who has an account here. So the list checks not only whether the lock works. It also holds on to a decision, and whoever wants to change it one day will be reminded by a red row.</p>
{note('Keep the data close to the test while it is small. When it grows, move it to a CSV or JSON file: JUnit has @CsvFileSource, and pytest and Mocha can read any file into the same list.', 'tip')}
<h3>Which keys belong on the ring</h3>
<p>In the report each row then gets a name of its own. JUnit makes it out of the pattern <code>{{0}} / {{1}}</code>, so &ldquo;username / wrong&rdquo;. Take the trouble to choose good names here too. If one day it says &ldquo;row 14 failed&rdquo;, somebody has to count. If it says &ldquo;password with a space at the end&rdquo;, they already know what to do. With the third column of the list, the expected sentence, you should think about whether you want the whole sentence or only one word from it. If the sentence is changed often, three red rows will tell you nothing except that somebody has corrected a comma.</p>
<p>It is tempting to put twenty names on the list that all work. That makes the run longer and tells you nothing new. Twenty keys of the same shape. Rather look for those that differ. An empty field. A space at the end, because people copy their password from somewhere. A capital letter where a small one belongs. An apostrophe in the name, as with O&rsquo;Brien. A name in a different script. Each of these has already brought down a real form somewhere.</p>
<p>And if the rules are many and the page only passes them on, consider whether the rules can be tested without a browser. A function that says whether a password is long enough can be tried with a thousand values in one second. For the browser two rows are then enough, one that gets in and one that doesn&rsquo;t.</p>
''', kw=['data driven', 'parameterized test', 'parametrize', 'csv source', 'test data', 'rows'])

K.lesson('failshot', 'A screenshot when a test fails', f'''
<h3>The cake that has collapsed</h3>
<p>You take the cake out of the oven, and in the middle there is a crater. In the evening you ring your grandmother and ask what went wrong. &ldquo;What did it look like?&rdquo; she asks. &ldquo;Was it dark at the edge? Was it wet in the middle, or dry?&rdquo; You don&rsquo;t know any more. The remains are in the bin, the tin has been washed.</p>
<p>It would have been enough to take a photo before washing up.</p>
<p>With tests that run at night, it is the same every morning. In the report it says: expected &ldquo;Order received&rdquo;, found nothing. Nobody was there. The browser has long been closed, as it should be. Perhaps there was a message on the page, &ldquo;Our server is being serviced&rdquo;. Perhaps it was completely white. One glance would have answered it.</p>
<p>So take the photo, and take it at the right moment: after the test has failed, and before the browser is closed. If you take it too early, nothing has happened yet. If you take it too late, nobody is there to be photographed.</p>
{FAILSHOT}
<p>This test fails on purpose. It expects an exclamation mark that isn&rsquo;t in the title. In all three languages it says &ldquo;saved&rdquo; and &ldquo;true&rdquo;, so the photo has been taken and it isn&rsquo;t empty. Then you see the message about the failure, and it shows both titles underneath each other. With pytest there is even a small mark at the place at which they differ.</p>
{table(['Framework', 'Where the screenshot code goes', 'How it knows the test failed'], [
    ['JUnit 5', 'An extension with <code>AfterTestExecutionCallback</code>, which runs before <code>@AfterEach</code>', '<code>context.getExecutionException()</code> is present'],
    ['pytest', 'The fixture, after <code>yield</code> and before <code>quit()</code>', 'A <code>pytest_runtest_makereport</code> hook in conftest.py stores the report on the test'],
    ['Mocha', 'The <code>afterEach</code> hook, before <code>quit()</code>', '<code>this.currentTest.state</code> is "failed"']])}
<p>The three do it in different places, and the reason is always the order. In JUnit you need a small helper of your own, because <code>@AfterEach</code> does not know by itself whether the test has failed. In pytest the photo stands in the fixture between <code>yield</code> and <code>quit</code>, and an extra function passes on the result. In Mocha you can ask directly.</p>
<p>You write this part once per project. After that it works for every test, including those that somebody writes next year.</p>
<h3>What else belongs in the envelope</h3>
<p>If you are taking a photo anyway, put two or three more things with it. The address of the page, because sometimes the test was somewhere quite different from where you think. The text of the page, <code>page_source</code>, so that you can look for an element that you can&rsquo;t find in the photo. And the messages from the console of the browser, if you are able to get at them. Name everything after the test and the time.</p>
<p>Make sure that nothing is in it which others must not see. If your tests run with real customer data, which they should not, these photos will be lying in a folder that half the company can open.</p>
{ladder(
    '<p>A test framework runs your Selenium code as tests: setup before, the test, teardown after, and a pass or fail for each.</p>',
    '<p>Start a fresh browser in the before each step and quit it in the after each step. Use parameterized tests for many rows of data and take a screenshot in the after step when the test failed.</p>',
    '<p>Each framework has hooks at different points: JUnit extensions, pytest fixtures and hook functions, Mocha hooks with this.currentTest. Teardown runs whatever happened in the test, which is why quit belongs there.</p>',
    '<p>Fixtures with a wider scope, such as one browser per worker, trade isolation for speed. Combine them with deleteAllCookies and a fresh page in a function scoped fixture, and with parallel runners such as pytest-xdist or JUnit parallel execution.</p>')}
<p>What should happen to all these photos. Keep them as long as the report, a week or two, and delete them after that. On a build server you tell it which folder to keep, and then the picture hangs directly beside the red test in the report. That is the state to aim for: somebody clicks on the red line and sees in the same second what the page looked like. If they first have to look for the file on another computer, they won&rsquo;t do it, and will press &ldquo;start again&rdquo; instead.</p>
<h3>A second example: the boat trips in Paraty</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Luciana organises boat trips to the islands off Paraty, on the coast between Rio and São Paulo. On her page you choose a day, a boat and the number of guests. Her brother Renato has written fourteen scripts over the summer, each in a file of its own, and on Fridays he starts them one after the other and looks at what they print.</p>
<p>In December Luciana asks him whether everything works. &ldquo;I think so,&rdquo; he says. She asks what &ldquo;I think&rdquo; means. He has fourteen black windows open. In each there is some text, and he reads it and nods. In the eleventh there is a price of 0.00, and he has already nodded.</p>
<p>On the weekend he turns the scripts into tests. For each he has to answer a question that he had never written down: what should be there. For the price he doesn&rsquo;t know it and has to ring her up. &ldquo;120 per person, children half,&rdquo; she says, &ldquo;but on public holidays 150.&rdquo; He makes a list with six rows of it: one adult, two adults with a child, a public holiday, and so on. The fourth row is red. On public holidays children pay nothing at all, because the program looks for half of a price that it doesn&rsquo;t find.</p>
<p>He also builds in the photo. For two weeks nobody needs it. Then on a Monday a test is red that has always been green, and the message is only &ldquo;element not found&rdquo;. Earlier he would have started it again and forgotten it when it was green. Now he opens the photo. There it is: the page is fine, but over the calendar there is a notice about a storm warning, which Luciana had put up herself on Sunday evening. It covers the button on small screens.</p>
<p>She looks at the photo for a while. &ldquo;So nobody could book from a phone all day,&rdquo; she says. &ldquo;And I was wondering why it was so quiet. I thought it was the storm.&rdquo;</p>
<p>In January somebody asks Renato how many tests he has. He says 31, and then he corrects himself: 31 tests and one list with 19 rows. The list is the part of which he is most proud. Luciana can read it. She has written the last six rows herself, on paper, and among them was one that he would never have thought of: a group of eleven in a boat for ten, one of whom is a baby.</p>
<h3>A wrong belief: a green run means that everything works</h3>
<p>Green means that everything that has been asked was answered as expected. It says nothing about what nobody has asked. A test without an <code>assert</code> is always green, as long as nothing breaks off. It has jumped, and nobody has raised a flag. Go through your tests now and then and look for those that compare nothing. And try each new test the other way round once: write in something wrong on purpose and see whether it turns red. A test that you have never seen fail has not yet shown that it can.</p>
<h3>What you should take with you</h3>
<p>Selenium jumps, and the framework puts back the bar, raises the flag and writes the sheet. Every test begins with a fresh browser and leaves nothing behind. If the same steps apply to many cases, write them once and put a list next to them, with keys that really differ. And before the browser is closed after a failure, somebody takes a photo, so that in the morning you don&rsquo;t have to ask your grandmother.</p>
<p>Something for today: take a script from one of the earlier chapters and turn it into a test. Give it a name that is a whole sentence. Then change the expected value so that it is wrong, and read the message as though you had never seen the test. If you don&rsquo;t understand from it what is broken, improve the name and not the code.</p>
''', kw=['screenshot on failure', 'test watcher', 'extension', 'conftest', 'makereport', 'current test state', 'failure', 'report'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which part decides whether a Selenium test passed?', ['The driver', 'The browser', 'The test framework and its assertions', 'Selenium Manager'], 2,
       'Selenium only drives.', 'Assertions and pass or fail come from the test framework.')
K.quiz('e', 'In a pytest fixture, where does the teardown code go?', ['Before yield', 'After yield', 'In the test', 'In conftest only'], 1,
       'yield hands over the driver.', 'Code after yield runs when the test is finished.')
K.quiz('e', 'Which JUnit 5 annotation runs before every test method?', ['@BeforeAll', '@BeforeEach', '@Test', '@Setup'], 1,
       'Each.', '@BeforeEach runs before every test method.')
K.quiz('m', 'Why does the documentation recommend a fresh browser per test?', ['It is faster', 'No state leaks between tests, so they run in any order', 'Browsers crash otherwise', 'Grid requires it'], 1,
       'Think of cookies and logins.', 'Fresh browsers keep tests independent of each other and of their order.')
K.quiz('m', 'A test fails at its assertion. Does @AfterEach, the fixture teardown or afterEach still run?', ['No', 'Yes', 'Only in pytest', 'Only if the browser is open'], 1,
       'That is what teardown is for.', 'Teardown runs whether the test passed or failed, so quit is never skipped.')
K.quiz('m', 'A parameterized test has 3 rows. How many test results does the report show?', ['1', '3', '6', 'It depends on the browser'], 1,
       'One per row.', 'Each row is a separate run with its own result.')
K.quiz('m', 'Mocha has no parameter annotation. How did the example run one test per row?', ['With describe.each', 'A loop that calls it() for each row', 'A CSV plugin', 'It cannot'], 1,
       'Plain JavaScript.', 'A for loop around it() creates one test per row.')
K.quiz('h', 'Why does the JUnit example use AfterTestExecutionCallback and not a TestWatcher?', ['It is newer', 'It runs before @AfterEach, while the browser is still open', 'TestWatcher cannot read fields', 'It runs faster'], 1,
       'Order matters.', 'The screenshot needs the browser, and @AfterEach quits it.')
K.quiz('h', 'In the pytest example, what does request.node.rep_call.failed tell the fixture?', ['That setup failed', 'That the test body failed', 'That teardown failed', 'That the browser crashed'], 1,
       'call is the test body.', 'The hook stores one report per phase: setup, call and teardown. call is the test body.')
K.quiz('x', 'A suite shares one browser for a whole class to save time. What is the main risk?', ['Slower tests', 'State from one test changes the result of another', 'More memory', 'No screenshots'], 1,
       'Order dependence.', 'Shared state makes results depend on test order, the classic flaky test.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A class has 4 tests with a fresh browser per test. How many browsers start?', '4', 'One per test.',
       ['@BeforeEach runs once per test.', 'There are 4 tests.', eq('4 browsers')], check=4)
K.calc('e', 'A parameterized test has 5 rows and the class has 2 other tests. How many results are in the report?', '7', 'Rows count as tests.',
       ['The parameterized test gives 5 results.', 'The other tests give 2.', eq('5 + 2 = 7')], check=7)
K.calc('m', 'A browser starts in 1.5 s. A suite of 120 tests uses a fresh browser per test. How many minutes are spent starting browsers?', '3', 'Total seconds, then minutes.',
       ['120 × 1.5 = 180 s.', 'There are 60 s in a minute.', eq('180 ÷ 60 = 3 minutes')], check=3, unit='min')
K.calc('m', 'The same suite runs on 4 parallel workers. Roughly how long do browser starts take now, in seconds?', '45', 'Shared across workers.',
       ['180 s of starts in total.', 'Each worker does a quarter.', eq('180 ÷ 4 = 45 s')], check=45, unit='s')
K.calc('h', 'A nightly run of 400 tests fails 6 tests. Each screenshot is 60 KB. How many KB of screenshots does it store?', '360', 'Only failures.',
       ['Screenshots are taken only for failed tests.', '6 failures.', eq('6 × 60 = 360 KB')], check=360, unit='KB')
K.calc('x', 'A test has 3 rows of data and runs in 3 browsers. Each run takes 4 s. With 3 parallel workers, how many seconds does it take at least?', '12', 'Count runs, then share.',
       ['Runs: 3 rows × 3 browsers = 9.', 'Total time: 9 × 4 = 36 s.', eq('36 ÷ 3 workers = 12 s')], check=12, unit='s')

# ---------------------------------------------------------------- assignments
K.assign('hookorder', 'e', 'Write down the hook order',
         '<p>Write <code>hook_order(tests)</code>. <code>tests</code> is a list of test names. Return the list of steps a framework runs, with "before" and "after" around each test, like this: before, test name, after, before, next test, after.</p>',
         '''
def hook_order(tests):
    # your code here
    pass
''', [('hook_order(["a"])', ['before', 'a', 'after']), ('hook_order(["a", "b"])', ['before', 'a', 'after', 'before', 'b', 'after']), ('hook_order([])', [])],
         '''
def hook_order(tests):
    steps = []
    for name in tests:
        steps += ["before", name, "after"]
    return steps
''', 'Three entries per test.', '<p>This is the order of @BeforeEach and @AfterEach in JUnit, a function scoped fixture in pytest and beforeEach and afterEach in Mocha.</p>')
K.assign('shotname', 'm', 'Name the failure screenshot',
         '<p>Write <code>shot_name(test, row)</code>. Return a file name for the screenshot of a failed test: "failure-", then the test name with spaces replaced by dashes, then "-" and the row number when <code>row</code> is not None, then ".png".</p>',
         '''
def shot_name(test, row):
    # your code here
    pass
''', [('shot_name("is wrong on purpose", None)', 'failure-is-wrong-on-purpose.png'), ('shot_name("login", 2)', 'failure-login-2.png'), ('shot_name("a b", 0)', 'failure-a-b-0.png')],
         '''
def shot_name(test, row):
    name = "failure-" + test.replace(" ", "-")
    if row is not None:
        name += "-" + str(row)
    return name + ".png"
''', 'Check row against None, because row 0 is a real row.', '<p>A name with the row number tells you which data row failed. Testing <code>if row:</code> would drop row 0.</p>')

K.must('Framework jobs', 'Selenium drives the browser. JUnit 5, pytest or Mocha find the tests, run setup and teardown, assert and report.')
K.must('Fresh browser', 'Start the driver in the before each step and quit it in the after each step, so tests stay independent and can run in any order.')
K.must('Teardown always runs', '@AfterEach, code after yield and afterEach run also when the test failed, so quit belongs there.')
K.must('Data-driven', '@ParameterizedTest with @CsvSource, @pytest.mark.parametrize, or a loop around it() in Mocha. One result per row.')
K.must('Screenshot on failure', 'Take it after the test failed and before quit: a JUnit AfterTestExecutionCallback, a pytest makereport hook plus fixture, or Mocha this.currentTest.state.')

T = K.topic(
    slug='test-frameworks', topic='test-frameworks',
    step=(5, 'Build a test suite', 'se-suite', 'Test frameworks, page objects, good practices and the errors you will meet.', 'Intermediate'),
    title='Test frameworks: JUnit 5, pytest and Mocha', short='Test frameworks', badge='5.1', minutes=55, added='2026-10-29',
    lead='Turn Selenium scripts into real tests: setup and teardown with a fresh browser for each test, assertions, data-driven tests, and a screenshot whenever a test fails.',
    desc='JUnit 5, pytest and Mocha with real runs, an animation of the test lifecycle, before each and after each, fixtures with yield, assertions, parameterized tests with CsvSource, parametrize and a loop, and a screenshot on failure through a JUnit extension, a pytest hook and a Mocha hook.',
    summary='Running Selenium inside JUnit 5, pytest and Mocha, with data-driven tests and screenshots on failure.',
    keywords=['junit', 'pytest', 'mocha', 'test framework', 'fixture', 'before each', 'after each', 'parameterized', 'data driven', 'screenshot on failure'],
    recap='<p>A test framework runs Selenium code as tests. Start a fresh browser before each test and quit it after, because teardown runs whether the test passed or failed. Use parameterized tests for many rows of data, and take a screenshot after a failure and before quit.</p>')
