# Chapter 3.1: locator strategies, CSS selectors, XPath and relative locators. Sources: selenium.dev documentation
# (Locator strategies with the Contact Selenium example page, Relative Locators, Encouraged practices: locators),
# the W3C WebDriver specification (the five location strategies), the Python binding source that turns id, name and
# class name into CSS selectors, and real runs on the Selenium test pages locators_tests/locators.html and login.html.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

ALL8 = tri('locators', 'All eight locator strategies on the documentation example page', java=r'''
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class EightLocators {
    static void show(String how, WebElement e) {  ## A helper that prints which element a locator found.
        System.out.println(how + " -> <" + e.getTagName() + "> " + e.getAttribute("value") + " " + e.getText());
    }

    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html");
        show("className", driver.findElement(By.className("information")));  ## The first element whose class list contains information.
        show("cssSelector", driver.findElement(By.cssSelector("#fname")));  ## CSS: # means id, so the input with id fname.
        show("id", driver.findElement(By.id("lname")));  ## The element whose id attribute is lname.
        show("name", driver.findElement(By.name("newsletter")));  ## The element whose name attribute is newsletter.
        show("linkText", driver.findElement(By.linkText("Selenium Official Page")));  ## A link whose whole visible text matches.
        show("partialLinkText", driver.findElement(By.partialLinkText("Official")));  ## A link whose visible text contains Official.
        show("tagName", driver.findElement(By.tagName("a")));  ## The first a element on the page.
        show("xpath", driver.findElement(By.xpath("//input[@value='f']")));  ## XPath: any input whose value attribute is f.
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By

def show(how, e):  ## A helper that prints which element a locator found.
    print(how, "-> <" + e.tag_name + ">", e.get_attribute("value"), e.text)

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html")
show("CLASS_NAME", driver.find_element(By.CLASS_NAME, "information"))  ## The first element whose class list contains information.
show("CSS_SELECTOR", driver.find_element(By.CSS_SELECTOR, "#fname"))  ## CSS: # means id, so the input with id fname.
show("ID", driver.find_element(By.ID, "lname"))  ## The element whose id attribute is lname.
show("NAME", driver.find_element(By.NAME, "newsletter"))  ## The element whose name attribute is newsletter.
show("LINK_TEXT", driver.find_element(By.LINK_TEXT, "Selenium Official Page"))  ## A link whose whole visible text matches.
show("PARTIAL_LINK_TEXT", driver.find_element(By.PARTIAL_LINK_TEXT, "Official"))  ## A link whose visible text contains Official.
show("TAG_NAME", driver.find_element(By.TAG_NAME, "a"))  ## The first a element on the page.
show("XPATH", driver.find_element(By.XPATH, "//input[@value='f']"))  ## XPath: any input whose value attribute is f.
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');

async function show(how, e) {  ## A helper that prints which element a locator found.
  console.log(how + ' -> <' + await e.getTagName() + '> ' + await e.getAttribute('value') + ' ' + await e.getText());
}

(async function eightLocators() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/locators_tests/locators.html');
  await show('className', await driver.findElement(By.className('information')));  ## The first element whose class list contains information.
  await show('css', await driver.findElement(By.css('#fname')));  ## CSS: # means id, so the input with id fname.
  await show('id', await driver.findElement(By.id('lname')));  ## The element whose id attribute is lname.
  await show('name', await driver.findElement(By.name('newsletter')));  ## The element whose name attribute is newsletter.
  await show('linkText', await driver.findElement(By.linkText('Selenium Official Page')));  ## A link whose whole visible text matches.
  await show('partialLinkText', await driver.findElement(By.partialLinkText('Official')));  ## A link whose visible text contains Official.
  await show('tagName', await driver.findElement(By.tagName('a')));  ## The first a element on the page.
  await show('xpath', await driver.findElement(By.xpath("//input[@value='f']")));  ## XPath: any input whose value attribute is f.
  await driver.quit();
})();
''', expect='Selenium Official Page')

