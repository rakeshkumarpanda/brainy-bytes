# Chapter 6.2: WebDriver BiDi, the Chrome DevTools Protocol and advanced Grid features. Sources: selenium.dev
# documentation (BiDirectional functionality, WebDriver BiDi: Logging, Network, Chrome DevTools Protocol, Grid advanced
# features: GraphQL support and Grid endpoints), the official docs examples (LogTest.java, test_bidi_logging.py,
# logInspector.spec.js, test_network_commands.py), the W3C WebDriver BiDi specification, and real runs with Chrome 153
# and a Selenium Grid 4.51.0 standalone server.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

BIDILOG = tri('bidilog', 'Hear console messages and page errors as they happen', java=r'''
import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.bidi.module.LogInspector;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;

public class BidiLog {
    public static void main(String[] args) throws Exception {
        ChromeOptions options = new ChromeOptions();
        options.setCapability("webSocketUrl", true);  ## Ask for a BiDi WebSocket next to the normal HTTP connection.
        WebDriver driver = new ChromeDriver(options);
        List<String> heard = new CopyOnWriteArrayList<>();  ## Events arrive on another thread, so use a thread safe list.
        try (LogInspector inspector = new LogInspector(driver)) {  ## Subscribes to log events. Closing it unsubscribes.
            inspector.onConsoleEntry(e -> heard.add("console " + e.getLevel() + ": " + e.getText()));  ## Called for every console.log, console.error and so on.
            inspector.onJavaScriptException(e -> heard.add("page error: " + e.getText()));  ## Called for every uncaught error in the page.
            driver.get("https://www.selenium.dev/selenium/web/bidi/logEntryAdded.html");
            for (String id : new String[] {"consoleLog", "consoleError", "jsException"}) {
                driver.findElement(By.id(id)).click();
            }
            long end = System.currentTimeMillis() + 5000;
            while (heard.size() < 3 && System.currentTimeMillis() < end) Thread.sleep(50);  ## Events are pushed, not returned, so wait until all three arrived.
        }
        heard.forEach(System.out::println);
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.wait import WebDriverWait

options = webdriver.ChromeOptions()
options.enable_bidi = True  ## Ask for a BiDi WebSocket next to the normal HTTP connection.
driver = webdriver.Chrome(options=options)
heard = []
driver.script.add_console_message_handler(lambda e: heard.append(f"console {e.level}: {e.text}"))  ## Called for every console.log, console.error and so on.
driver.script.add_javascript_error_handler(lambda e: heard.append(f"page error: {e.text}"))  ## Called for every uncaught error in the page.
driver.get("https://www.selenium.dev/selenium/web/bidi/logEntryAdded.html")
for button in ["consoleLog", "consoleError", "jsException"]:
    driver.find_element(By.ID, button).click()
WebDriverWait(driver, 5).until(lambda _: len(heard) == 3)  ## Events are pushed, not returned, so wait until all three arrived.
print("\n".join(heard))
driver.quit()
''', js=r'''
const { Builder, Browser, By } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');
const LogInspector = require('selenium-webdriver/bidi/logInspector');

(async function bidiLog() {
  const driver = await new Builder().forBrowser(Browser.CHROME).setChromeOptions(new chrome.Options().enableBidi()).build();  ## Ask for a BiDi WebSocket next to the normal HTTP connection.
  const heard = [];
  const inspector = await LogInspector(driver);  ## Subscribes to log events.
  await inspector.onConsoleEntry(e => heard.push(`console ${e.level}: ${e.text}`));  ## Called for every console.log, console.error and so on.
  await inspector.onJavascriptException(e => heard.push(`page error: ${e.text}`));  ## Called for every uncaught error in the page.
  await driver.get('https://www.selenium.dev/selenium/web/bidi/logEntryAdded.html');
  for (const id of ['consoleLog', 'consoleError', 'jsException']) {
    await driver.findElement(By.id(id)).click();
  }
  await driver.wait(() => heard.length === 3, 5000);  ## Events are pushed, not returned, so wait until all three arrived.
  console.log(heard.join('\n'));
  await inspector.close();
  await driver.quit();
})();
''', expect='page error: Error: Not working')

