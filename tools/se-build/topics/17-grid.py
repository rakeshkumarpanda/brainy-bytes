# Chapter 6.1: Selenium Grid 4. Sources: selenium.dev documentation (Grid: When to use Grid, Components, Getting
# started with Standalone, Hub and Node and Distributed roles and their default ports, Metadata in tests, Querying
# Selenium Grid, Grid sizes, Remote WebDriver and the file detector), and real runs against a Selenium Grid 4.51.0
# standalone server on http://localhost:4444 started by runner.py with --max-sessions 2.
from cvkit import Kit, fx, fxs, frac, ladder, scene, note, deep, table, steps, code, viz, eq
from sekit import tri, solo, shell, src, flow

K = Kit()

STATUS = tri('gridstatus', 'Ask the Grid if it is ready and what it offers', java=r'''
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.util.List;
import java.util.Map;
import org.openqa.selenium.json.Json;

public class GridStatus {
    @SuppressWarnings("unchecked")  ## JSON gives back plain objects, so the casts are unchecked.
    public static void main(String[] args) throws Exception {
        HttpResponse<String> res = HttpClient.newHttpClient().send(
            HttpRequest.newBuilder(URI.create("http://localhost:4444/status")).build(),  ## The same endpoint a driver has, now answered by the Grid.
            HttpResponse.BodyHandlers.ofString());
        Map<String, Object> body = new Json().toType(res.body(), Json.MAP_TYPE);  ## Selenium ships its own JSON reader.
        Map<String, Object> value = (Map<String, Object>) body.get("value");
        System.out.println("ready: " + value.get("ready") + ", " + value.get("message"));
        List<Map<String, Object>> nodes = (List<Map<String, Object>>) value.get("nodes");
        Map<String, Object> node = nodes.get(0);
        System.out.println("nodes: " + nodes.size() + ", max sessions: " + node.get("maxSessions"));
        for (Map<String, Object> slot : (List<Map<String, Object>>) node.get("slots")) {
            System.out.println("slot: " + ((Map<String, Object>) slot.get("stereotype")).get("browserName"));  ## Each slot can hold one session of this browser.
        }
    }
}
''', py=r'''
import json
import urllib.request

with urllib.request.urlopen("http://localhost:4444/status") as res:  ## The same endpoint a driver has, now answered by the Grid.
    value = json.load(res)["value"]
print(f"ready: {value['ready']}, {value['message']}")
node = value["nodes"][0]
print(f"nodes: {len(value['nodes'])}, max sessions: {node['maxSessions']}")
for slot in node["slots"]:
    print("slot:", slot["stereotype"]["browserName"])  ## Each slot can hold one session of this browser.
''', js=r'''
(async function gridStatus() {
  const res = await fetch('http://localhost:4444/status');  ## The same endpoint a driver has, now answered by the Grid.
  const value = (await res.json()).value;
  console.log('ready: ' + value.ready + ', ' + value.message);
  const node = value.nodes[0];
  console.log('nodes: ' + value.nodes.length + ', max sessions: ' + node.maxSessions);
  for (const slot of node.slots) {
    console.log('slot: ' + slot.stereotype.browserName);  ## Each slot can hold one session of this browser.
  }
})();
''', needs='grid', expect='max sessions: 2')

