# Chapter 1.2: architecture and the W3C WebDriver protocol. Sources: selenium.dev documentation (Components,
# WebDriver, Getting started, Drivers, BiDi, Upgrade to Selenium 4, Errors), the W3C WebDriver specification
# (local end, remote end, intermediary and endpoint nodes, endpoint table, error table with HTTP statuses), the
# Selenium Python binding source (locator_converter.py turns id and name into CSS selectors, the element key), and
# real logs and raw HTTP runs against chromedriver 153 recorded when the page was built.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, flow

K = Kit()

RAW = tri('rawhttp', 'Drive Chrome with plain HTTP and no Selenium library at all', java=r'''
import java.net.URI;  ## URI turns a text address into an address object the HTTP client accepts.
import java.net.http.HttpClient;  ## The HTTP client built into Java 11 and later.
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

public class RawWebDriver {
    static HttpClient http = HttpClient.newHttpClient();  ## One HTTP client, reused for every command.

    static String call(String method, String path, String body) throws Exception {  ## Send one W3C command and return the JSON answer as text.
        HttpRequest.Builder req = HttpRequest.newBuilder(URI.create("http://localhost:9515" + path))  ## chromedriver listens on port 9515 unless told otherwise.
            .header("Content-Type", "application/json");  ## The protocol speaks JSON in both directions.
        req.method(method, body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofString(body));  ## GET and DELETE carry no body. POST carries a JSON object.
        String reply = http.send(req.build(), HttpResponse.BodyHandlers.ofString()).body();  ## Send it and wait for the answer.
        System.out.println(method + " " + path + "  ->  " + (reply.length() > 70 ? reply.substring(0, 70) + "..." : reply));  ## Print the request and the start of the answer.
        return reply;
    }

    static String value(String json, String key) {  ## A tiny helper that pulls one string out of the JSON answer.
        return json.replaceAll("(?s).*\"" + key + "\":\"([^\"]+)\".*", "$1");
    }

    public static void main(String[] args) throws Exception {
        Process driver = new ProcessBuilder("chromedriver", "--port=9515").start();  ## Start the driver program yourself, the job Selenium usually does for you.
        Thread.sleep(1000);  ## Give chromedriver a moment to open its port.
        String created = call("POST", "/session", "{\"capabilities\":{\"alwaysMatch\":{\"browserName\":\"chrome\"}}}");  ## New Session. Chrome opens.
        String s = "/session/" + value(created, "sessionId");  ## Every later command names this session in its path.
        call("POST", s + "/timeouts", "{\"implicit\":2000}");  ## Set Timeouts: let Find Element keep looking for up to 2 seconds, so the next page has time to load.
        call("POST", s + "/url", "{\"url\":\"https://www.selenium.dev/selenium/web/web-form.html\"}");  ## Navigate To.
        call("GET", s + "/title", null);  ## Get Title.
        String box = value(call("POST", s + "/element", "{\"using\":\"css selector\",\"value\":\"[name='my-text']\"}"), "element-6066-11e4-a52e-4f735466cecf");  ## Find Element returns a reference under this fixed key.
        call("POST", s + "/element/" + box + "/value", "{\"text\":\"Selenium\"}");  ## Element Send Keys types into that element.
        String button = value(call("POST", s + "/element", "{\"using\":\"css selector\",\"value\":\"button\"}"), "element-6066-11e4-a52e-4f735466cecf");
        call("POST", s + "/element/" + button + "/click", "{}");  ## Element Click submits the form.
        String message = value(call("POST", s + "/element", "{\"using\":\"css selector\",\"value\":\"#message\"}"), "element-6066-11e4-a52e-4f735466cecf");
        call("GET", s + "/element/" + message + "/text", null);  ## Get Element Text on the next page.
        call("DELETE", s, null);  ## Delete Session closes Chrome.
        driver.destroy();  ## Stop chromedriver.
    }
}
''', py=r'''
import json  ## For turning Python dictionaries into JSON text and back.
import subprocess  ## For starting the chromedriver program.
import time
import urllib.request  ## Python's built in HTTP client. No Selenium library is imported anywhere.

driver = subprocess.Popen(["chromedriver", "--port=9515"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  ## Start the driver yourself, the job Selenium usually does for you. Its own messages are hidden.
time.sleep(1)  ## Give it a moment to open port 9515.

def call(method, path, body=None):  ## Send one W3C command and return the part of the answer under "value".
    data = json.dumps(body).encode() if body is not None else None  ## POST bodies are JSON objects. GET and DELETE have none.
    req = urllib.request.Request("http://localhost:9515" + path, data=data, method=method, headers={"Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(req))  ## Send it and read the JSON answer.
    text = json.dumps(reply)
    print(method, path, " -> ", text[:70] + ("..." if len(text) > 70 else ""))  ## Print the request and the start of the answer.
    return reply["value"]  ## Every success answer keeps its result under "value".

KEY = "element-6066-11e4-a52e-4f735466cecf"  ## The fixed key the W3C spec uses for element references.
s = "/session/" + call("POST", "/session", {"capabilities": {"alwaysMatch": {"browserName": "chrome"}}})["sessionId"]  ## New Session. Chrome opens and we keep the session path.
call("POST", s + "/timeouts", {"implicit": 2000})  ## Set Timeouts: Find Element may keep looking for 2 seconds, so the next page has time to load.
call("POST", s + "/url", {"url": "https://www.selenium.dev/selenium/web/web-form.html"})  ## Navigate To.
call("GET", s + "/title")  ## Get Title.
box = call("POST", s + "/element", {"using": "css selector", "value": "[name='my-text']"})[KEY]  ## Find Element.
call("POST", s + "/element/" + box + "/value", {"text": "Selenium"})  ## Element Send Keys.
button = call("POST", s + "/element", {"using": "css selector", "value": "button"})[KEY]
call("POST", s + "/element/" + button + "/click", {})  ## Element Click submits the form.
message = call("POST", s + "/element", {"using": "css selector", "value": "#message"})[KEY]
call("GET", s + "/element/" + message + "/text")  ## Get Element Text on the next page.
call("DELETE", s)  ## Delete Session closes Chrome.
driver.terminate()  ## Stop chromedriver.
''', js=r'''
const { spawn } = require('child_process');  ## For starting the chromedriver program. No Selenium package is loaded.

async function call(method, path, body) {  ## Send one W3C command and return the part of the answer under "value".
  const res = await fetch('http://localhost:9515' + path, {  ## fetch is built into Node.js 18 and later.
    method, headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),  ## POST bodies are JSON objects. GET and DELETE have none.
  });
  const reply = await res.json();
  const text = JSON.stringify(reply);
  console.log(method, path, ' -> ', text.length > 70 ? text.slice(0, 70) + '...' : text);  ## Print the request and the start of the answer.
  return reply.value;
}

(async () => {
  const driver = spawn('chromedriver', ['--port=9515'], { stdio: 'ignore' });  ## Start the driver yourself and hide its own messages.
  await new Promise(r => setTimeout(r, 1000));  ## Give it a moment to open its port.
  const KEY = 'element-6066-11e4-a52e-4f735466cecf';  ## The fixed key for element references.
  const s = '/session/' + (await call('POST', '/session', { capabilities: { alwaysMatch: { browserName: 'chrome' } } })).sessionId;  ## New Session.
  await call('POST', s + '/timeouts', { implicit: 2000 });  ## Set Timeouts: Find Element may keep looking for 2 seconds while the next page loads.
  await call('POST', s + '/url', { url: 'https://www.selenium.dev/selenium/web/web-form.html' });  ## Navigate To.
  await call('GET', s + '/title');  ## Get Title.
  const box = (await call('POST', s + '/element', { using: 'css selector', value: "[name='my-text']" }))[KEY];  ## Find Element.
  await call('POST', s + '/element/' + box + '/value', { text: 'Selenium' });  ## Element Send Keys.
  const button = (await call('POST', s + '/element', { using: 'css selector', value: 'button' }))[KEY];
  await call('POST', s + '/element/' + button + '/click', {});  ## Element Click.
  const message = (await call('POST', s + '/element', { using: 'css selector', value: '#message' }))[KEY];
  await call('GET', s + '/element/' + message + '/text');  ## Get Element Text.
  await call('DELETE', s);  ## Delete Session.
  driver.kill();  ## Stop chromedriver.
})();
''', expect='"Received!"')

