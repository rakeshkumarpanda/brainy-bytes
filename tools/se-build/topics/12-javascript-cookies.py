# Chapter 4.4: executing JavaScript and working with cookies. Sources: selenium.dev documentation (Execute script in
# Browser interactions, Working with cookies, Timeouts script), the W3C WebDriver specification (Execute Script,
# Execute Async Script, cookie commands and the invalid cookie domain error) and real runs on the Selenium test pages
# javascriptPage.html and blank.html.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()


JSRUN = tri('jsrun', 'Run JavaScript, pass an element in, and see what type comes back', java=r'''
import java.util.List;
import org.openqa.selenium.By;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class RunScript {
    static String type(Object o) { return o == null ? "null" : o.getClass().getSimpleName(); }  ## The Java class of whatever came back.

    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        JavascriptExecutor js = (JavascriptExecutor) driver;  ## Every driver class implements JavascriptExecutor, so this cast is safe.
        driver.get("https://www.selenium.dev/selenium/web/javascriptPage.html");
        for (String script : List.of("return 42", "return 4.5", "return 'hi'", "return [1, 'a']", "return {a: 1}", "return undefined", "return document.getElementById('dynamo')", "1 + 1")) {
            System.out.println(script + " -> " + type(js.executeScript(script)));  ## Run the script as the body of a function and convert the result.
        }
        WebElement dinner = driver.findElement(By.id("dynamo"));
        System.out.println("arguments: " + js.executeScript("return arguments[0].innerText + ' / ' + arguments[1]", dinner, 7));  ## Extra arguments arrive in the script as arguments[0], arguments[1] and so on.
        js.executeScript("arguments[0].click();", driver.findElement(By.id("updatediv")));  ## A click done by JavaScript. It skips the checks a real click makes.
        System.out.println("after js click: " + dinner.getText());
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/javascriptPage.html")
for script in ["return 42", "return 4.5", "return 'hi'", "return [1, 'a']", "return {a: 1}", "return undefined", "return document.getElementById('dynamo')", "1 + 1"]:
    print(script, "->", type(driver.execute_script(script)).__name__)  ## Run the script as the body of a function and convert the result.
dinner = driver.find_element(By.ID, "dynamo")
print("arguments:", driver.execute_script("return arguments[0].innerText + ' / ' + arguments[1]", dinner, 7))  ## Extra arguments arrive in the script as arguments[0], arguments[1] and so on.
driver.execute_script("arguments[0].click();", driver.find_element(By.ID, "updatediv"))  ## A click done by JavaScript. It skips the checks a real click makes.
print("after js click:", dinner.text)
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

const type = v => v === null ? 'null' : Array.isArray(v) ? 'Array' : typeof v === 'object' ? v.constructor.name : typeof v;  ## A readable name for whatever came back.
(async function runScript() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/javascriptPage.html');
  for (const script of ["return 42", "return 4.5", "return 'hi'", "return [1, 'a']", "return {a: 1}", "return undefined", "return document.getElementById('dynamo')", "1 + 1"]) {
    console.log(script + ' -> ' + type(await driver.executeScript(script)));  ## Run the script as the body of a function and convert the result.
  }
  const dinner = await driver.findElement(By.id('dynamo'));
  console.log('arguments: ' + await driver.executeScript("return arguments[0].innerText + ' / ' + arguments[1]", dinner, 7));  ## Extra arguments arrive in the script as arguments[0], arguments[1] and so on.
  await driver.executeScript('arguments[0].click();', await driver.findElement(By.id('updatediv')));  ## A click done by JavaScript. It skips the checks a real click makes.
  console.log('after js click: ' + await dinner.getText());
  await driver.quit();
})();
''', expect='after js click: Fish and chips!')