REMOTE = tri('remote', 'Run a test on the Grid with a name and a file upload', java=r'''
import java.net.URL;
import java.nio.file.Files;
import java.nio.file.Path;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.remote.LocalFileDetector;
import org.openqa.selenium.remote.RemoteWebDriver;

public class OnTheGrid {
    public static void main(String[] args) throws Exception {
        ChromeOptions options = new ChromeOptions();  ## Options say which browser you want. The Grid picks a node that has it.
        options.setCapability("se:name", "upload on the grid");  ## se: capabilities are Grid metadata. se:name shows in the Grid UI.
        RemoteWebDriver driver = new RemoteWebDriver(new URL("http://localhost:4444"), options);  ## The only change from a local test: a URL instead of a local driver.
        for (String k : new String[] {"browserName", "platformName", "se:name", "se:cdp"}) {
            Object v = driver.getCapabilities().getCapability(k);
            System.out.println(k + ": " + (k.equals("se:cdp") ? String.valueOf(v).replaceAll("[0-9a-f]{32}", "{id}") : v));  ## se:cdp is a DevTools address that goes through the Grid.
        }
        Path file = Files.writeString(Files.createTempDirectory("up").resolve("report.txt"), "hello grid");
        driver.setFileDetector(new LocalFileDetector());  ## Sends the local file to the node, which may be another machine.
        driver.get("https://www.selenium.dev/selenium/web/upload.html");
        WebElement input = driver.findElement(By.id("upload"));
        input.sendKeys(file.toAbsolutePath().toString());
        System.out.println("attached: " + driver.executeScript("return arguments[0].files[0].name", input));  ## The browser on the node has the file.
        driver.quit();
    }
}
''', py=r'''
import os
import tempfile

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.file_detector import LocalFileDetector

options = webdriver.ChromeOptions()  ## Options say which browser you want. The Grid picks a node that has it.
options.set_capability("se:name", "upload on the grid")  ## se: capabilities are Grid metadata. se:name shows in the Grid UI.
driver = webdriver.Remote("http://localhost:4444", options=options)  ## The only change from a local test: a URL instead of a local driver.
for k in ["browserName", "platformName", "se:name", "se:cdp"]:
    v = driver.capabilities.get(k)
    print(k + ":", v if k != "se:cdp" else v.replace(driver.session_id, "{id}"))  ## se:cdp is a DevTools address that goes through the Grid.
path = os.path.join(tempfile.mkdtemp(), "report.txt")
with open(path, "w") as f:
    f.write("hello grid")
driver.file_detector = LocalFileDetector()  ## Sends the local file to the node, which may be another machine.
driver.get("https://www.selenium.dev/selenium/web/upload.html")
upload = driver.find_element(By.ID, "upload")
upload.send_keys(path)
print("attached:", driver.execute_script("return arguments[0].files[0].name", upload))  ## The browser on the node has the file.
driver.quit()
''', js=r'''
const fs = require('fs');
const os = require('os');
const path = require('path');
const { Builder, Browser, By } = require('selenium-webdriver');
const chrome = require('selenium-webdriver/chrome');
const remote = require('selenium-webdriver/remote');

(async function onTheGrid() {
  const options = new chrome.Options();  ## Options say which browser you want. The Grid picks a node that has it.
  options.set('se:name', 'upload on the grid');  ## se: capabilities are Grid metadata. se:name shows in the Grid UI.
  const driver = await new Builder().forBrowser(Browser.CHROME).setChromeOptions(options).usingServer('http://localhost:4444').build();  ## The only change from a local test: a server URL.
  const caps = await driver.getCapabilities();
  const id = (await driver.getSession()).getId();
  for (const k of ['browserName', 'platformName', 'se:name', 'se:cdp']) {
    const v = caps.get(k);
    console.log(k + ': ' + (k === 'se:cdp' ? v.replace(id, '{id}') : v));  ## se:cdp is a DevTools address that goes through the Grid.
  }
  const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'up-')), 'report.txt');
  fs.writeFileSync(file, 'hello grid');
  driver.setFileDetector(new remote.FileDetector());  ## Sends the local file to the node, which may be another machine.
  await driver.get('https://www.selenium.dev/selenium/web/upload.html');
  const upload = await driver.findElement(By.id('upload'));
  await upload.sendKeys(file);
  console.log('attached: ' + await driver.executeScript('return arguments[0].files[0].name', upload));  ## The browser on the node has the file.
  await driver.quit();
})();
''', needs='grid', expect='se:name: upload on the grid')