RELATIVE = tri('relative', 'Relative locators: find an element by where it sits', java=r'''
import static org.openqa.selenium.support.locators.RelativeLocator.with;  ## with() starts a relative locator.

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class Relative {
    static void show(String how, WebElement e) {
        System.out.println(how + " -> " + e.getAttribute("outerHTML"));  ## outerHTML shows the whole tag that was found.
    }

    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html");
        show("below last name label", driver.findElement(with(By.tagName("input")).below(By.cssSelector("label[for='lname']"))));  ## An input below the Last name label. The closest one wins.
        show("above lname", driver.findElement(with(By.tagName("input")).above(By.id("lname"))));  ## An input above the lname box.
        show("right of Male", driver.findElement(with(By.tagName("input")).toRightOf(By.cssSelector("input[value='m']"))));  ## An input to the right of the Male radio.
        show("below fname and above the checkbox", driver.findElement(with(By.tagName("input")).below(By.id("fname")).above(By.name("newsletter"))));  ## Chained: both conditions must hold.
        show("near Newsletter label", driver.findElement(with(By.tagName("input")).near(By.cssSelector("label[for='newsletter']"))));  ## near means at most 50 pixels away. Look at what it really returned.
        driver.get("https://www.selenium.dev/selenium/web/login.html");
        show("left of password", driver.findElement(with(By.tagName("input")).toLeftOf(By.id("password-field"))));  ## On the login page the three inputs sit in one row.
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.relative_locator import locate_with  ## locate_with() starts a relative locator.

def show(how, e):
    print(how, "->", e.get_attribute("outerHTML"))  ## outerHTML shows the whole tag that was found.

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/locators_tests/locators.html")
show("below last name label", driver.find_element(locate_with(By.TAG_NAME, "input").below({By.CSS_SELECTOR: "label[for='lname']"})))  ## Python writes the anchor locator as a small dict.
show("above lname", driver.find_element(locate_with(By.TAG_NAME, "input").above({By.ID: "lname"})))  ## An input above the lname box.
show("right of Male", driver.find_element(locate_with(By.TAG_NAME, "input").to_right_of({By.CSS_SELECTOR: "input[value='m']"})))  ## An input to the right of the Male radio.
show("below fname and above the checkbox", driver.find_element(locate_with(By.TAG_NAME, "input").below({By.ID: "fname"}).above({By.NAME: "newsletter"})))  ## Chained: both conditions must hold.
show("near Newsletter label", driver.find_element(locate_with(By.TAG_NAME, "input").near({By.CSS_SELECTOR: "label[for='newsletter']"})))  ## near means at most 50 pixels away. Look at what it really returned.
driver.get("https://www.selenium.dev/selenium/web/login.html")
show("left of password", driver.find_element(locate_with(By.TAG_NAME, "input").to_left_of({By.ID: "password-field"})))  ## On the login page the three inputs sit in one row.
driver.quit()
''', js=r'''
const { Builder, Browser, By, locateWith } = require('selenium-webdriver');  ## locateWith() starts a relative locator.

async function show(how, e) {
  console.log(how + ' -> ' + await e.getAttribute('outerHTML'));  ## outerHTML shows the whole tag that was found.
}

(async function relative() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/locators_tests/locators.html');
  await show('below last name label', await driver.findElement(locateWith(By.tagName('input')).below(By.css("label[for='lname']"))));  ## An input below the Last name label. The closest one wins.
  await show('above lname', await driver.findElement(locateWith(By.tagName('input')).above(By.id('lname'))));  ## An input above the lname box.
  await show('right of Male', await driver.findElement(locateWith(By.tagName('input')).toRightOf(By.css("input[value='m']"))));  ## An input to the right of the Male radio.
  await show('below fname and above the checkbox', await driver.findElement(locateWith(By.tagName('input')).below(By.id('fname')).above(By.name('newsletter'))));  ## Chained: both conditions must hold.
  await show('near Newsletter label', await driver.findElement(locateWith(By.tagName('input')).near(By.css("label[for='newsletter']"))));  ## near means at most 50 pixels away. Look at what it really returned.
  await driver.get('https://www.selenium.dev/selenium/web/login.html');
  await show('left of password', await driver.findElement(locateWith(By.tagName('input')).toLeftOf(By.id('password-field'))));  ## On the login page the three inputs sit in one row.
  await driver.quit();
})();
''', expect='left of password')