CDP = tri('cdp', 'Send Chrome DevTools commands: read the version and change the time zone', java=r'''
import java.util.Map;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.chrome.ChromeDriver;

public class Cdp {
    public static void main(String[] args) {
        ChromeDriver driver = new ChromeDriver();  ## executeCdpCommand exists on Chrome and Edge drivers only.
        driver.get("https://www.selenium.dev/selenium/web/blank.html");
        Map<String, Object> version = driver.executeCdpCommand("Browser.getVersion", Map.of());  ## Any CDP method by name, with a map of parameters.
        System.out.println("protocol " + version.get("protocolVersion") + ", " + version.get("product"));
        String zone = "return Intl.DateTimeFormat().resolvedOptions().timeZone";
        System.out.println("time zone before: " + ((JavascriptExecutor) driver).executeScript(zone));
        driver.executeCdpCommand("Emulation.setTimezoneOverride", Map.of("timezoneId", "Asia/Kolkata"));  ## Something WebDriver Classic has no command for.
        System.out.println("time zone after: " + ((JavascriptExecutor) driver).executeScript(zone));
        driver.quit();
    }
}
''', py=r'''
from selenium import webdriver

driver = webdriver.Chrome()  ## execute_cdp_cmd exists on Chrome and Edge drivers only.
driver.get("https://www.selenium.dev/selenium/web/blank.html")
version = driver.execute_cdp_cmd("Browser.getVersion", {})  ## Any CDP method by name, with a dict of parameters.
print(f"protocol {version['protocolVersion']}, {version['product']}")
zone = "return Intl.DateTimeFormat().resolvedOptions().timeZone"
print("time zone before:", driver.execute_script(zone))
driver.execute_cdp_cmd("Emulation.setTimezoneOverride", {"timezoneId": "Asia/Kolkata"})  ## Something WebDriver Classic has no command for.
print("time zone after:", driver.execute_script(zone))
driver.quit()
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');

(async function cdp() {
  const driver = await new Builder().forBrowser(Browser.CHROME).build();  ## sendAndGetDevToolsCommand exists on Chrome and Edge drivers only.
  await driver.get('https://www.selenium.dev/selenium/web/blank.html');
  const version = await driver.sendAndGetDevToolsCommand('Browser.getVersion', {});  ## Any CDP method by name, with an object of parameters.
  console.log(`protocol ${version.protocolVersion}, ${version.product}`);
  const zone = 'return Intl.DateTimeFormat().resolvedOptions().timeZone';
  console.log('time zone before: ' + await driver.executeScript(zone));
  await driver.sendAndGetDevToolsCommand('Emulation.setTimezoneOverride', { timezoneId: 'Asia/Kolkata' });  ## Something WebDriver Classic has no command for.
  console.log('time zone after: ' + await driver.executeScript(zone));
  await driver.quit();
})();
''', expect='time zone after: Asia/Calcutta')