JSASYNC = tri('jsasync', 'Asynchronous scripts, promises, the script timeout and a JavaScript error', java=r'''
import java.time.Duration;
import org.openqa.selenium.JavascriptException;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.ScriptTimeoutException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class AsyncScript {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        JavascriptExecutor js = (JavascriptExecutor) driver;
        driver.get("https://www.selenium.dev/selenium/web/blank.html");
        Object waited = js.executeAsyncScript("const done = arguments[arguments.length - 1]; setTimeout(() => done('waited'), 300);");  ## Selenium adds a callback as the last argument. The command returns when the script calls it.
        System.out.println("async: " + waited);
        System.out.println("promise: " + js.executeScript("return new Promise(r => setTimeout(() => r('from promise'), 200));"));  ## A returned promise is awaited by the browser before it answers.
        driver.manage().timeouts().scriptTimeout(Duration.ofMillis(200));  ## How long a script may run. The default is 30 seconds.
        try {
            js.executeAsyncScript("const done = arguments[arguments.length - 1]; setTimeout(() => done('late'), 500);");
        } catch (ScriptTimeoutException e) {
            System.out.println("too slow: " + e.getMessage().split("\n")[0]);  ## The callback came after 500 ms, the limit was 200 ms.
        }
        try {
            js.executeScript("return nosuch.thing;");
        } catch (JavascriptException e) {
            System.out.println("broken script: " + e.getMessage().split("\n")[0]);  ## A JavaScript error in the page becomes javascript error.
        }
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import JavascriptException, TimeoutException

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/blank.html")
waited = driver.execute_async_script("const done = arguments[arguments.length - 1]; setTimeout(() => done('waited'), 300);")  ## Selenium adds a callback as the last argument. The command returns when the script calls it.
print("async:", waited)
print("promise:", driver.execute_script("return new Promise(r => setTimeout(() => r('from promise'), 200));"))  ## A returned promise is awaited by the browser before it answers.
driver.set_script_timeout(0.2)  ## How long a script may run, in seconds. The default is 30.
try:
    driver.execute_async_script("const done = arguments[arguments.length - 1]; setTimeout(() => done('late'), 500);")
except TimeoutException as e:
    print("too slow:", e.msg.split("\n")[0])  ## The callback came after 500 ms, the limit was 200 ms.
try:
    driver.execute_script("return nosuch.thing;")
except JavascriptException as e:
    print("broken script:", e.msg.split("\n")[0])  ## A JavaScript error in the page becomes javascript error.
driver.quit()
''', js=r'''
const { Builder, Browser, error } = require('selenium-webdriver');

(async function asyncScript() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/blank.html');
  const waited = await driver.executeAsyncScript("const done = arguments[arguments.length - 1]; setTimeout(() => done('waited'), 300);");  ## Selenium adds a callback as the last argument. The command returns when the script calls it.
  console.log('async: ' + waited);
  console.log('promise: ' + await driver.executeScript("return new Promise(r => setTimeout(() => r('from promise'), 200));"));  ## A returned promise is awaited by the browser before it answers.
  await driver.manage().setTimeouts({ script: 200 });  ## How long a script may run, in ms. The default is 30000.
  try {
    await driver.executeAsyncScript("const done = arguments[arguments.length - 1]; setTimeout(() => done('late'), 500);");
  } catch (e) {
    if (!(e instanceof error.ScriptTimeoutError)) throw e;
    console.log('too slow: ' + e.message.split('\n')[0]);  ## The callback came after 500 ms, the limit was 200 ms.
  }
  try {
    await driver.executeScript('return nosuch.thing;');
  } catch (e) {
    if (!(e instanceof error.JavascriptError)) throw e;
    console.log('broken script: ' + e.message.split('\n')[0]);  ## A JavaScript error in the page becomes javascript error.
  }
  await driver.quit();
})();
''', expect='promise: from promise')