K.lesson('strategies', 'The eight locator strategies', f'''
<h3>&ldquo;The third house after the bakery&rdquo;</h3>
<p>You are standing in an unfamiliar village and ask for the potter. One person says: &ldquo;Number 14, Mill Lane.&rdquo; Another says: &ldquo;The house with the blue door.&rdquo; A third: &ldquo;Where it says Pottery above the door.&rdquo; A fourth: &ldquo;Third house after the bakery, on the left.&rdquo; All four mean the same house, and each has its weaknesses. The blue door may be painted green next spring. If somebody builds a house beside the bakery, it is the fourth. The number remains.</p>
<p>Before Selenium can click or type, it has to know where. The description that you give it is called a locator. And just as in the village there are several ways of describing the same thing.</p>
{src('py', """<h2>Contact Selenium</h2>
<form>
  <input type="radio" name="gender" value="m" />Male
  <input type="radio" name="gender" value="f" />Female
  <label for="fname">First name:</label>
  <input class="information" type="text" id="fname" name="fname" value="Jane">
  <label for="lname">Last name:</label>
  <input class="information" type="text" id="lname" name="lname" value="Doe">
  <label for="newsletter">Newsletter:</label>
  <input type="checkbox" name="newsletter" value="1" />
  <input type="submit" value="Submit">
</form>
<p>... <a href="https://www.selenium.dev/">Selenium Official Page</a></p>""", 'locators.html (shortened)')}
<p>This is the village in which we are walking about in this chapter, a small contact form. Look for the two text fields. One has the <code>id</code> &ldquo;fname&rdquo;, the other &ldquo;lname&rdquo;. An id is the house number. It should occur only once on a page. In addition both have a <code>name</code> and both belong to the class &ldquo;information&rdquo;. A class is something like &ldquo;all houses with thatched roofs&rdquo;. There can be several of them, and that is the purpose.</p>
{table(['Strategy', 'Finds', 'Example'], [
    ['id', 'The element whose id attribute matches', '<code>lname</code>'],
    ['name', 'Elements whose name attribute matches', '<code>newsletter</code>'],
    ['class name', 'Elements whose class list contains the value. Compound names such as "a b" are not allowed.', '<code>information</code>'],
    ['css selector', 'Elements matching a CSS selector', '<code>#fname</code>'],
    ['xpath', 'Elements matching an XPath expression', '<code>//input[@value=\'f\']</code>'],
    ['tag name', 'Elements with that tag', '<code>a</code>'],
    ['link text', 'Links whose visible text is exactly the value', '<code>Selenium Official Page</code>'],
    ['partial link text', 'Links whose visible text contains the value', '<code>Official</code>']])}
<p>Eight ways, and they fall into three groups. The first three look at what stands on the element itself: number, name, roof. The next two, CSS and XPath, are languages of their own in which you can describe precise paths. They get the next lesson. The last three are for special cases. &ldquo;Tag name&rdquo; means only what kind of element it is, &ldquo;some house or other&rdquo;. And the two for links go by what can be read on the link.</p>
{ALL8}
<p>Here all eight are tried out one after another, and for each it is printed what was found. Look at the first line. We asked for the class &ldquo;information&rdquo;, and both text fields belong to it. We got Jane. Why not Doe. Because Jane stands further up on the page. If several fit, you get the first, and nobody tells you that there was a second. Remember this. Many tests type things into the wrong field for years because somebody once put a new field in front of it.</p>
<p>In the lines with the links it says &ldquo;None&rdquo; in Python and &ldquo;null&rdquo; in the others. That is only because links have no value. The program asks each element for it, and with a link there is nothing to say.</p>
{viz('se-locate')}
<p>Play with this one. Choose &ldquo;class name&rdquo; and type <code>information</code>. Two fields light up, and one of them is marked as the first. Then choose &ldquo;tag name&rdquo; and type <code>input</code>. Six at once. After that try to find a value with which exactly one lights up. This is the art of the whole thing: a description that fits one house and no other.</p>
<h3>Why only five arrive</h3>
<p>In chapter 1.2 you saw that the postcard with your id carries a CSS selector. The standard knows only five ways, and id, name and class are not among them. The library translates them. This makes no difference to you in everyday life. It only explains why an error message sometimes says &ldquo;css selector&rdquo; although you never wrote one.</p>
<p>One detail about classes trips up nearly everybody once. In a page there may be <code>class="btn btn-primary large"</code>. These are three classes and not one with a long name. With &ldquo;class name&rdquo; you may name only one of them. If you give all three with the spaces, you get an error. If you need several at the same time, take CSS and put dots between them: <code>.btn.btn-primary</code>.</p>
<p>And one about links. &ldquo;Link text&rdquo; compares with what can be read on the screen and not with what stands in the page. If the design shows all links in capitals, then for Selenium too it says &ldquo;CONTACT&rdquo;, although in the page it says &ldquo;Contact&rdquo;. If your link is not found even though it is spelled correctly, take a look at the screen and compare capital and small letters.</p>
{note('find element (singular) returns the first match or raises no such element. find elements (plural) returns every match in page order, or an empty list. Chapter 3.2 covers the difference in detail.', 'tip')}
''', kw=['locator', 'By', 'id', 'name', 'class name', 'css selector', 'xpath', 'tag name', 'link text', 'partial link text', 'locator strategies'])

