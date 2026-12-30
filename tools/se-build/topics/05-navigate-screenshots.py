# Chapter 2.2: navigation, browser information, window size and position, screenshots and printing to PDF.
# Sources: selenium.dev documentation (Browser interactions, Browser navigation, Working with windows and tabs:
# window management, TakeScreenshot, TakeElementScreenshot, Print Page), the W3C WebDriver specification
# (Navigate To, Back, Forward, Refresh, Get and Set Window Rect, Take Screenshot, Print Page) and real runs.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

NAV = tri('nav', 'Go somewhere, go back, go forward, reload', java=r'''
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class Navigate {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");  ## Navigate To. The short form of driver.navigate().to(...).
        System.out.println("1 " + driver.getTitle());
        driver.navigate().to("https://www.selenium.dev/selenium/web/xhtmlTest.html");  ## The long form does the same thing.
        System.out.println("2 " + driver.getTitle() + " at " + driver.getCurrentUrl());  ## Title and address of the page now showing.
        driver.navigate().back();  ## Press the Back button.
        System.out.println("3 " + driver.getTitle());
        driver.navigate().forward();  ## Press the Forward button.
        System.out.println("4 " + driver.getTitle());
        driver.navigate().refresh();  ## Reload the current page.
        System.out.println("5 " + driver.getTitle());
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver

driver = webdriver.Chrome()
driver.get("https://www.selenium.dev/selenium/web/web-form.html")  ## Navigate To. Waits for the page load strategy.
print("1", driver.title)
driver.get("https://www.selenium.dev/selenium/web/xhtmlTest.html")  ## A second page. History now holds two entries.
print("2", driver.title, "at", driver.current_url)  ## Title and address of the page now showing.
driver.back()  ## Press the Back button.
print("3", driver.title)
driver.forward()  ## Press the Forward button.
print("4", driver.title)
driver.refresh()  ## Reload the current page.
print("5", driver.title)
driver.quit()
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');

(async function navigate() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.get('https://www.selenium.dev/selenium/web/web-form.html');  ## Navigate To. Waits for the page load strategy.
  console.log('1 ' + await driver.getTitle());
  await driver.navigate().to('https://www.selenium.dev/selenium/web/xhtmlTest.html');  ## The long form of get.
  console.log('2 ' + await driver.getTitle() + ' at ' + await driver.getCurrentUrl());
  await driver.navigate().back();  ## Press the Back button.
  console.log('3 ' + await driver.getTitle());
  await driver.navigate().forward();  ## Press the Forward button.
  console.log('4 ' + await driver.getTitle());
  await driver.navigate().refresh();  ## Reload the current page.
  console.log('5 ' + await driver.getTitle());
  await driver.quit();
})();
''', expect='5 XHTML Test Page')

WIN = tri('window', 'Set the window size and position, then read them back', java=r'''
import org.openqa.selenium.Dimension;
import org.openqa.selenium.Point;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;

public class WindowRect {
    public static void main(String[] args) {
        WebDriver driver = new ChromeDriver();
        WebDriver.Window window = driver.manage().window();  ## Every window command lives under manage().window().
        window.setSize(new Dimension(1024, 768));  ## Restore the window and make it 1024 by 768 pixels.
        window.setPosition(new Point(40, 30));  ## Move its top left corner to x 40, y 30 on the screen.
        Dimension size = window.getSize();  ## Ask the browser for the size it really has.
        Point where = window.getPosition();
        System.out.println("size " + size.getWidth() + " x " + size.getHeight());
        System.out.println("position " + where.getX() + ", " + where.getY());
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver

driver = webdriver.Chrome()
driver.set_window_size(1024, 768)  ## Restore the window and make it 1024 by 768 pixels.
driver.set_window_position(40, 30)  ## Move its top left corner to x 40, y 30 on the screen.
size = driver.get_window_size()  ## A dict with width and height.
where = driver.get_window_position()  ## A dict with x and y.
print("size", size["width"], "x", size["height"])
print("position", str(where["x"]) + ",", where["y"])
print("rect", driver.get_window_rect())  ## One W3C command, Get Window Rect, returns all four numbers at once.
driver.quit()
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');

(async function windowRect() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  const window = driver.manage().window();  ## Window commands live under manage().window().
  await window.setRect({ width: 1024, height: 768, x: 40, y: 30 });  ## JavaScript sets size and position in one call to Set Window Rect.
  const { width, height, x, y } = await window.getRect();  ## Get Window Rect returns all four numbers.
  console.log('size ' + width + ' x ' + height);
  console.log('position ' + x + ', ' + y);
  await driver.quit();
})();
''', expect='size 1024 x 768')