WIRELOG = solo('wirelog', 'Watch the real requests a normal Selenium script sends', 'py', r'''
import logging  ## Python's standard logging module.
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By

logging.basicConfig(level=logging.DEBUG, format="%(message)s", stream=sys.stdout)  ## Print DEBUG messages, which include every HTTP request the binding sends.
for name in ("urllib3", "selenium.webdriver.common"):  ## Hide two noisy loggers so only the protocol messages remain.
    logging.getLogger(name).setLevel(logging.WARNING)

driver = webdriver.Chrome()  ## POST /session
driver.get("https://www.selenium.dev/selenium/web/web-form.html")  ## POST /session/{id}/url
box = driver.find_element(By.NAME, "my-text")  ## POST /session/{id}/element. Watch how By.NAME becomes a CSS selector.
box.send_keys("Hi")  ## POST /session/{id}/element/{element id}/value
print("title is", driver.title)  ## GET /session/{id}/title
driver.quit()  ## DELETE /session/{id}
''', why='Python is used here because its logging prints each request on one line. Java (java.util.logging at FINE for org.openqa.selenium.remote) and JavaScript (the webdriver.http logger) can show the same traffic.', expect='title is Web form')

K.lesson('pieces', 'The pieces between your code and the browser', f'''
<h3>The slip from the optician</h3>
<p>You have your eyes tested. The optician writes a slip: right eye minus 1.25, left eye minus 0.75, distance between the pupils 63 millimetres. The slip goes to a workshop in another town. There somebody grinds the lenses who has never seen you and who perhaps does not even speak your language. Two days later the glasses arrive, and they fit.</p>
<p>This works because of the slip. It has a fixed form, and every optician and every workshop knows it. The optician does not have to know how to grind. The workshop does not have to know how to test eyes. And if you move to a different town, a different optician writes the same kind of slip.</p>
<p>When you write <code>click()</code> in your program, it does not reach into Chrome and press the button. It writes a slip. Three other programs are involved until the button really goes down.</p>
{flow(('Your test', 'Java, Python or JavaScript code that calls the Selenium API.'), ('Language binding', 'The Selenium library. The W3C spec calls it the local end.'), ('Driver', 'chromedriver, geckodriver, msedgedriver or safaridriver. The remote end.'), ('Browser', 'Does the real work and reports back.'))}
<p>The first is your own code. The second is the language binding. This is what the library for Java, Python or JavaScript is called, because it binds your language to the rest. It writes the slip. The third is the driver, a program of its own that runs beside the browser. For Chrome it is called chromedriver, for Firefox geckodriver, for Edge msedgedriver and for Safari safaridriver. It takes the slip and makes the browser carry it out. The fourth is the browser itself.</p>
<p>The division is deliberate. Nobody knows Chrome better than the people who build it. So they look after chromedriver, just as others look after the driver for Firefox. Selenium for its part makes sure that the slip always looks the same.</p>
{viz('se-wire')}
<p>In the animation you can choose a command and a language and then follow the slip step by step. Take &ldquo;Find an element&rdquo; first. Watch how the answer comes back the same way, and how a long number becomes an object in your language. Then change the language. Only the first box looks different, the slip stays the same. At last tick &ldquo;Make it fail&rdquo; and look at where the mistake arises and where you get to see it.</p>
<h3>The four words from the standard</h3>
<p>In descriptions and error messages you will meet words that sound stiffer than they are.</p>
{table(['Spec word', 'In practice', 'Example'], [
    ['Local end', 'The client side, usually a language library on top of the protocol', 'selenium for Python, selenium-java, selenium-webdriver for npm'],
    ['Remote end', 'The server side that carries out the commands', 'chromedriver, or Selenium Grid'],
    ['Intermediary node', 'A remote end that passes commands on to another remote end', 'Selenium Grid, which forwards to a node'],
    ['Endpoint node', 'The last remote end in the chain, built into or next to the browser', 'chromedriver driving Chrome']])}
<p>Local end is the side on which you sit, the optician. Remote end is the side that carries it out, the workshop. This applies even if both are on the same computer. Remote here means only &ldquo;at the other end of the line&rdquo;. An intermediary node is a post office in between that merely passes on the slip, and an endpoint node is the last station, where the work is really done.</p>
{scene('ordering in a restaurant', '<p>You tell the waiter "one masala dosa". The waiter writes it on a slip in a fixed format the kitchen understands, the kitchen cooks, and the waiter brings the plate back. You never enter the kitchen. Your code is the customer, the binding writes the slip, the driver is the kitchen pass that hands orders to the cook, and the browser is the cook. Whatever language you speak to the waiter, the slip looks the same.</p>')}
<p>The picture with the restaurant shows the same thing from a different side. What matters in both cases is that between the person who wants something and the person who does it there is a piece of paper with a fixed form.</p>
<h3>Why this is good for you</h3>
<p>If something does not work, there are now four places where the reason can be. Is the wrong thing in your code. Does the library not fit. Is the driver missing, or is it too old. Or has the browser refused. Whoever knows only &ldquo;Selenium doesn&rsquo;t work&rdquo; searches everywhere. Whoever has these four boxes in mind reads the message and usually knows after the first line at which door to knock.</p>
''', kw=['architecture', 'local end', 'remote end', 'language binding', 'driver', 'chromedriver', 'geckodriver', 'intermediary node', 'endpoint node', 'client server'])