COOKIES = tri('cookies', 'Add, read, protect and delete cookies', java=r'''
import org.openqa.selenium.Cookie;
import org.openqa.selenium.InvalidCookieDomainException;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class Cookies {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        try {
            driver.manage().addCookie(new Cookie("key", "value"));  ## The browser is still on an empty start page with no domain.
        } catch (InvalidCookieDomainException e) {
            System.out.println("before visiting: " + e.getMessage().split("\n")[0]);
        }
        driver.get("https://www.selenium.dev/selenium/web/blank.html");  ## Visit the domain first. A small page is enough.
        driver.manage().addCookie(new Cookie("key", "value"));
        Cookie c = driver.manage().getCookieNamed("key");  ## Read one cookie by name.
        System.out.println("key: " + c.getValue() + ", domain " + c.getDomain() + ", sameSite " + c.getSameSite() + ", secure " + c.isSecure() + ", httpOnly " + c.isHttpOnly());
        driver.manage().addCookie(new Cookie.Builder("foo", "bar").sameSite("Strict").build());  ## The builder sets the other fields.
        driver.manage().addCookie(new Cookie.Builder("secret", "s").isHttpOnly(true).build());  ## httpOnly hides the cookie from page JavaScript.
        System.out.println("cookies: " + driver.manage().getCookies().size());
        System.out.println("page script sees: " + ((JavascriptExecutor) driver).executeScript("return document.cookie"));
        driver.manage().deleteCookieNamed("foo");
        System.out.println("missing cookie: " + driver.manage().getCookieNamed("foo"));  ## Asking for a cookie that is not there gives null, not an error.
        driver.manage().deleteAllCookies();  ## A clean start, for example before logging in as another user.
        System.out.println("after delete all: " + driver.manage().getCookies().size());
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import InvalidCookieDomainException

driver = webdriver.Chrome()
try:
    driver.add_cookie({"name": "key", "value": "value"})  ## The browser is still on an empty start page with no domain.
except InvalidCookieDomainException as e:
    print("before visiting:", e.msg.split("\n")[0])
driver.get("https://www.selenium.dev/selenium/web/blank.html")  ## Visit the domain first. A small page is enough.
driver.add_cookie({"name": "key", "value": "value"})
c = driver.get_cookie("key")  ## Read one cookie by name. It comes back as a dict.
print(f"key: {c['value']}, domain {c['domain']}, sameSite {c['sameSite']}, secure {c['secure']}, httpOnly {c['httpOnly']}")
driver.add_cookie({"name": "foo", "value": "bar", "sameSite": "Strict"})  ## Any other field goes in the same dict.
driver.add_cookie({"name": "secret", "value": "s", "httpOnly": True})  ## httpOnly hides the cookie from page JavaScript.
print("cookies:", len(driver.get_cookies()))
print("page script sees:", driver.execute_script("return document.cookie"))
driver.delete_cookie("foo")
print("missing cookie:", driver.get_cookie("foo"))  ## Asking for a cookie that is not there gives None, not an error.
driver.delete_all_cookies()  ## A clean start, for example before logging in as another user.
print("after delete all:", len(driver.get_cookies()))
driver.quit()
''', js=r'''
const { Builder, Browser, error } = require('selenium-webdriver');

(async function cookies() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  try {
    await driver.manage().addCookie({ name: 'key', value: 'value' });  ## The browser is still on an empty start page with no domain.
  } catch (e) {
    if (!(e instanceof error.InvalidCookieDomainError)) throw e;
    console.log('before visiting: ' + e.message.split('\n')[0]);
  }
  await driver.get('https://www.selenium.dev/selenium/web/blank.html');  ## Visit the domain first. A small page is enough.
  await driver.manage().addCookie({ name: 'key', value: 'value' });
  const c = await driver.manage().getCookie('key');  ## Read one cookie by name. It comes back as an object.
  console.log(`key: ${c.value}, domain ${c.domain}, sameSite ${c.sameSite}, secure ${c.secure}, httpOnly ${c.httpOnly}`);
  await driver.manage().addCookie({ name: 'foo', value: 'bar', sameSite: 'Strict' });  ## Any other field goes in the same object.
  await driver.manage().addCookie({ name: 'secret', value: 's', httpOnly: true });  ## httpOnly hides the cookie from page JavaScript.
  console.log('cookies: ' + (await driver.manage().getCookies()).length);
  console.log('page script sees: ' + await driver.executeScript('return document.cookie'));
  await driver.manage().deleteCookie('foo');
  try {
    console.log('missing cookie: ' + await driver.manage().getCookie('foo'));
  } catch (e) {
    console.log('missing cookie: ' + e.name);  ## JavaScript raises NoSuchCookieError here, where Java and Python return null or None.
  }
  await driver.manage().deleteAllCookies();  ## A clean start, for example before logging in as another user.
  console.log('after delete all: ' + (await driver.manage().getCookies()).length);
  await driver.quit();
})();
''', expect='page script sees: key=value; foo=bar')