QUEUE = tri('queue', 'Three tests, two slots: watch the queue', java=r'''
import java.net.URL;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.remote.RemoteWebDriver;

public class Queue {
    public static void main(String[] args) throws Exception {
        long t0 = System.currentTimeMillis();
        ExecutorService pool = Executors.newFixedThreadPool(3);  ## Three threads, so three tests start at the same moment.
        List<Future<String>> results = new ArrayList<>();
        for (int i = 1; i <= 3; i++) {
            int n = i;
            results.add(pool.submit(() -> {
                RemoteWebDriver driver = new RemoteWebDriver(new URL("http://localhost:4444"), new ChromeOptions());  ## Returns when the Grid has given this test a slot.
                long got = Math.round((System.currentTimeMillis() - t0) / 1000.0);
                Thread.sleep(3000);  ## Pretend the test takes 3 seconds.
                driver.quit();  ## Frees the slot for the next request in the queue.
                return got + " s";
            }));
        }
        List<String> times = new ArrayList<>();
        for (Future<String> f : results) times.add(f.get());
        pool.shutdown();
        times.sort(null);
        System.out.println("got a browser after: " + times);  ## Two at once, the third only after a slot was free.
    }
}
''', py=r'''
import time
from concurrent.futures import ThreadPoolExecutor

from selenium import webdriver

t0 = time.time()


def one_test(n):
    driver = webdriver.Remote("http://localhost:4444", options=webdriver.ChromeOptions())  ## Returns when the Grid has given this test a slot.
    got = round(time.time() - t0)
    time.sleep(3)  ## Pretend the test takes 3 seconds.
    driver.quit()  ## Frees the slot for the next request in the queue.
    return got


with ThreadPoolExecutor(max_workers=3) as pool:  ## Three threads, so three tests start at the same moment.
    times = sorted(pool.map(one_test, [1, 2, 3]))
print("got a browser after:", [f"{t} s" for t in times])  ## Two at once, the third only after a slot was free.
''', js=r'''
const { Builder, Browser } = require('selenium-webdriver');

const t0 = Date.now();
async function oneTest() {
  const driver = await new Builder().forBrowser(Browser.CHROME).usingServer('http://localhost:4444').build();  ## Resolves when the Grid has given this test a slot.
  const got = Math.round((Date.now() - t0) / 1000);
  await new Promise(r => setTimeout(r, 3000));  ## Pretend the test takes 3 seconds.
  await driver.quit();  ## Frees the slot for the next request in the queue.
  return got;
}

(async function queue() {
  const times = (await Promise.all([oneTest(), oneTest(), oneTest()])).sort((a, b) => a - b);  ## Three tests start at the same moment.
  console.log('got a browser after: ' + JSON.stringify(times.map(t => t + ' s')));  ## Two at once, the third only after a slot was free.
})();
''', needs='grid', expect='got a browser after')

K.lesson('why', 'When and why to use a Grid', f'''
<h3>Fifteen loads of washing</h3>
<p>After a summer camp you come home with fifteen loads of washing, and one takes 45 minutes. In the cellar there is one washing machine. You begin on Saturday at eight in the morning, and if you run up and down without a break, you will be finished at a quarter past seven in the evening. You have not worked much in that time. You have mainly waited.</p>
<p>Your neighbour takes the fifteen loads to a laundrette with five machines. She fills all five, reads the newspaper, fills them again, and again. After two and a quarter hours she goes home. If there had been fifteen machines, it would have been 45 minutes, the time of a single load. Below that nobody can go, not even with a hundred machines, because one load needs its time.</p>
<p>With tests it is the same calculation, only in seconds. If your suite has 15 tests of 45 seconds, it takes eleven and a quarter minutes on one computer. During this time it mainly waits, for pages, for windows, for servers. Selenium Grid is the laundrette. It distributes the tests over several computers, and each of these computers is called a node.</p>
{fx('Suite time on a Grid', 'total time = ' + frac('number of tests × average test time', 'number of nodes'), 'From the documentation: 15 tests of 45 s take 11 min 15 s on one node, 2 min 15 s on 5 nodes and 45 s on 15 nodes.', key=True)}
<p>The formula is the one of the washing. Above there is all the work, below there are the machines. Try it out with your own suite. How many tests do you have, how long does one take on average, and how long may the whole thing take without somebody losing patience? In the last chapter you will turn the formula round and work out how many machines you need.</p>
<p>Remember when calculating that it assumes that all tests are of roughly the same length. If one takes six minutes and the others 20 seconds, then the whole thing takes at least six minutes, however many nodes you add. One more reason to divide the long ones, as in chapter 5.3.</p>
<p>There is a second reason for a Grid, and it has nothing to do with speed. In the cellar you have one machine of one make. If you want to know whether your page also works in Safari on a Mac, you need a Mac. With a Grid one of the nodes can be a Mac, the next a Windows computer, the third a Linux one with Firefox, and your tests simply ask for what they need.</p>
{viz('se-grid')}
<p>You decide how many nodes there are, how many slots each has, and how many tests ask at the same time. A slot is a place for one browser, so one drum. Leave the numbers as they are, two nodes, one slot each, three tests, and go through with Step. In the second step two tests have a place and one is waiting. In the fifth one has finished, and the waiting one moves up. Then change the numbers so that nobody has to wait any more. You can see that it is not the number of nodes that matters but the slots in all.</p>
{STATUS}
<p>Before you set up anything, there is something you can do without any Grid at all. Most computers have eight cores or more, and a single browser uses one of them. Let your framework run four tests side by side on your own machine. pytest has an addition for it called <code>pytest-xdist</code>, JUnit and Mocha each have a switch. For many teams this is enough for a year. And at the same time you will find out whether your tests get on with one another, before you put up more machines.</p>
<p>For a test the Grid looks like one very large driver. It has an address, here <code>http://localhost:4444</code>, and it understands the same questions. The program asks for the state, and the answer tells you what is on offer: one node with two places each for Chrome, Firefox and Edge. Read the line with &ldquo;max sessions: 2&rdquo; carefully, though. There are six slots, but only two can be used at the same time. In the laundrette there are six machines, and the fuse can only bear two.</p>
{scene('Black Friday regression', '<p>A shop has 600 browser tests of about 40 seconds. On one machine the run takes 6 hours 40 minutes, too long to run before every release. On a Grid of 20 small nodes it takes about 20 minutes, so the team runs it on every merge, in Chrome, Firefox and Edge.</p>')}
''', kw=['selenium grid', 'grid 4', 'node', 'parallel', 'remote', 'status', 'slots', 'standalone', 'execution time'])

