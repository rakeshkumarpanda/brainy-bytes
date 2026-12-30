# Chapter 4.1: waiting strategies. Sources: selenium.dev documentation (Waiting Strategies with the dynamic.html
# example, Expected Conditions, Browser options timeouts), the WebDriverWait sources of Selenium 4.51 (Python polls
# every 0.5 s and ignores NoSuchElementException by default, Java polls every 500 ms, JavaScript driver.wait polls
# every 200 ms and waits forever when no timeout is given) and real runs against Chrome 153 on dynamic.html, where
# "Add a box!" and "Reveal a new input" act after 1 second.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

RACE = tri('race', 'The race: look for the box straight after the click', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.NoSuchElementException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class Race {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/dynamic.html");
        driver.findElement(By.id("adder")).click();  ## The page adds a red box, but only 1 second after the click.
        try {
            driver.findElement(By.id("box0"));  ## Our code asks at once. No wait is set, so the driver checks only once.
            System.out.println("found the box");
        } catch (NoSuchElementException e) {
            System.out.println("too early: no such element");  ## Selenium was faster than the page.
        }
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/dynamic.html")
driver.find_element(By.ID, "adder").click()  ## The page adds a red box, but only 1 second after the click.
try:
    driver.find_element(By.ID, "box0")  ## Our code asks at once. No wait is set, so the driver checks only once.
    print("found the box")
except NoSuchElementException:
    print("too early: no such element")  ## Selenium was faster than the page.
driver.quit()
''', js=r'''
const { Builder, Browser, By, error } = require('selenium-webdriver');

(async function race() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/dynamic.html');
  await driver.findElement(By.id('adder')).click();  ## The page adds a red box, but only 1 second after the click.
  try {
    await driver.findElement(By.id('box0'));  ## Our code asks at once. No wait is set, so the driver checks only once.
    console.log('found the box');
  } catch (e) {
    if (!(e instanceof error.NoSuchElementError)) throw e;
    console.log('too early: no such element');  ## Selenium was faster than the page.
  }
  await driver.quit();
})();
''', expect='too early')

IMPLICIT = tri('implicit', 'Implicit wait: every find keeps looking', java=r'''
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class Implicit {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.manage().timeouts().implicitlyWait(Duration.ofSeconds(2));  ## For the whole session: a find may keep looking for up to 2 seconds.
        driver.get("https://www.selenium.dev/selenium/web/dynamic.html");
        driver.findElement(By.id("adder")).click();
        long start = System.nanoTime();
        WebElement box = driver.findElement(By.id("box0"));  ## Not there yet, so the driver keeps checking until the box appears.
        double seconds = (System.nanoTime() - start) / 1e9;
        System.out.println("found " + box.getAttribute("class") + " after about " + Math.round(seconds) + " s");  ## Returns as soon as it is found, not after the full 2 seconds.
        driver.quit();
    }
}
''', py=r'''
import time

from selenium import webdriver
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.implicitly_wait(2)  ## For the whole session: a find may keep looking for up to 2 seconds.
driver.get("https://www.selenium.dev/selenium/web/dynamic.html")
driver.find_element(By.ID, "adder").click()
start = time.monotonic()
box = driver.find_element(By.ID, "box0")  ## Not there yet, so the driver keeps checking until the box appears.
seconds = time.monotonic() - start
print("found", box.get_attribute("class"), "after about", round(seconds), "s")  ## Returns as soon as it is found, not after the full 2 seconds.
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

(async function implicit() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.manage().setTimeouts({ implicit: 2000 });  ## For the whole session: a find may keep looking for up to 2 seconds.
  await driver.get('https://www.selenium.dev/selenium/web/dynamic.html');
  await driver.findElement(By.id('adder')).click();
  const start = Date.now();
  const box = await driver.findElement(By.id('box0'));  ## Not there yet, so the driver keeps checking until the box appears.
  const seconds = (Date.now() - start) / 1000;
  console.log('found ' + await box.getAttribute('class') + ' after about ' + Math.round(seconds) + ' s');  ## Returns as soon as it is found, not after the full 2 seconds.
  await driver.quit();
})();
''', expect='found redbox')

EXPLICIT = tri('explicit', 'Explicit wait: wait for exactly the condition you need', java=r'''
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.WebDriverWait;

public class Explicit {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/dynamic.html");
        WebElement revealed = driver.findElement(By.id("revealed"));  ## The input is in the page already, just hidden.
        driver.findElement(By.id("reveal")).click();  ## The page shows it 1 second later.
        WebDriverWait wait = new WebDriverWait(driver, Duration.ofSeconds(2));  ## Wait at most 2 seconds. Java checks every 500 ms.
        wait.until(d -> revealed.isDisplayed());  ## A lambda: keep calling it until it returns true.
        revealed.sendKeys("Displayed");  ## Safe now: the input is displayed, so it can take keys.
        System.out.println("typed: " + revealed.getDomProperty("value"));
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/dynamic.html")
revealed = driver.find_element(By.ID, "revealed")  ## The input is in the page already, just hidden.
driver.find_element(By.ID, "reveal").click()  ## The page shows it 1 second later.
wait = WebDriverWait(driver, timeout=2)  ## Wait at most 2 seconds. Python checks every 0.5 s.
wait.until(lambda d: revealed.is_displayed())  ## A lambda: keep calling it until it returns something true.
revealed.send_keys("Displayed")  ## Safe now: the input is displayed, so it can take keys.
print("typed:", revealed.get_property("value"))
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

(async function explicit() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/dynamic.html');
  const revealed = await driver.findElement(By.id('revealed'));  ## The input is in the page already, just hidden.
  await driver.findElement(By.id('reveal')).click();  ## The page shows it 1 second later.
  await driver.wait(() => revealed.isDisplayed(), 2000);  ## Keep calling the function until it is true, for at most 2000 ms. JavaScript checks every 200 ms.
  await revealed.sendKeys('Displayed');  ## Safe now: the input is displayed, so it can take keys.
  console.log('typed: ' + await revealed.getProperty('value'));
  await driver.quit();
})();
''', expect='typed: Displayed')

EC = tri('conditions', 'Ready made conditions, and what a timeout looks like', java=r'''
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.TimeoutException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

