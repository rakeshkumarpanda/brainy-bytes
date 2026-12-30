# Chapter 4.3: the Actions API. Sources: selenium.dev documentation (Actions API, Mouse actions, Keyboard actions,
# Scroll wheel actions), the W3C WebDriver specification (Actions, input sources, ticks, Perform Actions and Release
# Actions), the binding sources in box/ (default move durations, clear and reset methods) and real runs on the Selenium
# test pages mouse_interaction.html, single_text_input.html and scrolling_tests/.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

MOUSE = tri('mouse', 'Double click, right click, hover, drag and drop, and move to a point', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.interactions.Actions;

public class Mouse {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/mouse_interaction.html");
        WebElement box = driver.findElement(By.id("clickable"));
        new Actions(driver).doubleClick(box).perform();  ## Build a chain, then perform() sends it to the browser in one request.
        System.out.println("double: " + driver.findElement(By.id("click-status")).getText());
        new Actions(driver).contextClick(box).perform();  ## A right click.
        System.out.println("right: " + driver.findElement(By.id("click-status")).getText());
        new Actions(driver).moveToElement(driver.findElement(By.id("hover"))).perform();  ## Move to the centre of the element. Nothing is clicked.
        System.out.println("hover: " + driver.findElement(By.id("move-status")).getText());
        WebElement from = driver.findElement(By.id("draggable"));
        WebElement to = driver.findElement(By.id("droppable"));
        new Actions(driver).dragAndDrop(from, to).perform();  ## Move to from, press, move to to, release.
        System.out.println("drag: " + driver.findElement(By.id("drop-status")).getText());
        new Actions(driver).moveToLocation(8, 12).perform();  ## A point measured from the top left of the viewport.
        System.out.println("at: " + driver.findElement(By.id("absolute-location")).getText());
        new Actions(driver).moveByOffset(13, 15).perform();  ## From wherever the pointer is now. The driver remembered it between chains.
        System.out.println("moved by: " + driver.findElement(By.id("absolute-location")).getText());
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.actions.action_builder import ActionBuilder
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/mouse_interaction.html")
box = driver.find_element(By.ID, "clickable")
ActionChains(driver).double_click(box).perform()  ## Build a chain, then perform() sends it to the browser in one request.
print("double:", driver.find_element(By.ID, "click-status").text)
ActionChains(driver).context_click(box).perform()  ## A right click.
print("right:", driver.find_element(By.ID, "click-status").text)
ActionChains(driver).move_to_element(driver.find_element(By.ID, "hover")).perform()  ## Move to the centre of the element. Nothing is clicked.
print("hover:", driver.find_element(By.ID, "move-status").text)
source = driver.find_element(By.ID, "draggable")
target = driver.find_element(By.ID, "droppable")
ActionChains(driver).drag_and_drop(source, target).perform()  ## Move to source, press, move to target, release.
print("drag:", driver.find_element(By.ID, "drop-status").text)
builder = ActionBuilder(driver)  ## The lower level builder. Python has no move_to_location on ActionChains.
builder.pointer_action.move_to_location(8, 12)  ## A point measured from the top left of the viewport.
builder.perform()
print("at:", driver.find_element(By.ID, "absolute-location").text)
ActionChains(driver).move_by_offset(13, 15).perform()  ## From wherever the pointer is now. The driver remembered it between chains.
print("moved by:", driver.find_element(By.ID, "absolute-location").text)
driver.quit()
''', js=r'''
const { Builder, Browser, By, Origin } = require('selenium-webdriver');

(async function mouse() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/mouse_interaction.html');
  const box = await driver.findElement(By.id('clickable'));
  await driver.actions().doubleClick(box).perform();  ## Build a chain, then perform() sends it to the browser in one request.
  console.log('double: ' + await driver.findElement(By.id('click-status')).getText());
  await driver.actions().contextClick(box).perform();  ## A right click.
  console.log('right: ' + await driver.findElement(By.id('click-status')).getText());
  await driver.actions().move({ origin: await driver.findElement(By.id('hover')) }).perform();  ## Move to the centre of the element. Nothing is clicked.
  console.log('hover: ' + await driver.findElement(By.id('move-status')).getText());
  const from = await driver.findElement(By.id('draggable'));
  const to = await driver.findElement(By.id('droppable'));
  await driver.actions().dragAndDrop(from, to).perform();  ## Move to from, press, move to to, release.
  console.log('drag: ' + await driver.findElement(By.id('drop-status')).getText());
  await driver.actions().move({ x: 8, y: 12 }).perform();  ## With no origin, x and y are measured from the top left of the viewport.
  console.log('at: ' + await driver.findElement(By.id('absolute-location')).getText());
  await driver.actions().move({ x: 13, y: 15, origin: Origin.POINTER }).perform();  ## From wherever the pointer is now. The driver remembered it between chains.
  console.log('moved by: ' + await driver.findElement(By.id('absolute-location')).getText());
  await driver.quit();
})();
''', expect='drag: dropped')

KEYS = tri('keys', 'Hold Shift, select all with the right modifier, and type into an element', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.Keys;
import org.openqa.selenium.Platform;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.interactions.Actions;

public class KeyboardActions {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/single_text_input.html");
        WebElement input = driver.findElement(By.id("textInput"));
        new Actions(driver)
            .keyDown(Keys.SHIFT)  ## Press Shift and keep holding it.
            .sendKeys("abc")  ## Goes to the element that has focus. The page focuses this box on load.
            .keyUp(Keys.SHIFT)  ## Let go of Shift.
            .sendKeys("def")
            .perform();
        System.out.println("typed: " + input.getAttribute("value"));
        Keys cmdCtrl = Platform.getCurrent().is(Platform.MAC) ? Keys.COMMAND : Keys.CONTROL;  ## Select all is Command A on a Mac and Control A elsewhere.
        new Actions(driver).keyDown(cmdCtrl).sendKeys("a").keyUp(cmdCtrl).sendKeys(Keys.BACK_SPACE).perform();
        System.out.println("after select all and delete: '" + input.getAttribute("value") + "'");
        new Actions(driver).sendKeys(input, "Selenium!").perform();  ## Clicks the element first, then types.
        System.out.println("typed into element: " + input.getAttribute("value"));
        driver.quit();
    }
}
''', py=r'''
import sys
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/single_text_input.html")
box = driver.find_element(By.ID, "textInput")
ActionChains(driver) \
    .key_down(Keys.SHIFT) \
    .send_keys("abc") \
    .key_up(Keys.SHIFT) \
    .send_keys("def") \
    .perform()  ## Shift is held for abc only. send_keys goes to the box that has focus.
print("typed:", box.get_attribute("value"))
cmd_ctrl = Keys.COMMAND if sys.platform == "darwin" else Keys.CONTROL  ## Select all is Command A on a Mac and Control A elsewhere.
ActionChains(driver).key_down(cmd_ctrl).send_keys("a").key_up(cmd_ctrl).send_keys(Keys.BACKSPACE).perform()
print("after select all and delete: '" + box.get_attribute("value") + "'")
ActionChains(driver).send_keys_to_element(box, "Selenium!").perform()  ## Clicks the element first, then types.
print("typed into element:", box.get_attribute("value"))
driver.quit()
''', js=r'''
const { Builder, Browser, By, Key } = require('selenium-webdriver');

(async function keyboard() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/single_text_input.html');
  const input = await driver.findElement(By.id('textInput'));
  await driver.actions()
    .keyDown(Key.SHIFT)  ## Press Shift and keep holding it.
    .sendKeys('abc')  ## Goes to the element that has focus. The page focuses this box on load.
    .keyUp(Key.SHIFT)  ## Let go of Shift.
    .sendKeys('def')
    .perform();
  console.log('typed: ' + await input.getAttribute('value'));
  const cmdCtrl = process.platform === 'darwin' ? Key.COMMAND : Key.CONTROL;  ## Select all is Command A on a Mac and Control A elsewhere.
  await driver.actions().keyDown(cmdCtrl).sendKeys('a').keyUp(cmdCtrl).sendKeys(Key.BACK_SPACE).perform();
  console.log("after select all and delete: '" + await input.getAttribute('value') + "'");
  await driver.actions().click(input).sendKeys('Selenium!').perform();  ## JavaScript has no send keys to element in actions, so click first, then type.
  console.log('typed into element: ' + await input.getAttribute('value'));
  await driver.quit();
})();
''', expect='typed: ABCdef')