K.lesson('cssxpath', 'CSS selectors and XPath', f'''
<h3>Directions for the removal men</h3>
<p>&ldquo;Go in at the front door. Straight on through the hall. Second room on the right. The cupboard by the window.&rdquo; With this the removal men find the cupboard, although there is no number on it. Directions describe a path through things that lie inside one another: the house, the floor, the room, the cupboard.</p>
<p>A web page is built in the same way. In the page there is a form, in the form there are fields. If an element has no number and no name, you describe the path to it. There are two languages for this. CSS selectors come from the people who make pages look nice. They use them to say &ldquo;all links in the menu should be blue&rdquo;. XPath comes from the world of documents that consist of nested boxes. Both describe the same things, only in different words.</p>
{table(['To find', 'CSS selector', 'XPath'], [
    ['By id', '<code>#fname</code>', '<code>//*[@id="fname"]</code>'],
    ['By class', '<code>.information</code>', '<code>//*[contains(@class,"information")]</code>'],
    ['Tag with attribute', '<code>input[name="fname"]</code>', '<code>//input[@name="fname"]</code>'],
    ['Attribute starts with', '<code>a[href^="https"]</code>', '<code>//a[starts-with(@href,"https")]</code>'],
    ['Attribute contains', '<code>a[href*="selenium"]</code>', '<code>//a[contains(@href,"selenium")]</code>'],
    ['Direct child', '<code>form > input</code>', '<code>//form/input</code>'],
    ['Any descendant', '<code>form input</code>', '<code>//form//input</code>'],
    ['Second matching input', '<code>input:nth-of-type(2)</code>', '<code>(//input)[2]</code>'],
    ['By visible text', 'not possible', '<code>//label[text()="Last name:"]</code>'],
    ['The parent', 'not possible', '<code>//input[@id="lname"]/..</code>'],
    ['Next sibling', '<code>label + input</code>', '<code>//label[@for="lname"]/following-sibling::input[1]</code>']])}
<p>Do not try to learn the table. Take one row and read it aloud in both languages. <code>#fname</code>: the one with the number fname. <code>//*[@id="fname"]</code>: from anywhere, any element, whose id is fname. The second is longer and says the same.</p>
<p>In three rows CSS has nothing to offer. By the visible text, and up to the parent. With CSS you always go from the outside in and never back out. If you know the label &ldquo;Last name:&rdquo; and want to get to the field beside it, XPath can do it by the text. It is the reason why XPath is still in use.</p>
{steps('Read a CSS selector from left to right', [
    '<code>form</code>: start at a form element.',
    '<code>></code>: go to its direct children only.',
    '<code>input</code>: keep the children that are inputs.',
    '<code>[type="text"]</code>: keep the ones whose type attribute is text.',
    'So <code>form > input[type="text"]</code> finds the First name and Last name boxes.'])}
<p>Five small pieces, and each makes the search narrower. First the form. The arrow means &ldquo;directly in it, not three boxes deeper&rdquo;. Then only fields. Then only those for text. What is left are two fields. If you ever see a selector as long as your arm, take it apart like this, piece by piece from left to right.</p>
<h3>The path from the front door and the path from anywhere</h3>
<p>With XPath there are two kinds of directions. One begins at the very front, at the root of the page: <code>/html/body/form/input[1]</code>. That is &ldquo;from the garden gate three steps, then left, two steps&rdquo;. As soon as somebody puts a flowerpot in the way, it no longer fits. The other begins with two strokes: <code>//input[@name="fname"]</code>. That is &ldquo;wherever it is, the field with the name fname&rdquo;. Always take the second kind. Tools that copy an XPath for you with a right click unfortunately like to supply the first.</p>
<h3>Try it out</h3>
<p>In the box below there is the village again. Change a locator, let the line run and look at which element gets a frame. In the log you see what was really sent. Try for example <code>form &gt; input</code> and then <code>form input</code>. On this page both find the same thing, as all the fields lie directly in the form.</p>
<div class="sp" data-sp="locators"></div>
<p>A few signs in CSS are worth knowing by heart, because they come up daily. A dot is a class, a hash an id, square brackets a property. A space means &ldquo;somewhere inside&rdquo;, a greater-than sign &ldquo;directly inside&rdquo;. And within the brackets there are three little signs: <code>^=</code> begins with, <code>$=</code> ends with, <code>*=</code> contains. With this handful you can describe nine out of ten elements.</p>
<p>With texts in XPath there is one more trap. <code>text()="Save"</code> compares exactly. If in the page there is a line break or a space in front of the word, it does not match, although you cannot see it on the screen. With <code>normalize-space()="Save"</code> the spaces at the edges are ignored and those in the middle reduced to one. If a search by text fails for no reason, this is almost always why.</p>
{deep('How to test a selector before you use it', '<p>Open the page in Chrome, press F12 and go to the Console. <code>document.querySelectorAll("form > input")</code> lists what a CSS selector matches. <code>$x("//label[text()=\'Last name:\']")</code> does the same for XPath. In the Elements panel, Ctrl+F also accepts both. If the browser finds it, Selenium will too, because the driver asks the same browser.</p>')}
<p>This box will save you the most time in the coming weeks. Before you write a selector into a program, try it out in the browser. It takes two seconds, whereas starting a test takes ten. If the browser finds one element with it, Selenium will find the same one. If it finds seven, you have just avoided a mistake.</p>
''', kw=['css selector', 'xpath', 'absolute xpath', 'relative xpath', 'contains', 'starts-with', 'text()', 'nth-of-type', 'following-sibling', 'parent', 'devtools'])