GQL = tri('graphql', 'Ask the Grid exactly what you need with GraphQL', java=r'''
import java.net.URI;
import java.net.URL;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.json.Json;
import org.openqa.selenium.remote.RemoteWebDriver;

@SuppressWarnings("unchecked")
public class GridQuery {
    static final Json JSON = new Json();  ## Selenium ships its own JSON reader.

    static Map<String, Object> ask(String query) throws Exception {
        String body = "{\"query\": \"" + query + "\"}";  ## GraphQL over HTTP: one POST with the query as a string.
        String text = HttpClient.newHttpClient().send(
            HttpRequest.newBuilder(URI.create("http://localhost:4444/graphql")).POST(HttpRequest.BodyPublishers.ofString(body)).build(),
            HttpResponse.BodyHandlers.ofString()).body();
        Map<String, Object> reply = JSON.toType(text, Json.MAP_TYPE);
        return (Map<String, Object>) reply.get("data");  ## The answer sits under data.
    }

    public static void main(String[] args) throws Exception {
        String q = "{ grid { nodeCount, totalSlots, maxSession, sessionCount, sessionQueueSize } }";  ## Ask only for these fields.
        System.out.println("idle: " + ask(q).get("grid"));
        ChromeOptions options = new ChromeOptions();
        options.setCapability("se:name", "graphql demo");
        RemoteWebDriver driver = new RemoteWebDriver(new URL("http://localhost:4444"), options);
        System.out.println("busy: " + ask(q).get("grid"));  ## One session is running now.
        Map<String, Object> info = (Map<String, Object>) ask("{ sessionsInfo { sessions { capabilities } } }").get("sessionsInfo");
        List<Map<String, Object>> sessions = (List<Map<String, Object>>) info.get("sessions");
        System.out.println("names: " + sessions.stream()
            .map(x -> JSON.<Map<String, Object>>toType((String) x.get("capabilities"), Json.MAP_TYPE).get("se:name"))  ## The se:name metadata is in the session capabilities.
            .collect(Collectors.toList()));
        driver.quit();
    }
}
''', py=r'''
import json
import urllib.request

from selenium import webdriver


def ask(query):
    req = urllib.request.Request("http://localhost:4444/graphql", data=json.dumps({"query": query}).encode(), method="POST")  ## GraphQL over HTTP: one POST with the query as a string.
    with urllib.request.urlopen(req) as res:
        return json.load(res)["data"]


q = "{ grid { nodeCount, totalSlots, maxSession, sessionCount, sessionQueueSize } }"  ## Ask only for these fields.
print("idle:", ask(q)["grid"])
options = webdriver.ChromeOptions()
options.set_capability("se:name", "graphql demo")
driver = webdriver.Remote("http://localhost:4444", options=options)
print("busy:", ask(q)["grid"])  ## One session is running now.
sessions = ask("{ sessionsInfo { sessions { capabilities } } }")["sessionsInfo"]["sessions"]
print("names:", [json.loads(s["capabilities"]).get("se:name") for s in sessions])  ## The se:name metadata is in the session capabilities.
driver.quit()
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');

async function ask(query) {
  const res = await fetch('http://localhost:4444/graphql', { method: 'POST', body: JSON.stringify({ query }) });  ## GraphQL over HTTP: one POST with the query as a string.
  return (await res.json()).data;
}

(async function gridQuery() {
  const q = '{ grid { nodeCount, totalSlots, maxSession, sessionCount, sessionQueueSize } }';  ## Ask only for these fields.
  console.log('idle: ' + JSON.stringify((await ask(q)).grid));
  const options = new chrome.Options();
  options.set('se:name', 'graphql demo');
  const driver = await new Builder().forBrowser(Browser.CHROME).setChromeOptions(options).usingServer('http://localhost:4444').build();
  console.log('busy: ' + JSON.stringify((await ask(q)).grid));  ## One session is running now.
  const sessions = (await ask('{ sessionsInfo { sessions { capabilities } } }')).sessionsInfo.sessions;
  console.log('names: ' + JSON.stringify(sessions.map(s => JSON.parse(s.capabilities)['se:name'])));  ## The se:name metadata is in the session capabilities.
  await driver.quit();
})();
''', needs='grid', expect='busy')

