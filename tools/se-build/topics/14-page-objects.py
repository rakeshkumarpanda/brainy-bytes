# Chapter 5.2: page objects and page component objects. Sources: selenium.dev documentation (Page object models,
# including Assertions in Page Objects, Page Component Objects and the Summary rules, and Domain specific language),
# Martin Fowler's PageObject note as cited by the documentation, and real runs of the page objects below against
# web-form.html, submitted-form.html and login.html.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

POM = tri('pom', 'Two page objects, one component and three tests', java=r'''
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.util.List;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import pages.Field;
import pages.ReceivedPage;
import pages.WebFormPage;

public class WebFormTest {
    WebDriver driver;

    @BeforeEach
    void start() { driver = new ChromeDriver(); }

    @Test
    void submittingTextShowsReceived() {
        WebFormPage form = WebFormPage.open(driver);  ## The test talks to pages, not to locators.
        form.field("Text input").fill("Selenium");
        ReceivedPage received = form.submit();  ## submit() moves to another page, so it returns that page object.
        assertEquals("Received!", received.message());  ## The assertion stays in the test.
    }

    @Test
    void onlyOneFieldIsDisabled() {
        List<Field> fields = WebFormPage.open(driver).fields();
        assertEquals(11, fields.size());  ## Eleven labelled controls on this page.
        assertEquals(List.of("Disabled input"), fields.stream().filter(f -> !f.isEnabled()).map(Field::name).toList());
    }

    @Test
    void refusesTheWrongPage() {
        driver.get("https://www.selenium.dev/selenium/web/login.html");
        assertThrows(IllegalStateException.class, () -> new WebFormPage(driver));  ## The constructor checks the page and fails loudly.
    }

    @AfterEach
    void stop() { driver.quit(); }
}
''', py=r'''
import pytest
from selenium import webdriver

from pages.web_form_page import WebFormPage


@pytest.fixture
def driver():
    driver = webdriver.Chrome()
    yield driver
    driver.quit()


def test_submitting_text_shows_received(driver):
    form = WebFormPage.open(driver)  ## The test talks to pages, not to locators.
    form.field("Text input").fill("Selenium")
    received = form.submit()  ## submit() moves to another page, so it returns that page object.
    assert received.message() == "Received!"  ## The assertion stays in the test.


def test_only_one_field_is_disabled(driver):
    fields = WebFormPage.open(driver).fields()
    assert len(fields) == 11  ## Eleven labelled controls on this page.
    assert [f.name() for f in fields if not f.is_enabled()] == ["Disabled input"]


def test_refuses_the_wrong_page(driver):
    driver.get("https://www.selenium.dev/selenium/web/login.html")
    with pytest.raises(ValueError):  ## The constructor checks the page and fails loudly.
        WebFormPage(driver)
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');
const assert = require('assert');
const { WebFormPage } = require('./pages/web_form_page');

describe('Web form with page objects', function () {
  let driver;
  beforeEach(async function () { driver = await new Builder().forBrowser(Browser.CHROME).build(); });

  it('shows Received! after submitting text', async function () {
    const form = await WebFormPage.open(driver);  ## The test talks to pages, not to locators.
    await (await form.field('Text input')).fill('Selenium');
    const received = await form.submit();  ## submit() moves to another page, so it returns that page object.
    assert.strictEqual(await received.message(), 'Received!');  ## The assertion stays in the test.
  });

  it('has only one disabled field', async function () {
    const fields = await (await WebFormPage.open(driver)).fields();
    assert.strictEqual(fields.length, 11);  ## Eleven labelled controls on this page.
    const disabled = [];
    for (const f of fields) if (!(await f.isEnabled())) disabled.push(await f.name());
    assert.deepStrictEqual(disabled, ['Disabled input']);
  });

  it('refuses the wrong page', async function () {
    await driver.get('https://www.selenium.dev/selenium/web/login.html');
    await assert.rejects(WebFormPage.at(driver), /This is not the web form/);  ## The check fails loudly.
  });

  afterEach(async function () { await driver.quit(); });
});
''', mode={'java': 'junit', 'py': 'pytest', 'js': 'mocha'}, extra={
    'java': {
        'pages/WebFormPage.java': r'''
package pages;

import java.util.List;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;

public class WebFormPage {
    static final String URL = "https://www.selenium.dev/selenium/web/web-form.html";
    private final By fieldsBy = By.cssSelector("label.form-label");  ## Locators live here and nowhere else.
    private final By submitBy = By.cssSelector("button[type=submit]");
    private final WebDriver driver;

    public WebFormPage(WebDriver driver) {
        this.driver = driver;
        if (!"Web form".equals(driver.getTitle())) {  ## The one check a page object should make: am I on the right page?
            throw new IllegalStateException("This is not the web form, it is: " + driver.getTitle());
        }
    }

    public static WebFormPage open(WebDriver driver) {
        driver.get(URL);
        return new WebFormPage(driver);
    }

    public List<Field> fields() {
        return driver.findElements(fieldsBy).stream().map(Field::new).toList();  ## Wrap every label element in a Field component.
    }

    public Field field(String name) {
        return fields().stream().filter(f -> f.name().equals(name)).findFirst()
            .orElseThrow(() -> new IllegalArgumentException("No field called " + name));
    }

    public ReceivedPage submit() {
        driver.findElement(submitBy).click();
        return new ReceivedPage(driver);
    }
}
''',
        'pages/Field.java': r'''
package pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;

public class Field {  ## A page component: one label and the control inside it.
    private final WebElement root;

    public Field(WebElement root) { this.root = root; }

    public String name() { return root.getText().split("\n")[0].trim(); }  ## The first line of the label is its name.

    private WebElement control() { return root.findElement(By.cssSelector("input, textarea, select")); }  ## Search inside this component only.

    public boolean isEnabled() { return control().isEnabled(); }

    public Field fill(String text) {
        control().clear();
        control().sendKeys(text);
        return this;  ## Returning itself allows field(...).fill(...).fill(...).
    }
}
''',
        'pages/ReceivedPage.java': r'''
package pages;

import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

public class ReceivedPage {
    private final WebDriver driver;

    public ReceivedPage(WebDriver driver) {
        this.driver = driver;
        new WebDriverWait(driver, Duration.ofSeconds(3)).until(ExpectedConditions.titleIs("Web form - target page"));  ## The page arrives after a navigation, so wait for it instead of checking once.
    }

    public String message() { return driver.findElement(By.id("message")).getText(); }
}
'''},
    'py': {
        'pages/web_form_page.py': r'''
from selenium.webdriver.common.by import By

from pages.field import Field
from pages.received_page import ReceivedPage


class WebFormPage:
    URL = "https://www.selenium.dev/selenium/web/web-form.html"
    FIELDS = (By.CSS_SELECTOR, "label.form-label")  ## Locators live here and nowhere else.
    SUBMIT = (By.CSS_SELECTOR, "button[type=submit]")

    def __init__(self, driver):
        self.driver = driver
        if driver.title != "Web form":  ## The one check a page object should make: am I on the right page?
            raise ValueError("This is not the web form, it is: " + driver.title)

    @classmethod
    def open(cls, driver):
        driver.get(cls.URL)
        return cls(driver)

    def fields(self):
        return [Field(e) for e in self.driver.find_elements(*self.FIELDS)]  ## Wrap every label element in a Field component.

    def field(self, name):
        for f in self.fields():
            if f.name() == name:
                return f
        raise LookupError("No field called " + name)

    def submit(self):
        self.driver.find_element(*self.SUBMIT).click()
        return ReceivedPage(self.driver)
''',
        'pages/field.py': r'''
from selenium.webdriver.common.by import By


class Field:  ## A page component: one label and the control inside it.
    def __init__(self, root):
        self.root = root

    def name(self):
        return self.root.text.split("\n")[0].strip()  ## The first line of the label is its name.

    def control(self):
        return self.root.find_element(By.CSS_SELECTOR, "input, textarea, select")  ## Search inside this component only.

    def is_enabled(self):
        return self.control().is_enabled()

    def fill(self, text):
        self.control().clear()
        self.control().send_keys(text)
        return self  ## Returning itself allows field(...).fill(...).fill(...).
''',
        'pages/received_page.py': r'''
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait


class ReceivedPage:
    def __init__(self, driver):
        self.driver = driver
        WebDriverWait(driver, 3).until(EC.title_is("Web form - target page"))  ## The page arrives after a navigation, so wait for it instead of checking once.

    def message(self):
        return self.driver.find_element(By.ID, "message").text
'''},
    'js': {
        'pages/web_form_page.js': r'''
const { By } = require('selenium-webdriver');
const { Field } = require('./field');
const { ReceivedPage } = require('./received_page');

const URL = 'https://www.selenium.dev/selenium/web/web-form.html';
const FIELDS = By.css('label.form-label');  ## Locators live here and nowhere else.
const SUBMIT = By.css('button[type=submit]');

class WebFormPage {
  constructor(driver) { this.driver = driver; }

  static async at(driver) {  ## A constructor cannot await, so an async factory does the page check.
    const title = await driver.getTitle();
    if (title !== 'Web form') throw new Error('This is not the web form, it is: ' + title);
    return new WebFormPage(driver);
  }

  static async open(driver) {
    await driver.get(URL);
    return WebFormPage.at(driver);
  }

  async fields() {
    return (await this.driver.findElements(FIELDS)).map(e => new Field(e));  ## Wrap every label element in a Field component.
  }

  async field(name) {
    for (const f of await this.fields()) if ((await f.name()) === name) return f;
    throw new Error('No field called ' + name);
  }

  async submit() {
    await this.driver.findElement(SUBMIT).click();
    return ReceivedPage.at(this.driver);
  }
}

module.exports = { WebFormPage };
''',
        'pages/field.js': r'''
const { By } = require('selenium-webdriver');

class Field {  ## A page component: one label and the control inside it.
  constructor(root) { this.root = root; }

  async name() { return (await this.root.getText()).split('\n')[0].trim(); }  ## The first line of the label is its name.

  control() { return this.root.findElement(By.css('input, textarea, select')); }  ## Search inside this component only.

  async isEnabled() { return (await this.control()).isEnabled(); }

  async fill(text) {
    const c = await this.control();
    await c.clear();
    await c.sendKeys(text);
    return this;
  }
}

module.exports = { Field };
''',
        'pages/received_page.js': r'''
const { By, until } = require('selenium-webdriver');

class ReceivedPage {
  constructor(driver) { this.driver = driver; }

  static async at(driver) {
    await driver.wait(until.titleIs('Web form - target page'), 3000);  ## The page arrives after a navigation, so wait for it instead of checking once.
    return new ReceivedPage(driver);
  }

  async message() { return this.driver.findElement(By.id('message')).getText(); }
}

module.exports = { ReceivedPage };
'''}})