public class Conditions {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/dynamic.html");
        WebDriverWait wait = new WebDriverWait(driver, Duration.ofSeconds(2));
        driver.findElement(By.id("adder")).click();
        WebElement box = wait.until(ExpectedConditions.presenceOfElementLocated(By.id("box0")));  ## A ready made condition. It returns the element it waited for.
        System.out.println("present: " + box.getAttribute("id"));
        driver.findElement(By.id("reveal")).click();
        WebElement input = wait.until(ExpectedConditions.visibilityOfElementLocated(By.id("revealed")));  ## Present is not enough for typing. Wait until it is visible.
        System.out.println("visible: " + input.isDisplayed());
        try {
            new WebDriverWait(driver, Duration.ofSeconds(1)).withMessage("the second box never came")  ## Our own message makes the failure readable.
                .until(ExpectedConditions.presenceOfElementLocated(By.id("box1")));  ## Nobody clicked again, so box1 never appears.
        } catch (TimeoutException e) {
            System.out.println("TimeoutException: " + e.getMessage().split("\n")[0]);
        }
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC  ## The usual short name for the expected conditions module.
from selenium.webdriver.support.wait import WebDriverWait

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/dynamic.html")
wait = WebDriverWait(driver, 2)
driver.find_element(By.ID, "adder").click()
box = wait.until(EC.presence_of_element_located((By.ID, "box0")))  ## A ready made condition. Note the locator is one tuple. It returns the element.
print("present:", box.get_attribute("id"))
driver.find_element(By.ID, "reveal").click()
field = wait.until(EC.visibility_of_element_located((By.ID, "revealed")))  ## Present is not enough for typing. Wait until it is visible.
print("visible:", field.is_displayed())
try:
    WebDriverWait(driver, 1).until(EC.presence_of_element_located((By.ID, "box1")), "the second box never came")  ## Nobody clicked again, so box1 never appears. The second argument is our message.
except TimeoutException as e:
    print("TimeoutException:", e.msg)
driver.quit()
''', js=r'''
const { Builder, Browser, By, until, error } = require('selenium-webdriver');  ## until holds the ready made conditions in JavaScript.

(async function conditions() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/dynamic.html');
  await driver.findElement(By.id('adder')).click();
  const box = await driver.wait(until.elementLocated(By.id('box0')), 2000);  ## A ready made condition. It resolves to the element.
  console.log('present: ' + await box.getAttribute('id'));
  await driver.findElement(By.id('reveal')).click();
  const field = await driver.findElement(By.id('revealed'));
  await driver.wait(until.elementIsVisible(field), 2000);  ## Present is not enough for typing. Wait until it is visible.
  console.log('visible: ' + await field.isDisplayed());
  try {
    await driver.wait(until.elementLocated(By.id('box1')), 1000, 'the second box never came');  ## Nobody clicked again, so box1 never appears. The third argument is our message.
  } catch (e) {
    if (!(e instanceof error.TimeoutError)) throw e;
    console.log('TimeoutError: ' + e.message.split('\n')[0]);
  }
  await driver.quit();
})();
''', expect='the second box never came')

FLUENT = tri('fluent', 'A customised wait: poll faster and retry on an error', java=r'''
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.ElementNotInteractableException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.FluentWait;
import org.openqa.selenium.support.ui.Wait;