K.lesson('protocol', 'The W3C WebDriver protocol', f'''
<h3>Chess by post</h3>
<p>Before there were telephones in every house, people played chess by post. On each card stood the number of the game and one move, &ldquo;knight g1 to f3&rdquo;. A few days later a card came back with the number of the game and the answer. Whoever had six games going at once kept them apart by the number. And because the way of writing the moves was the same everywhere, somebody in Lisbon could play against somebody in Riga without either of them understanding a word of the other&rsquo;s language.</p>
<p>The conversation between the library and the driver is such a game. The agreement about how to write the moves is called the W3C WebDriver protocol. W3C is the organisation that writes standards for the web. The postcards are ordinary HTTP requests, the same kind that a browser sends when it fetches a page. One command is one request, and to every request there is one answer. What is on the card is written in JSON, a simple way of putting names and values on paper.</p>
{table(['Command', 'Method', 'Path', 'What you write in Python'], [
    ['New Session', 'POST', '/session', '<code>webdriver.Chrome()</code>'],
    ['Delete Session', 'DELETE', '/session/{session id}', '<code>driver.quit()</code>'],
    ['Navigate To', 'POST', '/session/{id}/url', '<code>driver.get(url)</code>'],
    ['Get Title', 'GET', '/session/{id}/title', '<code>driver.title</code>'],
    ['Find Element', 'POST', '/session/{id}/element', '<code>driver.find_element(...)</code>'],
    ['Find Elements', 'POST', '/session/{id}/elements', '<code>driver.find_elements(...)</code>'],
    ['Element Click', 'POST', '/session/{id}/element/{element id}/click', '<code>element.click()</code>'],
    ['Element Send Keys', 'POST', '/session/{id}/element/{element id}/value', '<code>element.send_keys(...)</code>'],
    ['Get Element Text', 'GET', '/session/{id}/element/{element id}/text', '<code>element.text</code>'],
    ['Set Timeouts', 'POST', '/session/{id}/timeouts', '<code>driver.implicitly_wait(2)</code>'],
    ['Execute Script', 'POST', '/session/{id}/execute/sync', '<code>driver.execute_script(...)</code>'],
    ['Take Screenshot', 'GET', '/session/{id}/screenshot', '<code>driver.get_screenshot_as_png()</code>']])}
<p>Look at the table a little more closely, as it is easier than it looks. In the column &ldquo;Path&rdquo; there is nearly always <code>/session/{{id}}</code>. That is the number of the game. With it the driver knows which of several browsers is meant. After that comes what it is about: <code>url</code>, <code>title</code>, <code>element</code>. And in front stands how it is meant. GET asks and changes nothing. POST does something. DELETE ends it.</p>
<p>With this you can already guess a few that you have never seen. What does <code>GET /session/{{id}}/url</code> do. It asks which address is being shown at the moment.</p>
<h3>Three kinds of answer</h3>
{fxs(
    fx('Success', 'HTTP 200 and {"value": result}', 'The result is null for commands that only act, a string for text and titles, a list for Find Elements.', key=True),
    fx('Error', 'HTTP 4xx or 5xx and {"value": {"error", "message", "stacktrace"}}', 'error is a fixed code such as no such element. The binding turns it into an exception.', key=True),
    fx('Element reference', '{"element-6066-11e4-a52e-4f735466cecf": "f.C6…e.6"}', 'A web element travels as an object with this one fixed key. The value is an opaque id made by the driver.'))}
<p>On the card that comes back there is always the word <code>value</code>. If everything went well, the result is in it. For a command that only does something, like a click, there is nothing to report, and so it says <code>null</code>. For the title it is a text.</p>
<p>If it went wrong, <code>value</code> contains an error with a fixed name. That is the second box. And the third is the most curious one. If you have found an element, you do not get the element. How could you, it lives in the browser. You get a cloakroom ticket with a long number on it. If you later want to click on it, you hand in the ticket. The strange name <code>element-6066-11e4-a52e-4f735466cecf</code> is always the same, in every browser. It was laid down once and says only: here comes a cloakroom ticket.</p>
{table(['Error code', 'HTTP status', 'Python exception you see'], [
    ['no such element', '404', 'NoSuchElementException'],
    ['stale element reference', '404', 'StaleElementReferenceException'],
    ['invalid session id', '404', 'InvalidSessionIdException'],
    ['element not interactable', '400', 'ElementNotInteractableException'],
    ['element click intercepted', '400', 'ElementClickInterceptedException'],
    ['invalid selector', '400', 'InvalidSelectorException'],
    ['timeout', '500', 'TimeoutException'],
    ['unexpected alert open', '500', 'UnexpectedAlertPresentException'],
    ['session not created', '500', 'SessionNotCreatedException']])}
<p>These names are worth their weight. The driver sends &ldquo;no such element&rdquo; with the number 404, just as a web server says that a page does not exist. The library turns it into an exception in your language. So <code>NoSuchElementException</code> is nothing more than a card on which it says &ldquo;not found&rdquo;. In chapter 5.4 we go through the most common ones and what to do about them.</p>
{note('The binding changes some locators before they leave your machine. The Python binding sends By.ID "x" as the CSS selector [id="x"], By.NAME as [name="x"] and By.CLASS_NAME as .x. Look for it in the log in the next lesson. That is why the W3C spec only needs five strategies: css selector, link text, partial link text, tag name and xpath.', 'tip')}
<p>This box surprises many. You write <code>By.ID</code>, and on the card there is a CSS selector. The library translates for you, since the standard knows only five ways of searching. If you look for your id in a log and do not find it, look for square brackets.</p>
{steps('Read one real request from the log', [
    'The binding sent <code>POST http://localhost:PORT/session/a443…/element</code>.',
    'Its body was <code>{"using": "css selector", "value": "[name="my-text"]"}</code>, made from <code>By.NAME, "my-text"</code>.',
    'chromedriver answered 200 with <code>{"value": {"element-6066-11e4-a52e-4f735466cecf": "f.C6C4…e.6"}}</code>.',
    'The binding wrapped that id in a WebElement object, so later calls such as send_keys know which element to name in their path.'])}
<p>Go through the four steps with your finger, and compare them with the table above. Request, content, answer, cloakroom ticket. If you can follow this one exchange, you have understood all the others. There are only different words on the card.</p>
''', kw=['W3C WebDriver', 'protocol', 'HTTP', 'JSON', 'endpoint', 'session id', 'element reference', 'element-6066-11e4-a52e-4f735466cecf', 'error codes', 'HTTP status'])