K.lesson('bidi', 'WebDriver BiDi: the browser talks back', f'''
<h3>The kettle with the whistle</h3>
<p>You are making tea and have an ordinary kettle without a whistle. You go into the living room and write a letter. After a minute you get up and look. Not yet. You sit down, write a sentence, get up. Not yet. At some point you have been so deep in the letter that you are three minutes late, and half of the water has gone. You have been to the kitchen six times and have still missed the moment.</p>
<p>With a kettle that whistles you write the letter. When the water boils, you will hear it.</p>
<p>All that you have learned so far has been the first kettle. Your test asks, the driver answers. If it doesn&rsquo;t ask, it doesn&rsquo;t learn anything. For clicking and reading that is exactly right, because you know when you want to know something. But there are things of which you don&rsquo;t know when they will happen or whether they will at all. An error in a script. A message in the console. A question to the server that comes back with &ldquo;not found&rdquo;. Nobody gets up every second to look whether an error has happened just now.</p>
<p>WebDriver BiDi is the kettle with the whistle. The name comes from &ldquo;bidirectional&rdquo;, in both directions. Next to the ordinary connection a second one is opened that stays open the whole time, a WebSocket. Through it the browser can speak up of its own accord.</p>
{viz('se-bidi')}
<p>The page reports three things within six seconds. In the upper lane a test asks at regular intervals, and in the lower one a test listens. With &ldquo;HTTP test asks every (s)&rdquo; you decide how often somebody gets up. Set it to 1: six walks to the kitchen, and three of them for nothing. Set it to 3: two walks, but the error at 2.4 seconds is noticed only at 3. Below nobody walks at all, and each event is there at the moment it happens. At the end it says how many seconds late the news was on average.</p>
{BIDILOG}
<p>First the second connection is ordered on the form, with <code>webSocketUrl</code>. Then somebody is told what to do when the kettle whistles: &ldquo;if there is a message in the console, write it on this list&rdquo; and &ldquo;if there is an error in the page, write that down too&rdquo;. Only after that is the page opened, and three buttons are clicked.</p>
<p>You can listen to more than errors. The browser can report every request that a page makes: what was asked for, how long it took, what came back. With this you can test something that no eye can see, for example that the page doesn&rsquo;t send the name of the customer to an advertising company before they have agreed. And you can wait for something for which there is otherwise no good moment: &ldquo;until the answer to the search has arrived&rdquo; is more exact than &ldquo;until something moves on the page&rdquo;.</p>
<p>Now look at what comes next in the code. The program waits until there are three on the list, with an upper limit of five seconds. For the whistle does not come in the middle of a line but whenever it wants to. If you look at the list straight after the click, it may still be empty. This is the race from chapter 4.1 in new clothes, and it catches nearly everybody the first time.</p>
<p>In the output there are the three messages, in all languages the same. The third is the most valuable: &ldquo;Error: Not working&rdquo;. On the page nothing could be seen of it. A customer would only have noticed that the button does nothing.</p>
<h3>The best use on the first day</h3>
<p>Turn this on for all your tests at once. In the setup before each test you subscribe to the errors of the page, and in the tidying up you check whether the list is empty. If it isn&rsquo;t, the test is red, even if everything else was right. You don&rsquo;t have to write a single new test, and yet all of them now see something that they were blind to before.</p>
<p>On the first day you will probably get a shock. Many pages throw errors that nobody has known about for years. Make a list of the known ones, let them through for the time being, and strike out one after another. What counts is that no new ones are added.</p>
<p>One piece of advice about the list: write not only the message on it but also the address of the page and the time. &ldquo;Error: Not working&rdquo; is of little use if 40 tests are running and nobody knows where it was. And empty the list before each test. Otherwise the second test will be punished for the errors of the first, and you know from the high jump where that leads.</p>
{table(['How to switch it on', 'Java', 'Python', 'JavaScript'], [
    ['Capability', '<code>options.setCapability("webSocketUrl", true)</code>', '<code>options.enable_bidi = True</code>', '<code>new chrome.Options().enableBidi()</code>'],
    ['Console and page errors', '<code>new LogInspector(driver)</code>', '<code>driver.script.add_console_message_handler</code>', '<code>await LogInspector(driver)</code>']])}
{note('BiDi is still growing. The documentation lists log, network, script and browsing context features, and some network APIs are marked as not yet stable in some bindings, for example the Python docs example uses an underscore method for intercepts. Check the documentation page for your binding before you build on a feature.', 'warn')}
''', kw=['bidi', 'webdriver bidi', 'websocket', 'events', 'console log', 'javascript error', 'log inspector', 'bidirectional'])