K.lesson('components', 'Components, roles and ports', f'''
<h3>Who does what in the laundrette</h3>
<p>A small laundrette needs nobody. You go in, look for a free machine, put in the coins. In a large one, with sixty machines on three floors, this would be chaos. There somebody stands at the entrance and receives everybody. There is a machine that gives out numbers. Somebody knows which machines are free and allocates them. On a board it says which number is at which machine, so that you can find your washing again. And there is a loudspeaker through which everybody can hear when a machine has finished or a new one has been set up.</p>
<p>A Grid has precisely these parts, and they have rather serious names.</p>
{table(['Component', 'Job', 'Default port'], [
    ['Router', 'Entry point for every request. New sessions go to the queue. Commands for existing sessions go straight to the right node, found through the Session Map', '4444'],
    ['New Session Queue', 'Holds new session requests in first in, first out order, with a timeout', '5559'],
    ['Distributor', 'Knows every node and its slots. Takes requests from the queue, finds a matching free slot and creates the session', '5553'],
    ['Session Map', 'Remembers which node runs which session id', '5556'],
    ['Node', 'Runs the browsers. By default one slot per CPU for Chromium browsers and Firefox, one for Safari', '5555'],
    ['Event Bus', 'Messages between the other components, cheaper than HTTP. Started first in a distributed Grid', '4442, 4443 and 5557']])}
<p>Go through them with the laundrette in mind. The Router stands at the entrance. Everything comes past it, and it has the only address that your tests need to know. The New Session Queue gives out the numbers, first come, first served. The Distributor knows the machines and allocates them. The Session Map is the board. The nodes are the machines. The Event Bus is the loudspeaker.</p>
<p>Now follow a test. &ldquo;I would like a Chrome.&rdquo; The Router sends it to the queue. The Distributor takes the front one, finds a free place on node 3 and starts the browser there. On the board it now says: this number is at node 3. The next command, &ldquo;open this page&rdquo;, also comes to the entrance, but now it doesn&rsquo;t have to queue up any more. The Router looks at the board and passes it on straight to node 3. That is why a Grid is hardly slower than a browser on your own computer, once the session has been opened.</p>
<h3>Three sizes</h3>
<p>You don&rsquo;t have to set up six things to begin with.</p>
{table(['Role', 'Command', 'Use it for'], [
    ['Standalone', '<code>java -jar selenium-server-&lt;version&gt;.jar standalone</code>', 'All components in one process on one machine. Local debugging, quick suites, CI'],
    ['Hub and Node', '<code>... hub</code> and <code>... node --hub http://&lt;hub-ip&gt;:4444</code>', 'The most used role. Combine machines with different systems and browsers behind one address'],
    ['Distributed', '<code>... event-bus</code>, <code>sessionqueue</code>, <code>sessions</code>, <code>distributor</code>, <code>router</code>, <code>node</code>', 'Large Grids with more than 100 nodes, each component scaled on its own']])}
<p>&ldquo;Standalone&rdquo; is the small laundrette, everything in one process, started with one line. For your own computer and for a small build server this is enough. &ldquo;Hub and Node&rdquo; is the usual thing in companies: one computer at the entrance, and as many nodes as you want, each with one line. &ldquo;Distributed&rdquo; takes everything apart, and you need that only when the person at the entrance alone has so much to do that they need a room of their own. If you are asking yourself whether you need it, you don&rsquo;t.</p>
{note('A node registers by sending a message on the Event Bus, and the Distributor then calls it over HTTP to confirm. When hub and node are on different machines, the Event Bus ports 4442 and 4443 and the node port must be reachable.', 'tip')}
<h3>The queue, seen in real life</h3>
{QUEUE}
<p>Three tests start at the same moment, and there are two places. Each test holds its browser for three seconds. Look at the times. Two got their browser after one second (in Java after two). The third got it three seconds later. It did nothing wrong, and there is no error either. It stood there with its number and waited until somebody was finished.</p>
<p>How does the Distributor decide who gets which place. It compares. Your test says what it wants: Chrome, on Linux. Each place says what it is: Chrome, on Linux, version 153. If everything that was asked for is there, it fits. If you ask for something that nobody has, for example Safari on Windows, the test isn&rsquo;t turned away at once. It stands in the queue until its time runs out, and then it says that no session could be created. If a test hangs right at the start, look first at whether what it is asking for exists at all.</p>
<p>What if somebody never finishes? In the laundrette somebody has gone home and left their washing in the drum. The machine is taken, and it isn&rsquo;t turning. This is a test that never calls <code>quit</code>, for example because it broke off before that line. After a while the Grid clears the place by itself, here after 300 seconds. For five minutes it is lost to the others. If ten tests do this, your Grid is standing still, and everybody says that it is too small. That is why the <code>quit</code> belongs in the tidying up that always runs, as in chapter 5.1.</p>
<p>And it also explains why a test should not set its time limit too tight when it asks for a browser. On a busy afternoon it may have to wait a minute for a place. That isn&rsquo;t the fault of the page.</p>
''', kw=['router', 'distributor', 'session map', 'new session queue', 'event bus', 'node', 'hub', 'standalone', 'distributed', 'ports', '4444', 'queue'])