K.lesson('wire', 'See the wire for yourself', f'''
<h3>Baking one loaf without the machine</h3>
<p>Somebody has had a bread machine for years. Flour in, water in, press the button. One day the machine breaks, and they bake by hand for the first time, with a bowl and a cloth. After that they buy a new machine, of course. But now they know what it is doing when it hums for twenty minutes.</p>
<p>We are going to do the same. The following program does not use Selenium at all. It starts chromedriver and writes the postcards itself, with nothing more than what each language brings along for HTTP.</p>
{RAW}
<p>It looks longer than it is. The function <code>call</code> sends a card and prints what was asked and how the answer begins. Everything after that is a list of moves. New session. Set a time limit. Go to the address. Ask for the title. Find the field, type &ldquo;Selenium&rdquo; into it. Find the button, click it. Find the message on the next page and read it. End the session.</p>
<p>Now read the output beside it. In the first line there is no number of a game yet, as it is only given out with this answer. From the second line on it stands in every path. The long texts beginning with <code>f.</code> are the cloakroom tickets. With every run they are different, so with you there will be others.</p>
<p>In the program there is one line that seems unimportant: the time limit of 2,000 milliseconds. Without it the search for the message can come too early, while the next page is still loading. Then the answer is &ldquo;no such element&rdquo;, although everything is in order. This is the most common trouble in the whole of Selenium, and chapter 4.1 is devoted to it.</p>
<h3>Listening in on your own program</h3>
<p>You can also have the postcards of a perfectly normal program shown to you. All it takes is to turn on the log.</p>
{WIRELOG}
<p>The first line is the invitation to the game. The library asks for a session and says what kind of browser it would like. In the answer the driver lists what it has granted, with the exact version of Chrome and of chromedriver. Further on, look for the search with <code>By.NAME</code>. There it really does say <code>css selector</code>, as the box in the last lesson claimed.</p>
<p>Do you need this every day? No. But if a test behaves in a way that nobody can explain, this log is like a recording of the telephone call. You no longer have to guess who said what.</p>
{note('You will never write raw HTTP in real tests. The point is to see that nothing magic happens: Selenium is a polite HTTP client with good manners about waiting, errors and types. When a test fails with a strange message, picture the request that was sent and the error code that came back.', 'tip')}
{deep('How chromedriver controls Chrome', '<p>The W3C spec only defines the HTTP side. How a driver controls its browser is up to the vendor. In the logged answer to New Session you can see <code>goog:chromeOptions</code> with a <code>debuggerAddress</code>: chromedriver connects to Chrome through its DevTools port. geckodriver uses the remote protocol built into Firefox, and safaridriver is built into macOS. This is why a driver version must match its browser: the inner protocol changes with each browser release.</p>')}
<p>The box explains why a driver has to match its browser. The postcards are laid down in a standard and stay the same for years. But how chromedriver talks to Chrome after that is a matter between the two, and the people who build them change it with every version. The optician&rsquo;s slip stays, but the machines in the workshop are always being renewed.</p>
''', kw=['raw HTTP', 'chromedriver port 9515', 'curl', 'fetch', 'urllib', 'HttpClient', 'logging', 'debug log', 'wire log', 'debuggerAddress'])