SHOT = tri('shots', 'Save a screenshot of the page and of one element', java=r'''
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import org.openqa.selenium.By;
import org.openqa.selenium.Dimension;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeDriver;

public class Screenshots {
    public static void main(String[] args) throws Exception {
        WebDriver driver = new ChromeDriver();
        driver.manage().window().setSize(new Dimension(1024, 768));
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");
        File page = ((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE);  ## Take Screenshot of the viewport. Selenium writes a temporary PNG file.
        Files.copy(page.toPath(), Path.of("page.png"));  ## Copy it somewhere you will find it.
        WebElement button = driver.findElement(By.cssSelector("button"));
        File only = button.getScreenshotAs(OutputType.FILE);  ## Take Element Screenshot: just the area of the button.
        Files.copy(only.toPath(), Path.of("button.png"));
        for (String name : new String[] {"page.png", "button.png"}) {
            BufferedImage img = ImageIO.read(new File(name));  ## Open the PNG to read its size in pixels.
            System.out.println(name + ": " + img.getWidth() + " x " + img.getHeight());
        }
        driver.quit();
    }
}
''', py=r'''
import struct

from selenium import webdriver
from selenium.webdriver.common.by import By

def png_size(path):  ## A PNG keeps its width and height at bytes 16 to 24 of the file.
    with open(path, "rb") as f:
        return struct.unpack(">II", f.read(24)[16:24])

driver = webdriver.Chrome()
driver.set_window_size(1024, 768)
driver.get("https://www.selenium.dev/selenium/web/web-form.html")
driver.save_screenshot("page.png")  ## Take Screenshot of the viewport and save it as a PNG.
button = driver.find_element(By.CSS_SELECTOR, "button")
button.screenshot("button.png")  ## Take Element Screenshot: just the area of the button.
for name in ("page.png", "button.png"):
    w, h = png_size(name)
    print(f"{name}: {w} x {h}")
driver.quit()
''', js=r'''
const fs = require('fs');
const { Builder, Browser, By } = require('selenium-webdriver');

const pngSize = file => { const b = fs.readFileSync(file); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };  ## A PNG keeps width and height at bytes 16 and 20.

(async function screenshots() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();
  await driver.manage().window().setRect({ width: 1024, height: 768 });
  await driver.get('https://www.selenium.dev/selenium/web/web-form.html');
  const page = await driver.takeScreenshot();  ## Take Screenshot answers with the PNG as base64 text.
  fs.writeFileSync('page.png', page, 'base64');  ## Decode the base64 and write the bytes to a file.
  const button = await driver.findElement(By.css('button'));
  fs.writeFileSync('button.png', await button.takeScreenshot(), 'base64');  ## Take Element Screenshot: just the area of the button.
  for (const name of ['page.png', 'button.png']) {
    const [w, h] = pngSize(name);
    console.log(`${name}: ${w} x ${h}`);
  }
  await driver.quit();
})();
''', expect='button.png:')

PDF = tri('printpdf', 'Print the page to a PDF file', java=r'''
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Base64;
import org.openqa.selenium.Pdf;
import org.openqa.selenium.PrintsPage;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.print.PrintOptions;

public class PrintPdf {
    public static void main(String[] args) throws Exception {
        ChromeOptions options = new ChromeOptions().addArguments("--headless=new");  ## Chromium prints to PDF only in headless mode.
        ChromeDriver driver = new ChromeDriver(options);
        driver.get("https://www.selenium.dev/selenium/web/web-form.html");
        PrintOptions print = new PrintOptions();  ## Paper settings: orientation, page ranges, size, margins, scale, background.
        print.setOrientation(PrintOptions.Orientation.LANDSCAPE);
        Pdf pdf = ((PrintsPage) driver).print(print);  ## The W3C Print Page command. The PDF comes back as base64 text.
        byte[] bytes = Base64.getDecoder().decode(pdf.getContent());  ## Decode it to the real bytes.
        Files.write(Path.of("page.pdf"), bytes);
        System.out.println("page.pdf starts with " + new String(bytes, 0, 5));  ## Every PDF file starts with %PDF-.
        driver.quit();
    }
}
''', py=r'''
import base64

from selenium import webdriver
from selenium.webdriver.common.print_page_options import PrintOptions

options = webdriver.ChromeOptions()
options.add_argument("--headless=new")  ## Chromium prints to PDF only in headless mode.
driver = webdriver.Chrome(options=options)
driver.get("https://www.selenium.dev/selenium/web/web-form.html")
print_options = PrintOptions()  ## Paper settings: orientation, page ranges, size, margins, scale, background.
print_options.orientation = "landscape"
pdf = base64.b64decode(driver.print_page(print_options))  ## The W3C Print Page command answers with base64, so decode it.
with open("page.pdf", "wb") as f:
    f.write(pdf)
print("page.pdf starts with", pdf[:5].decode())  ## Every PDF file starts with %PDF-.
driver.quit()
''', js=r'''
const fs = require('fs');
const { Builder, Browser } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

(async function printPdf() {
  const options = new chrome.Options().addArguments('--headless=new');  ## Chromium prints to PDF only in headless mode.
  const driver = await new Builder().forBrowser(Browser.CHROME).setChromeOptions(options).build();
  await driver.get('https://www.selenium.dev/selenium/web/web-form.html');
  const base64 = await driver.printPage({ orientation: 'landscape' });  ## The W3C Print Page command answers with base64 text.
  const pdf = Buffer.from(base64, 'base64');  ## Decode it to the real bytes.
  fs.writeFileSync('page.pdf', pdf);
  console.log('page.pdf starts with ' + pdf.subarray(0, 5).toString());  ## Every PDF file starts with %PDF-.
  await driver.quit();
})();
''', expect='%PDF-')

