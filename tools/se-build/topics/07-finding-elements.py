# Chapter 3.2: finding elements. Sources: selenium.dev documentation (Finding web elements: first matching
# element, subset of the DOM, Shadow DOM, optimized locator, all matching elements, find elements from element,
# active element), the W3C WebDriver specification (Find Element, Find Elements, Find Element From Element, Get
# Element Shadow Root, Find Element From Shadow Root, Get Active Element) and real runs against Chrome 153.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

MANY = tri('findall', 'One element, all elements, and what happens when nothing matches', java=r'''
import java.util.List;
import org.openqa.selenium.By;
import org.openqa.selenium.NoSuchElementException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class FindAll {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html");
        List<WebElement> inputs = driver.findElements(By.tagName("input"));  ## Plural: a List of every input, in page order.
        System.out.println("inputs: " + inputs.size());
        for (WebElement e : inputs) {  ## Walk the list like any Java list.
            System.out.println("  " + e.getAttribute("type") + " " + e.getAttribute("name"));
        }
        List<WebElement> none = driver.findElements(By.id("email"));  ## No match: an empty list, never an error.
        System.out.println("email boxes: " + none.size());
        try {
            driver.findElement(By.id("email"));  ## Singular with no match: an exception.
        } catch (NoSuchElementException e) {
            System.out.println("findElement: NoSuchElementException");
        }
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html")
inputs = driver.find_elements(By.TAG_NAME, "input")  ## Plural: a list of every input, in page order.
print("inputs:", len(inputs))
for e in inputs:  ## Walk the list like any Python list.
    print(" ", e.get_attribute("type"), e.get_attribute("name"))
none = driver.find_elements(By.ID, "email")  ## No match: an empty list, never an error.
print("email boxes:", len(none))
try:
    driver.find_element(By.ID, "email")  ## Singular with no match: an exception.
except NoSuchElementException:
    print("find_element: NoSuchElementException")
driver.quit()
''', js=r'''
const { Builder, Browser, By, error } = require('selenium-webdriver');

(async function findAll() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/locators_tests/locators.html');
  const inputs = await driver.findElements(By.tagName('input'));  ## Plural: an array of every input, in page order.
  console.log('inputs: ' + inputs.length);
  for (const e of inputs) {  ## for...of with await inside, so the questions are asked one by one.
    console.log('  ' + await e.getAttribute('type') + ' ' + await e.getAttribute('name'));
  }
  const none = await driver.findElements(By.id('email'));  ## No match: an empty array, never an error.
  console.log('email boxes: ' + none.length);
  try {
    await driver.findElement(By.id('email'));  ## Singular with no match: the promise rejects.
  } catch (e) {
    if (!(e instanceof error.NoSuchElementError)) throw e;
    console.log('findElement: NoSuchElementError');
  }
  await driver.quit();
})();
''', expect='email boxes: 0')