WHEEL = tri('wheel', 'Scroll to an element, by an amount, and inside a frame', java=r'''
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.interactions.Actions;
import org.openqa.selenium.interactions.WheelInput;
import org.openqa.selenium.support.ui.WebDriverWait;

public class Wheel {
    static final String IN_VIEW = "const r = arguments[0].getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight;";

    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        JavascriptExecutor js = (JavascriptExecutor) driver;
        driver.get("https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame_out_of_view.html");
        WebElement frame = driver.findElement(By.tagName("iframe"));  ## The page starts with a 5000 px tall block, so the iframe is far below.
        System.out.println("frame in view before: " + js.executeScript(IN_VIEW, frame));
        new Actions(driver).scrollToElement(frame).perform();  ## Scroll until the bottom of the element is in view.
        System.out.println("frame in view after: " + js.executeScript(IN_VIEW, frame));
        driver.get("https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame_out_of_view.html");  ## Load it again. A refresh would keep the scroll position.
        new Actions(driver).scrollByAmount(0, 300).perform();  ## Like turning the wheel: 300 px down from the top left of the viewport.
        System.out.println("scrollY right after perform: " + js.executeScript("return window.scrollY"));
        new WebDriverWait(driver, Duration.ofSeconds(2)).until(d -> ((Number) js.executeScript("return window.scrollY")).intValue() >= 300);  ## The scroll can land after perform returns, so wait for it.
        System.out.println("scrollY after waiting: " + js.executeScript("return window.scrollY"));
        driver.get("https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame.html");
        WebElement inner = driver.findElement(By.tagName("iframe"));
        new Actions(driver).scrollFromOrigin(WheelInput.ScrollOrigin.fromElement(inner), 0, 200).perform();  ## Turn the wheel with the pointer over the frame, so the frame scrolls.
        driver.switchTo().frame(inner);
        new WebDriverWait(driver, Duration.ofSeconds(2)).until(d -> ((Number) js.executeScript("return window.scrollY")).intValue() > 0);
        System.out.println("frame scrollY: " + js.executeScript("return window.scrollY") + " of at most " + js.executeScript("return document.documentElement.scrollHeight - window.innerHeight"));
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.actions.wheel_input import ScrollOrigin
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait

IN_VIEW = "const r = arguments[0].getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight;"
driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame_out_of_view.html")
frame = driver.find_element(By.TAG_NAME, "iframe")  ## The page starts with a 5000 px tall block, so the iframe is far below.
print("frame in view before:", driver.execute_script(IN_VIEW, frame))
ActionChains(driver).scroll_to_element(frame).perform()  ## Scroll until the bottom of the element is in view.
print("frame in view after:", driver.execute_script(IN_VIEW, frame))
driver.get("https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame_out_of_view.html")  ## Load it again. A refresh would keep the scroll position.
ActionChains(driver).scroll_by_amount(0, 300).perform()  ## Like turning the wheel: 300 px down from the top left of the viewport.
print("scrollY right after perform:", driver.execute_script("return window.scrollY"))
WebDriverWait(driver, 2).until(lambda d: d.execute_script("return window.scrollY") >= 300)  ## The scroll can land after perform returns, so wait for it.
print("scrollY after waiting:", driver.execute_script("return window.scrollY"))
driver.get("https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame.html")
inner = driver.find_element(By.TAG_NAME, "iframe")
ActionChains(driver).scroll_from_origin(ScrollOrigin.from_element(inner), 0, 200).perform()  ## Turn the wheel with the pointer over the frame, so the frame scrolls.
driver.switch_to.frame(inner)
WebDriverWait(driver, 2).until(lambda d: d.execute_script("return window.scrollY") > 0)
print("frame scrollY:", driver.execute_script("return window.scrollY"), "of at most", driver.execute_script("return document.documentElement.scrollHeight - window.innerHeight"))
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

const IN_VIEW = 'const r = arguments[0].getBoundingClientRect(); return r.top >= 0 && r.bottom <= window.innerHeight;';
(async function wheel() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame_out_of_view.html');
  const frame = await driver.findElement(By.tagName('iframe'));  ## The page starts with a 5000 px tall block, so the iframe is far below.
  console.log('frame in view before: ' + await driver.executeScript(IN_VIEW, frame));
  await driver.actions().scroll(0, 0, 0, 0, frame).perform();  ## scroll(x, y, deltaX, deltaY, origin). With an element as origin and no delta, it scrolls the element into view.
  console.log('frame in view after: ' + await driver.executeScript(IN_VIEW, frame));
  await driver.get('https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame_out_of_view.html');  ## Load it again. A refresh would keep the scroll position.
  await driver.actions().scroll(0, 0, 0, 300).perform();  ## Like turning the wheel: 300 px down from the top left of the viewport.
  console.log('scrollY right after perform: ' + await driver.executeScript('return window.scrollY'));
  await driver.wait(async () => (await driver.executeScript('return window.scrollY')) >= 300, 2000);  ## The scroll can land after perform returns, so wait for it.
  console.log('scrollY after waiting: ' + await driver.executeScript('return window.scrollY'));
  await driver.get('https://www.selenium.dev/selenium/web/scrolling_tests/frame_with_nested_scrolling_frame.html');
  const inner = await driver.findElement(By.tagName('iframe'));
  await driver.actions().scroll(0, 0, 0, 200, inner).perform();  ## Turn the wheel with the pointer over the frame, so the frame scrolls.
  await driver.switchTo().frame(inner);
  await driver.wait(async () => (await driver.executeScript('return window.scrollY')) > 0, 2000);
  console.log('frame scrollY: ' + await driver.executeScript('return window.scrollY') + ' of at most ' + await driver.executeScript('return document.documentElement.scrollHeight - window.innerHeight'));
  await driver.quit();
})();
''', expect='frame in view after: ')