K.lesson('cdp', 'The Chrome DevTools Protocol', f'''
<h3>The hatch for the technician</h3>
<p>In every lift there is a small hatch with a lock. Behind it the technician finds switches that no passenger ever sees: travel slowly, hold the doors open, pretend that somebody has pressed on the fourth floor. It is not meant for passengers, and nobody promises that it will look the same in the next model. In the new lift of the same company the switches may be on the left and have different names.</p>
<p>Chrome has a hatch like this. It is called the Chrome DevTools Protocol, CDP for short, and the developer tools that you open with F12 speak through it. Selenium lets you get at it too.</p>
{CDP}
<p>The first command asks for something that isn&rsquo;t in the ordinary set, the exact version of the browser. The second is the more interesting. The computer on which it runs is set to the time zone UTC. Then the browser is told: behave as if you were in India. Afterwards the page itself says that it is in India. The clock of the computer hasn&rsquo;t been touched.</p>
<p>What else is behind the hatch. You can slow the network down, so that it is as it is on a train in the mountains, and see whether your page shows a sign of life while it is loading. You can switch it off completely and see what happens to a half-filled form. You can pretend to be in a different place on the map. For each of these there is a real person who is in exactly that position today, and hardly anybody tests it because it is so awkward to do by hand.</p>
<p>So you can check from a server in Ireland whether your page shows a customer in Kolkata the right delivery time, or what happens at midnight at the turn of the year on a different continent. By the way, in the output it says <code>Asia/Calcutta</code> although <code>Asia/Kolkata</code> was requested. Both mean the same. Chrome uses the older name. If you compare this in a test, you should know that.</p>
{table(['', 'WebDriver Classic', 'CDP', 'WebDriver BiDi'], [
    ['Standard', 'W3C Recommendation', 'Chrome only, no stability promise', 'W3C, in progress'],
    ['Browsers', 'All', 'Chrome and Edge', 'Chrome, Edge and Firefox, growing'],
    ['Style', 'Request and response over HTTP', 'Commands and events over WebSocket', 'Commands and events over WebSocket'],
    ['Use it for', 'Every normal test step', 'Chromium features with no other API', 'Events, logs, network, and the future of Selenium']])}
<p>Read the table from left to right as a recommendation. The first column is for everything ordinary. The third is where things are heading: the same possibilities, but written down as a standard and for several browsers. The middle column is the hatch: powerful, only for Chrome and its relatives, and without a promise. Take it if there is no other way, and put it in one single place in your project, in a function with a name such as <code>pretendToBeIn(zone)</code>. When the next model comes and the switch is somewhere else, you change this one place.</p>
<p>How do you notice that the switch has moved. With a new version of the browser a command may be missing or have a different name, and then all the tests that use it are red on the same morning. If you see such a morning, first look at the version number of the browser and not at your code. In Java the matching classes carry the version in their name, and that is why Selenium comes with those for the three latest versions. If you call a command by its name, as in the example here, you depend less on that.</p>
{note('The documentation calls out two popular CDP examples with limited value: emulated geolocation, because most sites use the IP address, and overriding device metrics, because Chrome mobile emulation in the options is the better tool.', 'tip')}
<p>The second example in the note is a good occasion for a rule. Before you open the hatch, look at whether there is a button for it inside the lift. For the imitation of a telephone there is a setting on the form when starting. It does more and lasts longer.</p>
''', kw=['cdp', 'chrome devtools protocol', 'devtools', 'execute cdp command', 'emulation', 'time zone', 'browser version', 'chromium'])