SCOPE = tri('scope', 'Search inside one element, and the XPath trap', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class Scope {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html");
        WebElement form = driver.findElement(By.tagName("form"));  ## First find the parent element.
        System.out.println("inputs in form: " + form.findElements(By.cssSelector("input")).size());  ## Called on the form, CSS only looks inside it.
        System.out.println("links via //a: " + form.findElements(By.xpath("//a")).size());  ## The trap: // starts at the top of the document, so the link outside the form is found.
        System.out.println("links via .//a: " + form.findElements(By.xpath(".//a")).size());  ## The dot means start here. Now nothing outside the form counts.
        WebElement last = form.findElement(By.id("lname"));  ## Two commands: find the form, then find inside it.
        WebElement same = driver.findElement(By.cssSelector("form #lname"));  ## The optimised version: one CSS selector, one command.
        System.out.println("same element: " + last.equals(same));  ## Both references point at the same element.
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html")
form = driver.find_element(By.TAG_NAME, "form")  ## First find the parent element.
print("inputs in form:", len(form.find_elements(By.CSS_SELECTOR, "input")))  ## Called on the form, CSS only looks inside it.
print("links via //a:", len(form.find_elements(By.XPATH, "//a")))  ## The trap: // starts at the top of the document, so the link outside the form is found.
print("links via .//a:", len(form.find_elements(By.XPATH, ".//a")))  ## The dot means start here. Now nothing outside the form counts.
last = form.find_element(By.ID, "lname")  ## Two commands: find the form, then find inside it.
same = driver.find_element(By.CSS_SELECTOR, "form #lname")  ## The optimised version: one CSS selector, one command.
print("same element:", last == same)  ## Both references point at the same element.
driver.quit()
''', js=r'''
const { Builder, Browser, By, WebElement } = require('selenium-webdriver');

(async function scope() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/locators_tests/locators.html');
  const form = await driver.findElement(By.css('form'));  ## First find the parent element.
  console.log('inputs in form: ' + (await form.findElements(By.css('input'))).length);  ## Called on the form, CSS only looks inside it.
  console.log('links via //a: ' + (await form.findElements(By.xpath('//a'))).length);  ## The trap: // starts at the top of the document, so the link outside the form is found.
  console.log('links via .//a: ' + (await form.findElements(By.xpath('.//a'))).length);  ## The dot means start here. Now nothing outside the form counts.
  const last = await form.findElement(By.id('lname'));  ## Two commands: find the form, then find inside it.
  const same = await driver.findElement(By.css('form #lname'));  ## The optimised version: one CSS selector, one command.
  console.log('same element: ' + await WebElement.equals(last, same));  ## Both references point at the same element.
  await driver.quit();
})();
''', expect='links via .//a: 0')

SHADOW = tri('shadow', 'Reach into a shadow root', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.InvalidArgumentException;
import org.openqa.selenium.SearchContext;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class Shadow {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/shadowRootPage.html");
        String box = "input[type='checkbox']";
        System.out.println("from the page: " + driver.findElements(By.cssSelector(box)).size());  ## The checkbox lives in a shadow tree, so a normal search finds nothing.
        WebElement host = driver.findElement(By.cssSelector("custom-checkbox-element"));  ## The shadow host: the element the hidden tree is attached to.
        SearchContext shadowRoot = host.getShadowRoot();  ## Get Element Shadow Root. A SearchContext, like the driver and an element.
        WebElement checkbox = shadowRoot.findElement(By.cssSelector(box));  ## Search inside the shadow tree.
        System.out.println("from the shadow root: " + checkbox.getAttribute("type"));
        try {
            shadowRoot.findElement(By.xpath(".//input"));  ## XPath inside a shadow root.
        } catch (InvalidArgumentException e) {
            System.out.println("xpath in shadow root: " + e.getMessage().split("\n")[0]);  ## Chrome refuses it.
        }
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import InvalidArgumentException
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/shadowRootPage.html")
box = "input[type='checkbox']"
print("from the page:", len(driver.find_elements(By.CSS_SELECTOR, box)))  ## The checkbox lives in a shadow tree, so a normal search finds nothing.
host = driver.find_element(By.CSS_SELECTOR, "custom-checkbox-element")  ## The shadow host: the element the hidden tree is attached to.
shadow_root = host.shadow_root  ## Get Element Shadow Root. A ShadowRoot object with find_element and find_elements.
checkbox = shadow_root.find_element(By.CSS_SELECTOR, box)  ## Search inside the shadow tree.
print("from the shadow root:", checkbox.get_attribute("type"))
try:
    shadow_root.find_element(By.XPATH, ".//input")  ## XPath inside a shadow root.
except InvalidArgumentException as e:
    print("xpath in shadow root:", e.msg.split("\n")[0])  ## Chrome refuses it.
driver.quit()
''', js=r'''
const { Builder, Browser, By, error } = require('selenium-webdriver');

(async function shadow() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/shadowRootPage.html');
  const box = "input[type='checkbox']";
  console.log('from the page: ' + (await driver.findElements(By.css(box))).length);  ## The checkbox lives in a shadow tree, so a normal search finds nothing.
  const host = await driver.findElement(By.css('custom-checkbox-element'));  ## The shadow host: the element the hidden tree is attached to.
  const shadowRoot = await host.getShadowRoot();  ## Get Element Shadow Root.
  const checkbox = await shadowRoot.findElement(By.css(box));  ## Search inside the shadow tree.
  console.log('from the shadow root: ' + await checkbox.getAttribute('type'));
  try {
    await shadowRoot.findElement(By.xpath('.//input'));  ## XPath inside a shadow root.
  } catch (e) {
    if (!(e instanceof error.InvalidArgumentError)) throw e;
    console.log('xpath in shadow root: ' + e.message.split('\n')[0]);  ## Chrome refuses it.
  }
  await driver.quit();
})();
''', expect='from the shadow root: checkbox')