K.lesson('why', 'Why page objects', f'''
<h3>The caretaker who knows where the tap is</h3>
<p>In a large house with sixty flats there is a caretaker. If water is dripping from the ceiling on the third floor, you ring him and say: &ldquo;Please turn off the water on the third floor.&rdquo; You don&rsquo;t know where the tap is. It is in the cellar, behind the bicycles, the second red wheel from the left. He knows. In spring the pipes are renewed, and the tap is now in a cupboard on the landing. You learn nothing about it. You ring, you say the same sentence, and the water stops.</p>
<p>Now imagine a house without him. In every flat there is a note on the fridge: &ldquo;Water: cellar, behind the bicycles, second red wheel from the left.&rdquo; Sixty notes. After the pipes have been renewed, all sixty are wrong. Somebody goes from door to door and corrects them. Flat 41 is on holiday and flat 17 doesn&rsquo;t open. In November, in the middle of the night, somebody is standing in the cellar at flat 17&rsquo;s request, turning a wheel that doesn&rsquo;t exist any more.</p>
<p>Tests are such flats. Each has to know where the button is. If you write the locator into each, you have stuck sixty notes on sixty fridges. If a developer renames the button, sixty tests are red, although nothing at all is broken for any customer.</p>
<p>A page object is the caretaker. It is a class for a page of your application. In it stands, once, where everything is. The tests say what they want: fill in the form, send it off. How that is done is known only to the class.</p>
{viz('se-pom')}
<p>Leave &ldquo;Tests use&rdquo; on &ldquo;Locators copied into each test&rdquo; and go through step by step. Each small box is a test. In step 3 a whole field of them turns red, and underneath it says how many places have to be corrected and how long that takes if you need so and so many minutes for each. Then change to &ldquo;A page object&rdquo;. Look closely: in step 3 all the tests are still red. The caretaker doesn&rsquo;t prevent the pipes from being renewed. But only one place has to be corrected. Now set the number of tests to 60. With the first way it gets longer and longer, with the second nothing changes.</p>
{table(['Without page objects', 'With page objects'], [
    ['Locators are copied into every test that uses the page', 'Each locator is written once, inside the page object'],
    ['A test reads as a list of clicks and CSS selectors', 'A test reads as what the user does: open the form, fill a field, submit'],
    ['A UI change breaks many tests in many files', 'A UI change is fixed in one class'],
    ['Waiting and page checks are repeated', 'The page object waits for its page once, in its constructor']])}
<p>There is also a benefit for those who write the page. If the locators all stand together in one file, you can see at a glance how fragile they are. Five neat names and in between a path as long as your arm. Then somebody can go to the developers with this one line and ask for an <code>id</code>. If it is spread over sixty files, nobody sees it, and nobody asks.</p>
<p>The second row is the one that people notice only later. Read a test full of locators, and you will see <code>button[type=submit]</code> and have to work out what is meant. Read one with page objects, and it says &ldquo;open the form, fill in &rsquo;Text input&rsquo;, submit&rdquo;. That is a sentence which you can read to the person who ordered the form. If they say &ldquo;no, before that you have to tick something&rdquo;, you have found a mistake without running a single test.</p>
{scene('the renamed button', '<p>A shop has 60 checkout tests. The design team changes the Pay button from an id to a data attribute. Without page objects the change touches 60 files and two of them are missed, so the nightly run is red for a day. With a CheckoutPage class, one line changes in one file and all 60 tests pass again on the next run.</p>')}
<p>Two of the 60 files were overlooked. Whoever has ever replaced something by hand in 60 files knows that it isn&rsquo;t carelessness. It is simply what happens with sixty.</p>
''', kw=['page object', 'page object model', 'pom', 'design pattern', 'maintenance', 'duplication', 'locators in one place'])

