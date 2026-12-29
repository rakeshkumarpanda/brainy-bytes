# Chapter 4.2: windows and tabs, frames and iframes, and JavaScript alerts. Sources: selenium.dev documentation
# (Working with windows and tabs, Working with IFrames and frames, JavaScript alerts, prompts and confirmations,
# Browser options unhandledPromptBehavior), the W3C WebDriver specification (window handles, Switch To Frame,
# Switch To Parent Frame, user prompts) and real runs on the Selenium test pages xhtmlTest.html, iframes.html,
# iframeWithIframe.html and alerts.html.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

WIN = tri('windows', 'Follow a link into a new window, come back, open a new tab', java=r'''
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WindowType;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

public class Windows {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/xhtmlTest.html");
        String original = driver.getWindowHandle();  ## The id of the current window. It stays the same for the whole session.
        System.out.println("windows at start: " + driver.getWindowHandles().size());
        driver.findElement(By.name("windowTwo")).click();  ## This link has target="_blank", so it opens a new window.
        new WebDriverWait(driver, Duration.ofSeconds(2)).until(ExpectedConditions.numberOfWindowsToBe(2));  ## Wait until the second window exists.
        for (String handle : driver.getWindowHandles()) {  ## Every open window, in the order they were opened.
            if (!handle.equals(original)) driver.switchTo().window(handle);  ## Switch to the one that is not the original.
        }
        System.out.println("new window: " + driver.getTitle());
        driver.close();  ## Close only this window.
        driver.switchTo().window(original);  ## Switch back, or the next command fails with no such window.
        System.out.println("back to: " + driver.getTitle());
        driver.switchTo().newWindow(WindowType.TAB);  ## Selenium 4: open a new tab and switch to it in one step.
        driver.get("https://www.selenium.dev/selenium/web/resultPage.html");
        System.out.println("new tab: " + driver.getTitle() + ", windows: " + driver.getWindowHandles().size());
        driver.quit();  ## Closes every window and tab at once.
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/xhtmlTest.html")
original = driver.current_window_handle  ## The id of the current window. It stays the same for the whole session.
print("windows at start:", len(driver.window_handles))
driver.find_element(By.NAME, "windowTwo").click()  ## This link has target="_blank", so it opens a new window.
WebDriverWait(driver, 2).until(EC.number_of_windows_to_be(2))  ## Wait until the second window exists.
for handle in driver.window_handles:  ## Every open window, in the order they were opened.
    if handle != original:
        driver.switch_to.window(handle)  ## Switch to the one that is not the original.
print("new window:", driver.title)
driver.close()  ## Close only this window.
driver.switch_to.window(original)  ## Switch back, or the next command fails with no such window.
print("back to:", driver.title)
driver.switch_to.new_window("tab")  ## Selenium 4: open a new tab and switch to it in one step.
driver.get("https://www.selenium.dev/selenium/web/resultPage.html")
print("new tab:", driver.title + ", windows:", len(driver.window_handles))
driver.quit()  ## Closes every window and tab at once.
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

(async function windows() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/xhtmlTest.html');
  const original = await driver.getWindowHandle();  ## The id of the current window. It stays the same for the whole session.
  console.log('windows at start: ' + (await driver.getAllWindowHandles()).length);
  await driver.findElement(By.name('windowTwo')).click();  ## This link has target="_blank", so it opens a new window.
  await driver.wait(async () => (await driver.getAllWindowHandles()).length === 2, 2000);  ## Wait until the second window exists.
  for (const handle of await driver.getAllWindowHandles()) {  ## Every open window, in the order they were opened.
    if (handle !== original) await driver.switchTo().window(handle);  ## Switch to the one that is not the original.
  }
  console.log('new window: ' + await driver.getTitle());
  await driver.close();  ## Close only this window.
  await driver.switchTo().window(original);  ## Switch back, or the next command fails with no such window.
  console.log('back to: ' + await driver.getTitle());
  await driver.switchTo().newWindow('tab');  ## Selenium 4: open a new tab and switch to it in one step.
  await driver.get('https://www.selenium.dev/selenium/web/resultPage.html');
  console.log('new tab: ' + await driver.getTitle() + ', windows: ' + (await driver.getAllWindowHandles()).length);
  await driver.quit();  ## Closes every window and tab at once.
})();
''', expect='back to: XHTML Test Page')