K.lesson('remote', 'Remote sessions, metadata and files', f'''
<h3>&ldquo;It&rsquo;s on the third shelf on the left&rdquo;</h3>
<p>You are on the telephone to a friend in another country and want to show them a passage in a book. &ldquo;Get the green one,&rdquo; you say, &ldquo;third shelf, on the left.&rdquo; There is silence. Then they say: &ldquo;On my third shelf there are saucepans.&rdquo; The description was perfect, but it applies to your flat. If they are to read the passage, you have to send them the book.</p>
<p>As long as the browser was running on your own computer, all your paths were correct. On a Grid, the browser is running somewhere else. For most things you don&rsquo;t notice this at all, because an address on the internet is the same everywhere. It becomes noticeable as soon as you say &ldquo;this file here&rdquo;.</p>
{REMOTE}
<p>First look at how little has changed. In place of <code>new ChromeDriver()</code> there is a <code>RemoteWebDriver</code> with an address. That is the only line. The options are the same, the commands are the same, even the errors are the same. So put the creation of the driver in one single place in your project, and let an environment variable decide whether it runs here or there. Then the same test runs in the morning on your laptop and at night on forty nodes.</p>
<p>The capability <code>se:name</code> gives the thing a name. In the overview of the Grid you will otherwise see only long strings of characters, and if there are twenty sessions and one is stuck, you want to know which. Get used to entering the name of the test.</p>
<p>And then comes the book. <code>setFileDetector(new LocalFileDetector())</code> means: if I type in a path, take the file, pack it, send it over, and type in over there where it has ended up. After that the browser has a file that it can find. In the output it says <code>report.txt</code>. If you forget this line, the test works on your computer and fails on the Grid with a message that the file doesn&rsquo;t exist, and you will say that it is lying right there.</p>
{table(['Language', 'Remote driver', 'File detector'], [
    ['Java', '<code>new RemoteWebDriver(new URL(gridUrl), options)</code>', '<code>setFileDetector(new LocalFileDetector())</code>'],
    ['Python', '<code>webdriver.Remote(gridUrl, options=options)</code>', '<code>driver.file_detector = LocalFileDetector()</code>'],
    ['JavaScript', '<code>new Builder().usingServer(gridUrl)</code>', '<code>setFileDetector(new remote.FileDetector())</code>']])}
<p>And give some thought to the distance. Every command is a journey to the node and back. If the node is standing in the next room, you won&rsquo;t notice. If it is on a different continent, each journey costs perhaps a fifth of a second, and a test with 300 commands takes a minute longer. So set up the place from which the tests are started close to the nodes and not close to you.</p>
<p>In Python you can leave the line out, since a remote driver there sends files along of its own accord. In Java and JavaScript you have to say it.</p>
<p>The same thing applies in the opposite direction. If the browser downloads something, the file is then lying on the node and not with you. And <code>localhost</code>: if your page is running on your own computer under this address, the browser on the node looks for it on itself and finds nothing. Give it the real name of your computer in the network.</p>
{ladder(
    '<p>A Grid runs your tests on other machines, many at once. Your test only changes the address it connects to.</p>',
    '<p>The Router takes requests, the queue holds new ones, the Distributor finds a free slot on a node and the Session Map remembers where each session runs. Standalone, hub and node, or distributed decide how the components are deployed.</p>',
    '<p>Slots are matched by capabilities. A request waits in the queue until a slot is free or the queue timeout passes. se: capabilities carry metadata, and se:cdp exposes DevTools through the Router.</p>',
    '<p>The documentation recommends many small nodes over one large one, about one CPU and 1 GB of RAM per browser, and Docker for isolation. Large Grids use the distributed role, with GraphQL and observability from chapter 6.2.</p>')}
<h3>How many machines and how large</h3>
<p>The documentation recommends many small nodes rather than a few large ones, and it reckons with about one processor core and one gigabyte of memory for each browser. If you put twenty browsers on a computer with four cores, all twenty get slower, waits run out, and you have a flaky suite that was perfectly healthy the day before. If tests are red on the Grid and green on your computer, count the browsers per core first.</p>
<p>Many small ones have a further advantage. If one breaks down, you lose one drum and not half of the laundrette. With Docker you can set up such a node in seconds and throw it away afterwards, and so the clean chopping board from chapter 5.3 extends to the entire computer.</p>
<p>There is something that belongs to every Grid and is easily forgotten: whoever can reach it can start browsers on your computers. So it belongs inside the company network and never openly on the internet.</p>
<h3>A second example: the ponchos from Otavalo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Killa sells ponchos and blankets from Otavalo in the highlands of Ecuador, woven by eleven families. Her page is used by customers in many countries, with every browser that you can think of. Her brother Andrés has 180 tests, and one takes about 20 seconds. That makes one hour on his laptop, and during this time he can hardly use it. So he starts them on Sunday evenings.</p>
<p>One Monday Killa calls. A customer can&rsquo;t choose a colour. Andrés tries it, and it works. &ldquo;What browser?&rdquo; he asks. Firefox. His tests all run in Chrome. How long would it take to run them in Firefox as well? Another hour. And in Edge? He does the sum and sees that on Sundays he will soon not be sleeping.</p>
<p>In the family&rsquo;s office there are three old computers. He sets up a hub on one and starts nodes on all three, with four browsers on each at first, since the computers have four cores. Now it takes five minutes instead of an hour. Then he lets all three browsers run, 540 tests in fifteen minutes. He is so pleased that he raises the number to ten per computer, in order to get below ten minutes. Suddenly there are 40 red tests, all <code>timeout</code>, and always different ones. He goes back to four. It is quiet again.</p>
<p>In Firefox there are seven that are red and stay red. They are all about the choice of colour. And one more, which has to do with uploading a photo, is red in all three browsers, but only on two of the computers. He thinks about it for an entire evening. Then he remembers that the hub, on which he also starts the tests, is the third computer. There the file is lying where the path says. On the other two there are saucepans on the shelf.</p>
<p>He adds the line that sends the file along. Killa has had the colour choice repaired by Wednesday. The customer from Lyon buys two blankets, and in the message she writes that the first time she had thought there was only grey.</p>
<p>In the autumn Andrés adds a fourth computer, his own old laptop, and leaves its lid closed on a shelf. For two weeks everything is a little faster. Then on some evenings there are red tests again, always with &ldquo;no such session&rdquo;, and never two on the same evening. When the laptop hasn&rsquo;t been touched for an hour, it goes to sleep and takes its four browsers with it. In the queue, he learns, everybody looks alike. You only see which machine is missing when you look at the board. Since then the name of the node is in each of his reports.</p>
<h3>A wrong belief: with a Grid, slow tests become fast</h3>
<p>A single test takes just as long on a Grid as before, and even a tiny bit longer, because each command has a further way to go. Only the whole thing becomes shorter, since much happens side by side. And everything that you have put off until now comes to light. Tests that share a user get in each other&rsquo;s way as soon as they really run at the same time. Tests that rely on an order fail. A Grid is no cure for poor tests. It is a very honest mirror for them. So first let your tests run two at a time on your own computer, and only when that is quiet, order the machines.</p>
<h3>What you should take with you</h3>
<p>All the work divided by the number of machines, that is the time you have to wait, and it never gets shorter than the longest test. Your test knows only the address at the entrance. Behind it there are the queue, the allocation, the board and the nodes. Whoever doesn&rsquo;t call <code>quit</code> blocks a drum for minutes. Paths and <code>localhost</code> apply only to your own flat, so files have to be sent along. And one browser per core is a good place to begin.</p>
<p>Something for today: take the number of your tests and their average length, and work out how long they would take with 2, 5 and 10 places. Then look for your longest test. Below its length you will not get, so that is the one with which it is worth starting.</p>
''', kw=['remote webdriver', 'remote', 'se:name', 'metadata', 'se:cdp', 'file detector', 'local file detector', 'upload', 'capabilities'])