K.lesson('navigate', 'Navigate and ask where you are', f'''
<h3>The stack of postcards on the kitchen table</h3>
<p>An aunt is looking at her holiday postcards. They lie in a pile in front of her. She puts one after another to the left, Venice, Trieste, Ljubljana. If she wants to see Trieste again, she takes Ljubljana off and lays it to the right. She can put it back at any time. But then a new card arrives in the post, from Zagreb. She puts it on Trieste. What was lying on the right no longer belongs there, and it goes into the box.</p>
<p>This is exactly how a browser tab remembers where you have been. There is a pile behind you and a pile in front of you. &ldquo;Back&rdquo; takes a card from the left to the right, &ldquo;Forward&rdquo; does the opposite. And whoever goes to a new address in the middle of it loses everything that was lying in front.</p>
<p>With Selenium you move through this pile with four commands. They correspond to what a person has at the top of the window: the address line, the arrow to the left, the arrow to the right and the round arrow.</p>
{table(['What you want', 'Java', 'Python', 'JavaScript'], [
    ['Open an address', '<code>driver.get(url)</code> or <code>navigate().to(url)</code>', '<code>driver.get(url)</code>', '<code>driver.get(url)</code> or <code>navigate().to(url)</code>'],
    ['Back', '<code>navigate().back()</code>', '<code>driver.back()</code>', '<code>navigate().back()</code>'],
    ['Forward', '<code>navigate().forward()</code>', '<code>driver.forward()</code>', '<code>navigate().forward()</code>'],
    ['Reload', '<code>navigate().refresh()</code>', '<code>driver.refresh()</code>', '<code>navigate().refresh()</code>'],
    ['Page title', '<code>getTitle()</code>', '<code>driver.title</code>', '<code>getTitle()</code>'],
    ['Current address', '<code>getCurrentUrl()</code>', '<code>driver.current_url</code>', '<code>getCurrentUrl()</code>']])}
<p>The first row has two ways of writing the same thing. <code>get</code> and <code>navigate().to</code> do exactly the same. In Python there is only <code>get</code>. Take the short one. Two further rows are questions and not movements: the title of the page and its address. Without them you would be walking through a strange town with your eyes closed.</p>
{NAV}
<p>Five steps, and after each it is asked where we are. First the form page. Then the second page. Back, and there is the form again. Forward, the second one. Reload, still the second. Follow the numbers in the output with your finger and move the postcards in your mind while you do so.</p>
{viz('se-history')}
<p>Choose the plan &ldquo;Shopping trip&rdquo; in the animation. At one point somebody goes back and then opens a new address. Watch what happens to the card that was in front. After that take &ldquo;Pressing too far&rdquo;. There somebody presses &ldquo;Back&rdquo; although they are already on the first page. What happens is: nothing. No error either. This is polite for a person and dangerous for a test. Your program believes it has gone back a page and is still standing in the same place.</p>
<p>That is why experienced people always ask after a movement where they have landed. The address is better suited for this than the title, as many pages have the same title.</p>
<p>Addresses often have an appendix that you should know. Behind a question mark there may be further information, <code>?page=2</code>, and behind a hash the place on the page, <code>#comments</code>. When you compare addresses, think about whether these appendices matter to you. If the shop adds the time to every address, a comparison of the entire text will fail each time. Then check whether it contains <code>/account</code>, or take it apart and compare only the path.</p>
{scene('a login redirect', '<p>A test opens the account page of a shop. The shop is not logged in, so it redirects to the login page. The test checks <code>current_url</code> and sees <code>/login?next=/account</code>. After logging in it expects to land back on <code>/account</code>. Reading the address after each step is how the test proves the redirect works.</p>')}
<p>This test proves something that you cannot see by clicking. After the login a person lands on some page and thinks &ldquo;that will be right&rdquo;. The program compares the address letter by letter.</p>
{note('After refresh or any navigation, the elements you found before belong to the old page. Using them raises stale element reference. Find them again on the new page. Chapter 5.4 covers this error in depth.', 'warn')}
<p>There is also a difference between &ldquo;Back&rdquo; and opening the previous address once more. With &ldquo;Back&rdquo; the browser often takes the page out of its memory, with everything that had been typed in. With <code>get</code> it fetches it anew. A customer who goes back from the payment page to correct the address expects to find their text still there. If you want to check this, you have to use <code>back</code> and must not take the shortcut.</p>
<p>This box announces an error that sooner or later everybody meets. Imagine that you have written down the number of a seat in a train. Then you change trains. The number is still on your slip, but it belongs to the old train. If you reload a page, all the elements are new, even if they look exactly the same. You have to find them again.</p>
''', kw=['navigate', 'get', 'navigate to', 'back', 'forward', 'refresh', 'title', 'current url', 'history', 'redirect'])