K.lesson('javascript', 'Run JavaScript in the page', f'''
<h3>The slate that goes down with the diver</h3>
<p>In a harbour a diver is checking the hull of a ship. You are standing on the quay and want to know something: how many bolts are there on the third plate. You cannot see it from above, and talking under water is difficult. So you write the question on a slate, the diver takes it down with him, looks, writes the number on it and comes up again. The answer is on the slate. If you forget to write &ldquo;write down the number&rdquo;, he will come up with an empty slate, although he has counted.</p>
<p>Up to now you have stood on the quay. All the commands so far looked at the page from outside: find, click, read, as a visitor would. But some things you can&rsquo;t see from there. How far has the page been scrolled. What does the page itself remember about the shopping basket. For this you send something down: a few lines of JavaScript that are executed in the page itself. The command is called <code>executeScript</code>.</p>
{viz('se-script')}
<p>Under &ldquo;The script returns&rdquo; you choose what the diver is to bring up, and under &ldquo;Your language&rdquo; who is standing on the quay. Press Step and follow the slate through the five stations. At the third it is down below. At the fourth the answer is translated into a language that everybody understands. At the fifth you get it in your own. Then choose &ldquo;Nothing (no return)&rdquo;. The browser calculates <code>1 + 1</code> properly and comes up with nothing, because it doesn&rsquo;t say <code>return</code> anywhere. This is the most common mistake with this command, and it makes no noise.</p>
{JSRUN}
<p>The program sends down eight slates. Look at the output of your language. Whole numbers, decimals, texts, lists and even an entire element come back as something that is common in your language. In Java a whole number is a <code>Long</code>, in Python an <code>int</code>. If in Java you store the result in an <code>Integer</code>, the program will break off at this place, and now you know why. And the last of the eight, <code>1 + 1</code>, brings back nothing.</p>
<p>Below there is the way in the other direction. Whatever you write after the script goes down with it and is available there as <code>arguments[0]</code>, <code>arguments[1]</code> and so on. That works with elements too. You have looked for something up on the quay and hand it to the diver: &ldquo;exactly this one&rdquo;. He doesn&rsquo;t have to look for it any more.</p>
<p>Always use this way when a value of yours has to go into the script. The other way would be to glue the value into the text. With a name such as O&rsquo;Brien the sentence is then torn apart in the middle, since the apostrophe ends the text, and the script breaks. If it is handed over separately, nothing can happen to it.</p>
<p>What else are such slates good for. For reading things that cannot be seen from outside: how many entries a list has when only the first twenty have been drawn, whether a video is running, what is stored in the memory of the page. For setting up: enter a value in the storage of the page before it starts. And for measuring: how long did the page take to load by its own reckoning. These are all questions to the page or preparations. Not one of them pretends to be a customer.</p>
<h3>The click that asks nobody</h3>
<p>In the last line but one the program clicks by script. It works. It always works. That is the problem with it.</p>
<p>The ordinary click checks, as you saw in chapter 3.3, whether the button can be seen and whether something is lying on top of it. The click by script checks nothing. It is as if you wanted to know whether the front door can be opened and somebody opened it from the inside. Yes, the door is open. Whether the customer standing in the rain with the key gets in, you have not found out.</p>
{note('A click done with JavaScript always works, even on a covered or disabled element, because it skips every check a user faces. A test that passes with a JavaScript click may be hiding a real bug. Use it only when you know why the real click cannot work.', 'warn')}
<p>If you find such a click in an old test, do not delete it at once. Replace it by an ordinary one, let it run, and read the message. It will tell you what somebody wanted to get round at the time.</p>
{scene('reading the cart total', '<p>A shop keeps the cart in a JavaScript object called window.cart. The test adds three items through the user interface, then reads <code>return window.cart.items.length</code> and <code>return window.cart.total</code> with one script each, and compares them with what the page shows. If the numbers match the state but not the screen, the bug is in the rendering.</p>')}
<p>This is a good use. You are not taking a shortcut past the user but looking behind the scenes in addition. If the total is right in the memory of the page and wrong on the screen, you know in which half of the program to look. But bear in mind that a check of this kind hangs on the internals of the page. If somebody renames <code>window.cart</code>, the test breaks, although nothing has changed for any customer. Use it sparingly and for a reason.</p>
''', kw=['execute script', 'javascript executor', 'arguments', 'return value', 'javascript click', 'types', 'executeScript'])