K.lesson('relative', 'Relative locators', f'''
<h3>&ldquo;The one next to it&rdquo;</h3>
<p>At a market you point at a crate and say: &ldquo;No, not that one, the one to the right of it.&rdquo; You do not know what the thing is called, but you know where it is lying, compared with something you do know. People do this all day long. With computers it was not possible for a long time.</p>
<p>Since version 4 there have been relative locators. You name something that can be found easily, the anchor, and say how the thing you want lies in relation to it: above, below, to the left, to the right, nearby.</p>
{table(['Method', 'Finds an element that is', 'Note'], [
    ['above', 'higher on the page than the anchor', ''],
    ['below', 'lower on the page than the anchor', ''],
    ['toLeftOf / to_left_of', 'left of the anchor', ''],
    ['toRightOf / to_right_of', 'right of the anchor', ''],
    ['near', 'at most 50 pixels from the anchor', 'Useful for an input next to its label']])}
<p>For this, Selenium asks the browser where all the elements are lying, with their width and height in pixels, and then calculates. That is something fundamentally different from everything before. The other ways look at how the page is built. This one looks at what it looks like.</p>
{RELATIVE}
<p>Go through the output line by line and look for each in your mind on the form. Below the label &ldquo;Last name&rdquo; there is the field with Doe. Above it the one with Jane. To the right of &ldquo;Male&rdquo; the round button for &ldquo;Female&rdquo;. Everything as expected.</p>
<p>And now the fifth line. We are looking for a field near the label &ldquo;Newsletter&rdquo;. Beside it is the little box to be ticked. Anybody would say: that one. We got the button &ldquo;Submit&rdquo;.</p>
<h3>Why the obvious did not come</h3>
<p>&ldquo;Near&rdquo; means that something lies no more than 50 pixels away. Both the little box and the button fulfil this. Then the middle point is measured, the middle of the label to the middle of the box and to the middle of the button. The label is a long word. Its middle is in the middle of the word, and from there it is further to the little box at the right end than to the button underneath.</p>
<p>So the calculation is right, and yet the result is not what a person means. At the market you would have said &ldquo;not that one&rdquo; once more. A program cannot do that.</p>
<p>In the last line, on the login page, it works beautifully: to the left of the password there is the user name. There three fields stand in a row, and there is no doubt about what &ldquo;to the left&rdquo; means. The clearer the arrangement, the more reliable the answer. In a table with narrow rows, though, &ldquo;below&rdquo; may hit the row after next.</p>
<p>Learn from it what these locators are good for and what not. They depend on how the page looks. If the window is narrower, the things lie differently, and to the right of something there is suddenly nothing any more. Take them if an element really offers nothing else, and then prefer &ldquo;below&rdquo; and &ldquo;right of&rdquo; to &ldquo;near&rdquo;. And check afterwards what you have got.</p>
{note('Each relative locator sends the page a script to run, so it is slower than a plain CSS selector. Prefer an id or a short CSS selector, and keep relative locators for elements with no good attributes.', 'warn')}
''', kw=['relative locators', 'friendly locators', 'above', 'below', 'toLeftOf', 'toRightOf', 'near', '50 pixels', 'getBoundingClientRect', 'locate_with', 'locateWith', 'chaining'])