K.lesson('windowsize', 'Window size and position', f'''
<h3>The poster on two walls</h3>
<p>A printer has designed a poster for a theatre. In his workshop it hangs on a big wall, and everything can be read. Then somebody hangs it in the narrow corridor beside the cash desk. The names of the actors at the edge disappear behind the door frame. The poster has not changed. The wall is a different one.</p>
<p>Web pages are cleverer than posters. They notice how wide the wall is and rearrange themselves. A menu with six entries turns into three lines, a table leaves out columns, pictures slip under one another. This also means that there is not one page but several, and that a test sees only the one that belongs to its width.</p>
<p>So decide for yourself how wide the window is. Otherwise chance decides, or the machine on which the test happens to run.</p>
{WIN}
<p>The program makes the window 1024 wide and 768 high and moves it 40 to the right and 30 down. Then it asks. That is not mere politeness. Not every wish is granted. A window cannot be made as narrow as you like, and on a small screen it cannot be as wide as you like. If the size matters to your test, ask for it afterwards and compare.</p>
{table(['Command', 'What it does'], [
    ['Set window size', 'Restores the window if it was maximised, then sets width and height in pixels'],
    ['Set window position', 'Moves the top left corner to x and y on the screen'],
    ['Get window rect', 'Width, height, x and y in one answer'],
    ['Maximize', 'Makes the window fill the screen, without covering the system menus'],
    ['Minimize', 'Hides the window, usually to the taskbar. The exact result depends on the window manager. Selenium 4 and later.'],
    ['Fullscreen', 'Fills the whole screen, like pressing F11']])}
<p>The first three are the ones you need. &ldquo;Maximize&rdquo; sounds practical, and in many examples on the internet it stands in the second line. Think about what it means: &ldquo;as large as possible&rdquo;. On your screen this is something different from what it is on that of your colleague, and on the build machine something else again. Three machines, three widths, perhaps three layouts of the page.</p>
{note('Maximize and minimize need a desktop window manager. On a bare Linux build server they can fail with an unknown error, which is what happened when this page was built. Setting an exact size with Set Window Rect or the --window-size switch works everywhere and gives the same layout on every machine.', 'warn')}
<p>The note tells of something that really happened when this page was being made. On a machine without a desktop there is nobody who can make a window large. An exact size works everywhere.</p>
{scene('testing the mobile menu', '<p>A news site shows a full menu above 768 pixels and a hamburger button below. One test sets the window to 1280 by 800 and checks the full menu. Another sets it to 375 by 800 and checks that the hamburger opens the menu. Same page, two layouts, two sizes.</p>')}
<p>Be careful with one conclusion. A narrow window is not a telephone. It shows you the layout of a narrow page, and for menus and columns that is enough. But a telephone has a touch screen, a different density of pixels, and a keyboard that covers half of the page. For Chrome there is a setting on the form that imitates more of this, called mobile emulation. And in the end nothing replaces a look at a real device now and then.</p>
<p>It is also worth changing the size in the middle of a test once. People turn their tablet while they are filling in a form. The page rearranges itself, and at this moment some pages forget what had been typed in. A test of three lines finds this out: type something, change the size, read the field.</p>
<p>A page usually has two or three widths at which it jumps. Developers call them breakpoints. Ask for them, and then test one width on either side. In between nothing exciting happens.</p>
''', kw=['window size', 'window position', 'window rect', 'maximize', 'minimize', 'fullscreen', 'responsive', 'Dimension', 'Point'])