PAYLOAD = '''{"actions": [
  {"type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"},
   "actions": [
     {"type": "pointerMove", "duration": 250, "x": 0, "y": 0, "origin": {"element-6066-...": "...e.3"}},
     {"type": "pointerDown", "duration": 0, "button": 0},
     {"type": "pointerMove", "duration": 250, "x": 0, "y": 0, "origin": {"element-6066-...": "...e.4"}},
     {"type": "pointerUp", "duration": 0, "button": 0}]},
  {"type": "key", "id": "key",
   "actions": [
     {"type": "pause", "duration": 0}, {"type": "pause", "duration": 0},
     {"type": "pause", "duration": 0}, {"type": "pause", "duration": 0}]}
]}'''

K.lesson('mouse', 'How actions work, and the mouse', f'''
<h3>What a click cannot say</h3>
<p>For most things two commands are enough: click and type. With them you can fill in every form and press every button. But watch somebody at a computer for five minutes. They move the mouse over a menu so that it folds open, without clicking. They take hold of a card and pull it into another column. They click twice on a name to change it. They keep Shift pressed while choosing ten photos. They turn the wheel. None of this can be expressed with &ldquo;click&rdquo; and &ldquo;type&rdquo;.</p>
<p>For this Selenium has a second, more precise language. In it you no longer say &ldquo;press the button&rdquo; but describe what the hand does: go there, press, keep pressed, go over there, let go. It is called the Actions API.</p>
<h3>The instruction sheet for a puppet player</h3>
<p>Imagine a puppet theatre. A player holds a puppet with two hands. For a new piece she gets a sheet with two lines, one for the left hand and one for the right. Underneath each other there is always what happens at the same time. In the first column the left hand lifts the puppet and the right one rests. In the second the left hand holds still and the right pulls the string. Only when both have finished their column do they go on to the next. If one of them has something slow to do, the other waits.</p>
<p>Before the performance she writes the sheet in full. Only then does the curtain rise, and everything runs as it is written there, without anybody calling something in from the side.</p>
<p>An action chain is exactly such a sheet. You write down the steps one after the other, and as long as you are writing, nothing happens in the browser. Only when <code>perform()</code> comes does the curtain go up, and the entire sheet is sent over in one piece.</p>
{src('js', PAYLOAD, 'POST /session/{id}/actions')}
<p>This is a real sheet, as Python sent it for &ldquo;pull this onto that&rdquo;. Do not let the brackets confuse you. There are two lines, one for the mouse (&ldquo;pointer&rdquo;) and one for the keyboard (&ldquo;key&rdquo;). The mouse goes to the first element, presses, goes to the second, lets go. Those are four columns. The keyboard has nothing to do, so four times it says &ldquo;pause&rdquo;, so that both lines are of the same length. Each column is called a tick, and it lasts as long as the slowest thing in it.</p>
{viz('se-ticks')}
<p>Under &ldquo;Chain&rdquo; you choose the sheet. Leave it on &ldquo;Drag and drop&rdquo; and go through step by step. You see the column that is being played and next to it how long it takes. With &ldquo;Pointer move duration (ms)&rdquo; you decide how slowly the mouse travels. Set it to 0 once. Then the mouse no longer travels at all but is suddenly somewhere else. Some pages that react to dragging do not notice this. They are waiting for a movement, and there wasn&rsquo;t one.</p>
<p>After that choose &ldquo;Shift plus a and b&rdquo;. There Shift goes down in the first column and comes up again in the last. Everything in between happens with Shift held down.</p>
{MOUSE}
<p>Six sheets one after the other, and the practice page writes down after each what it has noticed. A double click, a right click, a hover, a drag. Then come two that have nothing to do with an element. First the mouse goes to the point 8 to the right and 12 down, measured from the top left-hand corner of the window. Then 13 further to the right and 15 further down, from where it is now. In the output it says <code>21, 27</code>. Do the sum: 8 plus 13 and 12 plus 15.</p>
<p>From this you can learn something that is easily overlooked. The mouse stays where it was, even after the sheet has been played. The next one begins there. The same goes for keys and buttons that you have pressed and never released. If a drag gets stuck in the middle, the button remains pressed, and the next test takes the whole page along with it. There is a command for that which lets go of everything.</p>
{table(['Mouse action', 'Java', 'Python', 'JavaScript'], [
    ['Double click', '<code>doubleClick(el)</code>', '<code>double_click(el)</code>', '<code>doubleClick(el)</code>'],
    ['Right click', '<code>contextClick(el)</code>', '<code>context_click(el)</code>', '<code>contextClick(el)</code>'],
    ['Hover', '<code>moveToElement(el)</code>', '<code>move_to_element(el)</code>', '<code>move({{origin: el}})</code>'],
    ['Press and hold', '<code>clickAndHold(el)</code>', '<code>click_and_hold(el)</code>', '<code>press()</code>'],
    ['Drag and drop', '<code>dragAndDrop(a, b)</code>', '<code>drag_and_drop(a, b)</code>', '<code>dragAndDrop(a, b)</code>'],
    ['Point in the viewport', '<code>moveToLocation(x, y)</code>', '<code>ActionBuilder</code> then <code>move_to_location(x, y)</code>', '<code>move({{x, y}})</code>'],
    ['From the current point', '<code>moveByOffset(x, y)</code>', '<code>move_by_offset(x, y)</code>', '<code>move({{x, y, origin: Origin.POINTER}})</code>'],
    ['Release everything', '<code>((RemoteWebDriver) driver).resetInputState()</code>', '<code>ActionBuilder(driver).clear_actions()</code>', '<code>actions().clear()</code>']])}
<p>One question remains: what do you check after dragging. Not whether the command ran without an error, because it nearly always does. Look at whether the card is in the new column and no longer in the old one. And then reload the page and look again. Many boards show the card in its new place at once and only then send it to the server. If the sending fails, the card jumps back when it is next loaded, and the person who moved it has long since gone home.</p>
<p>You don&rsquo;t need to learn the table by heart. Notice two rows. &ldquo;Press and hold&rdquo; together with a movement and &ldquo;release&rdquo; is the drag, taken apart into its pieces. And the last row is the one that you will look for on the day when something is sticking.</p>
{note('A pointer move has a duration. In the bindings used here, Python uses 250 ms by default and JavaScript 100 ms. Some drag libraries ignore a move that takes 0 ms, so if a drag does nothing, try a chain with a longer move.', 'tip')}
{scene('a Kanban board', '<p>A task board lets a user drag a card from To do to Done. element.click() cannot express that. The test finds the card and the Done column, calls drag and drop, then checks that the card is now inside the Done column. When the board is built with a library that needs several mouse moves, the test builds the chain by hand: click and hold the card, move by an offset, move to the column, release.</p>')}
<p>The last sentence of the scene happens more often than one would like. The ready-made &ldquo;drag from here to there&rdquo; is a very short sheet. Many drag programs, however, first want to see that the thing has been moved a few pixels before they believe that somebody means it seriously. Otherwise every shaky click would tear something loose. So you write the sheet yourself: press, move ten to the right, then to the target, let go.</p>
<h3>Hovering, and why the menu closes again</h3>
<p>A menu that opens when the mouse comes near is a small test of patience. You go over it, it folds open, and you want to click on an entry. If you write two sheets for this, the mouse is still where it was in between, so that is fine. It becomes difficult when on the way from the menu to the entry the mouse crosses a gap. Then the menu shuts. People get annoyed by this too, by the way. If your test fails at such a menu, try it with your own hand once before you change the test.</p>
<p>And think of those who have no mouse. On a telephone there is no hovering. If a menu can only be reached by hovering, that is worth a note to the team.</p>
''', kw=['actions api', 'action chains', 'perform', 'ticks', 'input source', 'double click', 'context click', 'right click', 'hover', 'drag and drop', 'move to element', 'move by offset', 'release actions'])