public class Fluent {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/dynamic.html");
        WebElement revealed = driver.findElement(By.id("revealed"));
        driver.findElement(By.id("reveal")).click();
        Wait<WebDriver> wait = new FluentWait<WebDriver>(driver)  ## FluentWait lets you set every part of the loop.
            .withTimeout(Duration.ofSeconds(2))  ## Give up after 2 seconds.
            .pollingEvery(Duration.ofMillis(300))  ## Check every 300 ms instead of 500.
            .ignoring(ElementNotInteractableException.class);  ## Treat this error as not yet and try again.
        wait.until(d -> {  ## The condition does the action itself and returns true when it worked.
            revealed.sendKeys("Displayed");
            return true;
        });
        System.out.println("typed: " + revealed.getDomProperty("value"));
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import ElementNotInteractableException
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/dynamic.html")
revealed = driver.find_element(By.ID, "revealed")
driver.find_element(By.ID, "reveal").click()
errors = [ElementNotInteractableException]  ## The errors that mean not yet, try again.
wait = WebDriverWait(driver, timeout=2, poll_frequency=0.3, ignored_exceptions=errors)  ## Give up after 2 s, check every 0.3 s.
wait.until(lambda d: revealed.send_keys("Displayed") or True)  ## Do the action inside the condition. send_keys returns None, so "or True" reports success.
print("typed:", revealed.get_property("value"))
driver.quit()
''', js=r'''
const { Builder, Browser, By, error } = require('selenium-webdriver');

(async function fluent() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/dynamic.html');
  const revealed = await driver.findElement(By.id('revealed'));
  await driver.findElement(By.id('reveal')).click();
  await driver.wait(async () => {  ## JavaScript has no ignore list, so the condition catches the error itself.
    try {
      await revealed.sendKeys('Displayed');
      return true;  ## Worked: the wait ends.
    } catch (e) {
      if (e instanceof error.ElementNotInteractableError) return false;  ## Not yet: the wait tries again.
      throw e;  ## Any other error is a real problem.
    }
  }, 2000, 'the input never became usable', 300);  ## Timeout 2000 ms, our message, and poll every 300 ms.
  console.log('typed: ' + await revealed.getProperty('value'));
  await driver.quit();
})();
''', expect='typed: Displayed')

MIX = solo('mixwait', 'Proof: mixing implicit and explicit waits stretches the timeout', 'py', r'''
import time

from selenium import webdriver
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/dynamic.html")
driver.implicitly_wait(2)  ## Implicit wait: each find may block for 2 seconds.
start = time.monotonic()
try:
    WebDriverWait(driver, 3).until(EC.presence_of_element_located((By.ID, "box9")))  ## Explicit wait of 3 seconds for an element that never comes.
except TimeoutException:
    print(f"gave up after {time.monotonic() - start:.1f} s, not 3 s")  ## Each check inside the explicit wait blocked 2 seconds on the implicit wait.
driver.quit()
''', expect='gave up after', why='Python only, because the timing rule is the same in every binding. The documentation warns that 10 s implicit plus 15 s explicit can time out after 20 s. Here smaller numbers make the run short.')

K.lesson('race', 'The race between your code and the page', f'''
<h3>The hand that reaches for the toast too early</h3>
<p>You are standing in the kitchen in the morning. You push the slice of bread into the toaster, press the lever down, and in the same second your hand reaches for the plate, where the toast ought to be by now. There is nothing on it. Of course there isn&rsquo;t. The toaster has understood what you want and has set to work, but it needs its two minutes. Nothing is broken. You were just quicker than the toaster.</p>
<p>Nobody does this in a kitchen. A program does it all the time. It clicks on &ldquo;Search&rdquo;, and not one thousandth of a second passes before it asks for the first result. The page has received the click. It has sent off its question to the server and is waiting itself. And your program reports that there are no results.</p>
<p>Such a situation is called a race. Two are running side by side, your code and the page, and nobody has arranged who arrives first. If the page is quicker, the test is green. If your code is quicker, it is red. Most annoying of all is that it changes. In the morning it is green, at noon it is red, in the evening on your colleague&rsquo;s computer it is green again, and nobody has altered a letter. For tests like this there is a word, flaky, and it is worth looking at how it comes about, because hardly anything costs a team more trust in its tests.</p>
{RACE}
<p>The practice page has a button &ldquo;Add a box!&rdquo;. When you click on it, it adds a red box, but only one second later. Look at the two lines in the middle. In the first the button is clicked. In the second the box with the name <code>box0</code> is looked for, straight away. The answer comes just as fast: <code>no such element</code>. In the output it says &ldquo;too early&rdquo;, and that is the whole truth. The box would have come. Nobody waited for it.</p>
<h3>But Selenium waits when loading</h3>
<p>That is right, and it is the reason why many people do not reckon with the race. When you open a page with <code>get</code>, the command only comes back when the page has been loaded. You got to know this in chapter 2.1. But it only applies to loading. What is on the page afterwards, a script puts there: the search results, the message &ldquo;saved&rdquo;, the window that slides in from the right, the little wheel that turns and disappears. For all that the page is long since &ldquo;finished&rdquo;, and Selenium has no reason to wait. The toaster has been delivered and plugged in. That says nothing about the bread.</p>
<h3>Count to a hundred and eighty</h3>
<p>The first idea that everybody has: then I just wait. Two seconds of sleep, and the box is there. This is like a person who after pressing the lever closes their eyes and counts to a hundred and eighty. Sometimes the toast has long been lying there getting cold. Sometimes the slice was frozen and is still pale when they open their eyes again.</p>
<p>Calculate it once for a test programme. You have 200 tests, and in each there are five such places with three seconds of sleep. That is 200 times 5 times 3 seconds, 3,000 in all, so 50 minutes in which nobody does anything. And on a day when the server needs four seconds, all of them are red nevertheless. A fixed sleep is too long on every good day and too short on every bad one.</p>
{viz('se-waits')}
<p>In the animation you see the four ways on one clock. Under &ldquo;Strategy&rdquo; you choose who is waiting how, and with &ldquo;Element appears after (s)&rdquo; you determine how slow the page is. Begin with &ldquo;No wait&rdquo; and press Play. It fails at zero seconds. Then take &ldquo;Fixed sleep&rdquo;, three seconds, and let the box appear after one. It works, and underneath it says how much time was wasted. Now let it appear only after four seconds. The whole sleep was in vain. After that choose &ldquo;Explicit wait&rdquo; and look at the many small points on the line. Each of them is one glance at the toaster. Tick &ldquo;The element never appears&rdquo; too, because an honest wait also has to be able to give up.</p>
''', kw=['race condition', 'flaky test', 'synchronisation', 'sleep', 'dynamic content', 'single page application', 'dynamic.html'])

K.lesson('implicit', 'Implicit waits', f'''
<h3>The house rule that applies to every cupboard</h3>
<p>Imagine a house in which a rule has been hung up by the front door: &ldquo;Whoever is looking for something and does not find it at once shall look again and again for up to two minutes before they say that it isn&rsquo;t there.&rdquo; From now on nobody has to think about it. Whether it is the scissors, the salt or the car key, everybody goes on looking until the thing turns up. If it is there straight away, they take it and no time has been lost.</p>
<p>Selenium knows such a house rule. It is called the implicit wait. &ldquo;Implicit&rdquo; means that you do not say it each time. You say it once, at the beginning, and it applies to every search in this session. If nobody sets it, it stands at zero, and that means: one glance, and if it isn&rsquo;t there, it isn&rsquo;t there. That is exactly what happened in the last program.</p>
{IMPLICIT}
<p>It is the same page and the same click. Only one line has been added, the one with the 2 seconds. This time the search finds the box, and in the output it says after about how many seconds: one. Not two. The rule gives an upper limit and not a duration. As soon as the thing turns up, the search is over.</p>
<p>So a large number does no harm as long as everything is found. It costs only when something is missing, because then the search uses up its full time before it gives up.</p>
<h3>Where the house rule reaches its limits</h3>
<p>That sounds as though this were the answer to everything. For a small script it often is. But think the rule through in the house. &ldquo;Is the salt there&rdquo; and &ldquo;has the soup been cooked&rdquo; are two different questions. The rule only ever answers the first.</p>
{table(['Strength', 'Weakness'], [
    ['One line covers every find in the session', 'It only waits for presence. A present element can still be hidden, covered or disabled'],
    ['Finds return as soon as the element appears', 'Every check that something is absent now takes the full wait'],
    ['Easy to show in a first script', 'It cannot wait for text, a title, a count or anything that is not a find']])}