K.lesson('screenshots', 'Screenshots', f'''
<h3>The instant photo at the scene</h3>
<p>Two cars have touched in a car park. Nobody is hurt. One driver takes out a phone and takes a photo before anybody moves anything. A week later at the insurance company the two describe the accident differently, and the photo settles in five seconds what would otherwise have taken five letters.</p>
<p>A test that fails at night has no witnesses. In the morning you find a line in the log: an element was not there. Why not. Was the page empty. Was there an error message on it. Was it a completely different page. If somebody has taken a photo at the moment of the accident, you look at it and know.</p>
{SHOT}
<p>There are two kinds of picture. One of the page and one of a single element. In the example both are taken, then the files are opened and measured.</p>
<p>Look at the first number. The window is 1024 wide and 768 high. The picture is 1024 wide and only 625 high. Where are the missing 143? They are the tabs and the address line. Only what belongs to the page is photographed, the so-called viewport. This is the window pane without the frame. Whatever is further down on the page and would only appear after scrolling is not in the picture either.</p>
<p>The second one is 79 by 38, precisely the button and nothing else. Such a small picture is good if you want to compare how one part looks today and how it looked yesterday.</p>
{table(['Language', 'Page screenshot to file', 'Element screenshot to file'], [
    ['Java', '<code>((TakesScreenshot) driver).getScreenshotAs(OutputType.FILE)</code>', '<code>element.getScreenshotAs(OutputType.FILE)</code>'],
    ['Python', '<code>driver.save_screenshot("page.png")</code>', '<code>element.screenshot("el.png")</code>'],
    ['JavaScript', '<code>driver.takeScreenshot()</code> gives base64', '<code>element.takeScreenshot()</code> gives base64']])}
<p>In Python it is one line. In JavaScript you get a long text back. This is because the picture has to travel in a postcard on which there is only room for text. For that the bytes of the picture are translated into letters, a method called base64. In Python and Java somebody has already done the translating back for you. In JavaScript you write it yourself, <code>Buffer.from(text, 'base64')</code>, and save the result.</p>
{note('Take a screenshot in the teardown of a failing test, before quit. Name the file after the test, so the report can link to it. Chapter 5.1 wires this into JUnit, pytest and Mocha.', 'tip')}
<p>This box is one of the most useful in the whole chapter. When a test fails, the picture has to be taken before the browser is closed. That sounds obvious, and it is done wrong again and again. In chapter 5.1 it is built in so that you do not have to think of it any more.</p>
<p>A picture alone is sometimes not enough. If an element is not found although you can see it on the photo, you would like to know what the page looked like on the inside. For this there is <code>page_source</code> in Python and <code>getPageSource()</code> in the two others. It supplies the text of the page as it is at the moment. Save both side by side with the same name, <code>login.png</code> and <code>login.html</code>. With the two together most puzzles of the night can be solved in the morning without having to start anything.</p>
<p>Give the files names from which something can be read. <code>screenshot1.png</code> says nothing. <code>2026-12-30_checkout_pay-button_firefox.png</code> tells you when, where and in which browser, before you have even opened it.</p>
<p>One word of caution. On a screenshot there may be things that are nobody else&rsquo;s business: a name, an address, an account balance. In your tests use invented people. Then the pictures can lie about without doing any harm.</p>
''', kw=['screenshot', 'take screenshot', 'element screenshot', 'png', 'base64', 'TakesScreenshot', 'save_screenshot', 'viewport'])