K.lesson('pom', 'Write page objects and components', f'''
<h3>What the caretaker says and what he keeps to himself</h3>
<p>A good caretaker has a few sentences that he understands. &ldquo;Turn off the water.&rdquo; &ldquo;Turn on the heating.&rdquo; &ldquo;Is the lift working?&rdquo; He doesn&rsquo;t tell you the number of the wheel, and you don&rsquo;t ask. If one day you do need the number, something is wrong with the sentences.</p>
<p>Sometimes he passes you on. &ldquo;The laundry room is in the building next door, my colleague there will help you.&rdquo; From then on you talk to the colleague. And he doesn&rsquo;t judge. If you ask whether the lift is working, he says yes or no. Whether that is good enough, you decide.</p>
{POM}
<p>In the example there are several files. Begin with the test, since that is where you see what it is all for. There is no locator in it, not a single one. <code>WebFormPage.open</code> opens the page and gives you the caretaker. <code>form.field("Text input").fill("Selenium")</code> fills in the field with this name. And now the most important line: <code>submit()</code> gives something back, the caretaker of the next page. After sending off, you are no longer on the form, so the old one can&rsquo;t help you any more. The method tells you so by handing you over to his colleague. In your editor, only what is possible on the new page is then suggested to you.</p>
<p>Then look into the page object. At the very top there are the two locators, and they are private. Nobody outside sees them. In the constructor there is a check: is the title right? If not, it breaks off straight away with a sentence that says which page it is instead. The third test shows this on purpose. It opens the login page and calls the caretaker of the form, and he refuses.</p>
<p>How detailed should this check be. One feature that only this page has is enough: the title, or a heading. Don&rsquo;t check ten things. If you make a list of everything that ought to be there, the caretaker will soon refuse to work because somebody has changed the colour of the footer. He should recognise his house and not inspect it.</p>
<p>This refusal saves you a great deal of time. Without it the test would go on on the wrong page, and somewhere, five steps later, a field would be missing. You would look for the field. Now it says at the first step: &ldquo;This is not the web form.&rdquo;</p>
<h3>The small caretakers inside the big one</h3>
<p>The third class is called <code>Field</code> and does not describe a page at all but a single label with what belongs to it. The form has eleven of these. Instead of writing eleven locators there is one class that knows how such a pair is built, and eleven objects of it. Its search always begins at its own label, so it can&rsquo;t get hold of its neighbour&rsquo;s field.</p>
<p>Every part that repeats is suitable for this: a product card in a list, a row in a table, the menu at the top. A row object that knows its name, its price and its &ldquo;Delete&rdquo; button will make a test of forty lines into one of six.</p>
{table(['Rule from the documentation', 'Where it shows in the example'], [
    ['The public methods represent the services the page offers', '<code>field</code>, <code>fields</code>, <code>submit</code>, <code>message</code>'],
    ['Try not to expose the internals of the page', 'Locators are private. <code>Field.control()</code> is private in Java'],
    ['Generally do not make assertions', 'Every <code>assert</code> is in the test file'],
    ['The one allowed check: the right page is loaded', 'The constructors check the title, or wait for it after a navigation'],
    ['Methods return other page objects, components or themselves', '<code>submit()</code> returns ReceivedPage, <code>fill()</code> returns the Field'],
    ['A page object need not represent an entire page', '<code>Field</code> represents one labelled control']])}
<p>Notice too what <code>fill</code> gives back: itself. So you can write one call after another in a row, <code>form.field("Text input").fill("Selenium")</code> and straight on. It reads almost like a sentence. Don&rsquo;t overdo it, though. If a chain runs over five lines and fails, the report names only the one line, and you have to guess at which link it broke.</p>
<p>These are the house rules from the documentation, and next to each it says where you can find it in the example. The third deserves a word. The comparing stays in the test. If the caretaker himself decides what is good, you need a different one for every test, because one test expects success and the next a message about an error. He supplies what is there. The test judges.</p>
<p>The fourth is the exception to it. There is one thing that he may check: whether he is in the right house.</p>
{note('ReceivedPage waits for its title, while WebFormPage checks the title once. The web form is opened with get(), which returns after the page loads. The received page appears after a click, and chapter 3.3 showed that the next command can run before the new page is there.', 'tip')}
''', kw=['page object', 'page component', 'component object', 'constructor check', 'return page object', 'fluent', 'no assertions in page objects', 'encapsulation'])