<p>Read the right-hand column slowly. An element can be there and yet hidden, like a curtain that is hanging but has been drawn. The search finds it immediately, is content, and the next command fails because nobody can type into something invisible.</p>
<p>The second line on the right hits those who want to check that something is not there. &ldquo;After deleting, the entry should have vanished.&rdquo; You look for it, and now the house rule applies: up to two minutes of looking for something that you hope not to find. The better everything works, the longer the test takes. If you have fifty such checks, you will spend the morning proving that nothing is there.</p>
<p>And the third: a house rule knows nothing about texts, about numbers and about titles. &ldquo;Until it says &rsquo;paid&rsquo; there&rdquo; it cannot do. For this you need somebody who knows what they are waiting for.</p>
<h3>Try it out</h3>
<p>In the box below you will find the red box again. Run the script once as it is, and read the error. Then take away the comment sign in front of the line with the implicit wait and let it run again. In the log there is a clock next to each line. There you can see that not the whole time was needed.</p>
<div class="sp" data-sp="waits"></div>
<p>In the script there is also a second line with a comment sign, the explicit wait. Leave it for the moment. In the next lesson you will know what it does, and then come back and swap the two.</p>
''', kw=['implicit wait', 'implicitly wait', 'session timeout', 'presence', 'global setting'])

K.lesson('explicit', 'Explicit waits and expected conditions', f'''
<h3>You fetch a friend from the station</h3>
<p>Your friend is coming on the 17:42. You are standing in the station hall. What exactly are you waiting for now. &ldquo;The train&rdquo; is a surprisingly inaccurate answer. First the train appears on the display board. It exists, but you see nothing of it. Then it rolls in and stands at the platform. Now you can see it, but the doors are still closed. Then they open, and one could get in or out. Finally there is a person with a red rucksack in the doorway, and only that is what you have come for.</p>
<p>Whoever goes home when the train is on the board has come for nothing. Whoever waits until the train has left again misses their friend. You have to know which of these moments is yours.</p>
<p>In exactly this way an explicit wait works. &ldquo;Explicit&rdquo; means that you say it out loud, at this one place and for this one thing. You name the moment and you name the longest time that you are prepared to stand there.</p>
{steps('One explicit wait, step by step', [
    'Create the wait with a timeout, for example 2 seconds.',
    'Call until with a condition: a lambda, a function, or a ready made expected condition.',
    'The wait calls the condition. If the result is true, or an element, it returns it to you.',
    'If the result is false, or an ignored error was raised, it looks at the clock. Past the timeout, it raises a timeout error with your message.',
    'Otherwise it sleeps for the polling interval and tries again.'])}