# ---------------------------------------------------------------- quiz
K.quiz('e', 'What are the two reasons the documentation gives for using a Grid?', ['Prettier reports and fewer locators', 'Parallel runs on different browsers and systems, and shorter suite time', 'Faster page loads and fewer waits', 'Recording tests'], 1,
       'When would you use a Grid.', 'Run in parallel across browsers, versions and systems, and reduce suite time.')
K.quiz('e', 'Which component is the entry point of the Grid?', ['Node', 'Router', 'Event Bus', 'Session Map'], 1,
       'It routes.', 'The Router receives every external request.')
K.quiz('e', 'What changes in a test that moves to the Grid?', ['Every locator', 'The driver is created with the Grid URL', 'The assertions', 'Nothing at all'], 1,
       'One line.', 'Only the driver creation changes, from local to remote.')
K.quiz('m', 'A command for an existing session reaches the Router. Where does it go?', ['To the New Session Queue', 'Straight to the node, found through the Session Map', 'To every node', 'To the Event Bus'], 1,
       'Existing session.', 'The Router asks the Session Map for the node and forwards the command there.')
K.quiz('m', 'Three tests ask for a browser and two slots are free. What happens to the third?', ['It fails at once', 'It waits in the New Session Queue until a slot frees or it times out', 'It runs on the hub', 'It shares a browser'], 1,
       'Look at the queue run.', 'It waited until a test quit and freed a slot.')