K.lesson('keyboard', 'Keyboard actions', f'''
<h3>The foot in the door</h3>
<p>You are carrying crates from the car into the house, and the door closes by itself. So you put your foot in it. While your foot is there, you can carry in as many crates as you like. When you are finished, you take it away. If you forget to and go to the kitchen, well, with a foot that would be difficult. With a key it is easy.</p>
<p>Shift, Control and Command are such feet. They do nothing on their own. They are held down while something else happens, and afterwards they are let go. For this there are two commands, one for pressing and one for releasing, and in between comes the rest.</p>
{KEYS}
<p>The first sheet: Shift down, <code>abc</code>, Shift up, <code>def</code>. In the field there is <code>ABCdef</code>. You see exactly when the foot was in the door.</p>
<p>The second one does what you do a hundred times a day: select everything and delete it. For selecting you hold Control and press A. On a Mac it is Command. That is why the program first asks which computer it is running on. If you leave this out, the test runs on your computer and not on your colleague&rsquo;s, and what makes it nasty is that it does not fail there. It types an &ldquo;a&rdquo; into the field and goes on.</p>
<p>The third types into a particular element. It is clicked on first, so that the cursor is there.</p>
{table(['Key method', 'What it does'], [
    ['keyDown(key)', 'Press a key and keep it down. Meant for modifier keys.'],
    ['keyUp(key)', 'Release it. Forget this and the key stays down for the next chain.'],
    ['sendKeys(text)', 'Type into whatever has focus, one key down and key up per character.'],
    ['sendKeys(element, text)', 'Click the element first, then type. Java and Python only.']])}
<p>The second row contains the mistake that everybody makes once. Whoever forgets <code>keyUp</code> leaves Shift pressed. The next sheet begins with it, and suddenly all names are in capitals, or a click opens a new window, because Shift and click means that. The cause is in a different test from the effect. So write the release at once, as soon as you write the pressing, and only then what is to come in between.</p>
{note('Actions type into the focused element. If nothing has focus, the keys go to the page body and the test seems to type into nothing. Element sendKeys focuses the element itself, which is why it is the better choice for plain typing.', 'warn')}
<p>Remember the difference between the two ways of typing. The <code>sendKeys</code> of an element says: into this field. The <code>sendKeys</code> on a sheet says: press these keys, whoever is listening. For filling in forms the first is right. The second is for the cases in which it is precisely about the keyboard: a shortcut, a game, a page that you want to operate without a mouse.</p>
<p>This is a good opportunity for a test that is missing in most projects. Write a sheet that does nothing but press Tab several times, and after each press ask which element has the focus. You know the question from chapter 3.2. Then you have a check of whether a person without a mouse gets through your form, and it is made of keys and nothing else.</p>
''', kw=['keyboard actions', 'key down', 'key up', 'shift', 'control', 'command', 'select all', 'send keys', 'special keys', 'unicode keys'])