FRAMES = tri('frames', 'Switch into an iframe three ways and back out', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class Frames {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/iframes.html");
        System.out.println("email boxes seen from the top: " + driver.findElements(By.id("email")).size());  ## The form lives inside the iframe, so the top document sees none.
        WebElement frame = driver.findElement(By.id("iframe1"));
        driver.switchTo().frame(frame);  ## 1. Switch with a WebElement: the most flexible way.
        System.out.println("by element: " + driver.findElement(By.id("email")).getAttribute("type"));
        driver.switchTo().defaultContent();  ## Leave the frame: back to the top document.
        driver.switchTo().frame("iframe1-name");  ## 2. Switch with the frame name or id.
        System.out.println("by name: " + driver.findElements(By.id("email")).size() + " email box");
        driver.switchTo().defaultContent();
        driver.switchTo().frame(0);  ## 3. Switch with an index: the first frame of the page.
        System.out.println("title inside the frame: " + driver.getTitle());  ## Get Title always reports the top level page, even from inside a frame.
        driver.switchTo().defaultContent();
        System.out.println("heading: " + driver.findElement(By.id("iframe_page_heading")).getText());  ## Outside elements are reachable again.
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/iframes.html")
print("email boxes seen from the top:", len(driver.find_elements(By.ID, "email")))  ## The form lives inside the iframe, so the top document sees none.
frame = driver.find_element(By.ID, "iframe1")
driver.switch_to.frame(frame)  ## 1. Switch with a WebElement: the most flexible way.
print("by element:", driver.find_element(By.ID, "email").get_attribute("type"))
driver.switch_to.default_content()  ## Leave the frame: back to the top document.
driver.switch_to.frame("iframe1-name")  ## 2. Switch with the frame name or id.
print("by name:", len(driver.find_elements(By.ID, "email")), "email box")
driver.switch_to.default_content()
driver.switch_to.frame(0)  ## 3. Switch with an index: the first frame of the page.
print("title inside the frame:", driver.title)  ## Get Title always reports the top level page, even from inside a frame.
driver.switch_to.default_content()
print("heading:", driver.find_element(By.ID, "iframe_page_heading").text)  ## Outside elements are reachable again.
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

(async function frames() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/iframes.html');
  console.log('email boxes seen from the top: ' + (await driver.findElements(By.id('email'))).length);  ## The form lives inside the iframe, so the top document sees none.
  const frame = await driver.findElement(By.id('iframe1'));
  await driver.switchTo().frame(frame);  ## 1. Switch with a WebElement: the most flexible way.
  console.log('by element: ' + await driver.findElement(By.id('email')).getAttribute('type'));
  await driver.switchTo().defaultContent();  ## Leave the frame: back to the top document.
  await driver.switchTo().frame(await driver.findElement(By.name('iframe1-name')));  ## 2. JavaScript has no switch by name string, so find the frame by its name first.
  console.log('by name: ' + (await driver.findElements(By.id('email'))).length + ' email box');
  await driver.switchTo().defaultContent();
  await driver.switchTo().frame(0);  ## 3. Switch with an index: the first frame of the page.
  console.log('title inside the frame: ' + await driver.getTitle());  ## Get Title always reports the top level page, even from inside a frame.
  await driver.switchTo().defaultContent();
  console.log('heading: ' + await driver.findElement(By.id('iframe_page_heading')).getText());  ## Outside elements are reachable again.
  await driver.quit();
})();
''', expect='heading: This is the heading')

ALERTS = tri('alerts', 'Alert, confirm, prompt, a slow alert and one left open', java=r'''
import java.time.Duration;
import org.openqa.selenium.Alert;
import org.openqa.selenium.By;
import org.openqa.selenium.UnhandledAlertException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

public class Alerts {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        WebDriverWait wait = new WebDriverWait(driver, Duration.ofSeconds(2));
        driver.get("https://www.selenium.dev/selenium/web/alerts.html");
        driver.findElement(By.id("alert")).click();  ## The page calls alert('cheese').
        Alert alert = wait.until(ExpectedConditions.alertIsPresent());  ## Wait for the alert, then get a handle on it.
        System.out.println("alert: " + alert.getText());
        alert.accept();  ## Press OK.
        driver.findElement(By.id("confirm")).click();  ## A confirm box: OK or Cancel.
        Alert confirm = driver.switchTo().alert();  ## Switch to it without waiting, because it opens at once.
        System.out.println("confirm: " + confirm.getText());
        confirm.dismiss();  ## Press Cancel.
        driver.findElement(By.id("prompt")).click();  ## A prompt asks for text.
        Alert prompt = wait.until(ExpectedConditions.alertIsPresent());
        prompt.sendKeys("Selenium");  ## Type the answer into the prompt.
        prompt.accept();
        System.out.println("page shows: " + driver.findElement(By.id("text")).getText());  ## The page wrote our answer into a paragraph.
        driver.findElement(By.id("slow-alert")).click();  ## This one opens 200 ms later.
        System.out.println("slow: " + wait.until(ExpectedConditions.alertIsPresent()).getText());  ## switchTo().alert() now would fail, so wait.
        driver.switchTo().alert().accept();
        driver.findElement(By.id("alert")).click();  ## Open one more alert and forget about it.
        try {
            driver.getTitle();  ## Any command while an alert is open.
        } catch (UnhandledAlertException e) {
            System.out.println("left open: " + e.getMessage().split("\n")[0]);  ## The default behaviour dismisses it and reports an error.
        }
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.common.exceptions import UnexpectedAlertPresentException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait

driver = webdriver.Chrome()
wait = WebDriverWait(driver, 2)
driver.get("https://www.selenium.dev/selenium/web/alerts.html")
driver.find_element(By.ID, "alert").click()  ## The page calls alert('cheese').
alert = wait.until(EC.alert_is_present())  ## Wait for the alert, then get a handle on it.
print("alert:", alert.text)
alert.accept()  ## Press OK.
driver.find_element(By.ID, "confirm").click()  ## A confirm box: OK or Cancel.
confirm = driver.switch_to.alert  ## Switch to it without waiting, because it opens at once.
print("confirm:", confirm.text)
confirm.dismiss()  ## Press Cancel.
driver.find_element(By.ID, "prompt").click()  ## A prompt asks for text.
prompt = wait.until(EC.alert_is_present())
prompt.send_keys("Selenium")  ## Type the answer into the prompt.
prompt.accept()
print("page shows:", driver.find_element(By.ID, "text").text)  ## The page wrote our answer into a paragraph.
driver.find_element(By.ID, "slow-alert").click()  ## This one opens 200 ms later.
print("slow:", wait.until(EC.alert_is_present()).text)  ## switch_to.alert now would fail, so wait.
driver.switch_to.alert.accept()
driver.find_element(By.ID, "alert").click()  ## Open one more alert and forget about it.
try:
    driver.title  ## Any command while an alert is open.
except UnexpectedAlertPresentException as e:
    print("left open:", e.msg.split("\n")[0])  ## The default behaviour dismisses it and reports an error.
driver.quit()
''', js=r'''
const { Builder, Browser, By, until, error } = require('selenium-webdriver');

(async function alerts() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/alerts.html');
  await driver.findElement(By.id('alert')).click();  ## The page calls alert('cheese').
  const alert = await driver.wait(until.alertIsPresent(), 2000);  ## Wait for the alert, then get a handle on it.
  console.log('alert: ' + await alert.getText());
  await alert.accept();  ## Press OK.
  await driver.findElement(By.id('confirm')).click();  ## A confirm box: OK or Cancel.
  const confirm = await driver.switchTo().alert();  ## Switch to it without waiting, because it opens at once.
  console.log('confirm: ' + await confirm.getText());
  await confirm.dismiss();  ## Press Cancel.
  await driver.findElement(By.id('prompt')).click();  ## A prompt asks for text.
  const prompt = await driver.wait(until.alertIsPresent(), 2000);
  await prompt.sendKeys('Selenium');  ## Type the answer into the prompt.
  await prompt.accept();
  console.log('page shows: ' + await driver.findElement(By.id('text')).getText());  ## The page wrote our answer into a paragraph.
  await driver.findElement(By.id('slow-alert')).click();  ## This one opens 200 ms later.
  const slow = await driver.wait(until.alertIsPresent(), 2000);  ## switchTo().alert() now would fail, so wait.
  console.log('slow: ' + await slow.getText());
  await slow.accept();
  await driver.findElement(By.id('alert')).click();  ## Open one more alert and forget about it.
  try {
    await driver.getTitle();  ## Any command while an alert is open.
  } catch (e) {
    if (!(e instanceof error.UnexpectedAlertOpenError)) throw e;
    console.log('left open: ' + e.message.split('\n')[0]);  ## The default behaviour dismisses it and reports an error.
  }
  await driver.quit();
})();
''', expect='page shows: Selenium')

K.lesson('windows', 'Windows and tabs', f'''
<h3>The helper with the earpiece</h3>
<p>You are setting up two flats at the same time, one on the ground floor and one upstairs. You yourself are sitting in the car outside and have a helper with an earpiece. &ldquo;Open the window,&rdquo; you say, and he opens it. He is on the ground floor, so the window on the ground floor is open. Then somebody unlocks the flat upstairs. You see through the windscreen that the light goes on up there, and you say: &ldquo;Put the lamp on the table.&rdquo; He looks around on the ground floor and answers: &ldquo;There is no table here.&rdquo;</p>
<p>You are not wrong and he isn&rsquo;t either. You have seen that the second flat is open. He has not moved from the spot, because nobody told him to go upstairs.</p>
<p>This is how it is with Selenium when a link opens a new window. On the screen you see the new page in front, big and clear. But the driver is still standing in the old one. All your commands go there. If you look for the button in the new window, you will hear that it does not exist, and you will swear that it is right in front of your eyes.</p>
<h3>Every room has a number</h3>
<p>So that you can send the helper to and fro, each window has a number of its own, the window handle. It is a long, meaningless string of characters that you never read, only keep. It stays the same as long as the window is open. Between a window and a tab Selenium makes no difference at all, for it both are rooms.</p>
{viz('se-context')}
<p>Leave &ldquo;Plan&rdquo; on &ldquo;A link opens a new window&rdquo; and go through with Step. In the second step two windows are standing side by side, but the thick frame is still around the first. That is the moment of the misunderstanding. In the third the helper goes over. In the fourth he closes the room in which he is standing, and in the fifth you see what happens then: he is still on the spot where there is no longer any floor. Every command ends with <code>no such window</code> until you send him somewhere that still exists.</p>
{WIN}
<p>Go through the program with the helper in mind. First the number of the first room is written down, in <code>original</code>. This is the most important line, although it seems to do nothing. Then the click on the link that opens a new window. Then it waits until there really are two windows, because opening one takes its time as well, and you know the race from chapter 4.1. After that it goes through all the numbers and takes the one that is not the old one. The title proves that he is over there: &ldquo;This page has iframes&rdquo;.</p>
<p>Then <code>close</code> closes the room, and the very next line sends him back. The title says &ldquo;XHTML Test Page&rdquo;, he is on the ground floor again. At the end you see the convenient variant: with <code>newWindow</code> you open a tab yourself, and there he goes along at once. Two windows are open in the end, and <code>quit</code> closes both together.</p>
{table(['What you want', 'Java', 'Python', 'JavaScript'], [
    ['Current handle', '<code>getWindowHandle()</code>', '<code>current_window_handle</code>', '<code>getWindowHandle()</code>'],
    ['All handles', '<code>getWindowHandles()</code>', '<code>window_handles</code>', '<code>getAllWindowHandles()</code>'],
    ['Switch', '<code>switchTo().window(h)</code>', '<code>switch_to.window(h)</code>', '<code>switchTo().window(h)</code>'],
    ['New tab or window', '<code>switchTo().newWindow(WindowType.TAB)</code>', '<code>switch_to.new_window("tab")</code>', '<code>switchTo().newWindow("tab")</code>'],
    ['Close current', '<code>close()</code>', '<code>close()</code>', '<code>close()</code>']])}
<p>Compare the last row with <code>quit</code>. <code>close</code> shuts one door. <code>quit</code> sends everybody home and hands in the key. If at the end of a test you only write <code>close</code>, a browser without a window sometimes remains in the background, and after a hundred tests your computer wonders where its memory has gone.</p>
{note('After close() you are still pointing at the closed window. The documentation warns that the next command raises no such window. Always switch back to a handle you saved before.', 'warn')}
{scene('the payment pop up', '<p>A shop opens the card payment page of its bank in a new window. The test saves the shop window handle, clicks Pay, waits for two windows, switches to the bank window, fills in the test card and confirms. The bank window closes itself, so the test switches back to the saved shop handle and checks the order confirmation.</p>')}
<p>In this scene there is a trap in the last sentence. The bank window closes itself. Nobody has written <code>close</code>, and still the helper is standing in a room that no longer exists. If a window can disappear without your help, go back before you do anything else.</p>
<p>One habit saves trouble: in every test in which a second window appears, write the way back immediately, as soon as you write the way there. If you do it later, there will be the one case in which an error comes in between, and the next test begins in the wrong room.</p>
<h3>Does it have to be the second window at all</h3>
<p>Often you need only the content of the new page and not the window. Then there is a shorter way. The link has an address. Read it with <code>getAttribute("href")</code> and open it directly. You lose the check that the link really opens a new window, but you gain a test without any running to and fro. For a download page or the terms and conditions this is usually the better exchange.</p>
''', kw=['window handle', 'tabs', 'switch to window', 'new window', 'new tab', 'close', 'no such window', 'getWindowHandles', 'target blank'])

K.lesson('frames', 'Frames and iframes', f'''
<h3>The post office counter in the supermarket</h3>
<p>At the back of the supermarket, next to the newspapers, there is a post office counter. It stands under the same roof, it has the same opening hours, and whoever comes in at the front sees it from the door. But go to a saleswoman by the vegetables and ask for a stamp. She will tell you that they don&rsquo;t have any. She is not being unfriendly. The counter belongs to another company, with its own till, its own staff and its own shelf. If you want a stamp, you have to go over and ask there.</p>
<p>On a page this counter is called a frame, or in full an iframe. It is a rectangle in which a complete second page is running. The field for the card number often comes from the payment company, the map from a map service, the video from a video service, the small chat window from yet another. For your eye it is one page. For the browser there are two, one inside the other, and each has its own elements.</p>
<p>That is why the search fails for an element that you see clearly in front of you. Selenium is standing by the vegetables. It searches the entire supermarket and finds no stamps, because the counter does not belong to it.</p>
{FRAMES}
<p>The first line of output is the best explanation there is: seen from above there are 0 fields with the name <code>email</code>. It is not that they are late or hidden. In this document they don&rsquo;t exist. After switching, exactly the same search finds exactly one.</p>
<p>Three ways lead to the counter. With the element: you first look for the rectangle, as you would look for anything else, and then say &ldquo;in there&rdquo;. With the name, if it has one. And with the number, the first frame on the page being number 0. Between the attempts it goes back each time with <code>defaultContent</code>, which means the supermarket itself.</p>
<p>One line at the end surprises everybody. Inside the frame the title is asked for, and the answer is the title of the whole page. The sign above the entrance belongs to the supermarket, even if you are standing at the post office counter. So do not use the title to check whether you are in the right frame. Look for something that exists only there.</p>
{table(['Switch by', 'Example', 'When to use'], [
    ['WebElement', '<code>switchTo().frame(element)</code>', 'Most flexible. Find the frame with any locator.'],
    ['Name or id', '<code>switchTo().frame("iframe1-name")</code>', 'The frame has a stable name or id. If several match, the first one is used. Java and Python accept the string. JavaScript needs the element.'],
    ['Index', '<code>switchTo().frame(0)</code>', 'Position in window.frames. Breaks if frames are added.'],
    ['Leave all frames', '<code>switchTo().defaultContent()</code>', 'Back to the top document.'],
    ['Up one level', '<code>switchTo().parentFrame()</code>', 'For frames inside frames.']])}
<p>Take the first row whenever you can. The name is good if it is stable. With the number you should be careful: as soon as somebody puts an advertisement at the top of the page, number 0 is the advertisement. You will be standing at the counter for lottery tickets asking for stamps.</p>
<p>The last two rows are easily confused. In a frame there can be another frame, a shelf by a third company in the post office counter. <code>parentFrame</code> goes up one level, back to the counter. <code>defaultContent</code> goes all the way out into the shop. In the animation above you can see this with the plan &ldquo;A frame inside a frame&rdquo;.</p>
<h3>In, do the thing, and out again</h3>
<p>The most common mistake with frames does not happen on the way in but afterwards. You have typed in the card number, and now you want to click on &ldquo;Buy&rdquo;, and this button is outside in the shop. You look for it at the post office counter. &ldquo;No such element.&rdquo; So you search for the mistake in the name of the button, and it is not there.</p>
<p>Make it a fixed pair, like opening and closing a tap. In, do the thing, out. If you put it in a small function of your own, <code>enterCard(number)</code>, which goes in and always comes out again, nobody outside needs to know that there is a frame at all.</p>
<p>And remember the race. A frame has to load too. The rectangle may be there while the counter is still closed. For this there is a condition of its own among the ready-made ones, which waits for the frame and switches at the same moment. In Java it is called <code>frameToBeAvailableAndSwitchToIt</code>, in Python <code>frame_to_be_available_and_switch_to_it</code>, and in JavaScript <code>until.ableToSwitchToFrame</code>.</p>
<p>How can you tell whether something is in a frame. Click on it with the right mouse button. If the menu says something about a frame, for instance &ldquo;View frame source&rdquo;, you know. Or look upwards in the developer tools: somewhere above your element it then says <code>&lt;iframe</code>.</p>
<h3>Try it out</h3>
<p>In the box there is a page with a counter of its own. Run the script. Then delete the line with the switch and read the error. After that put it back, and instead delete the line that leads out again, and look at which of the following lines it hits.</p>
<div class="sp" data-sp="frames"></div>
''', kw=['iframe', 'frame', 'switch to frame', 'default content', 'parent frame', 'frame index', 'frame name', 'nested frames'])

K.lesson('alerts', 'Alerts, confirms and prompts', f'''
<h3>The man with the clipboard</h3>
<p>You want to go into a building, and in the doorway a man with a clipboard is standing in front of you. &ldquo;Have you seen the notice?&rdquo; Until you have answered him, you will not get any further. You can&rsquo;t go round him, you can&rsquo;t look at what is on the wall in the hall behind him, and whoever is waiting behind you is not getting any further either. Only when you say &ldquo;yes&rdquo; or &ldquo;no&rdquo; does he step aside.</p>
<p>Browsers have such men with clipboards, three of them. They come from an early time, and a page can call them with a single line. The first only wants to be noticed and has one button, &ldquo;OK&rdquo;. The second asks and has two. The third also has a line on which you are to write something.</p>
{table(['Pop up', 'Buttons', 'What you can do'], [
    ['alert', 'OK', 'Read the text, accept'],
    ['confirm', 'OK and Cancel', 'Read the text, accept or dismiss'],
    ['prompt', 'OK and Cancel, plus a text box', 'Read the text, send keys, accept or dismiss. Sending keys replaces the placeholder text']])}
<p>What is special about them is that they do not belong to the page. The browser itself draws them, and that is why there is nothing to find in the developer tools and no locator that fits. You do not look for them. You turn to them, with <code>switchTo().alert()</code>, and then have four verbs: read, accept, dismiss, write.</p>
{ALERTS}
<p>One after the other come all three. The first says &ldquo;cheese&rdquo; and gets an OK. The second asks &ldquo;Are you sure?&rdquo; and is dismissed. The third gets a word, and in the page there is &ldquo;Selenium&rdquo; afterwards, so it has arrived. The fourth comes only after a moment, and that is why there is a wait in front of it. Turn to a man who is not there yet and you will get <code>no such alert</code>.</p>
<p>The fifth is the instructive one. The program clicks, the man stands in the doorway, and the program behaves as though he weren&rsquo;t there and asks for the title of the page. The answer: <code>unexpected alert open</code>, with his text attached. Notice at which line this happens. Not at the click that called him but at the next command, which has nothing to do with it. If one day you are staring at a harmless line that fails for no reason, read the message to the end. Somebody is standing in the doorway.</p>
<h3>What should happen to somebody nobody talks to</h3>
<p>For this case there is a field on the form from chapter 2.1.</p>
{table(['unhandledPromptBehavior', 'What happens to a forgotten pop up'], [
    ['dismiss and notify (default)', 'Dismissed, and the command raises unexpected alert open'],
    ['accept and notify', 'Accepted, and the command raises unexpected alert open'],
    ['dismiss', 'Dismissed silently'],
    ['accept', 'Accepted silently'],
    ['ignore', 'Left open, and the command raises unexpected alert open']])}
<p>The first row applies if you say nothing, and it is a good choice. The man is sent away, but the test turns red, so you find out about him. The third and fourth rows are tempting, because they give peace and quiet. But that is the peace of a person who signs everything without reading it. If one day the page asks &ldquo;Really delete everything?&rdquo;, your test says yes and stays green.</p>
{note('Recent drivers dismiss beforeunload prompts, the "Leave site?" box, by default. Chapter 2.1 showed where unhandledPromptBehavior is set.', 'tip')}
<p>Many windows on modern pages look like these three and are something different. A beautiful box in the colours of the shop, with rounded corners and the page darkened behind it, has been painted by the page itself. It is made of ordinary elements, and you look for them and click on them like anything else. The test is simple: try to mark the text in the window with the mouse, or click on it with the right button and look at it in the developer tools. If that works, it belongs to the page.</p>
<p>There is a third family, the questions that the browser asks on its own account: may this page know your location, may it send you messages. For these neither the search nor <code>switchTo().alert()</code> helps. They are settled beforehand, on the form when the browser is started.</p>
<h3>Try it out</h3>
<p>In the box the slow man comes after two seconds. Run it as it is. Then replace the wait by turning to him directly, and see what you get if you turn to somebody who hasn&rsquo;t come yet.</p>
<div class="sp" data-sp="alerts"></div>
{ladder(
    '<p>Selenium works in one window and one document at a time. To use a new tab, a frame or a pop up, you tell it to switch there first.</p>',
    '<p>Windows have handles, frames are switched into by element, name or index, and alerts have their own accept, dismiss, text and send keys commands. Save the original handle and always switch back.</p>',
    '<p>The W3C spec keeps a current top level browsing context and a current browsing context. Window commands change the first, frame commands the second. Title and window rect read the top level context, element commands use the current one.</p>',
    '<p>BiDi models every window, tab and frame as a browsingContext with events for creation, navigation and user prompts. A test can then react to a pop up or a new tab the moment it opens, instead of polling for it.</p>')}
<h3>A second example: the paprika shop in Kalocsa</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Zsófia sells paprika, wreaths of dried pods and embroidered cloths in Kalocsa in Hungary. Her shop page takes payment through a company that shows its fields for the card in a frame. Her cousin Bence is writing the first test that goes through the whole order.</p>
<p>It goes well as far as the payment. Then: &ldquo;no such element&rdquo;, for the field with the card number. He can see it. He checks the name letter by letter. He raises the wait to twenty seconds and looks at the field for twenty seconds while the test claims that it isn&rsquo;t there. Zsófia, who is packing parcels next to him, asks: &ldquo;Does the field belong to us at all?&rdquo; It doesn&rsquo;t. That is the point. In the developer tools it says <code>&lt;iframe</code> three lines higher.</p>
<p>He switches over, types in the test number, and the next line fails, the click on &ldquo;Pay&rdquo;. This time he is quicker. The button belongs to the shop again. Out, click.</p>
<p>Then the bank opens a second window in which the payment has to be confirmed. He has written down the number of the first beforehand, waits for two windows, goes over, confirms. The window closes by itself. He goes back and reads: &ldquo;Köszönjük!&rdquo; It is green, and they are pleased.</p>
<p>A week later the test fails at a place where it has never failed before, at reading the order number. <code>unexpected alert open</code>. In the message there is the text too: &ldquo;Your basket is empty. Continue?&rdquo; Bence wants to add a line that clicks it away. Zsófia reads the sentence again. &ldquo;Why should the basket be empty if somebody has just paid?&rdquo; It turns out that since the last change the page empties the basket one step too early and then asks about it itself. With customers who paid slowly the order had arrived without any articles. Three parcels had not been sent out in this week, because she had taken the empty orders for a joke.</p>
<p>The line that clicks it away was never written. In its place there is a check that no such window comes.</p>
<h3>A wrong belief: what I see, the test must find</h3>
<p>This belief is behind nearly all the confusion in this chapter. The eye sees one surface. It does not notice that the field in the middle is a page of its own, that the window in front is a different one, and that the question at the top comes from the browser. Selenium does not see a surface. It stands in one room and knows only that. If something cannot be found although you see it, do not check the name first and not the waiting time either. First ask in which room it is and in which you are standing.</p>
<h3>What you should take with you</h3>
<p>Commands always go to the one place where the driver is standing. If a second window opens, it doesn&rsquo;t go along until you send it, and the number of the old one has to be written down beforehand. A frame is a counter by another company in the same shop: in, do the thing, out again. The three men with the clipboard belong to the browser, and as long as one is standing there, nothing else works. A forgotten one is reported by the next command and not by the one that called him.</p>
<p>Something for today: look for a page with a map, a video or a chat window, click on it with the right button and find out whether it is a frame and from which company it comes. Then count how many counters by other companies there are under the roof of a single news page. Most people guess far too low.</p>
''', kw=['alert', 'confirm', 'prompt', 'accept', 'dismiss', 'switch to alert', 'alert is present', 'unexpected alert open', 'unhandledPromptBehavior', 'beforeunload'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Does WebDriver treat a tab differently from a window?', ['Yes, tabs need special commands', 'No, both are windows with a handle', 'Tabs cannot be automated', 'Only in Firefox'], 1,
       'One kind of handle.', 'WebDriver does not make a distinction between windows and tabs.')
K.quiz('e', 'Which command leaves every frame and returns to the top document?', ['parentFrame', 'defaultContent', 'frame(0)', 'window(original)'], 1,
       'Default means top.', 'switchTo().defaultContent() returns to the top level document.')
K.quiz('e', 'How do you press OK on an alert?', ['alert.dismiss()', 'alert.accept()', 'click the OK button by xpath', 'alert.close()'], 1,
       'Accept means OK.', 'accept presses OK. dismiss presses Cancel or closes it.')
K.quiz('m', 'A link opens a new window. Where do your next commands go if you do nothing?', ['The new window', 'The original window', 'Both', 'Nowhere, the session ends'], 1,
       'WebDriver does not follow the screen.', 'WebDriver keeps its current window until you switch, even if the new one is focused on screen.')
K.quiz('m', 'You close a window and then call getTitle() without switching. What happens?', ['The title of the other window', 'no such window error', 'An empty title', 'The browser quits'], 1,
       'The current window is gone.', 'The documentation warns that forgetting to switch back triggers a No Such Window Exception.')
K.quiz('m', 'An element is inside an iframe. find element from the top document gives which error?', ['stale element reference', 'no such element', 'no such frame', 'invalid selector'], 1,
       'The top document cannot see into the frame.', 'Selenium only sees the current document, so it raises no such element until you switch.')
K.quiz('m', 'An alert appears 200 ms after a click. What should the test do before switching to it?', ['Sleep 1 s', 'Wait for alert is present', 'Refresh', 'Nothing'], 1,
       'Same as a slow element.', 'Use an explicit wait with the alert present condition, which also returns the alert.')
K.quiz('h', 'From inside an iframe you call Get Title. Which title do you get?', ['The iframe document title', 'The top level page title', 'An error', 'An empty string'], 1,
       'Look at the real output.', 'Get Title reads the top level browsing context, as the run on this page showed.')
K.quiz('h', 'With the default unhandledPromptBehavior, what happens to a forgotten alert at the next command?', ['It stays open silently', 'It is accepted silently', 'It is dismissed and the command raises unexpected alert open', 'The session ends'], 2,
       'dismiss and notify.', 'The default dismiss and notify closes it and reports an error.')
K.quiz('x', 'Which is the most fragile way to switch to a frame?', ['By WebElement', 'By a unique id', 'By index', 'By name'], 2,
       'Positions change.', 'An index depends on the order of frames, so adding a frame anywhere earlier breaks it.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A test opens 3 extra tabs with newWindow and closes 1 of them. How many window handles does the session have?', '3', 'Start with one.',
       ['Start: 1 window.', 'Open 3: 4 windows.', eq('Close 1: 4 − 1 = 3 handles')], check=3)
K.calc('e', 'A page has 4 iframes. What is the highest index you can pass to switchTo().frame()?', '3', 'Indexes start at 0.',
       ['The frames are 0, 1, 2 and 3.', 'The highest is the count minus one.', eq('4 − 1 = 3')], check=3)
K.calc('m', 'You are 3 frames deep. How many parentFrame() calls bring you to the top document?', '3', 'One level each.',
       ['parentFrame goes up one level.', 'Three levels of frames.', eq('3 calls, or one defaultContent()')], check=3)
K.calc('m', 'An alert opens 200 ms after the click and an explicit wait polls every 500 ms from 0. When does the wait return, in ms?', '500', 'First poll after 200 ms.',
       ['Poll at 0 ms: no alert yet.', 'The alert opens at 200 ms.', eq('Poll at 500 ms finds it')], check=500, unit='ms')
K.calc('h', 'A suite of 400 tests leaves one alert open in 5 % of tests, which fails the next command. How many tests fail for this reason?', '20', 'Percent of tests.',
       ['5 % of 400.', '0.05 × 400.', eq('20 tests fail at the line after the real cause')], check=20)
K.calc('x', 'A test switches window 6 times, each switch is one command of 12 ms, and it also needs 2 waits for a new window that poll every 500 ms and succeed on the second poll. Roughly how many ms does window handling add?', '1072', 'Commands plus waiting.',
       ['Switches: 6 × 12 = 72 ms.', 'Each wait succeeds on the second poll, at 500 ms: 2 × 500 = 1,000 ms.', eq('72 + 1,000 = 1,072 ms')], check=1072, unit='ms')

# ---------------------------------------------------------------- assignments
K.assign('newhandle', 'e', 'Find the new window handle',
         '<p>Write <code>new_handle(before, after)</code>. <code>before</code> is the list of handles before a click, <code>after</code> the list after it. Return the one handle that is new, or <code>None</code> if nothing new opened.</p>',
         '''
def new_handle(before, after):
    # your code here
    pass
''', [('new_handle(["A"], ["A", "B"])', 'B'), ('new_handle(["A", "B"], ["A", "B", "C"])', 'C'), ('new_handle(["A"], ["A"])', None)],
         '''
def new_handle(before, after):
    for handle in after:
        if handle not in before:
            return handle
    return None
''', 'Loop over after and return the first handle that is not in before.', '<p>Comparing with the handles you had before is safer than taking the last handle, because the order of handles is not guaranteed by every driver.</p>')
K.assign('promptres', 'm', 'What does the page get from a prompt?',
         '<p>Write <code>prompt_result(action, typed)</code> for a JavaScript prompt. <code>action</code> is "accept" or "dismiss", <code>typed</code> is the text sent with send keys or <code>None</code>. Accept returns the typed text, or an empty string if nothing was typed. Dismiss always returns <code>None</code>, because pressing Cancel submits nothing.</p>',
         '''
def prompt_result(action, typed):
    # your code here
    pass
''', [('prompt_result("accept", "Selenium")', 'Selenium'), ('prompt_result("accept", None)', ''), ('prompt_result("dismiss", "Selenium")', None)],
         '''
def prompt_result(action, typed):
    if action == "dismiss":
        return None
    return typed if typed is not None else ""
''', 'Handle dismiss first.', '<p>In a real browser, accept with nothing typed returns whatever default text the prompt had. The prompt on alerts.html has no default, so it is an empty string.</p>')

K.must('Windows', 'Each window or tab has a handle. Save the original, switch to the new one, and switch back after close(). newWindow("tab") opens and switches in one step.')
K.must('Frames', 'Switch into an iframe by element, name or id, or index before finding inside it. defaultContent goes to the top, parentFrame up one level.')
K.must('Title in frames', 'Get Title always reports the top level page, even from inside a frame.')
K.must('Alerts', 'alert, confirm and prompt: getText, accept, dismiss, sendKeys. Wait with alert is present when it appears late.')
K.must('Forgotten pop ups', 'unhandledPromptBehavior defaults to dismiss and notify: the pop up is closed and the next command raises unexpected alert open.')

T = K.topic(
    slug='windows-frames-alerts', topic='windows-frames-alerts',
    step=(4, 'Synchronise and control', 'se-control', 'Waits, windows, tabs, frames and alerts, the Actions API, JavaScript, cookies and print.', 'Intermediate'),
    title='Windows, tabs, frames and alerts', short='Windows, frames, alerts', badge='4.2', minutes=50, added='2026-10-29',
    lead='Point WebDriver at the right place: switch between windows and tabs, step into iframes and out again, and handle alerts, confirms and prompts, including the ones that appear late or are forgotten.',
    desc='Window handles, switching, new tabs and closing with real runs in Java, Python and JavaScript, an animation of the current browsing context, iframes by element, name and index, defaultContent and parentFrame, the top level title, alert, confirm and prompt, waiting for slow alerts, and unhandledPromptBehavior.',
    summary='Switching windows and tabs, working inside iframes, and handling alerts, confirms and prompts.',
    keywords=['windows', 'tabs', 'window handle', 'iframe', 'frames', 'alerts', 'confirm', 'prompt', 'switch to', 'unhandledpromptbehavior'],
    recap='<p>WebDriver works in one window and one document at a time. Switch windows by handle and switch back after closing. Switch into iframes before finding inside them and leave with defaultContent. Handle alerts with accept, dismiss, getText and sendKeys, wait for slow ones, and never leave one open.</p>')