K.quiz('m', 'What does se:name do?', ['Renames the browser', 'Shows the test name in the Grid UI', 'Sets the window title', 'Chooses a node'], 1,
       'Metadata.', 'se: capabilities are metadata, and se:name shows in the Grid UI.')
K.quiz('m', 'Why set a local file detector on a remote driver?', ['To find files faster', 'So the file is sent to the node, which may be another machine', 'To check file types', 'Uploads need it locally too'], 1,
       'Your laptop path means nothing on the node.', 'The binding sends the file to the node and types the path of the copy.')
K.quiz('h', 'Which Event Bus ports must be reachable when hub and nodes are on different machines?', ['4444 and 5555', '4442 and 4443', '5556 and 5559', '80 and 443'], 1,
       'Publish and subscribe.', 'The Event Bus uses 4442 and 4443 by default.')
K.quiz('h', 'A test forgets to quit on a busy Grid. What does it cost?', ['Nothing', 'Its slot stays busy until the session timeout, so others queue', 'The node restarts', 'The Router stops'], 1,
       'Slots are shared.', 'The slot stays taken until the session timeout, 300 s on this node.')
K.quiz('x', 'The documentation compares one 32 CPU node with 32 small nodes. Which does it prefer, and why?', ['One big node, it is faster', '32 small nodes, so a failure is isolated', 'Either, it does not matter', 'One big node, Docker needs it'], 1,
       'Isolation.', 'Many small nodes isolate failures, and Docker helps achieve that.')

# ---------------------------------------------------------------- worked problems
K.calc('e', '15 tests of 45 s run on 5 nodes. How long does the suite take, in seconds?', '135', 'Use the formula.',
       ['15 × 45 = 675 s of tests.', 'Divide by 5 nodes.', eq('675 ÷ 5 = 135 s, which is 2 min 15 s')], check=135, unit='s')
K.calc('e', '100 tests of 120 s run on 15 nodes. How many minutes does the suite take?', '13.33', 'Seconds first.',
       ['100 × 120 = 12,000 s.', '12,000 ÷ 15 = 800 s.', eq('800 ÷ 60 ≈ 13.33 min, 13 min 20 s')], check=13.33, unit='min')
K.calc('m', 'A node machine has 8 CPUs. How many Chrome sessions can it run at once by default?', '8', 'One per CPU.',
       ['The node creates one slot per CPU for Chromium browsers.', '8 CPUs.', eq('8 sessions')], check=8)
K.calc('m', 'Each browser session needs about 1 GB of RAM. How many GB does a node with 8 busy Chrome slots need, at least?', '8', 'Per browser.',
       ['About 1 GB per session.', '8 sessions.', eq('8 GB, plus the system itself')], check=8, unit='GB')