K.lesson('choose', 'Choosing a good locator', f'''
<h3>The key under the flowerpot</h3>
<p>A family leaves the key for the neighbour. &ldquo;It&rsquo;s under the flowerpot with the geraniums.&rdquo; In autumn the geraniums are thrown out, and pansies come into the pot. The neighbour stands in front of three flowerpots and has no geraniums. The description had been right on the day it was given. It simply depended on something that somebody else was allowed to change without asking.</p>
<p>With every locator, ask yourself this question: who is allowed to change this, and will they think of my test when they do so. The designer changes colours and spacing. The translator changes words. The developer adds a box somewhere. None of them does anything wrong. If your test depends on it, it breaks.</p>
{steps('From best to last resort', [
    '<b>A unique, stable id.</b> Fast, short and clear. Preferred whenever the id is unique and predictable.',
    '<b>A well written CSS selector.</b> The preferred choice when there is no good id.',
    '<b>XPath.</b> Works as well as CSS and can match text, but the syntax is harder to debug and browsers do not tune it for speed.',
    '<b>Link text and partial link text.</b> Only work on links.',
    '<b>Tag name.</b> Dangerous for a single element, because pages have many of each tag. Useful with find elements.'])}
<p>The order is easy to explain. An id was given in order to find something, and nobody changes it for the sake of beauty. A short CSS selector on a sensible property is nearly as good. XPath can do more and is harder to read. Texts on links are fine as long as nobody translates the page. And the mere kind of element is a last resort.</p>
{table(['Fragile locator', 'Why it breaks', 'Better'], [
    ['<code>/html/body/div[2]/form/input[3]</code>', 'Any new div or input shifts the path', '<code>#lname</code>'],
    ['<code>.btn.btn-primary.mt-3</code>', 'Styling classes change when the design changes', '<code>[data-test="submit"]</code>'],
    ['<code>//button[text()="Submit"]</code>', 'Breaks when the text is translated or reworded', 'An id or a data attribute'],
    ['<code>#ember1234</code>', 'Generated ids change on every page load', 'A stable attribute near it']])}
<p>The fourth row deserves a closer look. Some tools that build pages give out ids by themselves, with a number at the end that is different each time. On your screen today it says <code>#ember1234</code>, tomorrow <code>#ember1187</code>. If an id has a number in it, reload the page twice and see whether it stays the same.</p>
{scene('a test id agreement', '<p>A team keeps breaking tests whenever designers restyle buttons. They agree with the developers that every element a test touches gets a <code>data-test</code> attribute, such as <code>data-test="checkout-pay"</code>. Tests use <code>[data-test="checkout-pay"]</code>. Designers can now change classes and text freely, and the tests keep passing.</p>')}
<p>If you cannot get such a property, for instance because the page belongs to somebody else, look at what is there for people who use a screen reader. Buttons often have an <code>aria-label</code>, fields have a label with a <code>for</code>. These texts are chosen with care and rarely change, because somebody depends on them. As a side effect you notice where they are missing, and that is a finding of its own.</p>
<p>This agreement is the most effective thing you can do for your tests, and it costs almost nothing. An additional property that is there only for the tests. Everybody can see from its name what it is for, and nobody will rename it for reasons of beauty. Talk to the developers about it. Usually they are glad to be told at last what they must not touch.</p>
{note('Keep locators in one place, apart from the steps that use them. The documentation recommends declaring them separately, which is exactly what a page object does. Chapter 5.2 shows the pattern.', 'exam')}
{ladder(
    '<p>A locator is directions to an element. Short, unique directions that do not depend on looks are the best.</p>',
    '<p>id first, then CSS, then XPath. Avoid long absolute paths and styling classes. Relative locators help when an element has no good attribute.</p>',
    '<p>id, name and class name compile to CSS in the bindings, so all of them run on the browser selector engine. Narrowing the scope, for example finding inside one form, cuts the work the browser does and the chance of a wrong match.</p>',
    '<p>Locator stability is a contract between test and product code. Dedicated test attributes make that contract explicit and survive redesigns, translation and framework changes that rename generated ids.</p>')}
<h3>A second example: the seed library of Rovaniemi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Aino and Veikko look after a seed exchange in Rovaniemi in Finland. On the website people can see which seeds are there and reserve a bag. Aino has written 26 tests. In almost every one of them there is a line that begins with <code>/html/body/div[3]/div/div[2]</code>. She had copied it out of the browser, since that was offered.</p>
<p>In March Veikko adds a line at the top of the page: &ldquo;We are open again from 4 April.&rdquo; That is all he does. The next morning 26 tests are red. He is quite shocked and takes the line out again.</p>
<p>&ldquo;No,&rdquo; says Aino, &ldquo;leave it in. It is my fault.&rdquo; She takes the first one and asks herself how she would describe the button to a person. &ldquo;The Reserve button on the card with the runner beans.&rdquo; Then she writes it like this. First she looks for the card on which &ldquo;Runner beans&rdquo; stands, and in it the button. For the button Veikko gives her a property of its own, <code>data-test="reserve"</code>, on all the cards. It takes him ten minutes.</p>
<p>She rewrites all 26, and it takes her an afternoon. In doing so she makes a discovery. One test that checks the runner beans had been pressing the button for the broad beans for months. It said &ldquo;the second button in the list&rdquo;, and in January a new sort had been added at the top. The test had been green all the time. It had just been checking something else.</p>
<p>In summer the page gets a new design, green instead of brown, and the cards now stand side by side instead of below one another. Two tests turn red. In both of them the text of a button had been changed, from &ldquo;Reserve&rdquo; to &ldquo;Put aside for me&rdquo;. Aino smiles about it, and corrects the two lines before the coffee is ready.</p>
<h3>A wrong belief: the browser supplies the best locator</h3>
<p>With a right click in the developer tools you can copy a selector. It is tempting because it always works at once. The browser does not know what will change, though. It describes the way from the garden gate to the cupboard as it is lying there today. Use the tool in order to look at the element. Then write the description yourself, short, and by something that somebody has put there on purpose.</p>
<h3>What you should take with you</h3>
<p>The house number is better than the blue door. If several houses fit, you get the first one, and nobody says anything. CSS and XPath are directions, and those that begin anywhere last longer than those from the garden gate. &ldquo;The one next to it&rdquo; is good for people and tricky for programs. And before you put a key under a flowerpot, ask who is allowed to throw away the geraniums.</p>
<p>Something for today: open a page that you use often, and choose three things on it: a button, a field and a link. Write two locators for each, one with an id or a property and one with a path. Check in the console that each finds exactly one element. Then beside each write down who could change it without knowing about your test.</p>
''', kw=['best locator', 'stable locator', 'data-test', 'id first', 'fragile locators', 'generated ids', 'encouraged practices', 'page object'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'How many traditional locator strategies does the Selenium documentation list?', ['5', '6', '8', '10'], 2,
       'Count id, name, class name and the rest.', 'Eight: class name, css selector, id, name, link text, partial link text, tag name and xpath.')
K.quiz('e', 'What does By.id("lname") find?', ['Elements whose name is lname', 'The element whose id attribute is lname', 'Links with text lname', 'Any element containing lname'], 1,
       'The id attribute.', 'id finds the element whose ID attribute matches.')
K.quiz('e', 'Which locator only works on links?', ['tag name', 'link text', 'css selector', 'name'], 1,
       'Its name says it.', 'link text and partial link text only work on anchor elements.')
K.quiz('m', 'class name "information" matches two inputs. What does find element return?', ['Both', 'The first in page order', 'The last', 'An error'], 1,
       'Singular.', 'find element returns the first match. find elements returns both.')
K.quiz('m', 'Which locator strategies does the W3C protocol itself define?', ['All eight', 'id, name and class name only', 'css selector, link text, partial link text, tag name and xpath', 'Only xpath'], 2,
       'id is not one of them.', 'The W3C spec has five. Bindings turn id, name and class name into CSS.')
K.quiz('m', 'What is the main risk of /html/body/div[2]/form/input[3]?', ['It is too short', 'It breaks when the page structure changes', 'Browsers do not support XPath', 'It is case sensitive'], 1,
       'Absolute paths.', 'An absolute path depends on every level of the page, so any added element breaks it.')
K.quiz('m', 'What does near() mean for a relative locator?', ['Inside the anchor', 'At most 50 pixels away', 'The next sibling in HTML', 'Same parent'], 1,
       'A distance in pixels.', 'The documentation says near finds an element at most 50px from the anchor.')
K.quiz('h', 'Which can XPath do that CSS selectors cannot?', ['Match by attribute', 'Match direct children', 'Match by visible text and move to a parent', 'Match by id'], 2,
       'Think text() and ..', 'XPath can test text() and walk up with .. or the parent axis. CSS cannot.')
K.quiz('h', 'According to the documentation, which locator is preferred when ids are not available?', ['XPath', 'A well written CSS selector', 'Tag name', 'Partial link text'], 1,
       'The encouraged practices page.', 'If unique IDs are unavailable, a well written CSS selector is the preferred method.')
K.quiz('x', 'Relative locators use which browser function to compare positions?', ['offsetTop', 'getBoundingClientRect()', 'scrollIntoView()', 'elementFromPoint()'], 1,
       'It returns a rectangle.', 'The documentation names getBoundingClientRect() as the source of sizes and positions.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A page has 7 input elements. How many elements does find elements with tag name input return?', '7', 'Plural returns every match.',
       ['tag name matches every element with that tag.', 'find elements returns all of them in page order.', eq('7 elements')], check=7)
K.calc('e', 'near() allows at most 50 pixels. A checkbox is 42 pixels from a label and a button is 48 pixels away. How many qualify?', '2', 'Compare each with 50.',
       ['42 ≤ 50, so the checkbox qualifies.', '48 ≤ 50, so the button qualifies too.', eq('2 elements qualify, which is why near can surprise you')], check=2)
K.calc('m', 'An absolute XPath has 6 levels. Each release, each level has a 5 % chance of changing. What is the chance it survives one release, in percent?', '73.51', 'Every level must survive.',
       ['One level survives with 0.95.', 'Six levels must all survive: 0.95⁶.', eq('0.95⁶ ≈ 0.7351 = 73.51 %')], check=73.51, tol=0.05, unit='%')
K.calc('m', 'Same release model, but a short CSS selector depends on only 1 level. How many percentage points more likely is it to survive?', '21.49', 'Compare 95 % with 73.51 %.',
       ['One level survives with 95 %.', 'Six levels survive with 73.51 %.', eq('95 − 73.51 = 21.49 points')], check=21.49, tol=0.05)
K.calc('h', 'An input sits 120 px below a label. The next input sits 195 px below it. Which distance does below() pick first, in px?', '120', 'The closest one wins.',
       ['Both inputs are below the label.', 'Relative locators sort the candidates by the distance between centres.', eq('120 px, the nearer input')], check=120, unit='px')
K.calc('x', 'A suite uses 400 locators. 30 % are XPath, and moving to CSS saves 4 ms per lookup. Each locator is used 25 times per run. How many seconds per run would switching save?', '12', 'Count XPath lookups.',
       ['XPath locators: 30 % of 400 = 120.', 'Lookups: 120 × 25 = 3,000.', eq('3,000 × 4 ms = 12,000 ms = 12 seconds')], check=12)

# ---------------------------------------------------------------- assignments
K.assign('tocss', 'm', 'Turn a locator into what the Python binding sends',
         '<p>Write <code>to_w3c(by, value)</code> that returns <code>(using, value)</code> as the Python binding sends it. id becomes css selector <code>[id="value"]</code>, name becomes <code>[name="value"]</code>, class name becomes <code>.value</code>. css selector, xpath, tag name, link text and partial link text pass through unchanged.</p>',
         '''
def to_w3c(by, value):
    # your code here
    pass
''', [('to_w3c("id", "lname")', ('css selector', '[id="lname"]')), ('to_w3c("name", "newsletter")', ('css selector', '[name="newsletter"]')), ('to_w3c("class name", "information")', ('css selector', '.information')), ('to_w3c("xpath", "//a")', ('xpath', '//a')), ('to_w3c("link text", "Home")', ('link text', 'Home'))],
         '''
def to_w3c(by, value):
    if by == "id":
        return ("css selector", '[id="' + value + '"]')
    if by == "name":
        return ("css selector", '[name="' + value + '"]')
    if by == "class name":
        return ("css selector", "." + value)
    return (by, value)
''', 'Handle the three converted strategies, then return the rest unchanged.', '<p>The real binding also escapes special characters in the value. This version keeps the idea and leaves that out.</p>')
K.assign('fragile', 'e', 'Spot a fragile XPath',
         '<p>Write <code>is_absolute(xpath)</code> that returns True when an XPath is absolute, which means it starts with a single <code>/</code> and not with <code>//</code>.</p>',
         '''
def is_absolute(xpath):
    # your code here
    pass
''', [('is_absolute("/html/body/form/input[1]")', True), ('is_absolute("//input[@name=\'fname\']")', False), ('is_absolute("(//input)[2]")', False)],
         '''
def is_absolute(xpath):
    return xpath.startswith("/") and not xpath.startswith("//")
''', 'Check the first two characters.', '<p>A path in brackets such as <code>(//input)[2]</code> starts with a bracket, so it is relative too.</p>')

K.must('Eight strategies', 'id, name, class name, css selector, xpath, tag name, link text, partial link text. find element returns the first match.')
K.must('Five on the wire', 'W3C defines css selector, link text, partial link text, tag name and xpath. Bindings turn id, name and class name into CSS.')
K.must('CSS and XPath', 'CSS: #id, .class, tag[attr="v"], parent > child. XPath adds text matching and moving up to a parent. Prefer relative XPath (//).')
K.must('Relative locators', 'above, below, toLeftOf, toRightOf and near (50 px), built on getBoundingClientRect. They depend on layout, so check what they return.')
K.must('Preference', 'Unique stable id, then a short CSS selector, then XPath. Avoid absolute paths, styling classes and generated ids. Consider data-test attributes.')

T = K.topic(
    slug='locators', topic='locators',
    step=(3, 'Find and use elements', 'se-elements', 'Locators, finding elements, interacting with inputs, reading element information, select lists and file upload.', 'Beginner'),
    title='Locators: how Selenium finds an element', short='Locators', badge='3.1', minutes=50, added='2026-10-29',
    lead='Learn all eight locator strategies on one page, read and write CSS selectors and XPath, place elements with relative locators, and pick locators that survive the next redesign.',
    desc='The eight traditional locators run in Java, Python and JavaScript, the five W3C strategies and how bindings convert id, name and class name, CSS selector and XPath side by side, relative locators above, below, left, right and near with a real surprise, and the documentation advice on choosing locators.',
    summary='All eight locator strategies, CSS and XPath, relative locators and how to choose a locator that lasts.',
    keywords=['locators', 'by', 'css selector', 'xpath', 'id', 'name', 'class name', 'relative locators', 'link text', 'tag name'],
    recap='<p>A locator describes an element. Selenium has eight strategies, and the binding turns id, name and class name into CSS for the five W3C ones. CSS is short and fast, XPath can match text and parents, and relative locators place elements by position. Prefer stable ids, then short CSS.</p>')