<p>Read the five steps as if somebody in the station hall were doing them. They look at their watch and decide: fifteen minutes at most. They look at the platform. If the friend is there, off they go. If not, they look at the clock. Is the time up, they ring the friend and say what they have been waiting for in vain. Otherwise they wait a moment and look again. It is a loop, and it is so simple that you could write it yourself. The only good thing about the ready-made one is that nobody forgets the clock in it.</p>
{EXPLICIT}
<p>Now it is about the second button on the practice page. It uncovers a field that has been in the page from the start, only invisible. That is why the first search finds it at once, even before the click. The train is on the board. Then comes the click, and after it the wait with its condition: until the field is displayed. In the Java version it says <code>d -&gt; revealed.isDisplayed()</code>. Read it as &ldquo;ask this question again and again&rdquo;. Only when the answer is yes does the program type. In the output there is what the field contains afterwards: &ldquo;Displayed&rdquo;.</p>
{table(['Default', 'Java WebDriverWait', 'Python WebDriverWait', 'JavaScript driver.wait'], [
    ['Polling interval', '500 ms', '0.5 s', '200 ms'],
    ['Errors ignored while looping', 'NotFoundException (such as no such element)', 'NoSuchElementException', 'none, catch them yourself'],
    ['Timeout', 'you must give one', 'you must give one', '0, which means wait forever. Always pass one'],
    ['Error at the end', 'TimeoutException', 'TimeoutException', 'TimeoutError']])}
<p>Here are the habits of the three languages. Java and Python look every half second, JavaScript five times a second. For the last line but one you should take a red pen if you write JavaScript: if you name no time there, it waits forever. A test that waits forever is worse than a red one, because it holds up all the others, and nobody learns what it is waiting for.</p>
<p>In the second line you can see a kindness. While the wait is running, &ldquo;no such element&rdquo; is not an error but a &ldquo;not yet&rdquo;. In Java and Python this is built in. In JavaScript you have to catch it yourself or take one of the ready-made conditions.</p>
<h3>The moments that everybody needs</h3>
<p>Nobody has to invent the usual moments themselves. There is a collection of ready-made conditions, and it follows our station quite closely: is it there, can it be seen, can it be clicked on. In Java the collection is called <code>ExpectedConditions</code>, in Python <code>expected_conditions</code> with the short name <code>EC</code>, and in JavaScript <code>until</code>.</p>
{EC}
<p>Three things happen one after another. First it waits until the box exists, and as a present the condition gives back the box itself, so you do not have to look for it a second time. Then it waits until the hidden field can be seen. And in the third it waits for a second box that nobody has ordered. After one second it gives up.</p>
<p>Look at the message: &ldquo;the second box never came&rdquo;. This sentence was written by a person, in the line before. Without it there would only be a dry note that something took too long. Get used to writing it in. In three months&rsquo; time, at half past eight in the morning, somebody will read this line and know immediately where to look, and it is quite probable that it will be you.</p>
{table(['Wait for', 'Java', 'Python', 'JavaScript'], [
    ['Element exists', '<code>presenceOfElementLocated</code>', '<code>presence_of_element_located</code>', '<code>until.elementLocated</code>'],
    ['Element visible', '<code>visibilityOfElementLocated</code>', '<code>visibility_of_element_located</code>', '<code>until.elementIsVisible</code>'],
    ['Element clickable', '<code>elementToBeClickable</code>', '<code>element_to_be_clickable</code>', '<code>until.elementIsEnabled</code> plus visible'],
    ['Text present', '<code>textToBePresentInElement</code>', '<code>text_to_be_present_in_element</code>', '<code>until.elementTextContains</code>'],
    ['Title contains', '<code>titleContains</code>', '<code>title_contains</code>', '<code>until.titleContains</code>'],
    ['Element gone stale', '<code>stalenessOf</code>', '<code>staleness_of</code>', '<code>until.stalenessOf</code>']])}