ACTIVE = tri('active', 'Which element has the focus?', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.Keys;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class Active {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");
        System.out.println("at start: " + driver.switchTo().activeElement().getTagName());  ## Nothing is focused yet, so the active element is the body.
        driver.findElement(By.name("my-text")).click();  ## Clicking a text box gives it the focus.
        System.out.println("after click: " + driver.switchTo().activeElement().getAttribute("name"));
        driver.switchTo().activeElement().sendKeys(Keys.TAB);  ## Press Tab on whatever has the focus, as a user would.
        System.out.println("after Tab: " + driver.switchTo().activeElement().getAttribute("name"));  ## The focus moved to the next field.
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/web-form.html")
print("at start:", driver.switch_to.active_element.tag_name)  ## Nothing is focused yet, so the active element is the body.
driver.find_element(By.NAME, "my-text").click()  ## Clicking a text box gives it the focus.
print("after click:", driver.switch_to.active_element.get_attribute("name"))
driver.switch_to.active_element.send_keys(Keys.TAB)  ## Press Tab on whatever has the focus, as a user would.
print("after Tab:", driver.switch_to.active_element.get_attribute("name"))  ## The focus moved to the next field.
driver.quit()
''', js=r'''
const { Builder, Browser, By, Key } = require('selenium-webdriver');

(async function active() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/web-form.html');
  console.log('at start: ' + await (await driver.switchTo().activeElement()).getTagName());  ## Nothing is focused yet, so the active element is the body.
  await driver.findElement(By.name('my-text')).click();  ## Clicking a text box gives it the focus.
  console.log('after click: ' + await (await driver.switchTo().activeElement()).getAttribute('name'));
  await (await driver.switchTo().activeElement()).sendKeys(Key.TAB);  ## Press Tab on whatever has the focus, as a user would.
  console.log('after Tab: ' + await (await driver.switchTo().activeElement()).getAttribute('name'));  ## The focus moved to the next field.
  await driver.quit();
})();
''', expect='after click: my-text')

K.lesson('oneormany', 'Find one or find many', f'''
<h3>&ldquo;Bring me the red cup&rdquo; and &ldquo;bring me all the red cups&rdquo;</h3>
<p>A grandmother says to her grandchild: &ldquo;Bring me the red cup from the cupboard.&rdquo; The child comes back with a red cup. If there is none, it calls out: &ldquo;There isn&rsquo;t one!&rdquo; The next day she says: &ldquo;Bring me all the red cups.&rdquo; The child comes with a tray. There are three cups on it, or one, or none. An empty tray is not a reason to shout. It is an answer.</p>
<p>In Selenium there are two commands that differ in precisely this. One brings one element, the other brings a tray.</p>
{table(['', 'find element (singular)', 'find elements (plural)'], [
    ['Returns', 'One element: the first match in page order', 'A list of every match, in page order'],
    ['No match', 'Raises no such element', 'Returns an empty list'],
    ['W3C command', 'Find Element', 'Find Elements'],
    ['Use it for', 'An element that must be there', 'Counting, looping, or checking that something is absent']])}
<p>The important row is the second. If nothing is found, the first command raises an alarm, an exception. The program jumps out if nobody catches it. The second one returns an empty list and says nothing. Both are right, but for different questions.</p>
<p>If you want to press the button &ldquo;Pay&rdquo;, it has to be there. If it is missing, the test should fail at once, and at this spot. Take the first. If you want to know how many products are listed, or whether an error message has disappeared, an alarm is no use to you. Take the second and look at the length of the list.</p>
{MANY}
<p>First the program asks for all the fields on the contact page and gets six. They come in the order in which they stand on the page, and that is dependable. Then it asks for a field for an email address, which does not exist here. The list is empty, &ldquo;email boxes: 0&rdquo;, and the program calmly goes on. Then it asks for the same thing with the other command, and there is the alarm.</p>
<p>In the languages the alarm has slightly different names: <code>NoSuchElementException</code> in Java and Python, <code>NoSuchElementError</code> in JavaScript. The error on the postcard is the same.</p>
{scene('checking the search results', '<p>A test types "laptop" into a shop search and must check that exactly 20 results appear and that none says "Out of stock". It uses find elements on the result cards, checks the list has 20 entries, then loops over them reading each status. To check that an error banner is gone, it asks find elements for the banner and expects an empty list, which never raises.</p>')}
<p>In this example both kinds of questions come up. Twenty cards, that is a tray with something to count. No error banner, that is a tray that should be empty. Notice how the wish &ldquo;it should not be there&rdquo; is expressed. You do not write &ldquo;look for the banner and be glad if there is an alarm&rdquo;. You ask for the tray and check that it is empty.</p>
<p>There is a third question that people like to ask with these commands: &ldquo;exactly one&rdquo;. For a button &ldquo;Pay&rdquo; it is not enough that there is at least one. If by mistake there are two, the first command takes the first without a word. With the tray you can check it: the list must have the length 1. For important buttons this is a line well spent. It finds the day on which somebody inserted a component twice.</p>
<p>When looping through a tray, remember that the list is a snapshot. It contains the elements that were there at that moment. If you delete a row and the page draws the table anew, all the other tickets in your hand are worthless. Then collect the names first, in a list of ordinary texts, and afterwards look for each row anew by its name.</p>
{note('find elements never waits for the first element to appear unless an implicit wait is set, and then it returns as soon as at least one matches. An empty list can mean the page is not ready yet. Chapter 4.1 shows how to wait properly.', 'warn')}
<p>And here the empty tray becomes treacherous. Imagine the child looks into the cupboard while somebody is still putting the cups away. It finds none and brings back an empty tray. That is honest, but it says something about the moment and not about the cupboard. If a page is still loading, all the lists are empty at first. A test that checks &ldquo;there is no error message&rdquo; straight after a click is always green, including on days when the message appears half a second later. So first wait for something that proves that the page is ready, and only then ask about what should be missing.</p>
''', kw=['find element', 'find elements', 'first match', 'empty list', 'NoSuchElementException', 'list', 'loop', 'count elements'])

K.lesson('scope', 'Search inside an element', f'''
<h3>First the drawer, then the scissors</h3>
<p>&ldquo;Where are the scissors?&rdquo; &ldquo;In the kitchen, second drawer from the top.&rdquo; Whoever hears this does not search the entire flat. They go to the drawer and look only there. This is quicker, and besides, there is another pair of scissors in the bathroom that is not meant.</p>
<p>In Selenium you can also open a drawer first. You find a larger element, a form, a table row, a card, and then start the search from there. The commands are the same, only in front of the dot there is no longer <code>driver</code> but the element you have found.</p>
{SCOPE}
<p>First the form is found. In it six fields are looked for and found. So far it is as expected. Then come two lines that differ by a single dot, and the results are 1 and 0.</p>
<h3>The trap with the two strokes</h3>
<p>On this page there is one link, and it is outside the form. The question is: &ldquo;How many links are there in the form?&rdquo; The right answer is zero. With <code>//a</code> one is reported.</p>
<p>In XPath two strokes at the beginning mean &ldquo;from the garden gate&rdquo;. It does not matter that you are standing in the kitchen and have opened the drawer. Whoever hears &ldquo;from the garden gate&rdquo; goes out and starts from the front. With a dot before it, <code>.//a</code>, it means &ldquo;from here&rdquo;. Then the search stays in the drawer.</p>
<p>This is one of the most widespread mistakes there are, since it is quiet. There is no alarm. You simply get an element from somewhere else on the page. If in a list of ten products you search each card with <code>//span[@class="price"]</code>, you get the price of the first product ten times. The test compares ten times, everything is correct, and nine prices have never been looked at.</p>
<p>How do you find such a mistake if it makes no noise. By having something printed that must be different. In a list of ten products there are hardly ten equal prices. If your program reads the same value ten times, stop and look for the two strokes.</p>
<p>With CSS there is no such trap. A CSS selector on an element always looks inside.</p>
{viz('se-scope')}
<p>Set the search in the animation to &ldquo;the form element&rdquo; and choose <code>xpath //a</code>. Watch which elements are looked at. The search leaves the form. Then change to <code>xpath .//input</code> and see how it stays inside. The third choice for the starting place, &ldquo;the shadow root&rdquo;, belongs to the next lesson. Come back here afterwards.</p>
<p>In the last lines of the program the same field is looked for in two ways. Once in two steps, first the form and then the field. And once in one, <code>form #lname</code>. The result is the same element. The second needs one postcard instead of two. If you can say it in one breath, do so.</p>
{note('Searching inside a container is still very useful when the page repeats a pattern: the Delete button inside the third row of a table, or the price inside one product card. Find the row or card first, then the button inside it.', 'tip')}
<p>When something is repeated, on the other hand, the drawer is unbeatable. &ldquo;In the row in which Mr Okafor stands, the button Delete.&rdquo; First the row by the name, then the button in the row. Nobody has to know whether it is the third or the thirtieth.</p>
''', kw=['search context', 'find from element', 'scope', 'subset of the DOM', 'xpath dot', 'relative xpath', 'optimized locator', 'nested find'])

K.lesson('shadow', 'The shadow DOM', f'''
<h3>The jewellery box with a false bottom</h3>
<p>In a jewellery box there are rings. You take them all out, and the box is empty. A friend presses on one corner, and the bottom rises. Underneath there are two more. They had been in the box all the time. You had just not looked in the place where they are, and nobody had told you that there is a second place.</p>
<p>Many modern pages are put together from finished components: a calendar, a slider, a tick box in the company&rsquo;s colours. Such components often hide their insides in a shadow DOM. That is a small page of its own attached to an element. The element that you can see is called the host. The hidden part begins at the shadow root.</p>
<p>This is not meant to annoy testers. It protects the component. If somebody writes &ldquo;all buttons should be red&rdquo; on the page, the button in the component stays as it is. And ids inside do not collide with ids outside. But an ordinary search does not look under the false bottom either.</p>
{flow(('Find the host', 'A normal locator finds the element the shadow tree hangs from.'), ('Get its shadow root', 'Get Element Shadow Root. Selenium 4 and Chromium 96 or later.'), ('Search inside', 'Find Element From Shadow Root with a CSS selector.'))}
{SHADOW}
<p>Read the three lines of the output. Searched from the page: zero tick boxes. And yet you can see one on the screen. Then the host is found, its shadow root is asked for, and in there the search is successful.</p>
<p>The third line shows a boundary. In a shadow root Chrome does not accept an XPath and says &ldquo;invalid locator&rdquo;. For that reason get used to CSS in there from the outset.</p>
<p>Something similar in appearance and quite different in nature is the frame, an entire page within the page. There you have to go in with a different command, and chapter 4.2 deals with it. You can tell them apart by the name in the developer tools. If it says <code>iframe</code>, it is a window onto another page. If it says <code>#shadow-root</code>, it is a false bottom in this one.</p>
<p>Think also about whether you need to go inside at all. If the calendar comes from a company that tests it itself, it is enough for you to check that the chosen date arrives in your form. You do not have to test somebody else&rsquo;s jewellery box. You only have to know whether your ring is in it.</p>
<p>How do you notice that you are dealing with such a component. In the developer tools of the browser there is a line saying <code>#shadow-root</code> in the middle of the page. If you can see an element, if your selector is right, and if you find it neither with nor without waiting, look for this line.</p>
{note('A shadow root can contain another shadow host. Then you repeat the two steps: get that host, get its shadow root, search again. Each level is one more pair of commands.', 'tip')}
<p>If one component contains another, there are several false bottoms on top of each other. You go down step by step. Write a small helper function for this that takes a list of hosts, otherwise the same four lines will soon be standing everywhere.</p>
<p>If in the developer tools it says &ldquo;closed&rdquo; beside the shadow root, then somebody has locked it on purpose. Then you should talk to the people who have built the component and not look for tricks.</p>
''', kw=['shadow dom', 'shadow root', 'shadow host', 'getShadowRoot', 'shadow_root', 'web components', 'custom element', 'invalid locator'])

K.lesson('activeel', 'The active element', f'''
<h3>Who has the microphone</h3>
<p>At a meeting there is only one microphone. Whoever is holding it is heard. If somebody wants to say something, the microphone has to be passed on. And if you come into the room and want to know who is speaking, you look at who has it in their hand.</p>
<p>In a page the focus is the microphone. The element that has it receives what is typed on the keyboard. In a text field you recognise it by the blinking line, with a button by a frame. The question &ldquo;who has it&rdquo; is answered by the command for the active element.</p>
{ACTIVE}
<p>At the beginning nobody has it, and then the page itself counts as active, the <code>body</code>. After a click on the text field, the field has it. Then the Tab key is pressed, and it moves to the next one, the field for the password.</p>
<p>Notice that the key was not sent to a certain element but to whoever has the microphone. That is precisely what somebody at the keyboard does.</p>
<h3>Whom this is important for</h3>
<p>Not everyone uses a mouse. Some people cannot, others do not want to. They move through a page with the Tab key. If it jumps from the name to the footer and then back to the address, it is a labyrinth. If a window opens and the microphone stays behind on the page, they type into a field that they cannot see.</p>
<p>In the same way you can check a window that opens in the middle of the page. Three questions are enough. Does the microphone go into the window when it opens. Does it stay inside while somebody presses Tab. And after closing, does it come back to the button that opened it. Many windows fail at the third, and people who use the keyboard are then thrown back to the very top of the page each time.</p>
<p>Such faults never show up in tests that click. But they are easy to check. Press Tab ten times and write down each time who has the microphone. The list has to be in the order in which somebody would read the page. It is one of the cheapest tests there are and one of the kindest.</p>
{ladder(
    '<p>Ask for one element or for all of them. Look inside a part of the page, inside a hidden component, or at the element that has the focus.</p>',
    '<p>find element raises when nothing matches, find elements returns an empty list. Searches from an element stay inside it, except XPath that starts with //. Shadow roots need host, shadow root, then CSS.</p>',
    '<p>Each search is a W3C command with its own endpoint: Find Element, Find Elements, Find Element From Element, Find Elements From Element, Get Element Shadow Root, Find Element From Shadow Root and Get Active Element. Fewer, more precise commands make suites faster.</p>',
    '<p>The shadow root reference is its own web object with the key shadow-6066-11e4-a52e-4f735466cecf, like the element key in chapter 1.2. The W3C spec allows any strategy inside a shadow root, but browsers do not have to support XPath there, which is why portable tests use CSS.</p>')}
<h3>A second example: the boat register of Hvar</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zorana and Frane look after the register of berths in a small harbour on the Croatian island of Hvar. The page shows a table: number of the berth, name of the boat, owner, paid or not, and in every row a button &ldquo;Remind&rdquo;. Zorana has written a test: for all the boats that have not paid, the button has to be there, and for the others not.</p>
<p>The test goes through the 58 rows. In each it reads the word &ldquo;paid&rdquo; or &ldquo;open&rdquo; with <code>//td[@class="status"]</code> and compares. Green. It has been green since the winter.</p>
<p>In June an old man comes to the office, very annoyed. He has been reminded, although he paid in March. Zorana looks. In his row it says &ldquo;paid&rdquo;, and beside it is the button. &ldquo;But I have a test for that,&rdquo; she says.</p>
<p>She has the program print what it reads for each row. Paid, paid, paid, 58 times. Although eleven are open. She looks at it for a while. Then she sees the two strokes. From the garden gate. In every row the program had walked out and looked at the first row of the entire table. The first boat belongs to Frane, and he always pays on time.</p>
<p>She adds a dot in front. Now the test is red, and in four rows at once. The mistake in the page itself is found quickly: whoever pays by bank transfer is entered as &ldquo;paid&rdquo;, but the button is only taken away for those who pay in cash.</p>
<p>She writes a letter to the four. To the old man she takes it herself, with a bottle of wine. And on the wall above the desk hangs a slip since then with nothing on it but a dot. Visitors think it is art.</p>
<h3>A wrong belief: if something was found, it is the right thing</h3>
<p>The command that brings one element is satisfied with the first. The search from the garden gate is satisfied with something from elsewhere. In neither case is there an alarm. So with every new locator, have it printed once what was found, the text or the whole tag. And with loops, print the first three values. If they are all the same, although they should be different, you have found your mistake before it found you.</p>
<h3>What you should take with you</h3>
<p>One cup or a tray, that is the difference, and an empty tray is an answer. Before you trust it, make sure that nobody is still putting the cups away. Open the drawer first if there are several pairs of scissors, and put a dot in front of the two strokes. Some boxes have a false bottom. And ask now and then who has the microphone.</p>
<p>Something for today: take a page with a list, a shop or a timetable, and write a program that prints the name and the price from each card. First do it with <code>//</code> in the card and then with <code>.//</code>. Lay the two outputs side by side. After that press Tab ten times on the same page and print the active element each time.</p>
''', kw=['active element', 'focus', 'switchTo activeElement', 'keyboard', 'tab order', 'accessibility', 'Keys.TAB'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does find elements return when nothing matches?', ['null', 'An empty list', 'NoSuchElementException', 'The body element'], 1,
       'Plural is forgiving.', 'The plural methods return an empty collection when nothing matches.')
K.quiz('e', 'What does find element return when three elements match?', ['All three', 'The first in page order', 'The last', 'An error'], 1,
       'Singular.', 'It returns the first element found within the context.')
K.quiz('e', 'Which command gives you the element that has the keyboard focus?', ['Get Focus', 'Get Active Element', 'Find Focused', 'Get Selected'], 1,
       'switchTo().activeElement().', 'The W3C command Get Active Element returns the focused element.')
K.quiz('m', 'You call form.find_elements(By.XPATH, "//a"). The only link is outside the form. How many are returned?', ['0', '1', 'An error', 'All elements of the form'], 1,
       'Where does // start?', 'An XPath starting with // starts at the document root, so the link outside the form is found. Use .//a.')
K.quiz('m', 'Why can a normal find not reach an element inside a web component?', ['It is invisible', 'It is inside a shadow DOM tree attached to the host', 'It is in an iframe', 'Selenium does not support custom elements'], 1,
       'An encapsulated tree.', 'The shadow DOM is an encapsulated tree hidden inside an element, so you search from its shadow root.')
K.quiz('m', 'Which minimum versions does the documentation give for the shadow root methods?', ['Selenium 3 and Chrome 80', 'Selenium 4.0 and Chromium 96', 'Selenium 4.11 only', 'Any version'], 1,
       'Read the shadow DOM section.', 'The documentation says these methods need Selenium 4.0 or greater and Chromium v96.')
K.quiz('m', 'Which locator kind should you use inside a shadow root for Chrome?', ['XPath', 'CSS selector', 'Link text only', 'Any, all work'], 1,
       'One was refused in the real run.', 'Chrome refused XPath and tag name inside the shadow root. CSS selectors work.')
K.quiz('h', 'Why can driver.find_element(By.CSS_SELECTOR, "form #lname") be better than finding the form and then lname?', ['It finds more elements', 'It is one command instead of two', 'It waits longer', 'It works in shadow roots'], 1,
       'Count the round trips.', 'The documentation notes a nested lookup needs two commands. One selector does it in one.')
K.quiz('h', 'In Java, what do WebDriver, WebElement and the shadow root have in common?', ['They extend WebElement', 'They implement SearchContext', 'They are all JavascriptExecutor', 'Nothing'], 1,
       'A role based interface.', 'All three implement SearchContext, which declares findElement and findElements.')
K.quiz('x', 'A page is still loading and find elements returns an empty list for the result cards. What does that list prove?', ['There are no results', 'Only that none were present at that moment', 'The locator is invalid', 'The session ended'], 1,
       'Timing.', 'An empty list says nothing matched at that instant. Wait for the right condition before you decide.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A page has 6 inputs in a form and 1 search box outside it. How many does form.find_elements(css "input") return?', '6', 'CSS from an element stays inside it.',
       ['The search starts at the form.', 'The search box outside is not looked at.', eq('6 inputs')], check=6)
K.calc('e', 'Same page. How many does form.find_elements(xpath "//input") return?', '7', '// starts at the document.',
       ['// ignores the form and starts at the top.', 'It sees the 6 form inputs and the search box.', eq('6 + 1 = 7 inputs')], check=7)
K.calc('m', 'Each command takes 15 ms. A test finds a row, then a button inside it, in 40 rows. How many ms does using one combined CSS selector per row save?', '600', 'One command saved per row.',
       ['Nested: 2 commands per row.', 'Combined: 1 command per row, so 1 saved.', eq('40 × 15 ms = 600 ms saved')], check=600, unit='ms')
K.calc('m', 'A component is nested 3 shadow roots deep. Each level needs a find for the host and a Get Shadow Root. How many commands before the final find?', '6', 'Two per level.',
       ['Per level: find host, get shadow root.', 'Three levels.', eq('3 × 2 = 6 commands, then one more to find the element')], check=6)
K.calc('h', 'Tab moves focus through fields in order. Focus is on field 3 of 9. After pressing Tab 4 times, which field has focus?', '7', 'Add the presses.',
       ['Each Tab moves one field forward.', 'Start at 3, press 4 times.', eq('3 + 4 = 7')], check=7)
K.calc('x', 'A results list should have 20 cards. find_elements runs 300 ms after the search, but cards arrive at 50 ms each starting at 100 ms. How many cards will it count?', '5', 'Count those that arrived by 300 ms.',
       ['Card k arrives at 100 + 50 × (k − 1) ms.', 'By 300 ms: cards arriving at 100, 150, 200, 250 and 300 ms.', eq('5 cards, not 20, so the test must wait for the full list')], check=5)

# ---------------------------------------------------------------- assignments
K.assign('firstmatch', 'e', 'Model find element and find elements',
         '<p>Write <code>find(elements, wanted, plural)</code>. <code>elements</code> is a list of tag names in page order. Return the list of positions that equal <code>wanted</code> when <code>plural</code> is True. When it is False return the first position, or the string <code>"no such element"</code>.</p>',
         '''
def find(elements, wanted, plural):
    # your code here
    pass
''', [('find(["h2", "input", "input", "a"], "input", True)', [1, 2]), ('find(["h2", "input", "input", "a"], "input", False)', 1), ('find(["h2", "a"], "input", True)', []), ('find(["h2", "a"], "input", False)', 'no such element')],
         '''
def find(elements, wanted, plural):
    hits = [i for i, tag in enumerate(elements) if tag == wanted]
    if plural:
        return hits
    return hits[0] if hits else "no such element"
''', 'Collect every matching position first, then decide what to return.', '<p>Both methods do the same search. They only differ in what they hand back, which is why a missing element is an error for one and an empty list for the other.</p>')
K.assign('xpscope', 'm', 'Fix the XPath trap',
         '<p>Write <code>scoped(xpath)</code>. When an XPath is used on an element it should search below that element. If it starts with <code>//</code>, return it with a dot in front. Leave every other XPath unchanged.</p>',
         '''
def scoped(xpath):
    # your code here
    pass
''', [('scoped("//a")', './/a'), ('scoped(".//a")', './/a'), ('scoped("input")', 'input'), ('scoped("//div[@id=\'x\']//span")', ".//div[@id='x']//span")],
         '''
def scoped(xpath):
    if xpath.startswith("//"):
        return "." + xpath
    return xpath
''', 'Only the very start matters.', '<p>The later <code>//</code> in the last example means any descendant of the div, which is fine. Only a leading <code>//</code> jumps to the document root.</p>')

K.must('One or many', 'find element returns the first match or raises no such element. find elements returns all matches or an empty list.')
K.must('Search context', 'You can search from the driver, from an element or from a shadow root. CSS from an element stays inside it.')
K.must('XPath trap', 'An XPath starting with // always starts at the document, even when called on an element. Use .// to search below the element.')
K.must('Shadow DOM', 'Find the host, get its shadow root, then search with a CSS selector. Chrome refuses XPath there.')
K.must('Active element', 'switchTo().activeElement() returns the focused element. Use it to test keyboard flow such as Tab order.')

T = K.topic(
    slug='finding-elements', topic='finding-elements',
    step=(3, 'Find and use elements', 'se-elements', 'Locators, finding elements, interacting with inputs, reading element information, select lists and file upload.', 'Beginner'),
    title='Finding elements: one, many, scoped and in shadow DOM', short='Finding elements', badge='3.2', minutes=40, added='2026-10-29',
    lead='Know exactly what find element and find elements return, search inside one part of a page without falling into the XPath trap, reach into shadow DOM components and find the focused element.',
    desc='find element and find elements with real runs in Java, Python and JavaScript, empty lists and NoSuchElementException, searching from an element, the // XPath trap, optimised single selectors, an animation of search scope, shadow roots with a real refused XPath, and the active element for keyboard tests.',
    summary='Singular and plural finds, scoped searches and the XPath trap, shadow DOM and the active element.',
    keywords=['find element', 'find elements', 'search context', 'shadow dom', 'shadow root', 'active element', 'xpath scope', 'nosuchelement'],
    recap='<p>find element returns the first match or raises, find elements returns all or an empty list. Searching from an element keeps CSS inside it, but an XPath starting with // still starts at the document. Shadow DOM needs host, shadow root and a CSS selector. The active element is the one with the focus.</p>')