K.lesson('gridplus', 'Grid features: GraphQL and endpoints', f'''
<h3>Three carrots and a leek</h3>
<p>At some farms you can order a box of vegetables. It is good, but there is always everything in it. If you need three carrots and a leek for a soup, you get the box with the celeriac and the red cabbage as well, and have to look for the carrots. At the market stall you say: &ldquo;Three carrots and a leek, please.&rdquo; That is exactly what you are given.</p>
<p>The Grid from the last chapter knows a great deal about itself: nodes, slots, sessions, queue. If you ask for <code>/status</code>, you get the whole box. For the exact question there is a second address, <code>/graphql</code>. GraphQL is a language in which you write down which fields you want, and the answer has just this shape.</p>
{GQL}
<p>The question is <code>{{ grid {{ nodeCount, totalSlots, maxSession, sessionCount, sessionQueueSize }} }}</code>. Five fields, five answers. At first nobody is there: 0 sessions. Then a browser is started, and the same question says 1. The third question asks for something different, the names of the sessions that are running, and there &ldquo;graphql demo&rdquo; appears, the name that the program entered at the start. That is what the <code>se:name</code> is good for.</p>
<p>You need no program at all to try it out. The Grid has a page of its own that you open in the browser, at the same address as the tests. There you see the nodes, how full they are, and who is standing in the queue. In the case of a running session you can even look over its shoulder if the node is set up for it. For a quick look this is the best way. The question in GraphQL is for whatever is to be done again and again without a person.</p>
<p>What do you do with that? Two of the numbers are worth looking at regularly. If <code>sessionQueueSize</code> is above zero for a long time, people are standing in the laundrette with their washing, and you need more nodes. If <code>sessionCount</code> is high at three in the morning although no tests are running, then somebody is not calling <code>quit</code>. A small program that asks for these two numbers every minute and draws a curve from them will save you a great many guesses.</p>
{table(['Endpoint', 'What it does'], [
    ['GET /status', 'Current state of the Grid and every node, with slots and sessions'],
    ['POST /graphql', 'Ask for exactly the fields you need: grid, nodesInfo, sessionsInfo, session(id)'],
    ['DELETE /session/&lt;id&gt;', 'End a session and free its slot'],
    ['POST /se/grid/distributor/node/&lt;node-id&gt;/drain', 'Stop a node after its running sessions end, with no new sessions. Needs the registration secret header'],
    ['DELETE /se/grid/distributor/node/&lt;node-id&gt;', 'Remove a node from the Distributor. Its running sessions continue']])}
<p>The fourth row is a friendly one. <code>drain</code> means letting a node run dry: it finishes what it has begun and accepts nothing new. That is how you take a computer out of the Grid in the middle of the day without breaking off anybody&rsquo;s test. The last row is the unfriendly version. And the third is for a session that is stuck, when you don&rsquo;t want to wait five minutes until its place is cleared.</p>
{ladder(
    '<p>BiDi lets the browser tell the test about events, such as console messages and page errors, the moment they happen. CDP gives Chrome only extras. GraphQL tells you what the Grid is doing.</p>',
    '<p>Turn on BiDi with the webSocketUrl capability, then subscribe to log events. Use CDP commands by name for Chromium features with no W3C command. Query the Grid at /graphql for counts, sessions and the queue.</p>',
    '<p>BiDi and CDP both use a WebSocket with commands and events, but BiDi is a W3C standard across browsers while CDP has no stability promise. On a Grid, se:cdp in the capabilities is the DevTools address routed through the Grid.</p>',
    '<p>Selenium is moving its own implementation from Classic to BiDi while keeping compatibility. Network interception, authentication handlers and preload scripts are the next layer, and the Grid adds observability with tracing for each component.</p>')}
<h3>A second example: the whale trips from Twillingate</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Maeve takes visitors out to see icebergs and whales, from Twillingate on the north coast of Newfoundland. On her page you see the next departures and the weather, and you can reserve a place. Desmond, who used to work on fishing boats and has taught himself programming over three winters, looks after the page. He has 22 tests, all green.</p>
<p>In June two guests from Germany stand on the quay at half past four. The boat went at one. On their phone it says 16:30. Maeve apologises, takes them along in the evening and rings Desmond. He looks at his screen, and there it says 13:00. The tests say the same.</p>
<p>He asks her what exactly the guests had seen, and she has them show her: &ldquo;Departure 16:30&rdquo;. That is three and a half hours too late. He does the sum on a piece of paper. In Germany it is four and a half hours later than in Newfoundland. That would be 17:30. He doesn&rsquo;t understand it. Then it occurs to him that they had flown via London, and the phone had still been set to London, and there it is three and a half hours. The page shows the time of the phone and not the time on the quay.</p>
<p>So he needs a test in which the browser believes that it is in London. He opens the hatch and sets the time zone. The test is red: 16:30. He changes the page so that it always shows the time at the harbour, with &ldquo;local time&rdquo; after it. Green. He adds a list with four places, Berlin, London, New York, Kolkata.</p>
<p>While he is at it, he also switches on the whistle and lets all the tests listen to errors of the page. Six of the 22 are red. In all six it is the same message, that a weather service can&rsquo;t be reached. He had taken it out of the page a year ago, except for one line, and it had been asking into empty space ever since. No guest had ever seen anything of it. But on every phone in the harbour, where the reception is poor, the page had been waiting three seconds for an answer that doesn&rsquo;t exist.</p>
<p>He takes out the line. Then he does one more thing, because he now knows how. He lets the page load as though it were on the quay in the fog, with a very slow network, and looks at what guests see in the first five seconds. It is a white surface. At the top there is a photo of a whale, 6 megabytes, and only after that come the departure times. He turns the order round.</p>
<p>&ldquo;I always thought it was the reception,&rdquo; says Maeve.</p>
<h3>A wrong belief: BiDi replaces what I have learned</h3>
<p>When you read that Selenium is moving towards BiDi, it sounds as though the previous chapters would soon be out of date. They won&rsquo;t be. A click stays a click, a wait stays a wait, and the page objects don&rsquo;t even notice which line is being used for speaking. What changes is underneath. What is added are things that couldn&rsquo;t be done until now: listening, watching the network, answering a request yourself. So don&rsquo;t rewrite anything because of it. Turn on the whistle, and be pleased about each new thing as soon as your language has it.</p>
<h3>What you should take with you</h3>
<p>The ordinary connection answers only when it is asked. With BiDi the browser speaks up by itself, and the best thing to begin with is to let every test listen for errors of the page. Since the message comes whenever it wants to, you wait for it as for everything else. The hatch called CDP can do more than any other way, but only in Chrome and without a promise, so keep it in one place. And if you want to know how your Grid is doing, order three carrots and a leek and not the entire box.</p>
<p>Something for today: open a page that you use every day, press F12, and look at the tab &ldquo;Console&rdquo; while you click around. Every red line is something that a test with a whistle would have reported. Count them. Then you will know how much your present tests don&rsquo;t notice.</p>
''', kw=['graphql', 'grid endpoints', 'drain node', 'remove node', 'status', 'session queue size', 'observability'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What does BiDi add to WebDriver?', ['Faster clicks', 'Events pushed from the browser over a WebSocket', 'New locators', 'Grid support'], 1,
       'Two directions.', 'The browser can push events to the test as they happen.')
K.quiz('e', 'Which capability turns on BiDi?', ['enableCdp', 'webSocketUrl', 'bidi:true', 'se:bidi'], 1,
       'A WebSocket address.', 'Setting webSocketUrl to true asks for the BiDi WebSocket.')
K.quiz('e', 'Which browsers support CDP commands in Selenium?', ['All', 'Chrome and Edge', 'Firefox only', 'Safari'], 1,
       'Chrome DevTools.', 'CDP is a Chromium protocol, so Chrome and Edge.')
K.quiz('m', 'Why does the documentation warn about CDP?', ['It is slow', 'It is not designed for testing and has no stable API', 'It needs a Grid', 'It cannot run JavaScript'], 1,
       'Stability.', 'CDP changes with browser versions and was not built for testing.')
K.quiz('m', 'In the BiDi run, how did the test learn about the page error?', ['It polled the console', 'The browser pushed an event to a handler', 'It read a log file', 'It took a screenshot'], 1,
       'Subscribe once.', 'The handler was called when the event arrived.')
K.quiz('m', 'How many Chrome versions does Selenium support with generated CDP classes at a time?', ['1', '3', '5', 'All'], 1,
       'The jars show v153 to v155.', 'The three most recent versions.')
K.quiz('m', 'What is the advantage of GraphQL on the Grid?', ['It is faster than HTTP', 'You ask for exactly the fields you need', 'It starts nodes', 'It replaces /status entirely'], 1,
       'Exactly what you need.', 'GraphQL returns only the fields in the query.')
K.quiz('h', 'Why might an emulated geolocation not change what a site shows?', ['CDP is broken', 'Most sites use the IP address for location', 'Chrome ignores it', 'It needs BiDi'], 1,
       'From the documentation.', 'Most sites use the IP address, so the emulated position rarely matters.')
K.quiz('h', 'What does draining a Grid node do?', ['Kills its sessions', 'Lets running sessions finish and accepts no new ones', 'Restarts the node', 'Clears the queue'], 1,
       'Graceful.', 'A drained node stops after its sessions end and takes no new ones.')
K.quiz('x', 'A CI system wants to add nodes when tests wait for slots. Which GraphQL field fits?', ['nodeCount', 'sessionQueueSize', 'version', 'uri'], 1,
       'Waiting tests.', 'sessionQueueSize counts requests waiting for a slot.')

# ---------------------------------------------------------------- worked problems
K.calc('e', 'A page logs 3 console messages and throws 2 errors. With console and error handlers, how many events arrive?', '5', 'Count both.',
       ['3 console events.', '2 error events.', eq('3 + 2 = 5 events')], check=5)
K.calc('e', 'Selenium supports the 3 newest Chrome versions for CDP. The newest is 155. What is the oldest supported?', '153', 'Count back.',
       ['155, 154, 153.', 'Three versions.', eq('153')], check=153)
K.calc('m', 'A Grid has 4 nodes with 4 slots each and 10 running sessions. How many free slots are there?', '6', 'Total minus used.',
       ['Total: 4 × 4 = 16.', 'Used: 10.', eq('16 − 10 = 6 free')], check=6)
K.calc('m', 'Polling a page log every 500 ms, an error is seen on average after half the interval. How many ms faster is a pushed BiDi event, ignoring network time?', '250', 'Half the poll interval.',
       ['Polling finds it on average 250 ms late.', 'A pushed event arrives at once.', eq('About 250 ms faster')], check=250, unit='ms')
K.calc('h', 'sessionQueueSize is 12 and each new node has 4 slots. How many nodes clear the queue at once?', '3', 'Divide and round up.',
       ['12 ÷ 4 = 3.', 'No remainder.', eq('3 nodes')], check=3)
K.calc('x', 'Kolkata is UTC+5:30. A page shows 09:00 UTC in local time. What does it show after the time zone override, in hours with decimals?', '14.5', 'Add the offset.',
       ['UTC+5:30 is 5.5 hours ahead.', '9 + 5.5.', eq('14.5, which is 14:30')], check=14.5, unit='h')

# ---------------------------------------------------------------- assignments
K.assign('pageerrors', 'e', 'Fail on page errors',
         '<p>Write <code>page_ok(events)</code>. Each event is a dict with <code>type</code> ("console" or "javascript") and <code>level</code> ("info", "warn" or "error"). Return False if any event is of type "javascript" or has level "error", otherwise True.</p>',
         '''
def page_ok(events):
    # your code here
    pass
''', [('page_ok([{"type": "console", "level": "info"}])', True), ('page_ok([{"type": "console", "level": "error"}])', False), ('page_ok([{"type": "javascript", "level": "error"}])', False), ('page_ok([])', True)],
         '''
def page_ok(events):
    for e in events:
        if e["type"] == "javascript" or e["level"] == "error":
            return False
    return True
''', 'One loop, two conditions.', '<p>Collect events with BiDi handlers during a test and check them in the after each step, so every test also fails on page errors.</p>')
K.assign('freeslots', 'm', 'Read a GraphQL answer',
         '<p>Write <code>free_slots(answer)</code>. <code>answer</code> is the <code>grid</code> part of a GraphQL reply, a dict with <code>maxSession</code>, <code>sessionCount</code> and <code>sessionQueueSize</code>. Return how many more sessions can start now: max sessions minus running sessions, never below 0. If requests are waiting, return 0.</p>',
         '''
def free_slots(answer):
    # your code here
    pass
''', [('free_slots({"maxSession": 2, "sessionCount": 1, "sessionQueueSize": 0})', 1), ('free_slots({"maxSession": 2, "sessionCount": 2, "sessionQueueSize": 3})', 0), ('free_slots({"maxSession": 4, "sessionCount": 0, "sessionQueueSize": 0})', 4)],
         '''
def free_slots(answer):
    if answer["sessionQueueSize"] > 0:
        return 0
    return max(0, answer["maxSession"] - answer["sessionCount"])
''', 'Check the queue first.', '<p>maxSession is the limit of concurrent sessions, which on the Grid in this course is 2 even though it offers 6 slots.</p>')

K.must('BiDi', 'A W3C protocol with a WebSocket, so the browser can push events. Turn it on with webSocketUrl, then subscribe to console and page errors.')
K.must('Events, not polling', 'Handlers are called when events arrive. Wait for them, because they come after the action that caused them.')
K.must('CDP', 'Chrome and Edge only, no stability promise, the three newest Chrome versions. Use it for Chromium features with no other API.')
K.must('GraphQL', 'POST a query to /graphql on the Grid for nodes, slots, sessions and the queue size.')
K.must('Grid endpoints', '/status, DELETE /session, and drain or remove a node through the Distributor endpoints.')

T = K.topic(
    slug='bidi-cdp', topic='bidi-cdp',
    step=(6, 'Scale out with Grid', 'se-scale', 'Selenium Grid 4: components, roles, remote sessions and parallel runs, then BiDi, CDP and Grid features.', 'Advanced'),
    title='WebDriver BiDi, CDP and Grid features', short='BiDi, CDP, GraphQL', badge='6.2', minutes=50, added='2026-10-29',
    lead='Let the browser talk back with WebDriver BiDi events, reach Chromium extras through the Chrome DevTools Protocol, and look inside a running Grid with GraphQL.',
    desc='Classic request and response against BiDi events with an animation, real console and page error events in Java, Python and JavaScript, CDP commands for the browser version and a time zone override, a comparison of Classic, CDP and BiDi, and Grid GraphQL queries and endpoints from real runs.',
    summary='WebDriver BiDi events, Chrome DevTools Protocol commands and Grid GraphQL.',
    keywords=['bidi', 'webdriver bidi', 'cdp', 'devtools', 'websocket', 'events', 'log inspector', 'graphql', 'grid endpoints', 'drain'],
    recap='<p>BiDi adds a WebSocket so the browser pushes events such as console messages and page errors. CDP gives Chrome and Edge extras with no stability promise. The Grid answers GraphQL queries for exactly the counts and sessions you need, and has endpoints to end sessions and drain or remove nodes.</p>')