<p>Take the row that describes your next step. If you want to read, visible is enough. If you want to click, take clickable. If you want to know whether something has been saved, wait for the text. And the last row is for a case that looks strange at first: you wait until something old has disappeared. After &ldquo;next page&rdquo; the old list is still there for a moment. Whoever reads straight away reads the previous page and notices nothing. Wait until the old one has gone, and then read the new one.</p>
<h3>Try it out</h3>
<p>The next box is about the field that is there but cannot be seen. Run it as it is. The search succeeds and the typing fails. Then uncomment the line with the wait and compare the two logs.</p>
<div class="sp" data-sp="reveal"></div>
''', kw=['explicit wait', 'WebDriverWait', 'expected conditions', 'until', 'polling interval', 'timeout exception', 'visibility', 'presence', 'clickable', 'driver.wait'])

K.lesson('custom', 'Customising waits, and never mixing them', f'''
<h3>How often you look and what you put up with</h3>
<p>Whoever is boiling milk looks at the pot every few seconds. Whoever is waiting for dough to rise looks once every half hour. And whoever is trying to start an old moped in winter does not even look but tries it: kick, nothing, kick, nothing, kick, it runs. The first refusals are not a disaster. They belong to it.</p>
<p>You can set all of this for a wait as well: how long in all, how often to look, which errors count as &ldquo;not yet&rdquo;, and what is to be said at the end.</p>
{FLUENT}
<p>Here the condition is not a question but an attempt. The program simply types. As long as the field is hidden, this fails with &ldquo;not interactable&rdquo;, and this error has been put on the list of things to put up with. After 300 thousandths of a second comes the next kick. At some point the field is there, the typing succeeds, the function says yes and the wait is over. In Java this variant is called <code>FluentWait</code>.</p>
<p>Use this with care. It fits when an attempt that fails leaves nothing behind. Typing into a hidden field leaves nothing behind. Clicking on &ldquo;Order&rdquo; is a different matter, because if the click arrives but something afterwards fails, the second attempt orders a second time. And put only the one error on the list that you expect. Whoever puts up with everything no longer waits. They look away.</p>
<h3>Two patient people in a row</h3>
<p>At the chemist&rsquo;s, the assistant says to you: &ldquo;I&rsquo;ll wait fifteen minutes at most, then I&rsquo;ll give up and tell you.&rdquo; She sends the apprentice into the storeroom to look. But for the apprentice there is the house rule: if you don&rsquo;t find something, go on looking for up to ten minutes. So he goes, looks for ten minutes and comes back shaking his head. The assistant looks at the clock. Ten minutes, so there is still time. She sends him off again. Another ten minutes. When he comes back, more than twenty minutes have passed, and the assistant had promised fifteen. She has not lied. She can only look at the clock when the apprentice is standing in front of her.</p>
<p>This is what happens if you switch on both kinds of waiting at once. The documentation warns against it with exactly these numbers, 10 seconds implicit and 15 explicit, and names 20 as a possible result.</p>
{MIX}
<p>Three seconds were ordered. The run gave up after more than four, because the first look took two seconds, then came the short pause of half a second, and the second look was allowed to last two seconds again. Only then did somebody look at the clock. If you want to see it with the large numbers, go back up to the animation, choose &ldquo;Implicit and explicit mixed&rdquo; and tick &ldquo;The element never appears&rdquo;.</p>
{scene('the suite that took an hour longer', '<p>A team set a 10 second implicit wait "to be safe", and their page objects also used 15 second explicit waits. Most tests passed, so nobody noticed. On a day when the login service was down, every one of 300 tests waited about 20 seconds per failed check instead of 15. The run that normally took 20 minutes ran past the CI limit. Removing the implicit wait made failures fast again.</p>')}
<p>What makes this story so instructive is that for weeks there was nothing to see. As long as everything is found, neither of the two costs anything. Only on the bad day, when much is missing and everybody is in a hurry, do the times add up. So decide on one kind for the entire project. For most the answer is: implicit stays at zero, and at the places that need it there is an explicit wait.</p>
{ladder(
    '<p>Do not guess with sleep. Tell Selenium what you are waiting for and let it check again and again until it happens.</p>',
    '<p>An implicit wait makes every find patient. An explicit wait loops over a condition you choose, with a timeout and a polling interval. Use one or the other, not both.</p>',
    '<p>Explicit waits run in the client and send a command per poll. Implicit waits run in the driver inside one Find Element command. Combining them nests one loop inside the other, so the worst case is roughly the explicit timeout plus one whole implicit wait.</p>',
    '<p>Polling trades speed of reaction against commands sent. WebDriver BiDi lets a client subscribe to DOM mutations and network events instead, so future waits can react to the page instead of asking it repeatedly.</p>')}