K.lesson('design', 'Design choices and the limits of page objects', f'''
<h3>When the caretaker has too much to do</h3>
<p>After a year a class has 900 lines. It is called <code>ShopPage</code> and can do everything: search, order, change the address, print invoices. Whoever adds something adds it there, because everything is there. This is the caretaker of a whole town. He no longer finds his own keys.</p>
<p>If you notice this, divide it according to what can be seen. The menu at the top is on every page, so it becomes a class of its own that the others use. The basket on the right is one too. What remains is small and has a name that fits.</p>
<p>The opposite exists as well. For a page with one button that a single test uses, you don&rsquo;t need a class. A note on one fridge is all right. Build the caretaker when the second flat asks for the same thing.</p>
{table(['Choice', 'What the documentation or practice suggests'], [
    ['Same action, different result', 'Write two methods, for example loginAsValidUser and loginExpectingError, each returning the page that really follows'],
    ['A part that appears on many pages', 'A component object such as a header, a menu or a product card, used inside page objects'],
    ['Where waits go', 'Inside the page object, so tests do not repeat them'],
    ['Base class', 'Shared code such as the driver field and a wait helper. Keep it small'],
    ['PageFactory in Java', 'An older helper that fills fields annotated with @FindBy. Plain By fields, as in the example, work in every language']])}
<p>And how do you begin if you already have a hundred tests without a single caretaker. Not with a large rebuilding. Next time a test is red because a button has changed, don&rsquo;t correct only this one place. Build the class for this one button, let the ten tests that use it go through it, and leave everything else as it is. After three months the most important pages have a caretaker, and nobody has had to ask for permission to stop work for two weeks. The pages that never change remain as they are, and that is quite right.</p>
<p>Take the first row, because it is the one over which people stumble. With the right password you come to your account, with the wrong one you stay where you are. What should <code>login()</code> give back then? The caretaker of the account or the one of the login page? The documentation says: write two methods. The one is for people who will get in, and it returns the account. The other is for people who will be turned away, and it returns the login page. In the test you then read straight away what is expected. <code>loginExpectingError</code> leaves no doubt.</p>
<p>The third row makes tests more stable without anybody noticing. If a page needs a moment, the caretaker waits, and he does it in the one place. As long as every test waits for itself, there will be one that forgets it.</p>
<p>The last is for those who come across older Java projects. There is <code>@FindBy</code> above every field, and a helper that fills them. It works. You don&rsquo;t have to rebuild anything, but for something new the simple way is easier to understand and is the same in every language.</p>
<h3>One floor higher</h3>
<p>There are sentences that go beyond a single page. &ldquo;Buy a rucksack&rdquo; is: search, choose, put in the basket, enter the address, pay. Five pages. If ten tests need a purchase that has been completed, write a method that calls the five caretakers one after another, and call it <code>shop.buy("rucksack")</code>.</p>
<p>With this a language gradually comes into being that belongs to your company. The words in it are those that are also used at the coffee machine: buy, cancel, send back, give a voucher. When somebody from customer service explains a case to you, you can almost write it down word for word. That is worth more than any clever trick in the code, and it only works if you also really take the words of the others and don&rsquo;t invent your own.</p>
{ladder(
    '<p>A page object is a class for one page. Tests call its methods, so a change to the page is fixed in one place.</p>',
    '<p>Locators and waits live in the page object, assertions live in the test. Methods that move to another page return that page object. Repeated parts become component objects.</p>',
    '<p>The constructor checks that the right page is loaded, or waits for it after a navigation. Different results for the same action are modelled as different methods, as the documentation summary says.</p>',
    '<p>On top of page objects, a domain layer gives business level steps. Components scope their searches to a root element, which also makes them reusable in lists, tables and repeated cards.</p>')}
<h3>A second example: the garden allotments in Vilnius</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Rūta looks after the page of an allotment association on the edge of Vilnius. Members reserve the shredder there, report a broken fence and pay their annual fee. Her neighbour Jonas, who used to test software, offers to help. In winter he writes 34 tests.</p>
<p>In March the association gets a new page design. The button &ldquo;Reserve&rdquo; becomes &ldquo;Book&rdquo;, and the menu moves from the left to the top. On the evening after the change, 29 tests are red. Rūta is frightened and rings him up. &ldquo;Is everything broken?&rdquo; Nothing is broken. He explains it to her with the water tap, and she understands at once, because in the association exactly the same had happened: the tap by the entrance had been moved, and in 80 information letters there was the old place.</p>
<p>He takes three evenings. On the first he writes a class for the page with the shredder and a small one for the menu. On the second he goes through the tests and replaces every locator with a sentence. While doing so he notices that he had written the same thing in four different ways, once with the id, once with the text, twice with a path. On the third he reads the tests to Rūta, because he wants to know whether the words are right.</p>
<p>&ldquo;A member reserves the shredder for Saturday. A second member reserves it for the same Saturday and gets a message.&rdquo; She nods. &ldquo;A member who hasn&rsquo;t paid reserves the shredder and gets a message.&rdquo; She shakes her head. &ldquo;They&rsquo;re allowed to reserve it. They just don&rsquo;t get the key.&rdquo; That had been in the test since January, and in the page too, and a member had complained about it. Nobody had been able to read it in the old version, since there it said <code>div.err-2</code>.</p>
<p>In May &ldquo;Book&rdquo; becomes &ldquo;Reserve&rdquo; again, because the members don&rsquo;t want to get used to it. Jonas changes one line. He tells Rūta about it the next day over the fence, and she asks why he is telling her something so unimportant.</p>
<p>In June another association asks whether they could use the tests as well. Their page looks quite different, but there too somebody reserves a shredder, reports a fence and pays a fee. Jonas writes new classes for it, one for each page, with the same sentences as before. The tests themselves he copies over and changes nothing in them but the names of the members. Only then does he really understand what he had built on those three evenings.</p>
<h3>A wrong belief: page objects mean a class for every page</h3>
<p>The name leads you astray. It is not about pages but about whatever the tests have to know together. Sometimes this is a page, sometimes it is a menu, sometimes a window that appears on ten pages. Whoever creates a class for each page as a matter of duty, with one method per button (<code>clickSubmit</code>, <code>clickCancel</code>, <code>typeName</code>), has merely moved the notes from the fridge into a folder. The test then still says which buttons are pressed and not what is wanted. Ask yourself with each method: would somebody say this sentence who doesn&rsquo;t know the page. &ldquo;Send off the form&rdquo; yes. &ldquo;Click on the third button&rdquo; no.</p>
<h3>What you should take with you</h3>
<p>If sixty tests know where a button is, sixty tests are wrong when it moves. So one class knows it, and the tests say only what they want. Its methods are sentences from the everyday life of the users. If one leads to another page, it hands over the caretaker of that page. It checks whether it is on the right page, and otherwise it leaves the judging to the test. Parts that repeat get a small class of their own.</p>
<p>Something for today: take a page that you know, and write down five sentences that a user would say about it. Not a word about buttons or fields. These are the names of your methods. Then look into an existing test and count how many locators there are in it. That is the number of notes on the fridge.</p>
''', kw=['page factory', 'findby', 'base page', 'domain specific language', 'component', 'design', 'loadable component'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What is the main benefit of page objects?', ['Faster browsers', 'A UI change is fixed in one place', 'No need for waits', 'Shorter test names'], 1,
       'Maintenance.', 'Locators and page code live in one class, so a change is fixed once.')
K.quiz('e', 'Where should assertions go?', ['In the page object', 'In the test', 'In the driver', 'In the locator'], 1,
       'The documentation is clear.', 'Page objects should never make verifications. Assertions belong to the test.')
K.quiz('e', 'What should submit() return when it moves the browser to a new page?', ['Nothing', 'The page object of the new page', 'A boolean', 'The WebDriver'], 1,
       'Return the next page.', 'Methods that navigate return the page object of where you land.')
K.quiz('m', 'Which single check may a page object make?', ['That a test passed', 'That the right page is loaded', 'That the database is up', 'That the button is green'], 1,
       'In the constructor.', 'The documentation allows one verification: the page, and possibly critical elements, loaded correctly.')
K.quiz('m', 'What is a page component object?', ['A whole page', 'An object for a repeated part of a page, such as a card or a field', 'A Grid node', 'A JUnit extension'], 1,
       'Smaller than a page.', 'A component object represents a discrete chunk of a page and can be used inside page objects.')
K.quiz('m', 'Why does the Field component search with root.findElement and not driver.findElement?', ['It is faster to type', 'So it only looks inside its own label', 'driver.findElement does not work', 'To avoid waits'], 1,
       'Scope.', 'Searching from the root keeps the component to its own part of the page, chapter 3.2 style.')
K.quiz('m', 'A login can succeed or show an error. How does the documentation suggest modelling that?', ['One method returning Object', 'Two methods, one per result', 'An if in the test', 'A global flag'], 1,
       'Different results, different methods.', 'Different results for the same action are modelled as different methods.')
K.quiz('h', 'Why does ReceivedPage wait for its title instead of checking it once?', ['Titles are slow', 'It appears after a click, and the next command can run before it loads', 'Waits are required in constructors', 'To avoid a stale element'], 1,
       'After a navigation.', 'The page appears after a click, so a single check could run too early.')
K.quiz('h', 'The JavaScript page object uses a static async at() method. Why not the constructor?', ['Style only', 'A constructor cannot await', 'Mocha needs it', 'To save memory'], 1,
       'await in a constructor.', 'Checking the title needs an await, which a JavaScript constructor cannot do.')
K.quiz('x', '60 tests each use the submit locator twice. Without page objects, how many places change when it is renamed?', ['1', '60', '120', '2'], 2,
       'Count every copy.', '60 × 2 = 120 copies. With a page object it is 1.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A locator is copied into 25 tests. With a page object, how many copies are there?', '1', 'One home.',
       ['Without: 25 copies.', 'With a page object the tests call a method.', eq('1 copy, inside the page object')], check=1)
K.calc('e', 'The web form page in this chapter has how many labelled fields, and how many of them are disabled? Give the number of enabled fields.', '10', 'Use the real run.',
       ['The test found 11 fields.', 'One is disabled.', eq('11 − 1 = 10 enabled fields')], check=10)
K.calc('m', 'Fixing one copy of a locator takes 2 minutes. A rename touches 60 tests with 2 copies each. How many minutes does the fix take without page objects?', '240', 'Count copies.',
       ['60 × 2 = 120 copies.', 'Each takes 2 minutes.', eq('120 × 2 = 240 minutes, 4 hours')], check=240, unit='min')
K.calc('m', 'With a page object the same rename takes one fix of 2 minutes plus one run of 15 minutes to check. How many minutes are saved compared with 240?', '223', 'Subtract.',
       ['With a page object: 2 + 15 = 17 minutes.', 'Without: 240 minutes.', eq('240 − 17 = 223 minutes saved')], check=223, unit='min')
K.calc('h', 'A shop page shows 6 product cards. A test reads the price of each through a component, with 1 find for the card list and 1 find per card for the price. How many find commands?', '7', 'One list plus one per card.',
       ['1 findElements for the cards.', '6 findElement calls inside the cards.', eq('1 + 6 = 7 commands')], check=7)
K.calc('x', 'A suite has 8 page objects with 6 locators each and 3 components with 2 locators each. A redesign changes 25 % of all locators. How many locators change?', '13.5', 'Count, then take a quarter.',
       ['Page objects: 8 × 6 = 48.', 'Components: 3 × 2 = 6, so 54 in total.', eq('0.25 × 54 = 13.5, so about 14 locators')], check=13.5)

# ---------------------------------------------------------------- assignments
K.assign('fieldname', 'e', 'Read a field name from label text',
         '<p>Write <code>field_name(label_text)</code>. A label wraps its control, so its text can have several lines, for example a select lists its options. Return the first line without spaces at either end.</p>',
         '''
def field_name(label_text):
    # your code here
    pass
''', [('field_name("Text input")', 'Text input'), ('field_name("Dropdown (select)\\nOpen this select menu\\nOne")', 'Dropdown (select)'), ('field_name("  Password  ")', 'Password')],
         '''
def field_name(label_text):
    return label_text.split("\\n")[0].strip()
''', 'split on the line break, then strip.', '<p>This is exactly what the Field component does with the label text in all three languages.</p>')
K.assign('pagecheck', 'm', 'A page object check',
         '<p>Write a class <code>Page</code> with a constructor <code>Page(title, expected)</code>. If <code>title</code> differs from <code>expected</code>, raise <code>ValueError</code> with the text "Expected X but was Y". Otherwise store the title. Then write <code>open_page(title, expected)</code> that returns "ok" when a Page can be built and the error text when it cannot.</p>',
         '''
class Page:
    def __init__(self, title, expected):
        # your code here
        pass


def open_page(title, expected):
    # your code here
    pass
''', [('open_page("Web form", "Web form")', 'ok'), ('open_page("Login", "Web form")', 'Expected Web form but was Login')],
         '''
class Page:
    def __init__(self, title, expected):
        if title != expected:
            raise ValueError("Expected " + expected + " but was " + title)
        self.title = title


def open_page(title, expected):
    try:
        Page(title, expected)
        return "ok"
    except ValueError as e:
        return str(e)
''', 'raise in the constructor, catch in open_page.', '<p>A page object that refuses the wrong page turns a confusing failure several steps later into a clear one at the start.</p>')

K.must('Page object', 'A class that is the interface to one page. Tests call its methods, so a change to the page is fixed in one place.')
K.must('No assertions inside', 'Assertions belong to the test. The only check in a page object is that the right page is loaded.')
K.must('Return the next page', 'A method that moves to another page returns that page object. A method that stays may return itself.')
K.must('Components', 'A page component object models a repeated part, such as a field or a product card, and searches only inside its root element.')
K.must('Waits inside', 'Put waits in the page object, for example a constructor that waits for its title after a navigation.')

T = K.topic(
    slug='page-objects', topic='page-objects',
    step=(5, 'Build a test suite', 'se-suite', 'Test frameworks, page objects, good practices and the errors you will meet.', 'Intermediate'),
    title='Page objects and page components', short='Page objects', badge='5.2', minutes=50, added='2026-10-29',
    lead='Keep locators, waits and page checks in one class per page, so tests read like user steps and a UI change is fixed in one place.',
    desc='Why page objects, with an animation of a locator change with and without them, two page objects and a page component in Java, Python and JavaScript run as real JUnit 5, pytest and Mocha tests, the rules from the Selenium documentation, and design choices such as two methods for two results, base classes, PageFactory and a domain layer.',
    summary='Page objects, page component objects and the rules for writing them.',
    keywords=['page object', 'page object model', 'pom', 'page component', 'design pattern', 'maintainability', 'page factory'],
    recap='<p>A page object is the interface to one page: locators, waits and the page check live inside, assertions live in the test. Methods that navigate return the next page object. Component objects model repeated parts and search only inside their root. When the page changes, one class changes.</p>')