K.lesson('wheel', 'Scroll wheel actions', f'''
<h3>The roll with the river on it</h3>
<p>In a small museum there is a map of a river. It is eleven metres long and one hand wide, and nobody could lay it out on a table. So it has been wound onto two rollers. You see a section through a pane of glass, and with a crank you turn it on. Whoever is looking for a bridge turns until the bridge appears in the pane.</p>
<p>A long page is such a map, and the window is the pane. Things that are further down exist, but they are not in the picture at the moment. For ordinary clicks this need not worry you, because Selenium turns the crank itself before it presses. But sometimes the turning is the very thing that matters. A page that loads new pictures when you come to the bottom needs somebody who turns the crank.</p>
{WHEEL}
<p>There are three attempts, and it is worth reading them one by one.</p>
<p>In the first a frame is far below, underneath an empty block 5,000 pixels high. &ldquo;In view before: false&rdquo;, then the wheel is turned until it is there, &ldquo;in view after: true&rdquo;. Here you name the destination and not the distance.</p>
<p>In the second it is the other way round, a distance and no destination: 300 pixels down. Then the program asks at once where the page is. In Python and JavaScript the answer was 0 and in Java 300. After waiting, all three say 300. This is not a difference between the languages. It is the race from chapter 4.1. The crank has been turned, and the map needs a moment until it has followed. On another day the numbers might be distributed differently. So after turning wait until it has arrived, just as after a click.</p>
<p>In the third the wheel is turned over a frame. Here it depends on where the mouse is, exactly as with a real wheel. If it is over the small box, the small box rolls. 200 pixels were requested, and it moved 118, because there was no more there. The map was at its end.</p>
{table(['Wheel action', 'Java', 'Python', 'JavaScript'], [
    ['Into view', '<code>scrollToElement(el)</code>', '<code>scroll_to_element(el)</code>', '<code>scroll(0, 0, 0, 0, el)</code>'],
    ['By an amount', '<code>scrollByAmount(0, 300)</code>', '<code>scroll_by_amount(0, 300)</code>', '<code>scroll(0, 0, 0, 300)</code>'],
    ['From an element', '<code>scrollFromOrigin(ScrollOrigin.fromElement(el), 0, 200)</code>', '<code>scroll_from_origin(ScrollOrigin.from_element(el), 0, 200)</code>', '<code>scroll(0, 0, 0, 200, el)</code>']])}
<p>For most cases you need the first row. The second is for pages that load more. The third is for a list with a scroll bar of its own inside the page, and that is the one which you will curse if you don&rsquo;t know it, because the page rolls and the list stands still.</p>
{scene('an endless product feed', '<p>A shop loads 20 more products each time the user reaches the bottom of the list. The test counts the products, scrolls the last one into view with the wheel, waits until the count grows, and repeats until it finds the product it needs. Scrolling with JavaScript would move the page without firing the wheel events some feeds listen for, so the wheel action is closer to a real user.</p>')}
<p>You also don&rsquo;t always need the wheel in order to see something far down. An ordinary click fetches the element into view by itself, and reading a text works even when it is outside the pane. So before you write a scroll, ask yourself what it is for. If the answer is &ldquo;so that Selenium can find it&rdquo;, leave it out. If the answer is &ldquo;because the page does something when somebody scrolls&rdquo;, you need it.</p>
<p>In this scene there is a loop, and a loop needs a way out. If the product you are looking for isn&rsquo;t there at all, the test would turn the crank until the evening. So count along, and stop if after turning there are no more products than before. This is also the way in which you recognise the end of the list.</p>
{ladder(
    '<p>Actions let a test do what a person does with a mouse and keyboard: double click, right click, hover, drag, hold Shift and scroll.</p>',
    '<p>Build a chain, then call perform(). Each device is an input source. The browser runs the steps tick by tick, and waits for the slowest step in each tick.</p>',
    '<p>Perform Actions takes a list of input sources, each with a list of actions. Pointer moves have durations and origins: the viewport, the current pointer or an element centre. The driver keeps the input state between calls until Release Actions resets it.</p>',
    '<p>Because a whole chain is one request, timing inside it is exact and does not suffer from network delay between steps. Moves with a duration are broken into several pointer events, which is what some drag and drop and drawing libraries need.</p>')}
<h3>A second example: the bicycle workshop in Girona</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Núria repairs bicycles in Girona, in the north-east of Catalonia. For every bicycle there is a card on a board on the screen, with the columns &ldquo;Arrived&rdquo;, &ldquo;On the stand&rdquo; and &ldquo;Finished&rdquo;. Her partner Pau built the board, and she pulls the cards across with her fingers or the mouse. When a card arrives under &ldquo;Finished&rdquo;, the customer gets a message.</p>
<p>Pau writes a test: pull the card of the red racing bike to &ldquo;Finished&rdquo; and check whether it is there. He takes the ready-made command. No error is reported, and the card is still where it was. He tries it by hand, and it works. He tries it again with the program, and it doesn&rsquo;t.</p>
<p>He gets a piece of paper and has Núria pull a card very slowly while he writes along: press, the card doesn&rsquo;t move yet, a little to the right, now it comes loose, across, let go. &ldquo;It has to come loose,&rdquo; she says, &ldquo;otherwise I would push something over each time I tap on it to read it.&rdquo; That was in fact her own request, two years ago. He writes the sheet by hand, with a small movement at the beginning. The card goes across.</p>
<p>A few weeks later the test is green and Núria is annoyed. Three customers have come to fetch bicycles that were still on the stand. She had pulled the cards of other bicycles around, and the message had gone out even so. Pau looks at the log and sees that she had wanted to put a card in &ldquo;On the stand&rdquo;, and the wheel had moved in between. She had had it hanging in the air when the column rolled away under it, and it fell into the one next to it.</p>
<p>He writes a second test. It holds a card, turns the wheel and lets go, and then checks in which column it has ended up. It is red. He corrects it so that the board stands still while a card is in the air, and it turns green. And because he is at it, he builds in that the message goes out only two minutes after a card has been put down. &ldquo;You didn&rsquo;t test the pulling,&rdquo; says Núria. &ldquo;You tested my hand.&rdquo; He writes that above the test as a comment.</p>
<h3>A wrong belief: with actions, a test becomes more realistic, so I use them everywhere</h3>
<p>It is true that a sheet describes more precisely what a hand does. But the ordinary click does that too, and in addition it checks whether the button can be seen, whether it is covered and whether it is there at all. On a sheet nobody asks. The mouse goes to a point and presses, whatever is lying there. If a banner is lying over it, you press the banner, and the sheet reports success. So take the ordinary commands for ordinary things, and the sheets for what really needs a hand.</p>
<h3>What you should take with you</h3>
<p>With <code>click</code> and <code>sendKeys</code> you get through most of the day. For dragging, hovering, double clicks, held keys and the wheel you write a sheet, and only with <code>perform</code> does the curtain rise. Each device has its line, and what stands underneath each other happens at the same time. Mouse and keys stay as you left them, so let go of whatever you have pressed. And after turning the wheel, wait until the page has arrived.</p>
<p>Something for today: pull something across on a page, a file, a card, a slider, and do it as slowly as you can. Write down each movement as a line, for the mouse and for the keyboard. Then you will know at which point the page believes you, and you will have written your first sheet.</p>
''', kw=['scroll', 'wheel', 'scroll to element', 'scroll by amount', 'scroll from origin', 'infinite scroll', 'scroll origin'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'When does an action chain reach the browser?', ['When each step is added', 'When perform() is called', 'When the test ends', 'When the page loads'], 1,
       'Building is local.', 'The chain is built in your code and sent in one request when perform() is called.')
K.quiz('e', 'Which action opens a right click menu?', ['doubleClick', 'contextClick', 'clickAndHold', 'moveToElement'], 1,
       'Context menu.', 'contextClick, or context_click in Python, is a right click.')
K.quiz('e', 'Which action hovers over an element without clicking it?', ['click', 'moveToElement', 'dragAndDrop', 'sendKeys'], 1,
       'Only move.', 'moveToElement moves the pointer to the centre of the element and presses nothing.')
K.quiz('m', 'In the payload for drag and drop, why does the key source have four pauses?', ['To slow the drag down', 'So every input source has the same number of ticks', 'Because Shift is pressed', 'It is a bug'], 1,
       'Ticks line up by column.', 'The binding pads every input source so that each has one action per tick.')
K.quiz('m', 'A tick has a pointer move of 250 ms and a key pause of 0 ms. How long does the tick last?', ['0 ms', '125 ms', '250 ms', '250 ms plus network time'], 2,
       'The slowest one.', 'A tick lasts as long as its longest action.')
K.quiz('m', 'You call key down Shift and never key up. What happens to the next chain?', ['Shift is released automatically', 'Shift is still held', 'An error is raised', 'The page reloads'], 1,
       'The driver keeps input state.', 'Pressed keys stay down until released or until Release Actions resets the state.')
K.quiz('m', 'In the run, move to location (8, 12) and then move by offset (13, 15). Where is the pointer?', ['13, 15', '8, 12', '21, 27', '0, 0'], 2,
       'Add them.', 'Move by offset starts from the current position: 8 + 13 and 12 + 15.')
K.quiz('h', 'scroll by amount returned, but window.scrollY was still 0. What should the test do?', ['Fail', 'Wait until scrollY reaches the target', 'Scroll again', 'Use a bigger number'], 1,
       'It is a change on the page.', 'The scroll can land just after perform() returns, so wait for the result like any other change.')
K.quiz('h', 'Which actions method types into the element that already has focus?', ['sendKeys(text)', 'sendKeys(element, text)', 'keyDown(text)', 'click(text)'], 0,
       'No element given.', 'Without an element, keys go to whatever has focus.')
K.quiz('x', 'A list scrolls inside its own box. Which wheel action scrolls the list and not the page?', ['scroll by amount', 'scroll from origin with the list as origin', 'scroll to element on the page body', 'move by offset'], 1,
       'Where is the pointer?', 'The wheel scrolls whatever is under the pointer, so start from the list element.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A drag and drop chain has ticks of 250, 0, 250 and 0 ms. How long does the chain take at least, in ms?', '500', 'Add the ticks.',
       ['Tick 1 moves to the source: 250 ms.', 'Tick 2 presses, tick 4 releases: 0 ms each.', eq('250 + 0 + 250 + 0 = 500 ms')], check=500, unit='ms')
K.calc('e', 'How many key actions does send_keys("abc") add to the key source?', '6', 'Down and up.',
       ['Each character is one key down and one key up.', 'There are 3 characters.', eq('3 × 2 = 6 actions')], check=6)
K.calc('m', 'A chain holds Shift, types "ab" and releases Shift. How many ticks does it have?', '6', 'Count the key actions.',
       ['Shift down: 1.', 'a and b: 2 actions each, so 4.', eq('1 + 4 + 1 = 6 ticks')], check=6)
K.calc('m', 'The pointer is at (8, 12). You move by offset (13, 15) and then by (−5, 10). Where is the pointer x?', '16', 'Add offsets.',
       ['After the first move x is 8 + 13 = 21.', 'Then 21 − 5.', eq('x = 16')], check=16)
K.calc('h', 'An element is 202 px wide and its left edge is at x = 18. Move to element puts the pointer at the centre. What is the x of the pointer?', '119', 'Half the width.',
       ['Half of 202 is 101.', 'The centre is the left edge plus half the width.', eq('18 + 101 = 119')], check=119)
K.calc('x', 'A feed loads 20 products each time you reach the bottom. A test needs product number 95 and starts with 20 loaded. How many wheel scrolls to the bottom does it need, at least?', '4', 'Loads of 20.',
       ['After n loads there are 20 + 20n products.', 'Need 20 + 20n ≥ 95, so 20n ≥ 75.', eq('n ≥ 3.75, so n = 4')], check=4)

# ---------------------------------------------------------------- assignments
K.assign('ticklen', 'e', 'How long does a chain take?',
         '<p>Write <code>chain_ms(sources)</code>. <code>sources</code> is a list of input sources, and each source is a list of durations in ms, one per tick. All sources have the same length. Return the total time: the sum, over ticks, of the longest duration in that tick.</p>',
         '''
def chain_ms(sources):
    # your code here
    pass
''', [('chain_ms([[250, 0, 250, 0], [0, 0, 0, 0]])', 500), ('chain_ms([[100], [300]])', 300), ('chain_ms([[0, 0, 0]])', 0)],
         '''
def chain_ms(sources):
    total = 0
    for tick in zip(*sources):
        total += max(tick)
    return total
''', 'zip(*sources) gives one tuple per tick.', '<p>This is the rule from the W3C spec: all actions in a tick run together, and the tick ends when the slowest is done.</p>')
K.assign('keyseq', 'm', 'Turn text into key actions',
         '<p>Write <code>key_actions(text, shift)</code>. Return the list of key actions a binding sends for typing <code>text</code>. Each character becomes <code>("keyDown", ch)</code> then <code>("keyUp", ch)</code>. If <code>shift</code> is True, the list starts with <code>("keyDown", "SHIFT")</code> and ends with <code>("keyUp", "SHIFT")</code>.</p>',
         '''
def key_actions(text, shift):
    # your code here
    pass
''', [('key_actions("ab", False)', [('keyDown', 'a'), ('keyUp', 'a'), ('keyDown', 'b'), ('keyUp', 'b')]),
      ('key_actions("a", True)', [('keyDown', 'SHIFT'), ('keyDown', 'a'), ('keyUp', 'a'), ('keyUp', 'SHIFT')]),
      ('key_actions("", False)', [])],
         '''
def key_actions(text, shift):
    out = []
    if shift:
        out.append(("keyDown", "SHIFT"))
    for ch in text:
        out.append(("keyDown", ch))
        out.append(("keyUp", ch))
    if shift:
        out.append(("keyUp", "SHIFT"))
    return out
''', 'Add Shift down first and Shift up last.', '<p>The real payload uses the code point U+E008 in place of the word SHIFT, as the run on this page showed.</p>')

K.must('Build then perform', 'An action chain is sent in one request when perform() is called. Nothing happens before that.')
K.must('Ticks', 'Each input source has one action per tick. A tick lasts as long as its slowest action.')
K.must('Mouse', 'doubleClick, contextClick, moveToElement, clickAndHold, dragAndDrop, moveByOffset. The driver remembers the pointer position between chains.')
K.must('Keyboard', 'keyDown and keyUp for modifiers, sendKeys for text. Use Command on a Mac and Control elsewhere. Release every key you press.')
K.must('Wheel', 'scrollToElement, scrollByAmount, scrollFromOrigin. Wait for the scroll result, because it can land after perform() returns.')

T = K.topic(
    slug='actions', topic='actions',
    step=(4, 'Synchronise and control', 'se-control', 'Waits, windows, tabs, frames and alerts, the Actions API, JavaScript, cookies and print.', 'Intermediate'),
    title='The Actions API: mouse, keyboard and wheel', short='Actions API', badge='4.3', minutes=55, added='2026-10-29',
    lead='Do what a person does with a mouse, a keyboard and a scroll wheel: double click, right click, hover, drag and drop, hold Shift, and scroll inside a page or a frame.',
    desc='How action chains become one Perform Actions request with input sources and ticks, an animation of real payloads, mouse actions with real runs in Java, Python and JavaScript, keyboard actions with modifiers and select all, scroll wheel actions, and release actions.',
    summary='Mouse, keyboard and wheel actions, and how a chain becomes ticks.',
    keywords=['actions', 'action chains', 'mouse', 'keyboard', 'drag and drop', 'hover', 'double click', 'right click', 'scroll', 'wheel', 'ticks'],
    recap='<p>Build a chain of actions and call perform() to send it in one request. Each input source has one action per tick, and a tick lasts as long as its slowest action. Use mouse actions for hover, double click, right click and drag, key down and key up for modifiers, and wheel actions for scrolling. Wait for the result of a scroll, and release every key you press.</p>')