<h3>A second example: the cheese orders in Asiago</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Giulia makes cheese in Asiago in the Veneto and has a small order page for restaurants. You choose a cheese and a quantity, and the page works out the price with the current weight of the wheels. Her nephew Tommaso has written eleven tests for it, and for a while they all start with the same trick: after every click there are three seconds of sleep.</p>
<p>In autumn there are forty tests, and the run takes more than a quarter of an hour. In addition, on Mondays two or three are always red. On Mondays Giulia enters the new weights, and then the server has more to do. Tommaso raises the sleep to five seconds. The Mondays get better, and the run now takes nearly half an hour. Giulia, who wants to wait for the green light before she sends out the price list, drinks a second coffee and then a third.</p>
<p>One evening they sit down together, and she asks at each place: &ldquo;What are you actually waiting for there?&rdquo; The question is harder than it looks. At the price he first says &ldquo;for the page&rdquo;. But the page has been there for a long time. &ldquo;For the price,&rdquo; he says then. &ldquo;And what does it say there beforehand?&rdquo; Beforehand there is a dash. So he writes a wait until the text contains a euro sign. At the quantity it is the button, which is grey while the calculation is running. So he waits until it can be clicked. After &ldquo;Send&rdquo; he waits for the order number.</p>
<p>There remains one place that puzzles them. When the kind of cheese is changed, the old price stays for half a second. It has a euro sign, so the wait is satisfied at once, and the test reads the price of the wrong cheese. Here he first notes the old price and waits until something different is there.</p>
<p>The run now takes four minutes. On Monday the tests are a little slower than on Tuesday and still green. And when the calculation really does break down in January, the report does not say &ldquo;element not found&rdquo; but &ldquo;no price for Asiago stagionato after 10 seconds&rdquo;. Giulia reads this sentence herself, without asking anybody, and rings the restaurants.</p>
<h3>A wrong belief: a longer wait makes a test more stable</h3>
<p>If a test is red now and then, someone nearly always suggests doubling the time. Sometimes this helps, and then the reason is that something really does take that long. But very often it is not a question of duration. The test is waiting for the wrong thing. If you wait for the element to exist although you need it visible, then thirty seconds help just as little as three, because this condition is met straight away. Before you change the number, read the condition aloud and ask yourself whether it describes the moment in which a person would reach for the mouse.</p>
<p>There is also a signal in it if a wait has to become longer and longer. Then it is perhaps not the test that is getting worse but the page that is getting slower. Your customers are standing at this toaster too.</p>
<h3>What you should take with you</h3>
<p>Your code and the page run at the same time, and nobody has arranged who arrives first. A fixed sleep is too long on good days and too short on bad ones. The implicit wait is a house rule for every search, and all it can ask is whether something is there. The explicit wait stands at one place and knows exactly what it is waiting for: there, visible, clickable, or with a particular text. Give it an upper limit and a sentence that a tired person will understand. And never switch both on, because then the one waits for the other.</p>
<p>Something for today: open a page that you use often, and click on something that takes a moment. Watch what changes, and in what order. Then write down in one sentence what you would have to wait for so that the next click makes sense. If you wrote &ldquo;until it has loaded&rdquo;, look again more closely.</p>
''', kw=['FluentWait', 'polling', 'ignored exceptions', 'custom wait', 'mixing waits', 'implicit and explicit', 'unpredictable wait times', 'timeout message'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What is the default implicit wait?', ['0', '0.5 s', '10 s', '30 s'], 0,
       'It does not wait unless you ask.', 'The default implicit wait is 0, so a missing element fails at once.')
K.quiz('e', 'Why is time.sleep(5) a poor way to wait?', ['It is not allowed', 'Too short fails, too long wastes time on every run', 'It stops the browser', 'It clears the page'], 1,
       'The code cannot know the right length.', 'A fixed sleep is either too short and flaky, or too long and slow.')
K.quiz('e', 'What does an explicit wait return when its condition gives an element?', ['True', 'The element', 'Nothing', 'The driver'], 1,
       'Used with presence or visibility.', 'until returns the truthy result of the condition, such as the element it found.')
K.quiz('m', 'An implicit wait is 10 s and the element appears after 2 s. How long does find element take?', ['10 s', 'About 2 s', '0 s', '12 s'], 1,
       'It returns as soon as it finds.', 'The driver returns the element as soon as it is located.')
K.quiz('m', 'Which default polling interval does Python WebDriverWait use?', ['100 ms', '200 ms', '0.5 s', '1 s'], 2,
       'Look at the table.', 'POLL_FREQUENCY is 0.5 s in the Python binding. Java uses 500 ms and JavaScript 200 ms.')
K.quiz('m', 'An element is present but hidden. Which condition should you wait for before typing?', ['presence', 'visibility', 'staleness', 'title contains'], 1,
       'An element must be present and displayed.', 'Typing needs a displayed element. Wait for visibility.')
K.quiz('m', 'What does JavaScript driver.wait do when you pass no timeout?', ['Waits 30 s', 'Waits forever', 'Fails at once', 'Waits 2 s'], 1,
       'The default is 0.', 'A timeout of 0 means wait indefinitely in the JavaScript binding.')
K.quiz('h', 'According to the documentation, what can happen with an implicit wait of 10 s and an explicit wait of 15 s?', ['Timeout after 10 s', 'Timeout after 15 s exactly', 'Timeout after about 20 s', 'No timeout'], 2,
       'The waits nest.', 'Mixing them can cause a timeout to occur after 20 seconds.')
K.quiz('h', 'Which error does Python WebDriverWait ignore by default while looping?', ['TimeoutException', 'NoSuchElementException', 'StaleElementReferenceException', 'None'], 1,
       'The one that means not there yet.', 'IGNORED_EXCEPTIONS defaults to NoSuchElementException.')
K.quiz('x', 'Why is the mixed wait longer than the explicit timeout?', ['Selenium adds a bonus', 'Each check calls find element, which blocks for the implicit wait when the element is missing', 'The browser slows down', 'Polling is disabled'], 1,
       'Look inside one check.', 'The explicit loop only checks the clock between checks, and each check can block for the whole implicit wait.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'An explicit wait polls every 0.5 s starting at 0 s. The element appears at 1.2 s. At which check time does the wait return?', '1.5', 'The first check at or after 1.2 s.',
       ['Checks happen at 0, 0.5, 1.0, 1.5 s.', 'At 1.0 s the element is not there yet.', eq('It returns at the 1.5 s check')], check=1.5, unit='s')
K.calc('e', 'A suite has 200 tests, each with one sleep(3). The pages are ready after 1 s on average. How many minutes are wasted per run?', '6.67', 'Wasted seconds per test, then total.',
       ['Each sleep wastes 3 − 1 = 2 s.', '200 × 2 = 400 s.', eq('400 ÷ 60 ≈ 6.67 minutes')], check=6.67, tol=0.01)
K.calc('m', 'With polling every 0.2 s (JavaScript default), the element appears at 1.25 s. When does the wait return?', '1.4', 'Next multiple of 0.2 after 1.25.',
       ['Checks: 1.0, 1.2, 1.4 s.', 'At 1.2 s it is not there yet.', eq('The 1.4 s check succeeds')], check=1.4, unit='s')
K.calc('m', 'An implicit wait of 5 s is set. A test checks that an error banner is absent using find elements, 4 times. How many seconds does that add?', '20', 'Absence takes the full wait.',
       ['An absent element makes find elements wait the full implicit time.', 'Each check costs 5 s.', eq('4 × 5 = 20 s')], check=20, unit='s')
K.calc('h', 'Implicit 2 s, explicit 3 s, poll 0.5 s, element never comes. The Python loop checks, gives up if the time is past the timeout, otherwise sleeps and checks again. When does it give up?', '4.5', 'Each check blocks 2 s.',
       ['Check 1 runs 0 to 2 s and fails. 2 s is not past 3 s, so it sleeps to 2.5 s.', 'Check 2 runs 2.5 to 4.5 s and fails. 4.5 s is past 3 s.', eq('It gives up at about 4.5 s instead of 3 s. The real run on this page took 4.6 s')], check=4.5, unit='s')
K.calc('x', 'The documentation numbers: implicit 10 s, explicit 15 s, poll 0.5 s, element never comes. When does the loop give up?', '20.5', 'Same method.',
       ['Check 1: 0 to 10 s. 10 s is not past 15 s, so sleep to 10.5 s.', 'Check 2: 10.5 to 20.5 s. 20.5 s is past 15 s.', eq('About 20.5 s, matching the documentation warning of a timeout after 20 seconds')], check=20.5, unit='s')

# ---------------------------------------------------------------- assignments
K.assign('pollret', 'm', 'When does an explicit wait return?',
         '<p>Write <code>returns_at(appear, timeout, poll)</code>. Checks happen at 0, poll, 2 × poll and so on. Return the time of the first check at or after <code>appear</code>, rounded to 2 decimals. If that check would be later than <code>timeout</code>, return the string <code>"timeout"</code>.</p>',
         '''