K.lesson('remote', 'Local, remote and Grid, plus BiDi', f'''
<h3>A piano at home, at the neighbour&rsquo;s and in the music school</h3>
<p>You would like to play the piano. Perhaps you have one in your own living room. Perhaps the neighbour has one, and you go across. Or you go to the music school with its twenty practice rooms, where a porter at the entrance tells you which one is free. The sheet music you take along is the same each time.</p>
<p>With Selenium there are the same three arrangements.</p>
{table(['Layout', 'Where things run', 'Code difference'], [
    ['Direct', 'Your code, the driver and the browser on one machine.', '<code>new ChromeDriver()</code>, <code>webdriver.Chrome()</code>'],
    ['Remote', 'Your code on one machine, driver and browser on another, reached through Selenium Server or RemoteWebDriver.', '<code>new RemoteWebDriver(url, options)</code>, <code>webdriver.Remote(url, options=...)</code>'],
    ['Grid', 'Selenium Grid receives the commands and relays them to the driver on a node machine.', 'Same as remote, the URL points at the Grid']])}
<p>In the first everything stands on one computer. That is how you will work while learning. In the second the browser is on another machine, perhaps because it runs a different operating system. In the third there are many machines with a porter in front of them, the Grid. Since the postcards look the same in all three cases, you change only the line in which the driver is created. Everything after that stays as it is. This is the reward for all the paper: whoever has written a hundred tests at home can send them to the music school without rewriting them.</p>
<h3>The baby monitor</h3>
<p>A father wants to know whether the baby is awake. He can go to the door every five minutes and listen. Mostly it is quiet, and he has gone for nothing. Sometimes the baby has been crying for four minutes. Or he puts up a baby monitor. Then he does not have to ask any more. He hears something as soon as there is something to hear.</p>
<p>The postcards are the walk to the door. You ask, and the browser answers. By itself it never says a word. For clicking and reading this is fine. But some things happen without being asked: the page writes an error into its log, a request is sent to a server, a window opens. With questions alone you come too late for that or have to ask all the time.</p>
<p>So there is a second protocol, WebDriver BiDi. BiDi stands for bidirectional, in both directions. For it a line is opened that stays open, and through it the browser may speak up by itself. This too is becoming a standard, and the makers of the browsers are taking part. Before that there was a way through the developer tools of Chrome, which worked only there. The documentation calls it a temporary solution. In chapter 6.2 you will use the new way.</p>
{ladder(
    '<p>Your program sends small written orders to a helper program, and the helper makes the browser do them.</p>',
    '<p>The binding sends HTTP requests with JSON bodies to a driver. Each command has a fixed method and path, and every answer has a value or an error code.</p>',
    '<p>The W3C protocol is stateless HTTP with a session id in the path. Intermediary nodes such as Grid can route by that id without understanding the command. Capabilities in New Session negotiate the browser, version, platform and vendor extensions such as goog:chromeOptions.</p>',
    '<p>BiDi moves automation to an event driven model over WebSocket, with modules such as browsingContext, script, network and log. It lets one client subscribe to browser events across tabs, which classic WebDriver could only approximate by polling.</p>')}
<h3>A second example: the shop for reindeer mittens</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marit and Aslak sell mittens and caps in Karasjok in the north of Norway, and a relative of theirs, a student, has written tests for the website. One Tuesday morning all 34 are red. On Monday they were green. Nobody has changed anything.</p>
<p>Marit&rsquo;s first thought is that the shop is down. She opens the page, and it works. The student reads the first line of the message on the telephone: &ldquo;session not created&rdquo;. He thinks of the four boxes. A session is the first postcard. If it already fails there, no page has been opened yet. So it cannot be the shop. It cannot be the fields and the buttons either.</p>
<p>He reads on: this version of the driver supports only Chrome 147. So it is between the third and the fourth box. Chrome had renewed itself in the night, as it does every few weeks. The driver, which somebody had once copied into a folder by hand, had stayed the same. He deletes the old file. Since then Selenium has looked for a suitable one by itself. How this works is told in the next chapter.</p>
<p>On Thursday two tests are red. This time it says &ldquo;no such element&rdquo;. That is a different door. The session is there, the page has been opened, and something was not found on it. He looks at the postcard in the log. The search is for <code>[id="size"]</code>. Aslak had renamed the field to &ldquo;glove-size&rdquo; the evening before, because the caps now have sizes as well.</p>
<p>&ldquo;How do you know so quickly where to look?&rdquo; asks Marit. He shows her a slip on which four boxes are drawn in a row with a line through the middle. On the left it says &ldquo;nothing opens&rdquo;, on the right &ldquo;opens, but doesn&rsquo;t find&rdquo;. She sticks it to the edge of the screen.</p>
<h3>A wrong belief: the driver is the browser</h3>
<p>Because in the code it says <code>driver.get(...)</code>, many people think that <code>driver</code> is the browser. It is not even the driver. It is an object in your program that writes postcards. Behind it there is a second program that receives them, and only behind that is the browser. This sounds like splitting hairs until something remains running. Your program can be over while chromedriver and Chrome go on living quite happily. That is why there is a last postcard, the one with DELETE on it, and why it must never be forgotten.</p>
<h3>What you should take with you</h3>
<p>Between your code and the browser there is a slip with a fixed form. Four boxes stand in a row, and each has its own kind of mistake. The game has a number, every card has one move, and to every card there is an answer. Elements stay in the browser, and you get a cloakroom ticket. At home, at the neighbour&rsquo;s and in the music school you play from the same notes. And for whatever happens unasked there is now a baby monitor.</p>
<p>Something for today: take the table with the commands and cover the column &ldquo;What you write in Python&rdquo;. Try to guess from the method and the path what each command does. After that draw the four boxes on a sheet and write one error name from the second table under each box where you think that it arises.</p>
''', kw=['RemoteWebDriver', 'remote', 'Selenium Server', 'Grid', 'WebDriver BiDi', 'WebSocket', 'CDP', 'Chrome DevTools Protocol', 'events'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does the W3C spec call the language library side of WebDriver?', ['The remote end', 'The local end', 'The endpoint node', 'The browser'], 1,
       'Local means on your side.', 'The binding is the local end. The driver is the remote end.')
K.quiz('e', 'Which HTTP method and path start a new session?', ['GET /session', 'POST /session', 'PUT /browser', 'POST /start'], 1,
       'Creating something new.', 'New Session is POST /session with the capabilities in the JSON body.')
K.quiz('e', 'Where does a success answer keep its result?', ['Under "result"', 'Under "value"', 'In an HTTP header', 'In the status text'], 1,
       'Look at any line of the raw output.', 'Every answer is a JSON object with the key value.')
K.quiz('m', 'What HTTP status does "no such element" use?', ['200', '400', '404', '500'], 2,
       'Something was not found.', 'The spec maps no such element to 404, like stale element reference and invalid session id.')
K.quiz('m', 'The Python binding sends By.ID "lname" as which locator?', ['id "lname"', 'css selector [id="lname"]', 'xpath //*[@id="lname"]', 'name "lname"'], 1,
       'The spec has no id strategy.', 'locator_converter.py turns By.ID into the CSS selector [id="lname"].')
K.quiz('m', 'Which key holds an element reference in the JSON?', ['"element"', '"ELEMENT"', '"element-6066-11e4-a52e-4f735466cecf"', '"id"'], 2,
       'It looks like a fixed id.', 'The W3C spec uses the constant element-6066-11e4-a52e-4f735466cecf.')
K.quiz('m', 'Which command path types into an element?', ['/element/{id}/type', '/element/{id}/value', '/element/{id}/keys', '/keys'], 1,
       'A field holds a value.', 'Element Send Keys is POST /session/{id}/element/{element id}/value.')
K.quiz('h', 'Why can Selenium Grid route commands without understanding them?', ['It reads the page', 'The session id is in every path, so it can look up which node owns the session', 'It asks the test', 'It cannot'], 1,
       'Look at the paths.', 'Every command after New Session names the session in its path. The Grid router maps that id to a node.')
K.quiz('h', 'Why does a chromedriver have to match the Chrome version?', ['License rules', 'The driver controls Chrome through an inner protocol that changes with Chrome releases', 'Speed', 'It does not need to'], 1,
       'The W3C part is stable. What is not?', 'The W3C side is stable, but how chromedriver drives Chrome changes with releases. A mismatch gives session not created.')
K.quiz('x', 'Classic WebDriver cannot push a console error to your test the moment it happens. Why, and what fixes it?', ['HTTP is too slow, use HTTP/2', 'It is request and response only, WebDriver BiDi adds a WebSocket channel for events', 'Browsers hide console errors', 'Use implicit waits'], 1,
       'Who starts each conversation?', 'In classic WebDriver only the client starts a request. BiDi adds a two way WebSocket so the browser can send events.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'The first script fills a field and clicks submit: New Session, Navigate To, Find Element twice, Send Keys, Click, Find Element, Get Element Text, Delete Session. How many HTTP requests is that?', '9', 'Count each command once.',
       ['Session: New Session and Delete Session make 2.', 'Navigation: 1. Three Find Element calls: 3.', 'Send Keys, Click and Get Element Text: 3.', eq('2 + 1 + 3 + 3 = 9 requests')], check=9)
K.calc('e', 'What HTTP status code comes back for "element click intercepted"?', '400', 'It is a client error in the spec table.',
       ['The click could not land on the element because something covered it.', 'The spec lists it with the other bad request style errors.', eq('element click intercepted is HTTP 400')], check=400)
K.calc('m', 'A command reaches chromedriver in 2 ms each way and Chrome needs 6 ms to act. If a test sends 150 commands one after another, how many milliseconds go just on the HTTP trips?', '600', 'Two trips per command.',
       ['Each command makes a request and a response: 2 + 2 = 4 ms on the wire.', 'Chrome time is not part of the question.', eq('150 × 4 = 600 ms')], check=600, unit='ms')
K.calc('m', 'Find Element with By.NAME "q" in Python. What is the exact value string in the JSON body?', '[name="q"]', 'locator_converter.py writes [name="..."].',
       ['By.NAME is not a W3C strategy.', 'The binding switches to css selector.', eq('value = [name="q"]')], check='[name="q"]')
K.calc('h', 'A Grid adds 30 ms each way between the client and the node. A test of 150 commands that took 9 seconds locally now runs through the Grid. How many seconds does it take, if nothing else changes?', '18', 'Extra time = commands × 2 × 30 ms.',
       ['Extra per command: 2 × 30 = 60 ms.', 'For 150 commands: 150 × 60 = 9,000 ms = 9 seconds.', eq('9 + 9 = 18 seconds'), 'This is why a remote Grid should sit close to the test machines on the network.'], check=18, unit='s')
K.calc('x', 'Out of the 9 error codes in the lesson table, how many use HTTP 404?', '3', 'Look for the not found style errors.',
       ['404: no such element, stale element reference, invalid session id.', '400: element not interactable, element click intercepted, invalid selector.', '500: timeout, unexpected alert open, session not created.', eq('3 of the 9 are 404')], check=3)

# ---------------------------------------------------------------- assignments
K.assign('w3cloc', 'm', 'Convert a locator the way the bindings do',
         '<p>Write <code>to_w3c(by, value)</code> that returns the dictionary the Python binding sends for Find Element. Rules from locator_converter.py: <code>"id"</code> becomes css selector <code>[id="value"]</code>, <code>"name"</code> becomes <code>[name="value"]</code>, <code>"class name"</code> becomes <code>.value</code>. Every other strategy is sent unchanged.</p>',
         '''
def to_w3c(by, value):
    # return {"using": ..., "value": ...}
    pass
''', [('to_w3c("id", "lname")', {'using': 'css selector', 'value': '[id="lname"]'}), ('to_w3c("name", "q")', {'using': 'css selector', 'value': '[name="q"]'}),
      ('to_w3c("class name", "information")', {'using': 'css selector', 'value': '.information'}), ('to_w3c("xpath", "//a")', {'using': 'xpath', 'value': '//a'})],
         '''
def to_w3c(by, value):
    if by == "id":
        return {"using": "css selector", "value": '[id="' + value + '"]'}
    if by == "name":
        return {"using": "css selector", "value": '[name="' + value + '"]'}
    if by == "class name":
        return {"using": "css selector", "value": "." + value}
    return {"using": by, "value": value}
''', 'Three special cases, then return the pair as it is.', '<p>The W3C spec defines only five strategies, so the bindings rewrite the three older ones into CSS before sending.</p>')
K.assign('w3cerr', 'h', 'Turn an error answer into an exception name',
         '<p>Write <code>exception_for(status, body)</code>. body is the parsed JSON answer. If status is 200 return <code>"ok"</code>. Otherwise read <code>body["value"]["error"]</code> and return the Python exception name: no such element gives NoSuchElementException, stale element reference gives StaleElementReferenceException, timeout gives TimeoutException, and anything else gives WebDriverException.</p>',
         '''
def exception_for(status, body):
    # your code here
    pass
''', [('exception_for(200, {"value": None})', 'ok'), ('exception_for(404, {"value": {"error": "no such element", "message": "x"}})', 'NoSuchElementException'),
      ('exception_for(404, {"value": {"error": "stale element reference", "message": "x"}})', 'StaleElementReferenceException'),
      ('exception_for(500, {"value": {"error": "timeout", "message": "x"}})', 'TimeoutException'), ('exception_for(500, {"value": {"error": "unknown error", "message": "x"}})', 'WebDriverException')],
         '''
def exception_for(status, body):
    if status == 200:
        return "ok"
    names = {"no such element": "NoSuchElementException",
             "stale element reference": "StaleElementReferenceException",
             "timeout": "TimeoutException"}
    return names.get(body["value"]["error"], "WebDriverException")
''', 'A dictionary from error code to name, with a default.', '<p>This is a tiny version of the error handler inside every binding. The real one maps every code in the spec table.</p>')

K.must('Three programs', 'Your code and the binding (local end), the driver (remote end), the browser. The driver is written by the browser vendor.')
K.must('HTTP and JSON', 'Every command is one HTTP request with a fixed method and path. Answers are {"value": ...} on success or {"value": {"error", "message", "stacktrace"}} on failure.')
K.must('Session id', 'POST /session returns a session id. Every later path contains it. DELETE /session/{id} ends it.')
K.must('Element reference', 'Elements travel as {"element-6066-11e4-a52e-4f735466cecf": "id"}. Bindings turn id, name and class name into CSS selectors.')
K.must('BiDi', 'Classic WebDriver is request and response. WebDriver BiDi adds a WebSocket so the browser can send events. CDP access is temporary until BiDi covers it.')

T = K.topic(
    slug='architecture', topic='architecture',
    step=(1, 'Meet Selenium', 'se-meet', 'What Selenium is, how it talks to a browser through the W3C WebDriver protocol, and your first script in Java, Python and JavaScript.', 'Beginner'),
    title='Architecture and the W3C WebDriver protocol', short='Architecture', badge='1.2', minutes=45, added='2026-10-29',
    lead='Follow one click from your code through the language binding and the driver to the browser and back, then drive Chrome with plain HTTP to see that the protocol is simple.',
    desc='Local end, remote end, intermediary and endpoint nodes, the HTTP and JSON W3C protocol, the endpoint table, success and error answers, the element key, error codes with HTTP status, raw HTTP runs in Java, Python and JavaScript, a real debug log, direct, remote and Grid layouts, and WebDriver BiDi.',
    summary='How a command travels from your code to the browser over the W3C WebDriver protocol, shown with real HTTP traffic.',
    keywords=['architecture', 'w3c webdriver protocol', 'json wire', 'http', 'endpoint', 'session', 'driver', 'chromedriver', 'bidi', 'error codes'],
    recap='<p>Your code calls a binding, the binding sends HTTP requests with JSON bodies to a driver, and the driver controls the browser. Paths name the session and element, answers carry value or an error code, and the binding turns error codes into exceptions. Grid sits in the middle as an intermediary node, and BiDi adds two way events.</p>')