K.lesson('async', 'Asynchronous scripts and the script timeout', f'''
<h3>&ldquo;We&rsquo;ll call you when it&rsquo;s finished&rdquo;</h3>
<p>You take your car to the garage because of a noise. &ldquo;It&rsquo;ll take a while,&rdquo; says the man at the desk. &ldquo;Leave me your number, we&rsquo;ll call you.&rdquo; If you ask &ldquo;Well?&rdquo; straight away, he can tell you nothing. The answer does not exist yet. It comes into being when somebody has been lying under the car.</p>
<p>Some scripts are like that. They start something that takes time, a clock, a question to the server, an animation, and only when that has finished is there a result. An ordinary <code>return</code> comes too early, since at this moment there is nothing to give back yet.</p>
<p>For this there is the second command, <code>executeAsyncScript</code>. It adds something to your slate, a telephone number. In technical terms it is a function, the callback, and it is always the last argument. Your script starts its work, and when it has finished, it calls this number. Whatever it says there is the answer. Until then your program waits.</p>
{JSASYNC}
<p>In the first line of the script it says <code>arguments[arguments.length - 1]</code>. That looks complicated and means only &ldquo;the last thing that was handed over&rdquo;, so the telephone number. After 300 thousandths of a second it is called, with the word &ldquo;waited&rdquo;.</p>
<p>The second line shows the more modern way. Whoever gives back a promise doesn&rsquo;t need a telephone number. The browser itself waits until the promise is kept and then hands over the result. If you write something new today, take this one. The other you will still find in many older projects.</p>
<p>Then two failures. In the third the time allowed has been set to 200 thousandths of a second, and the call would come after 500. The answer: <code>script timeout</code>. In the fourth the script contains a mistake, a name that doesn&rsquo;t exist. The message from the page comes up to you word for word: &ldquo;nosuch is not defined&rdquo;. Read it. It is about the page and not about Selenium.</p>
{table(['Error', 'Java', 'Python', 'JavaScript'], [
    ['The script took longer than the script timeout', 'ScriptTimeoutException', 'TimeoutException', 'ScriptTimeoutError'],
    ['The script threw an error', 'JavascriptException', 'JavascriptException', 'JavascriptError']])}
{note('The script timeout is 30 seconds by default, as chapter 2.1 showed. It covers both sync and async scripts. A short timeout makes a broken async script fail fast.', 'tip')}
<p>There is one more thing to know about both commands. The script runs in the page on which you are at the moment, and in the frame in which you are standing. If you open a different page afterwards, everything that you put there is gone. A variable that you set in the first script no longer exists in the second unless you attach it to <code>window</code>. Each slate goes down on its own, and the diver has forgotten the last one.</p>
<p>The nastiest mistake is the forgotten call. The script does its work, everything is correct, and nobody rings up. Then you wait the full 30 seconds and read &ldquo;script timeout&rdquo;, and you look for something slow although nothing is slow. In the animation above you can see it if you choose <code>executeAsyncScript</code> and &ldquo;Nothing (no return)&rdquo;. If a script runs into this limit, first check whether the call happens on every path, including the one on which something has gone wrong.</p>
<p>Before you write a waiting script of your own, look back at chapter 4.1 once more. Most of what people build here, &ldquo;wait until the text is there&rdquo;, an explicit wait can do, and the next reader knows it already.</p>
''', kw=['execute async script', 'callback', 'promise', 'script timeout', 'javascript error', 'asynchronous'])