def returns_at(appear, timeout, poll):
    # your code here
    pass
''', [('returns_at(1.2, 2, 0.5)', 1.5), ('returns_at(0, 2, 0.5)', 0), ('returns_at(1.25, 2, 0.2)', 1.4), ('returns_at(3, 2, 0.5)', 'timeout')],
         '''
def returns_at(appear, timeout, poll):
    t = 0
    while round(t, 6) < appear:
        t += poll
    t = round(t, 2)
    return t if t <= timeout else "timeout"
''', 'Step a time variable by poll until it reaches appear.', '<p>Rounding protects against floating point steps such as 0.2 + 0.2 + 0.2 giving 0.6000000000000001.</p>')
K.assign('mixed', 'h', 'How long does a mixed wait really take?',
         '<p>Write <code>gives_up(implicit, timeout, poll)</code> for an element that never appears, following the Python loop. Start at t = 0. Each check takes <code>implicit</code> seconds and fails. If t is then past <code>timeout</code>, return t rounded to 2 decimals. Otherwise sleep <code>poll</code> seconds and check again.</p>',
         '''
def gives_up(implicit, timeout, poll):
    # your code here
    pass
''', [('gives_up(2, 3, 0.5)', 4.5), ('gives_up(10, 15, 0.5)', 20.5), ('gives_up(0, 2, 0.5)', 2.5)],
         '''
def gives_up(implicit, timeout, poll):
    t = 0
    while True:
        t += implicit
        if t > timeout:
            return round(t, 2)
        t += poll
''', 'Add the implicit time, compare, then add the poll.', '<p>With no implicit wait the loop ends one poll after the timeout at most. With one, the last check can start just before the timeout and still block for a whole implicit wait.</p>')

K.must('The race', 'Content added or shown by JavaScript after load is not covered by navigation waits. Finding it too early fails. Do not use fixed sleeps.')
K.must('Implicit wait', 'A session setting, default 0. Every find keeps looking up to that long and returns as soon as the element appears. It only waits for presence.')
K.must('Explicit wait', 'A loop with a condition, timeout and polling interval. Defaults: Java 500 ms, Python 0.5 s, JavaScript 200 ms. JavaScript waits forever without a timeout.')
K.must('Expected conditions', 'presence, visibility, clickable, text present, title contains, staleness. Wait for visibility before typing.')
K.must('Never mix', 'Implicit plus explicit makes waits unpredictable: 10 s with 15 s can time out after about 20 s. Keep implicit at 0 and use explicit waits.')

T = K.topic(
    slug='waits', topic='waits',
    step=(4, 'Synchronise and control', 'se-control', 'Waits, windows, tabs, frames and alerts, the Actions API, JavaScript, cookies and print.', 'Intermediate'),
    title='Waiting strategies: implicit, explicit and fluent', short='Waits', badge='4.1', minutes=55, added='2026-10-29',
    lead='Beat the race between your code and the page. See why sleeps fail, how implicit and explicit waits work, which conditions to wait for, and prove with a real run why the two must never be mixed.',
    desc='The race condition behind flaky tests on dynamic.html, a timeline animation of five strategies, implicit waits, explicit waits with lambdas and expected conditions, polling and ignored errors per language, custom messages, FluentWait, and a real run showing how mixing implicit and explicit waits stretches the timeout.',
    summary='Why tests race the page, implicit and explicit waits, expected conditions, custom waits and why not to mix them.',
    keywords=['waits', 'implicit wait', 'explicit wait', 'webdriverwait', 'expected conditions', 'fluentwait', 'flaky tests', 'synchronization'],
    recap='<p>Pages change after load, so tests must wait. Sleeps are too short or too long. An implicit wait makes every find patient but only for presence. An explicit wait loops over the exact condition you need, with a timeout and polling interval. Never mix the two.</p>')