K.lesson('print', 'Print a page to PDF', f'''
<h3>The box with receipts under the bed</h3>
<p>Some people keep every receipt in a shoebox. Once a year they need three of them, and then they are happy. On the internet there are often no receipts any more. There is a page on which the invoice can be seen, and next year the page may be different or gone.</p>
<p>The browser can put any page on paper, and paper today means a PDF file. For people there is the print menu. For your program there is a command of its own.</p>
{PDF}
<p>First the form for the browser is filled in: without a window. With Chrome printing works only in this mode. Then the settings for the paper, here in landscape. The answer comes as text again, for the same reason as with the picture. It is translated back and written into a file. At the end the program looks at the first five characters of the file: <code>%PDF-</code>. Every PDF begins like that. It is a cheap check that really a PDF has come out and not an error page.</p>
{table(['PrintOptions setting', 'Example'], [
    ['Orientation', 'portrait or landscape'],
    ['Page ranges', '"2-4"'],
    ['Page size', 'A4, Legal and others'],
    ['Margins', 'top, bottom, left, right'],
    ['Scale', '1.0 is 100 %, 0.25 is 25 %'],
    ['Background', 'whether background colours and images print'],
    ['Shrink to fit', 'whether wide content is shrunk to the page']])}
<p>These settings are the same as in the print menu, and you know them from there. One that is often forgotten is the last but one. By default colours in the background are left out, to save ink. If your invoice has a coloured header with white writing on it, then without the background you get white writing on white paper. The picture looks empty, and nobody understands why.</p>
{scene('archiving invoices', '<p>An accounts team must keep a copy of every invoice page the system shows on the last day of each month. A scheduled Selenium job logs in, opens each invoice and prints it to PDF in landscape with backgrounds on. No person clicks Print a hundred times.</p>')}
<p>In a test you can also turn the matter round and check the printed page itself. Many shops have a special layout for printing, without the menu and without the coloured edges. Nobody ever looks at it until a customer complains that half of the invoice is missing. Print the page with your program, open the PDF once a month and look at it. It takes one minute.</p>
<p>Here Selenium is not used for testing at all but takes over a piece of boring work. When you do something like this, think of two things. Is the program allowed to. And what happens if one invoice is missing. A job that quietly skips the 73rd of a hundred is worse than one that stops and says so.</p>
{ladder(
    '<p>You can tell the browser where to go, ask where it is, change its size, take a picture and print the page, all from code.</p>',
    '<p>Each of these is one W3C command: Navigate To, Back, Forward, Refresh, Get Title, Get Current URL, Set Window Rect, Take Screenshot and Print Page. Images and PDFs travel as base64 text inside the JSON answer.</p>',
    '<p>Navigation commands wait according to the page load strategy, but history and refresh can change the page under any element references you hold. Screenshots show the viewport only, so full page captures need a browser specific feature, such as Firefox full page screenshots.</p>',
    '<p>WebDriver BiDi adds a browsingContext module with navigate, print and captureScreenshot commands that can also report navigation events as they happen. Chapter 6.2 introduces BiDi.</p>')}
<h3>A second example: the tide calendar of Marennes</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Solenn and Mathis have a small oyster farm near Marennes on the French Atlantic coast. Every evening they need the tides and the wind for the next day, and they need them on paper, because out on the water nobody has a hand free for a phone. For years Mathis has opened the page of a weather service every evening, pressed Print, chosen landscape, and hung the sheet on the door.</p>
<p>Solenn writes a small program for him. She looks at the terms of use first: private use is permitted, once a day is no problem. The program opens the page, goes to the right harbour and prints it. Five minutes later the first sheet is hanging there, and it is almost blank. The curve of the tide is white on white. She switches on the background.</p>
<p>On the third evening Mathis says that the times are not right. The heading says La Rochelle. The program had gone to the page of the harbour, the service had asked about cookies, and the page behind that was the front page with a different harbour. No error had been reported. The PDF began with <code>%PDF-</code>, just as it should.</p>
<p>Now she adds a question. After opening the page the program checks whether &ldquo;Marennes&rdquo; stands in the address and in the title. If not, it takes a photo of the page and writes &ldquo;Attention, not the right harbour&rdquo; on the sheet in large letters. It has happened twice since then. Both times it could be seen from the picture within seconds what had been lying in front of the page.</p>
<p>In winter Mathis says that he would rather have the sheet in portrait format, as then it fits better on the door. This is one word in one line.</p>
<h3>A wrong belief: if no error comes, I am where I wanted to be</h3>
<p>Selenium reports whether a command has been carried out. It does not report whether the result makes sense. &ldquo;Back&rdquo; on the first page is carried out. A detour to a login page is carried out. An error page that says &ldquo;Sorry, something went wrong&rdquo; loads without any problem and has a title and an address. For a program all these are successes. That you have arrived is something you must ask: by the address, by a heading, by a word that stands only there.</p>
<h3>What you should take with you</h3>
<p>A tab keeps two piles of postcards, and a new address throws away the one in front. Ask after each movement where you are. Decide for yourself how wide the wall is, as otherwise chance does. Take the photo before the cars are moved. And put the background on the paper too, if the writing is white.</p>
<p>Something for today: write a program that goes through three pages of your choice, then back twice, and prints the address after every step. Before you start it, write down on a sheet what you expect. Then take a screenshot in two widths, 1280 and 400, and lay them side by side. Look for everything that is different.</p>
''', kw=['print page', 'pdf', 'PrintOptions', 'headless', 'orientation', 'landscape', 'base64', 'archive'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'Which Python call presses the browser Back button?', ['driver.navigate().back()', 'driver.back()', 'driver.history(-1)', 'driver.go_back()'], 1,
       'Python keeps it short.', 'Python has driver.back(). Java and JavaScript use navigate().back().')
K.quiz('e', 'What does driver.current_url (getCurrentUrl) return?', ['The first URL of the session', 'The address the browser shows now', 'The URL of the driver', 'The page title'], 1,
       'Like reading the address bar.', 'It returns the address of the current page.')
K.quiz('e', 'In which format does Take Screenshot return the image inside the JSON answer?', ['A file path', 'Base64 encoded PNG', 'JPEG bytes', 'SVG'], 1,
       'JSON carries text.', 'The endpoint returns the screenshot encoded in base64.')
K.quiz('m', 'You go back from page B to A and then call get(C). What is ahead of C in history?', ['B', 'Nothing', 'A', 'B and A'], 1,
       'A new navigation cuts the forward pages.', 'A new navigation drops the pages that were ahead, just like in a normal browser.')
K.quiz('m', 'You call back() on the first page of the session. What happens?', ['NoSuchWindowException', 'The browser closes', 'Nothing, no error', 'The session ends'], 2,
       'Like clicking a greyed out Back button.', 'With nothing behind, Back has no effect and no error is raised.')
K.quiz('m', 'What does Set Window Size do to a maximised window?', ['Nothing', 'Restores it, then sets the size', 'Raises an error', 'Makes it fullscreen'], 1,
       'The documentation says it in the heading.', 'Set window size restores the window and sets the size.')
K.quiz('m', 'Which mode do Chromium browsers need for Print Page?', ['Incognito', 'Headless', 'Kiosk', 'Any'], 1,
       'See the note in the documentation.', 'The documentation says Print Page requires Chromium browsers to be in headless mode.')
K.quiz('h', 'You found a button, then called refresh(), then clicked the old button object. What happens?', ['The click works', 'stale element reference error', 'no such window', 'The page refreshes again'], 1,
       'The old page is gone.', 'Refresh builds a new document, so references to elements of the old one are stale.')
K.quiz('h', 'Why is a page screenshot smaller than the window size you set?', ['Compression', 'It only covers the viewport, not the browser toolbar and borders', 'Selenium crops 10 %', 'It is not smaller'], 1,
       'What part of the window shows the page?', 'Take Screenshot captures the viewport. The window also contains the toolbar and frame.')
K.quiz('x', 'A CI server has no window manager and maximize fails. What is the most portable way to get a fixed layout?', ['Retry maximize', 'Set an exact window size with Set Window Rect or --window-size', 'Use fullscreen', 'Zoom the page with CSS'], 1,
       'Exact numbers are reproducible.', 'An exact size works without a window manager and gives every machine the same layout.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A base64 string of a screenshot has 4,000 characters. Base64 turns every 3 bytes into 4 characters. About how many bytes is the PNG?', '3000', 'Multiply by 3/4.',
       ['Every 4 characters hold 3 bytes.', '4,000 ÷ 4 = 1,000 groups.', eq('1,000 × 3 = 3,000 bytes')], check=3000)
K.calc('e', 'A window is 1024 by 768 and the browser toolbar and frame take 143 pixels of height, as in the real run on this page. How tall is the screenshot?', '625', 'Subtract the toolbar.',
       ['The window height includes the browser chrome.', 'The viewport is what remains.', eq('768 − 143 = 625 pixels, the height the real screenshot had')], check=625)
K.calc('m', 'You visit A, B, C, go back twice, then get D. How many pages are in the history now?', '2', 'Back twice lands on A, then D cuts the rest.',
       ['After A, B, C the pointer is on C.', 'Back twice: the pointer is on A, with B and C ahead.', eq('get D drops B and C, so history is A, D: 2 pages')], check=2)
K.calc('m', 'A test takes a 300 KB screenshot only when it fails. 2,000 tests run and 3 % fail. How many MB of screenshots? (1 MB = 1000 KB)', '18', 'Failures times size.',
       ['3 % of 2,000 = 60 failures.', '60 × 300 KB = 18,000 KB.', eq('18,000 ÷ 1000 = 18 MB')], check=18)
K.calc('h', 'The same suite takes a screenshot after every test instead. How many times more storage than in the previous problem?', '33.33', 'Compare 2,000 with 60.',
       ['Every test: 2,000 screenshots.', 'Failures only: 60 screenshots.', eq('2,000 ÷ 60 ≈ 33.3 times more')], check=33.33, tol=0.1)
K.calc('x', 'You test 4 window widths on 3 browsers, and each check takes 5 seconds including the resize. How many seconds for one page?', '60', 'Every width on every browser.',
       ['Combinations: 4 widths × 3 browsers = 12.', 'Each takes 5 seconds.', eq('12 × 5 = 60 seconds')], check=60)

# ---------------------------------------------------------------- assignments
K.assign('history', 'm', 'Simulate the history of a tab',
         '<p>Write <code>showing(actions)</code>. <code>actions</code> is a list such as <code>["get A", "get B", "back"]</code>. get opens a page and drops any pages ahead. back and forward move one page if they can and do nothing otherwise. refresh changes nothing. Return the page showing at the end.</p>',
         '''
def showing(actions):
    # your code here
    pass
''', [('showing(["get A", "get B", "back"])', 'A'), ('showing(["get A", "back", "back"])', 'A'), ('showing(["get A", "get B", "back", "get C", "forward"])', 'C'), ('showing(["get A", "get B", "back", "forward", "refresh"])', 'B')],
         '''
def showing(actions):
    history, at = [], -1
    for action in actions:
        parts = action.split()
        if parts[0] == "get":
            history = history[:at + 1] + [parts[1]]
            at = len(history) - 1
        elif parts[0] == "back" and at > 0:
            at -= 1
        elif parts[0] == "forward" and at < len(history) - 1:
            at += 1
    return history[at]
''', 'Keep a list and an index. get cuts the list after the index before adding.', '<p>The slice <code>history[:at + 1]</code> is the step people forget. It is what makes forward do nothing after a new get.</p>')
K.assign('pngsize', 'e', 'Read the size of a PNG',
         '<p>Write <code>png_size(data)</code>. <code>data</code> is the bytes of a PNG file. Width is the 4 byte big endian number at bytes 16 to 19 and height is at bytes 20 to 23. Return <code>(width, height)</code>.</p>',
         '''
def png_size(data):
    # your code here
    pass
''', [('png_size(bytes(16) + (1024).to_bytes(4, "big") + (625).to_bytes(4, "big"))', (1024, 625)), ('png_size(bytes(16) + (79).to_bytes(4, "big") + (38).to_bytes(4, "big"))', (79, 38))],
         '''
def png_size(data):
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    return (width, height)
''', 'int.from_bytes with "big" reads a big endian number.', '<p>The PNG format stores width and height in its first chunk, IHDR, right after the 8 byte signature and the chunk length and type. That is why the same offsets work for every PNG.</p>')

K.must('Navigation', 'get or navigate().to, back, forward, refresh. Python spells them driver.back(), driver.forward(), driver.refresh().')
K.must('Where am I', 'Title and current URL. Check them when a test depends on a redirect or on history, because back on the first page raises no error.')
K.must('Window rect', 'Set and get size and position. An exact size is more portable than maximize, which needs a window manager.')
K.must('Screenshots', 'Take Screenshot (viewport) and Take Element Screenshot return base64 PNG. Save one when a test fails, before quit.')
K.must('Print Page', 'Returns a base64 PDF. Use PrintOptions for orientation, ranges, size, margins and scale. Chromium needs headless.')

T = K.topic(
    slug='navigate-screenshots', topic='navigate-screenshots',
    step=(2, 'Control the browser', 'se-browser', 'Options, capabilities, page load strategy, timeouts, the driver service, navigation, windows and screenshots.', 'Beginner'),
    title='Navigation, window size, screenshots and PDF', short='Navigate and capture', badge='2.2', minutes=40, added='2026-10-29',
    lead='Move around like a person with the toolbar buttons, read where you are, size the window for each layout, and capture what the browser shows as PNG or PDF.',
    desc='Navigate To, Back, Forward and Refresh, title and current URL, how history works, window size and position with Set Window Rect, maximize and fullscreen, page and element screenshots, and printing to PDF with PrintOptions, run in Java, Python and JavaScript.',
    summary='Navigation and history, title and URL, window size and position, screenshots and printing pages to PDF.',
    keywords=['navigation', 'back', 'forward', 'refresh', 'title', 'current url', 'window size', 'screenshot', 'print', 'pdf'],
    recap='<p>get, back, forward and refresh move a tab the way the toolbar does, and title and current URL tell you where you are. Set Window Rect fixes the layout. Take Screenshot and Take Element Screenshot give base64 PNGs, and Print Page gives a base64 PDF.</p>')