K.calc('h', 'A Grid has 2 slots. 3 tests of 3 s start together. When does the last one finish, in seconds?', '6', 'Two rounds.',
       ['Tests 1 and 2 run from 0 to 3 s.', 'Test 3 waits for a slot and runs from 3 to 6 s.', eq('6 s, plus session start times')], check=6, unit='s')
K.calc('x', '600 tests of 40 s must finish in 20 minutes. How many nodes with one slot each are needed, at least?', '20', 'Rearrange the formula.',
       ['Total test time: 600 × 40 = 24,000 s.', '20 minutes is 1,200 s.', eq('24,000 ÷ 1,200 = 20 nodes')], check=20)

# ---------------------------------------------------------------- assignments
K.assign('suitetime', 'e', 'Suite time on a Grid',
         '<p>Write <code>suite_seconds(tests, avg_seconds, nodes)</code> with the formula from the documentation: tests times average time divided by nodes. Return a whole number of seconds, rounded up, because a half finished test still takes its time.</p>',
         '''
import math


def suite_seconds(tests, avg_seconds, nodes):
    # your code here
    pass
''', [('suite_seconds(15, 45, 1)', 675), ('suite_seconds(15, 45, 5)', 135), ('suite_seconds(100, 120, 15)', 800), ('suite_seconds(10, 7, 3)', 24)],
         '''
import math


def suite_seconds(tests, avg_seconds, nodes):
    return math.ceil(tests * avg_seconds / nodes)
''', 'math.ceil rounds up.', '<p>Real suites add session start time and queue waiting, so the formula is a lower bound.</p>')
K.assign('slots', 'm', 'Who gets a slot?',
         '<p>Write <code>start_times(requests, slots, duration)</code>. <code>requests</code> tests ask for a browser at time 0, the Grid has <code>slots</code> slots, and every test takes <code>duration</code> seconds. Return the sorted list of times at which each test gets a browser, ignoring start up time.</p>',
         '''
def start_times(requests, slots, duration):
    # your code here
    pass
''', [('start_times(3, 2, 3)', [0, 0, 3]), ('start_times(4, 2, 5)', [0, 0, 5, 5]), ('start_times(2, 4, 10)', [0, 0])],
         '''
def start_times(requests, slots, duration):
    return sorted((i // slots) * duration for i in range(requests))
''', 'Test number i starts in round i // slots.', '<p>The queue run on this page printed 1, 1 and 4 seconds in Python and JavaScript, and 2, 2 and 5 in Java, because a real session takes time to start. The third test still got its browser one test length after the first two.</p>')

K.must('Why a Grid', 'Parallel runs on many browsers, versions and systems, and shorter suites: tests × average time ÷ nodes.')
K.must('Components', 'Router (4444), New Session Queue, Distributor, Session Map, Node (5555) and Event Bus (4442, 4443).')
K.must('Roles', 'Standalone for one machine, Hub and Node for most Grids, Distributed for very large ones.')
K.must('Remote driver', 'Only the driver creation changes. se:name adds metadata, se:cdp gives DevTools through the Grid, and a local file detector sends upload files to the node.')
K.must('Queue and quit', 'New sessions wait in the queue for a free slot. Always quit, or the slot stays busy until the session timeout.')

T = K.topic(
    slug='grid', topic='grid',
    step=(6, 'Scale out with Grid', 'se-scale', 'Selenium Grid 4: components, roles, remote sessions and parallel runs, then BiDi, CDP and Grid features.', 'Advanced'),
    title='Selenium Grid 4', short='Selenium Grid', badge='6.1', minutes=55, added='2026-10-29',
    lead='Run the same tests on other machines and many at once: the six Grid components, the standalone, hub and node and distributed roles, remote sessions with metadata and file uploads, and the session queue, all from real runs against a Grid.',
    desc='When to use a Grid with the suite time formula, an animation of a request travelling through Router, queue, Distributor, Session Map and node, a real /status reply, components and default ports, roles and their commands, a remote session with se:name, se:cdp and a file detector, and three tests competing for two slots, in Java, Python and JavaScript.',
    summary='Selenium Grid 4 components, roles, remote sessions and parallel runs.',
    keywords=['selenium grid', 'grid 4', 'remote webdriver', 'router', 'distributor', 'node', 'hub', 'standalone', 'parallel', 'se:name', 'file detector'],
    recap='<p>A Grid runs tests on nodes, many at once. The Router takes every request, new sessions wait in the queue until the Distributor finds a free slot, and the Session Map remembers which node runs which session. A test only changes its driver creation. Use se:name for metadata, a file detector for uploads, and always quit to free the slot.</p>')