K.lesson('cookies', 'Cookies', f'''
<h3>The stamp on the back of your hand</h3>
<p>At the village fair you pay once at the entrance and get a stamp on your hand. After that you can go out and come in again as often as you like. Nobody asks for your name. They look at your hand and let you in. The stamp doesn&rsquo;t say who you are. It only says that somebody at the entrance has checked it. In the evening you wash it off, and the next day you begin again.</p>
<p>A page has the same difficulty as the people at the entrance. Every visit to every page is a new one for the server. It would have forgotten that you logged in a minute ago. So after the login it gives your browser a small note, and the browser shows it with every further request. Such a note is called a cookie. It has a name and a content, and there are a few rules for it: which site it is for, how long it is valid, who may read it.</p>
<p>Selenium can read these notes, put new ones in and take them away. That is useful in both directions. You can check whether the stamp is there after the login. And you can come with a stamp and spare yourself the queue at the entrance.</p>
{COOKIES}
<p>The first line of output is a refusal: <code>invalid cookie domain</code>. The program wanted to put a stamp on before it had even arrived at a fair. For which one, then. So go to a small page of the right site first, and then add the cookie.</p>
<p>In the second line you see what has become of the simple pair &ldquo;key&rdquo; and &ldquo;value&rdquo;. The browser has completed the form: for this site, only over a secure connection, and <code>sameSite Lax</code>, which regulates whether the note is also shown when somebody comes over from a different site. None of this was in the program. If you want something specific, say so, as is done with the second cookie.</p>
<p>The third is called <code>secret</code> and is marked <code>httpOnly</code>. Now compare the two lines that follow. There are 3 cookies, but the script in the page sees only two. The third is a sealed envelope. The browser carries it and hands it over at every visit, but whatever runs in the page can&rsquo;t read it. For logins this is important, because if a foreign script gets into the page, it does not get at the note. Selenium sees it nevertheless, since it is asking the browser and not the page. So you can check whether your login cookie really is sealed, and this is a test of three lines that many pages would not pass.</p>
<p>At the end one cookie is deleted, and it is asked for. In Java and Python the answer is &ldquo;nothing&rdquo;, in JavaScript an error. Then all are deleted, and there are 0.</p>
{table(['Field', 'Meaning'], [
    ['name, value', 'Required. The data.'],
    ['domain, path', 'Where the cookie is sent. They must match the current page.'],
    ['secure', 'Only sent over https.'],
    ['httpOnly', 'Hidden from page JavaScript.'],
    ['sameSite', 'Strict, Lax or None. Whether the cookie goes with requests started by other sites.'],
    ['expiry', 'Seconds since 1970. With no expiry the cookie lasts for the session.']])}
{scene('skip the login screen', '<p>Every test in a suite of 300 needs a logged in user. Logging in through the form takes 4 seconds. The suite logs in once through the API, gets the session cookie, and each test opens a small page on the domain, adds that cookie and goes straight to the page it tests. The form login is still tested once, in its own test.</p>')}
<p>Look at the sum in it. 300 tests at 4 seconds are 20 minutes of doing nothing but logging in, and it is always the same thing that is being checked. One test for the entrance is enough. The others go in with a stamp. But keep this one test, because otherwise one day nobody notices that the entrance is locked.</p>
<p>How do you get at a stamp in the first place. There are two ways. The first: a small program calls the login interface of your application, without a browser, and gets the cookie in the answer. That is fast and the best way if such an interface exists. The second: one test logs in through the form once, you read out the cookies with <code>getCookies</code>, write them to a file, and the others add them. It is a little slower but works everywhere. In both cases put the whole thing in one function, <code>logInAs("anna")</code>, so that the tests don&rsquo;t need to know which of the two it is.</p>
<p>Three things to watch out for. A stamp expires, and if the run lasts longer than the login is valid, all the tests from the middle onwards turn red. Two tests with the same stamp are the same person, so if one empties the basket, the other stands there with nothing. And the cookie of a login is as good as a password. Don&rsquo;t write it into the code and don&rsquo;t put it in a log that others can read.</p>
{ladder(
    '<p>Selenium can run JavaScript in the page and give you the answer, and it can read and set the cookies a site stores.</p>',
    '<p>executeScript runs your text as a function body, passes arguments in and converts the return value. executeAsyncScript waits for a callback. Cookies need the browser to be on their domain first.</p>',
    '<p>Execute Script and Execute Async Script are W3C commands that serialise arguments and results as JSON, with element references for DOM nodes. A returned promise is awaited. Cookie commands work on the cookies of the current browsing context domain.</p>',
    '<p>BiDi adds script.evaluate and script.callFunction with realms and preload scripts, and storage.getCookies and storage.setCookie with partitions, which can set cookies without visiting the site first.</p>')}
<h3>A second example: the cinema in Ponta Delgada</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Catarina runs a small cinema in Ponta Delgada on the Azores, with one hall and 84 seats. You can choose your seat on the page. Her friend Nuno looks after the page and the tests. There are thirty, and each begins by logging in, although only two are about logging in.</p>
<p>First he takes the stamp. He logs in once, keeps the cookie, and the others begin with it. The run drops from six minutes to two. The next day half the tests are red. In one the seat G7 is already taken, in another there are three seats in the basket instead of one. They all have the same stamp, so for the cinema they are all the same person, and that person is sitting at thirty computers at once. He makes four test persons with four stamps, and each test clears the basket at the beginning.</p>
<p>Then it is about the plan of the hall. It is a drawing, and when a seat is chosen, it turns yellow. How does one check a colour in a drawing. He finds out that the page keeps a list of the chosen seats, and asks for it by script: <code>return hall.selected</code>. The answer is an empty list, although G7 is glowing yellow in front of him. He thinks it is his mistake and tries it with <code>return hall.selected.length</code>. Zero.</p>
<p>He rings Catarina. &ldquo;Say, has it ever happened that somebody came with a ticket for the wrong seat?&rdquo; She laughs. It happens every Saturday, and until now they had always put it down to the customers. If you go from one seat to another very quickly, the drawing follows and the list doesn&rsquo;t. The page sends the list.</p>
<p>He writes two checks one below the other: what the drawing shows and what the list says, and both have to be the same. This test does not use the click by script, although it would be simpler with the small seats. &ldquo;If I choose the seat from the inside,&rdquo; he tells her, &ldquo;I&rsquo;ll never be too quick.&rdquo;</p>
<p>In the evening he also writes a very small test that has nothing to do with seats. It logs in and looks at the login cookie: is it sealed, does it travel only over a secure connection, does it run out at some point. The answer to the third question is no. Whoever had logged in once on the computer in the foyer stayed logged in for good. Catarina knows that computer. On it people look up the bus times while they wait for the film.</p>
<h3>A wrong belief: with JavaScript I can do everything faster, so why click</h3>
<p>Quite a few people discover <code>executeScript</code>, and three weeks later their tests consist of nothing else. Fields are filled by script, buttons pressed by script, windows closed by script. It is fast, and it is always green. But then what is being tested is a page without people. The question of whether somebody can find the field, whether the button is covered, whether anything happens while typing, no longer occurs. Use the script for looking and for preparing. What the customer does, do the way the customer does it.</p>
<h3>What you should take with you</h3>
<p>With <code>executeScript</code> you send a slate down into the page, and without <code>return</code> it comes up empty. Whatever you want to give it goes along as an argument and is not glued into the text. For answers that take time, give back a promise or call the number that has been handed over. A click by script asks nobody and so proves little. Cookies are stamps: they spare you the queue, they belong to one site, and they are worth as much as a password.</p>
<p>Something for today: open the developer tools on a page on which you are logged in, and look at the cookies under &ldquo;Application&rdquo;. Find out which of them is probably the stamp for your login, and whether there is a tick under <code>HttpOnly</code>. Then delete it and reload the page. You will be standing outside again.</p>
''', kw=['cookies', 'add cookie', 'get cookie', 'delete cookie', 'httpOnly', 'sameSite', 'secure', 'invalid cookie domain', 'session cookie', 'login'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Why does a script that should give a value start with return?', ['It is optional style', 'The script runs as the body of a function', 'return makes it faster', 'Only Java needs it'], 1,
       'A function body.', 'The browser wraps the script in a function, so only a return statement hands back a value.')
K.quiz('e', 'How does a script read the second value passed after it?', ['args[2]', 'arguments[1]', 'this.second', 'params[1]'], 1,
       'Counting from 0.', 'Extra values arrive as arguments[0], arguments[1] and so on.')
K.quiz('e', 'Before adding a cookie, what must the test do?', ['Nothing', 'Open a page on the cookie domain', 'Restart the browser', 'Clear the cache'], 1,
       'Look at the first line of the cookie run.', 'Cookies can only be added for the domain the browser is currently on.')
K.quiz('m', 'A script returns 42. What type does Java give you?', ['Integer', 'Long', 'Double', 'String'], 1,
       'Check the Java output.', 'Whole numbers come back as Long in Java.')
K.quiz('m', 'In executeAsyncScript, where is the callback?', ['arguments[0]', 'The last argument', 'window.done', 'this.callback'], 1,
       'arguments.length minus 1.', 'Selenium adds the callback as the last argument.')
K.quiz('m', 'A cookie has httpOnly true. What does document.cookie in the page show?', ['The cookie', 'Not this cookie', 'An error', 'Only its name'], 1,
       'Look at the run.', 'httpOnly cookies are hidden from page JavaScript, though Selenium can still read them.')
K.quiz('m', 'Why is a JavaScript click risky in a test?', ['It is slow', 'It skips the checks a real click makes', 'It cannot click links', 'It needs a callback'], 1,
       'Covered or disabled.', 'A JavaScript click works even when a user could not click, so it can hide bugs.')
K.quiz('h', 'A script returns a promise through plain executeScript. What comes back?', ['A promise object', 'The value the promise resolves to', 'null', 'An error'], 1,
       'The run printed from promise.', 'The W3C spec awaits a returned promise and sends back its value.')
K.quiz('h', 'An async script calls its callback after 500 ms and the script timeout is 200 ms. What happens in Python?', ['It returns after 500 ms', 'TimeoutException', 'JavascriptException', 'It returns None'], 1,
       'Python name.', 'Python raises TimeoutException with the message script timeout.')
K.quiz('x', 'A suite logs in by adding a session cookie. What else must it still test?', ['Nothing', 'The real login form, once', 'Cookie expiry only', 'Every page twice'], 1,
       'Do not lose coverage.', 'Skipping the form in every test is fine only if the form itself is tested on its own.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A script is called with 3 extra arguments and run with executeAsyncScript. What is arguments.length inside it?', '4', 'Add the callback.',
       ['3 values you passed.', 'Selenium adds 1 callback at the end.', eq('3 + 1 = 4')], check=4)
K.calc('e', 'The script timeout is 30 s. How many ms is that?', '30000', 'Times 1000.',
       ['1 s is 1,000 ms.', '30 × 1,000.', eq('30,000 ms')], check=30000, unit='ms')
K.calc('m', 'Logging in through the form takes 4 s and adding a cookie takes 0.2 s. How many seconds does a suite of 300 tests save?', '1140', 'Saving per test.',
       ['Each test saves 4 − 0.2 = 3.8 s.', 'There are 300 tests.', eq('300 × 3.8 = 1,140 s, 19 minutes')], check=1140, unit='s')
K.calc('m', 'A cookie expiry is 86,400 s after now. How many hours does it last?', '24', '3,600 s per hour.',
       ['1 hour is 3,600 s.', '86,400 ÷ 3,600.', eq('24 hours')], check=24, unit='h')
K.calc('h', 'An async script resolves after 300 ms. The script timeout is 200 ms. How many ms over the limit is it?', '100', 'Subtract.',
       ['The script needs 300 ms.', 'The limit is 200 ms.', eq('300 − 200 = 100 ms too late, so it fails')], check=100, unit='ms')
K.calc('x', 'A page has 5 cookies. The test adds 2, deletes 1 of its own and 1 of the page, then adds 1 httpOnly cookie. How many cookies does getCookies return?', '6', 'Count step by step.',
       ['5 + 2 = 7.', 'Delete 2: 7 − 2 = 5.', eq('Add 1: 5 + 1 = 6, the httpOnly one included')], check=6)

# ---------------------------------------------------------------- assignments
K.assign('jstype', 'e', 'Which Python type comes back?',
         '<p>Write <code>py_type(js_value)</code>. It gets a description of a JavaScript value: "whole number", "decimal", "text", "true or false", "array", "object", "undefined" or "element". Return the name of the Python type Selenium gives back, as the run on this page printed it.</p>',
         '''
def py_type(js_value):
    # your code here
    pass
''', [('py_type("whole number")', 'int'), ('py_type("array")', 'list'), ('py_type("undefined")', 'NoneType'), ('py_type("element")', 'WebElement')],
         '''
def py_type(js_value):
    table = {
        "whole number": "int",
        "decimal": "float",
        "text": "str",
        "true or false": "bool",
        "array": "list",
        "object": "dict",
        "undefined": "NoneType",
        "element": "WebElement",
    }
    return table[js_value]
''', 'A dictionary from description to type name.', '<p>Java gives Long, Double, String, Boolean, a List, a Map and a WebElement for the same values.</p>')
K.assign('cookiesent', 'm', 'Is the cookie sent?',
         '<p>Write <code>is_sent(cookie, https, path)</code>. <code>cookie</code> is a dict with <code>secure</code> (True or False) and <code>path</code>. Return True when the browser would send it on a request: if the cookie is secure the request must be https, and the request path must start with the cookie path.</p>',
         '''
def is_sent(cookie, https, path):
    # your code here
    pass
''', [('is_sent({"secure": True, "path": "/"}, True, "/shop")', True), ('is_sent({"secure": True, "path": "/"}, False, "/shop")', False), ('is_sent({"secure": False, "path": "/admin"}, True, "/shop")', False)],
         '''
def is_sent(cookie, https, path):
    if cookie["secure"] and not https:
        return False
    return path.startswith(cookie["path"])
''', 'Two checks, secure first.', '<p>Real browsers also check the domain, sameSite and expiry. This exercise keeps two of the rules.</p>')

K.must('executeScript', 'The script runs as a function body. Use return to get a value and arguments[n] to read what you pass in. Elements go in and come back as WebElements.')
K.must('Return types', 'Whole numbers are Long in Java and int in Python, objects are Map and dict, undefined is null or None.')
K.must('Async scripts', 'executeAsyncScript adds a callback as the last argument. A returned promise is also awaited. The script timeout, 30 s by default, limits both.')
K.must('JavaScript click', 'It skips the checks a real click makes, so use it only when you know why the real click cannot work.')
K.must('Cookies', 'Visit the domain first, then add. httpOnly hides a cookie from page scripts. deleteAllCookies gives a clean start.')

T = K.topic(
    slug='javascript-cookies', topic='javascript-cookies',
    step=(4, 'Synchronise and control', 'se-control', 'Waits, windows, tabs, frames and alerts, the Actions API, JavaScript, cookies and print.', 'Intermediate'),
    title='JavaScript execution and cookies', short='JavaScript and cookies', badge='4.4', minutes=45, added='2026-10-29',
    lead='Run your own JavaScript in the page and read the result in Java, Python or JavaScript, wait for asynchronous scripts, and add, read and delete cookies.',
    desc='executeScript as a function body with arguments and an animation of the request, the real return types in each language, JavaScript clicks and their risk, executeAsyncScript, promises, the script timeout and javascript error, and cookies with domain rules, httpOnly, sameSite and secure, from real runs.',
    summary='Running JavaScript in the page, async scripts, and working with cookies.',
    keywords=['execute script', 'javascript executor', 'async script', 'promise', 'script timeout', 'cookies', 'httponly', 'samesite', 'invalid cookie domain'],
    recap='<p>executeScript runs your text as a function body, with arguments in and a converted result out. executeAsyncScript waits for its callback, a returned promise is awaited, and the script timeout limits both. Cookies can be added only for the current domain, httpOnly hides them from page scripts, and deleteAllCookies gives a clean start.</p>')
