# Chapter 1: what JavaScript is, where it runs, the console, the page, strict mode and reading errors.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('🌱', 'Foundations', 'js-foundations', 'From your first program to functions and closures. Developers and testers both start here.')

CODES = {
    'node-version': show('''
node -v          # which Node.js is installed
npm -v           # npm comes with Node.js
node             # opens the REPL, type .exit to leave
node hello.js    # runs a file
''', 'Check your setup in a terminal', lang='bash', note='Terminal commands',
        result='<code>node -v</code> prints a version such as <code>v26.12.0</code>. Every example on this page was run with that version.'),
    'nvm': show('''
# macOS and Linux: install nvm once, then any Node.js version you need
nvm install --lts       # the long term support release, the safe choice for projects
nvm install 26          # the newest release line, used on this page
nvm use 26
node -v

# Windows: use the installer from nodejs.org or "nvm-windows"
''', 'Several Node.js versions side by side', lang='bash', note='Terminal commands'),
    'hello': run('''
console.log("Hello, Brainy Bytes!");
console.log("2 + 3 =", 2 + 3);
console.log(`Today we learn ${"JavaScript"}`);
''', 'Your first program'),
    'comments': run('''
// A single line comment explains the next line
let price = 250; // a comment can also sit at the end of a line

/* A block comment
   can span many lines */
let qty = 3;

console.log(price * qty)   // no semicolon here, JavaScript adds one for us
console.log("done");
''', 'Statements, comments and semicolons'),
    'asi-trap': run('''
function getUser() {
  return
  {
    name: "Asha"
  };
}
console.log(getUser());
''', 'The one place automatic semicolons bite'),
    'console-tour': run('''
console.log("log is for normal messages");
console.info("info looks the same in Node");
console.warn("warn goes to the error stream");
console.error("error also goes to the error stream");

console.log("%s scored %d points", "Ravi", 42);

console.table([
  { test: "login", status: "passed", ms: 812 },
  { test: "checkout", status: "failed", ms: 2310 },
]);

console.group("Suite: cart");
console.log("adds an item");
console.log("removes an item");
console.groupEnd();

console.count("retry");
console.count("retry");
console.assert(1 + 1 === 3, "maths is broken");
''', 'The console toolbox'),
    'timing': run('''
console.time("build list");
const items = [];
for (let i = 0; i < 100000; i++) items.push(i * 2);
console.timeEnd("build list");
console.log("items:", items.length);
''', 'Measuring how long something takes', replace=[(r'build list: [\d.]+ms', 'build list: 2.481ms')]),
    'page-script': dom('''
<!doctype html>
<html>
<head><title>Shop</title></head>
<body>
  <h1 id="title">Welcome</h1>
  <button id="buy">Buy now</button>
  <p id="msg"></p>
</body>
</html>
''', '''
const title = document.querySelector("#title");
console.log("Before:", title.textContent);
title.textContent = "Welcome back, Asha";
console.log("After:", title.textContent);

document.querySelector("#buy").addEventListener("click", () => {
  document.querySelector("#msg").textContent = "Added to cart";
  console.log("Clicked!");
});
document.querySelector("#buy").click();
console.log("Message:", document.querySelector("#msg").textContent);
''', 'JavaScript changes the page'),
    'script-tags': show('''
<!-- Classic script: blocks the HTML parser while it downloads and runs -->
<script src="app.js"></script>

<!-- defer: downloads in parallel, runs in order after the HTML is parsed -->
<script defer src="app.js"></script>

<!-- async: downloads in parallel, runs as soon as it arrives, in any order -->
<script async src="analytics.js"></script>

<!-- module: deferred by default, strict mode, can use import and export -->
<script type="module" src="main.js"></script>
''', 'Four ways to load a script', lang='html', note='HTML'),
    'qa-execute': show('''
// Selenium WebDriver for JavaScript
const title = await driver.executeScript("return document.title");

// Playwright
const count = await page.evaluate(() => document.querySelectorAll(".product").length);

// Cypress
cy.window().then(win => win.localStorage.setItem("token", "abc"));
''', 'Test tools send JavaScript into the page', note='Snippets, full runs come in {{ch:js-ui-automation}}'),
    'strict': run('''
"use strict";
let total = 0;
totl = 10;          // a typo creates a new global in sloppy mode, strict mode stops it
console.log(total);
''', 'Strict mode catches a typo', file='strict.cjs', expect='throw'),
    'sloppy': run('''
let total = 0;
totl = 10;          // sloppy mode silently creates a global variable
console.log(total, totl);
''', 'The same typo without strict mode', file='sloppy.cjs', play=False),
    'type-error': run('''
const user = { name: "Asha" };
console.log(user.name.toUpperCase());
console.log(user.address.city);
''', 'Reading an error message', expect='throw'),
    'try-it': run('''
const cart = [];
try {
  cart.push({ id: 1, price: 99 });
  console.log(cart[0].price.toFixed(2));
  console.log(cart[1].price);
} catch (err) {
  console.log("Caught:", err.name);
  console.log("Message:", err.message);
}
console.log("The program keeps going");
''', 'Catching the error instead of crashing'),
    'report': run('''
const results = [
  { name: "login works", status: "passed", ms: 812 },
  { name: "wrong password shows error", status: "passed", ms: 640 },
  { name: "checkout total", status: "failed", ms: 2310 },
  { name: "coupon applies", status: "skipped", ms: 0 },
  { name: "logout", status: "passed", ms: 301 },
];

const summary = { passed: 0, failed: 0, skipped: 0 };
let totalMs = 0;
for (const r of results) {
  summary[r.status]++;
  totalMs += r.ms;
}

console.table(summary);
console.log(`Total time: ${(totalMs / 1000).toFixed(2)} s`);
const failed = results.filter(r => r.status === "failed").map(r => r.name);
console.log("Failed:", failed);
''', 'Summarise a test run'),
    'report-test': test({
        'package.json': pkg('report', 'module', {'test': 'node --test'}),
        'summary.js': '''
export function summarize(results) {
  const summary = { passed: 0, failed: 0, skipped: 0 };
  for (const r of results) summary[r.status]++;
  return summary;
}
''',
        'summary.test.js': '''
import { test } from "node:test";
import assert from "node:assert/strict";
import { summarize } from "./summary.js";

test("counts each status", () => {
  const got = summarize([{ status: "passed" }, { status: "failed" }, { status: "passed" }]);
  assert.deepEqual(got, { passed: 2, failed: 1, skipped: 0 });
});

test("an empty run has zero of everything", () => {
  assert.deepEqual(summarize([]), { passed: 0, failed: 0, skipped: 0 });
});
''',
    }, 'npm test', 'A first automated check with the built in test runner', show=['summary.js', 'summary.test.js'],
        replace=[(r'duration_ms [\d.]+', 'duration_ms 0.5'), (r'\(\d+\.\d+ms\)', '(0.5ms)')]),
}

PARTS = [
    part('what-is-js', '🌍', 'What JavaScript is and where it runs', '''
<h3>The same recipe in three kitchens</h3>
<p>A woman in Jaisalmer writes down her recipe for flatbread and sends it to three people. Her sister bakes it on a gas stove at home. A cousin bakes it in the big oven of a hotel. A friend abroad has only a small electric plate. The recipe is the same in all three places, word for word. What is different is what stands around it. The hotel has a machine that kneads forty loaves at once. The friend has a window through which the neighbours can watch.</p>
<p>JavaScript is a recipe of this kind. It is a <b>programming language</b>, which means a set of words and rules in which you write down what a computer should do, step by step. The recipe is the file with your code. The kitchen is the program that reads the file and carries it out.</p>
<p>The first kitchen, and the oldest one, is the <b>browser</b>. Chrome, Firefox, Safari and Edge can all read JavaScript without any installation. When you press &ldquo;Add to cart&rdquo; on a shop page and the little number next to the basket jumps from 2 to 3 without the page loading again, a piece of JavaScript has just run on your own device.</p>
<p>The second kitchen is <b>Node.js</b>. It runs JavaScript without any web page, on a laptop, on a server or on the machine that tests the code of a team at night. There are two younger kitchens of the same sort, called <b>Deno</b> and <b>Bun</b>.</p>
<div class="viz" data-viz="flow" data-k="where"></div>
<p>Step through the picture and watch how the arrows leave the one box on the left. The code is the same. What each place adds is written in the boxes. A browser adds the page, clicks and storage. Node.js adds files, network servers and packages. This explains a mistake that nearly every beginner makes once: they copy code that says <code>document.querySelector</code> into a Node.js file and get an error. The recipe is fine. This kitchen simply has no window.</p>
<p class="key">JavaScript is one language that runs in several places. The engine reads the code, and the place around it decides which extra tools the code can use.</p>
<h3>Four words you will read everywhere</h3>
<p>People who talk about JavaScript use four words that sound alike at first. In the picture of the recipe they are easy to keep apart.</p>
<div class="tw"><table class="jt"><tr><th>Name</th><th>What it is</th></tr>
<tr><td>ECMAScript</td><td>The official standard. JavaScript is the language that follows it. A new edition comes out every June: ES2015 (also called ES6), ES2016 and so on up to ES2026.</td></tr>
<tr><td>TC39</td><td>The committee that decides new features. A proposal moves through stages 0 to 4 and joins the standard at stage 4.</td></tr>
<tr><td>Engine</td><td>The program that runs the code: V8 (Chrome, Edge, Node.js, Deno), SpiderMonkey (Firefox) and JavaScriptCore (Safari, Bun).</td></tr>
<tr><td>Runtime</td><td>An engine plus extra tools. A browser adds the page (DOM), fetch and storage. Node.js adds files, network servers and processes.</td></tr>
</table></div>
<p><b>ECMAScript</b> is the cookbook with the official rules. <b>TC39</b> is the group of people who decide what goes into the next edition. The <b>engine</b> is the cook who can read the recipe. The <b>runtime</b> is the whole kitchen: the cook together with all the equipment. If someone tells you that a feature is &ldquo;in ES2022 but not in this runtime&rdquo;, they are saying that the book has the recipe, but this kitchen has not learned it yet.</p>
<h3>Two professions, one language</h3>
<p>On this page you will often see two boxes, one for people who build software and one for people who test it. Both write JavaScript, but they ask different questions of it.</p>
<div class="vs"><div><b>🛠️ Developers use it for</b>web pages, React or Angular apps, servers and APIs with Node.js, mobile apps with React Native and desktop apps with Electron.</div><div><b>🧪 QA engineers use it for</b>UI automation with Playwright, Cypress, WebdriverIO and Selenium WebDriver, API tests, unit tests with Jest or Vitest, and small scripts that create test data or read reports.</div></div>
<p>You do not have to decide today. The first chapters are the same for both, and a developer who can test, or a tester who can read the code, is welcome in any team.</p>
<div class="fun">JavaScript has nothing to do with Java. The name was picked in 1995 for marketing, and the language was written in about ten days by Brendan Eich.</div>
''', qa=['Playwright', 'Cypress', 'Selenium', 'WebdriverIO'], qa_why='Most modern UI and API automation tools are written in JavaScript or TypeScript, and their tests are too.',
        kw=['ECMAScript', 'TC39', 'V8', 'SpiderMonkey', 'JavaScriptCore', 'Node.js', 'Deno', 'Bun', 'runtime', 'engine', 'ES6', 'ES2015']),
    part('setup', '🧰', 'Setting up Node.js and an editor', '''
<h3>Setting the table before you cook</h3>
<p>Nobody begins to cook while the shopping is still in the car. Ten minutes of preparation save an hour of searching later. For JavaScript the preparation consists of two things: the program that runs your files, which is Node.js, and a good place to write them, which is an <b>editor</b>.</p>
<p>An editor is a text program made for code. It paints the words of the language in different colours, it warns you when a bracket is missing, and it shows you a list of possible names while you type. You could write JavaScript in the simplest notepad, just as you could chop onions with a table knife. It works, but nobody does it for long.</p>
<ol class="steps">
<li>Install Node.js from <code>nodejs.org</code>. Pick the <b>LTS</b> (long term support) release for work projects. The <b>Current</b> release has the newest features.</li>
<li>Install <b>Visual Studio Code</b>, the editor most JavaScript teams use. Its built in terminal opens with <span class="kbd">Ctrl</span> + <span class="kbd">`</span>.</li>
<li>Open a terminal and check that both <code>node</code> and <code>npm</code> answer.</li>
</ol>
<p>If you do not want to install anything yet, that is no problem. Every example on this page has a button called &ldquo;Edit and run&rdquo;. It runs the code in your browser. Come back to the installation when you want to keep your own files.</p>
<h3>Asking the terminal whether everything is there</h3>
<p>The <b>terminal</b> is a window in which you type commands instead of clicking. For many people it looks unfriendly at first. Think of it as a conversation in which you say one short sentence and the computer gives one short answer.</p>
[[node-version]]
<p>The first line asks: which Node.js do you have. If a number comes back, the installation has worked. If the terminal answers that the command was not found, the most common reason is harmless: the terminal window was already open during the installation. Close it, open a new one and ask again.</p>
<p>The second line asks the same about <b>npm</b>, the tool that fetches packages written by other people. It came together with Node.js. The third line opens a small room in which you can type one line of JavaScript at a time and see the answer at once. It is called the REPL, which stands for read, evaluate, print, loop. Try <code>2 + 3</code> in it. The fourth line is the one you will need most often: <code>node</code> followed by the name of a file runs that file from top to bottom.</p>
<p class="key">You need Node.js to run JavaScript files and an editor to write them. The commands node and npm followed by -v tell you whether both are installed.</p>
<h3>Why the version matters</h3>
<p>A sewing pattern from 1960 and a sewing machine from this year do not always fit together. It is the same with projects. An old project may need an old Node.js, while the new one next to it needs the latest. A <b>version manager</b> keeps several versions side by side, and you switch with one command.</p>
[[nvm]]
<p>The word <b>LTS</b> in the third line stands for long term support. These versions receive repairs for about two and a half years, so teams use them for work that has to last. Every even release line becomes LTS in its first October.</p>
<div class="tip">A project can pin its Node.js version in a file called <code>.nvmrc</code> or in the <code>engines</code> field of <code>package.json</code>, so every developer and every CI machine uses the same one.</div>
<div class="qa-box">Playwright, Cypress and WebdriverIO all need Node.js. Before you install any of them, check <code>node -v</code> against the version the tool supports. A test that passes on your laptop and fails in CI is often just a different Node.js version.</div>
<p>The last box describes something that costs teams whole afternoons. The test is green on one laptop and red on the shared machine, everybody reads the test ten times, and in the end the two machines had different versions of Node.js. So the first question in such a case is always the cheap one: what does <code>node -v</code> say here, and what does it say there.</p>
''', qa=True, kw=['install Node.js', 'LTS', 'nvm', 'VS Code', 'REPL', 'node -v', 'npm -v', '.nvmrc', 'engines']),
    part('first-program', '👋', 'Your first program', '''
<h3>A note on the kitchen table</h3>
<p>&ldquo;Take the washing out. Water the tomatoes. Then call Grandma.&rdquo; Whoever finds this note does the first thing first, the second thing second and the third thing at the end. Nobody has to explain the order. A program works like this note. It is a list of instructions, called <b>statements</b>, and the computer carries them out from top to bottom.</p>
<p>The first instruction that everybody learns makes the program say something. It is called <code>console.log</code>. The <b>console</b> is the place where a program writes its messages. In the browser it is a tab in the developer tools, in Node.js it is your terminal.</p>
[[hello]]
<p>Look at the three lines and at the three lines of output. In the first line there is one text between quotation marks, and exactly this text appears. A text in quotation marks is called a <b>string</b>.</p>
<p>In the second line there are two things between the brackets, separated by a comma: the text <code>"2 + 3 ="</code> and the sum <code>2 + 3</code>. The part in quotation marks is copied as it is. The part without them is worked out first, so a 5 appears. This is the first important lesson about code: quotation marks mean &ldquo;take this literally&rdquo;, and without them it means &ldquo;work this out&rdquo;. <code>console.log</code> puts a space between the two.</p>
<p>In the third line the text stands between <b>backticks</b>, the small slanted marks. Such a text is called a <b>template literal</b>. It has gaps, like a form letter that says &ldquo;Dear ____, your parcel arrives on ____&rdquo;. Every gap is written as <code>${ }</code>, and whatever stands inside is worked out and put there. You will write this very often, for messages and for names of tests.</p>
<p class="key">A program is a list of statements that run from top to bottom. console.log prints a value, quotation marks mean take this literally, and a gap in backticks is filled with a worked out value.</p>
<h3>Notes in the margin</h3>
<p>In a family cookbook there are pencil notes in the margin: &ldquo;less salt&rdquo; or &ldquo;Aunt Meena doubles the garlic&rdquo;. They are for people. The oven does not read them. In code such notes are called <b>comments</b>.</p>
[[comments]]
<p>Everything after two slashes is ignored until the end of the line. Everything between <code>/*</code> and <code>*/</code> is ignored too, even over many lines. Two boxes with names appear here as well, <code>price</code> and <code>qty</code>. The word <code>let</code> creates such a named value, and the next chapter is about that. The program multiplies 250 by 3 and prints 750.</p>
<p>A good comment says why something is there. &ldquo;Multiply price by quantity&rdquo; is of no use, because the line already says that. &ldquo;The supplier only sends packs of three&rdquo; is of great use, because nobody can see that in the code.</p>
<h3>The full stop that sets itself</h3>
<p>At the end of most lines there is a semicolon. It is the full stop of JavaScript. If you leave it out, the language usually puts it there for you. This is called <b>automatic semicolon insertion</b>, or ASI for short, and in 99 cases out of 100 you will not notice it. The hundredth case looks like this.</p>
[[asi-trap]]
<p>A person reads this function and sees: give back an object with the name Asha. JavaScript reads <code>return</code>, sees the line end, and puts a full stop there. So it reads: give back. Give back what. Nothing. The answer is <code>undefined</code>, which is the JavaScript word for &ldquo;there is no value here&rdquo;.</p>
<p>Imagine a shop assistant who is told &ldquo;Please bring&rdquo;, and who turns round and leaves before the rest of the sentence. He was not disobedient. He heard a full stop where there was none.</p>
<div class="exam">A line break right after <code>return</code> makes JavaScript insert a semicolon there. The function returns <code>undefined</code> and the object below is never reached. Always start the returned value on the same line as <code>return</code>.</div>
<p>The cure is simple: begin the value on the same line as the word <code>return</code>. And most teams let a tool called Prettier set all the semicolons, so that nobody has to think about it.</p>
''', kw=['console.log', 'hello world', 'statement', 'comment', 'semicolon', 'ASI', 'automatic semicolon insertion', 'template literal']),
    part('console', '🖨️', 'The console toolbox', '''
<h3>The notebook on the workbench</h3>
<p>A man in Zamość repairs old radios. Next to the radio there is a notebook. He writes down every value he measures: battery 8.7, first valve warm, second valve cold. When the radio stays silent, he does not guess. He looks at his notes and sees that the second valve was cold. There he begins.</p>
<p>The console is this notebook for programs. You cannot look into a running program, but you can let it write down what it has in its hands at a certain place. For most people this is the first tool for finding mistakes, and it remains the most frequent one for the rest of their career.</p>
[[console-tour]]
<p>Go through the output from the top. The first four lines look the same here, yet there is a difference that you cannot see on paper. <code>log</code> and <code>info</code> go to the normal output. <code>warn</code> and <code>error</code> go to a second channel, the <b>error stream</b>. A post office has two trays in the same way, one for normal letters and one for complaints. If a machine reads only the second tray, it finds the problems without reading everything. In the browser the two kinds also get a yellow and a red background.</p>
<p>Then follows a line with gaps. <code>%s</code> stands for a text and <code>%d</code> for a number, and the values behind the text fill the gaps in order. This is the older way. Today most people use backticks.</p>
<p>After that comes the one that surprises beginners most, <code>console.table</code>. You give it a list of similar things and it draws a table. The login test took 812 milliseconds and passed, the checkout test took 2310 and failed, and you see this at a glance. The same list with <code>console.log</code> would be a heap of brackets.</p>
<p><code>group</code> indents everything until <code>groupEnd</code>, <code>count</code> counts how often it was called with the same word, and <code>assert</code> stays silent as long as the condition is true. Here it says that 1 + 1 is 3, so it speaks up.</p>
<div class="tw"><table class="jt"><tr><th>Method</th><th>Use it for</th></tr>
<tr><td><code>log</code>, <code>info</code></td><td>normal messages, written to standard output</td></tr>
<tr><td><code>warn</code>, <code>error</code></td><td>problems, written to the error stream, shown in yellow and red in the browser</td></tr>
<tr><td><code>table</code></td><td>arrays of objects shown as a table, perfect for test data</td></tr>
<tr><td><code>group</code>, <code>groupEnd</code></td><td>indenting related lines, like a suite and its tests</td></tr>
<tr><td><code>count</code></td><td>how many times a line ran, for example retries</td></tr>
<tr><td><code>assert</code></td><td>prints an error only when the condition is false</td></tr>
<tr><td><code>time</code>, <code>timeEnd</code></td><td>how long a piece of code took</td></tr>
</table></div>
<p class="key">The console is the notebook of your program. log is for normal messages, error is for problems, and table shows a list of objects so that you can read it at a glance.</p>
<h3>Taking the time</h3>
<p>A cook who wants to know why dinner is always late looks at the clock at the beginning and at the end of each step. <code>console.time</code> and <code>console.timeEnd</code> do the same. Both get the same word, so that the console knows which two moments belong together.</p>
[[timing]]
<p>The program fills a list with a hundred thousand numbers. Your own time will be different from the one shown here, and it will be different each time you run it. The computer is doing other things as well. So never compare two single measurements. Measure several times and look at the middle.</p>
<div class="qa-box">When a Playwright or Cypress test fails, add a <code>console.log</code> of the value you expected and the value you got. Playwright shows test output in its report, and in Cypress the browser console shows it. For timings, prefer the runner's own reports over <code>console.time</code>.</div>
''', qa=['Playwright', 'Cypress', 'Jest'], kw=['console.table', 'console.group', 'console.count', 'console.assert', 'console.time', 'console.warn', 'console.error', 'debugging', 'format specifiers']),
    part('browser', '🌐', 'JavaScript in a web page', '''
<h3>The shop window and the person behind it</h3>
<p>A shop window has a sign that says &ldquo;Welcome&rdquo;. A person behind the glass can take the sign away and put up another one, switch on a lamp or wait until somebody knocks. The people on the pavement see only the result.</p>
<p>In the browser the window is the page, and JavaScript is the person behind the glass. The page consists of headings, buttons and paragraphs, and the browser keeps them in memory as a tree: the page contains the body, the body contains a heading and a button, and so on. This tree is called the <b>DOM</b>, the document object model. JavaScript can search it, read it and change it, and the screen follows at once.</p>
<p>To change something you must first find it. For this there is <code>document.querySelector</code>. You hand it a description, called a <b>selector</b>, and get the first matching element. <code>"#title"</code> means: the element whose id is title.</p>
[[page-script]]
<p>The program does four things. It finds the heading and prints its text, &ldquo;Welcome&rdquo;. It changes the text and prints it again, now &ldquo;Welcome back, Asha&rdquo;. Then it finds the button and says: when somebody clicks you, do the following. This is called an <b>event listener</b>, and it is like a doorbell. The bell does nothing until someone presses it. In the last lines the program presses the button itself, and you see &ldquo;Clicked!&rdquo; and then the new message.</p>
<p>Look at the order in the output. The function for the click is written in the middle of the program, but it runs only after <code>click()</code> has been called. This is a new idea compared with the note on the kitchen table. Some lines do not run when the program reaches them. They are kept for later.</p>
<p class="key">In the browser JavaScript finds elements in the page, reads them and changes them. Event listeners wait for a click or a key and run only when it happens.</p>
<h3>When the script arrives</h3>
<p>Two removal men arrive at a new house. The first one runs in with the pictures before the walls are up and does not know where to hang them. The second one waits until the house stands. A script tag has the same problem. If the code runs before the button exists, <code>querySelector</code> finds nothing.</p>
[[script-tags]]
<div class="viz" data-viz="flow" data-k="loading"></div>
<p>Step through both rows of the picture. In the upper row the browser stops reading the page, downloads the script, runs it and only then goes on. The visitor meanwhile looks at an empty screen. In the lower row the download happens at the same time as the reading, and the script runs when the page is complete. For your own code <code>defer</code> or <code>type="module"</code> is nearly always right. <code>async</code> is meant for things that need nobody else, such as a visitor counter.</p>
<h3>Trying things out on a real page</h3>
<p>You can open any page, press F12 and choose the tab called Console. There you type JavaScript, and it works on the page in front of you. Nobody else sees your change, and after reloading it is gone. It is the best place for curiosity. Testers use it every day to check whether a selector finds one button or twelve.</p>
[[qa-execute]]
<p>These are the three most widespread test tools, and each of them has a small door through which you can send your own code into the page.</p>
<div class="qa-box">All three tools let you run your own JavaScript inside the page under test. That is how you read values the UI does not show, set up storage or check something a locator cannot reach. The code you send runs in the browser, so it can use <code>document</code> and <code>window</code>, but it cannot see the variables in your test file.</div>
<p>The last sentence of that box is worth reading twice. Your test runs in one house and the page lives in another. What you send through the door can use everything over there, but it cannot reach back for something lying on your own table. If it needs a value, you have to send it along.</p>
''', qa=['Selenium', 'Playwright', 'Cypress'], qa_why='Locators are CSS or XPath selectors, and executeScript or evaluate send JavaScript into the page.',
        kw=['script tag', 'defer', 'async', 'type module', 'DOM', 'querySelector', 'DevTools', 'console', 'executeScript', 'page.evaluate', 'cy.window']),
    part('how-it-runs', '⚙️', 'How the engine runs your code', '''
<h3>The play and its script</h3>
<p>A theatre group in Hoorn receives a new play. First the director reads the whole script from beginning to end. If a page is missing, there is no rehearsal at all. Then the actors play it slowly, scene by scene, with the script in their hands. After a few evenings they know the scenes that come up most often by heart, and those run very fast.</p>
<p>The engine treats your code in the same three steps.</p>
<div class="viz" data-viz="flow" data-k="engine"></div>
<p>Follow the animation from left to right. The <b>parser</b> reads the whole file and builds a tree of its sentences. Then the <b>interpreter</b> starts at once with a simple version, called bytecode. While the program runs, the engine counts which functions are used very often. Those are translated a second time into fast machine code by the <b>JIT compiler</b>. JIT means just in time. If one of these functions suddenly receives something it has never seen, the engine goes back to the slow version for safety. The dashed arrow in the picture shows that.</p>
<ul>
<li><b>Parse</b>: the engine reads the whole file first. A typo anywhere is a <code>SyntaxError</code> and nothing runs at all.</li>
<li><b>Compile</b>: V8 turns the code into bytecode, then a JIT (just in time) compiler turns busy functions into fast machine code while the program runs.</li>
<li><b>Execute</b>: one line at a time on a <b>single thread</b>. JavaScript does one thing at a time. Waiting for a server or a timer is handed to the runtime, which is how one thread stays responsive. {{Ch:js-async}} explains this event loop.</li>
</ul>
<p>From the first point follows something practical. If there is a missing bracket in line 90, not even line 1 runs. Beginners often wonder why their first message does not appear. The director has sent everybody home because a page was missing.</p>
<p class="key">The engine first reads the whole file, then runs it line by line on one thread, and translates busy functions into faster code while the program is running.</p>
<p>If you want to see each of these steps from close up, with the real bytecode and the real compilers at work, {{ch:js-how-it-runs}} does exactly that. For everything that follows now, the short version is enough.</p>
<h3>A second example: the parcel shop in Tavira</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Joana and her brother Rui run a parcel shop in Tavira. In the evening they write the number of parcels on a list so that the driver knows how many to collect. Joana writes &ldquo;parcels: 14&rdquo; on the sheet. Later two more parcels come in. Rui is in a hurry and writes &ldquo;parsels: 16&rdquo; at the bottom of the same sheet.</p>
<p>The driver comes, looks for the word &ldquo;parcels&rdquo;, finds 14, takes 14 and drives off. Two parcels stay behind. Nobody did anything forbidden. The sheet accepted the misspelt word without a complaint, and that was the problem.</p>
<p>The next day they buy a printed form. It has fixed fields: parcels, letters, returns. Whoever wants to enter something under another name finds no field for it and notices the mistake at once, with the pen still in their hand.</p>
<p>Old JavaScript is the empty sheet. If you misspell the name of a variable while giving it a value, the language quietly creates a new one.</p>
[[sloppy]]
<p>The programmer wanted to change <code>total</code> to 10. In the second line there is a typing error, <code>totl</code>. The result shows a total of 0 and, next to it, a second value that nobody wanted. No message, no warning. In a program with a thousand lines you can search for such a thing for hours.</p>
<p><b>Strict mode</b> is the printed form.</p>
[[strict]]
<p>The only difference is the first line. Now the program stops at the misspelt name and says: <code>totl is not defined</code>. It even names the file, the line and the column. Joana&rsquo;s driver would have rung the doorbell.</p>
<div class="rule">Write new code as modules and you get strict mode for free. Every <code>.mjs</code> example on this page is strict.</div>
<p>You hardly have to do anything for it. Files that end in <code>.mjs</code>, scripts with <code>type="module"</code> and everything written inside a class are strict on their own.</p>
''', kw=['engine', 'parse', 'JIT', 'bytecode', 'single thread', 'strict mode', 'use strict', 'sloppy mode', 'SyntaxError']),
    part('errors', '🚨', 'Reading error messages', '''
<h3>The note on the windscreen</h3>
<p>You come back to your car and there is a note under the wiper: &ldquo;Left rear light is broken, noticed at 6 pm in Station Road.&rdquo; You can be annoyed about the note. But it tells you what is wrong, where, and when somebody noticed it. Without it you would drive on in the dark for weeks.</p>
<p>An error message is such a note. Many beginners see red letters and close the window at once. That is a pity, because they are throwing away the answer. The message has a fixed form, and once you know it, you can read it in five seconds.</p>
[[type-error]]
<p>The first line of the output is <code>ASHA</code>. So the second line of the program worked. Then it stopped. Under the line there is a small arrow which points to the exact place. Then comes the name of the error, <code>TypeError</code>, then the message, and at the end the place: <code>main.mjs:3:26</code> means file main.mjs, line 3, character 26.</p>
<p>Now the message itself. &ldquo;Cannot read properties of undefined (reading &rsquo;city&rsquo;)&rdquo;. Translated into everyday language: somebody asked for the city of an address, but there is no address. The object has a name and nothing else. <code>user.address</code> is therefore <code>undefined</code>, and you cannot ask nothing for its city. If you ask a passer-by &ldquo;What colour is the door of the house that does not exist&rdquo;, they cannot answer either.</p>
<ol class="steps">
<li>Read the <b>name</b>: <code>TypeError</code> means a value was the wrong type for what you did with it. Here <code>user.address</code> is <code>undefined</code>, and you cannot read <code>city</code> from it.</li>
<li>Read the <b>first stack line</b> that points into your own file. <code>main.mjs:3</code> is file, line and column.</li>
<li>Look at that line and ask which value was missing. Then print it.</li>
</ol>
<p class="key">Every error message has a name, a sentence and a place. Read all three, go to the line in your own file and print the value that was missing.</p>
<h3>The four you will meet most often</h3>
<div class="tw"><table class="jt"><tr><th>Error</th><th>Usual cause</th></tr>
<tr><td><code>SyntaxError</code></td><td>The code is not valid JavaScript: a missing bracket or quote. Nothing in the file runs.</td></tr>
<tr><td><code>ReferenceError</code></td><td>A name that does not exist, often a typo, or a variable used before <code>let</code> declared it.</td></tr>
<tr><td><code>TypeError</code></td><td>Reading a property of <code>undefined</code> or <code>null</code>, or calling something that is not a function.</td></tr>
<tr><td><code>RangeError</code></td><td>A number out of range, such as <code>new Array(-1)</code>, or endless recursion.</td></tr>
</table></div>
<p>The first one is about the writing. The other three appear only when the line in question is reached. So a program can run for weeks and still contain a <code>ReferenceError</code>, namely in the corner that no customer has visited yet. That is one of the reasons why people write tests.</p>
<h3>Expecting trouble</h3>
<p>A waiter who trips does not lie on the floor until closing time. He says sorry, brings a new plate, and the evening goes on. A program can do the same if you wrap the risky part in <code>try</code> and write down in <code>catch</code> what should happen in case of trouble.</p>
[[try-it]]
<p>There is one item in the cart, and its price is printed as 99.00. Then the program asks for the second item, which does not exist. Without <code>try</code> it would end here. With it the program jumps into the <code>catch</code> part, writes down name and message, and the last line still appears. How to use this well, and when it is better to let the program stop, is a topic of {{ch:js-control-flow}}.</p>
<div class="qa-box">A failing test prints exactly this kind of stack. "Cannot read properties of undefined" inside a test usually means a locator found nothing or an API response did not have the field you expected. Read the line number, then log the value.</div>
''', qa=['Jest', 'Playwright', 'Cypress'], qa_why='Every failed test hands you an error message and a stack trace to read.',
        kw=['TypeError', 'ReferenceError', 'SyntaxError', 'RangeError', 'stack trace', 'error message', 'Cannot read properties of undefined', 'try catch']),
    part('scenario', '🎬', 'Real world scenario: summarise a test run', '''
<h3>What the lead wants to read at nine o&rsquo;clock</h3>
<p>Now we put everything together. Every night a machine runs the tests of a shop. In the morning there is a list with the results. Nobody wants to read a list with four hundred lines before the first coffee.</p>
<div class="scenario"><b>The situation</b>Your team's nightly run produces a list of results. The lead wants a short summary in the chat every morning: how many passed, how many failed, the total time and the names of the failures.</div>
<p>You know the situation from other places. After a school trip the teacher does not tell the headmaster about each of the 28 children. She says: 27 are back, one is ill, his name is Tim. Count, sum up, name the exceptions. That is what our program does.</p>
[[report]]
<p>Read it in four pieces. First there is the list <code>results</code>. It has five entries, and each has a name, a status and a time in milliseconds. In real life this list would come from a file.</p>
<p>Then comes <code>summary</code> with three counters, all at 0. The <code>for</code> line goes through the list and takes one entry after the other. <code>summary[r.status]++</code> looks complicated and is simple: if the status of this entry is &ldquo;passed&rdquo;, then the counter with the name passed goes up by one. It is a tally sheet with three columns, and the status says in which column to make the mark. In the same round the time is added to <code>totalMs</code>.</p>
<p>The third piece prints. <code>812 + 640 + 2310 + 0 + 301</code> is 4063 milliseconds. Divided by 1000 and rounded to two places that makes 4.06 seconds, exactly as in the output.</p>
<p>The fourth piece finds the names. <code>filter</code> keeps only the failed entries and <code>map</code> takes the name from each. What remains is a short list with one name: checkout total. That is where the lead will look first.</p>
<h3>A wrong belief: programs like this are too small to test</h3>
<p>Many people think that tests are for large systems, and that a little script with twenty lines can be checked by looking at it. But small scripts are the ones that nobody ever looks at again. If the counter for skipped tests were wrong, the message in the chat would be wrong every morning, politely and reliably, for a year.</p>
<p>So here is the same logic with two automatic checks. Node.js already has everything for that, you do not have to install anything.</p>
[[report-test]]
<p>The calculation now lives in its own file, and it has one single task: a list goes in, a summary comes out. The test file gives it a small list whose result you can work out in your head, and compares. The second test asks for the empty list. That is a very typical test, because at the edges, with nothing or with very much, programs like to break. After <code>npm test</code> you see two ticks.</p>
<div class="dev-box">Splitting the logic (<code>summarize</code>) from the printing makes it easy to test. The same idea, pure functions with the input and output kept separate, comes back in every chapter.</div>
<p class="key">A useful first program collects, counts and reports. Keep the calculation separate from the printing, and then a small test can check it in a moment.</p>
<h3>What you should take with you</h3>
<p>JavaScript is one language in several kitchens, and it helps to ask first in which kitchen a piece of code is running. A program is a list of instructions from top to bottom, except for the parts that wait for a click. The console is your notebook, and an error message is a note from somebody who wants to help. If you keep only one habit from this chapter, let it be this one: read the red text slowly, from the first word to the line number, before you change anything.</p>
<p>Something for today: open any web page, press F12, choose Console and type <code>document.title = "Mine"</code>. Look at the tab at the top of the window. Then misspell it on purpose, for example <code>documnt.title</code>, and read the message aloud. You now know its name, its sentence and its place.</p>
''', qa=['node:test'], qa_why='Reading results and reporting them is daily QA work, and node:test is the simplest way to start testing.',
        kw=['test report', 'summary', 'node --test', 'node:test', 'assert', 'deepEqual', 'npm test']),
]

DG = {
    'where': {'t': 'One language, many places to run', 'w': 900, 'h': 300,
              'n': [['code', 20, 120, 160, 60, 'your .js code', {'c': 5, 'sh': 'doc'}],
                    ['br', 270, 20, 180, 70, 'Browser', {'c': 2, 'sub': 'V8, SpiderMonkey, JSC', 'i': 'Adds the DOM, events, fetch, storage and timers.'}],
                    ['nd', 270, 115, 180, 70, 'Node.js', {'c': 1, 'sub': 'V8', 'i': 'Adds files, servers, processes and npm packages.'}],
                    ['dn', 270, 210, 180, 70, 'Deno and Bun', {'c': 3, 'sub': 'V8 and JSC', 'i': 'Newer runtimes with TypeScript and testing built in.'}],
                    ['ui', 560, 20, 300, 70, 'web pages and apps', {'c': 0, 'sub': 'React, Angular, Vue'}],
                    ['qa', 560, 115, 300, 70, 'servers, APIs, CLIs and test tools', {'c': 4, 'sub': 'Express, Playwright, Jest, Cypress'}],
                    ['sc', 560, 210, 300, 70, 'scripts and edge functions', {'c': 0, 'sub': 'build tools, CI tasks'}]],
              'e': [['code', 'br'], ['code', 'nd'], ['code', 'dn'], ['br', 'ui'], ['nd', 'qa'], ['dn', 'sc']]},
    'loading': {'t': 'When each kind of script runs', 'w': 900, 'h': 260,
                'n': [['p1', 20, 30, 230, 44, 'HTML parsing', {'c': 2}], ['n1', 270, 30, 130, 44, 'download', {'c': 0}], ['x1', 410, 30, 110, 44, 'run', {'c': 4}], ['p1b', 530, 30, 300, 44, 'parsing continues', {'c': 2}],
                      ['p2', 20, 110, 560, 44, 'HTML parsing never stops', {'c': 2}], ['n2', 270, 165, 160, 40, 'download in parallel', {'c': 0}], ['x2', 600, 110, 120, 44, 'run (defer)', {'c': 1}]],
                'tx': [[110, 16, 'classic <script>', {'b': 1}], [110, 98, '<script defer> and type="module"', {'b': 1}]],
                'e': [['p1', 'n1', {'t': 'pause'}], ['n1', 'x1'], ['x1', 'p1b'], ['n2', 'x2', {'t': 'after parsing'}]],
                'st': [[['p1', 'n1', 'x1', 'p1>n1', 'n1>x1', 'x1>p1b', 'p1b'], 'A classic script stops the parser, downloads, runs, and only then does the page keep loading. Users see a blank page meanwhile.'],
                       [['p2', 'n2', 'x2', 'n2>x2'], 'defer and module scripts download while the HTML is parsed and run once parsing is done, in the order they appear.']]},
    'engine': {'t': 'From source text to running program', 'w': 900, 'h': 230,
               'n': [['src', 20, 80, 130, 60, 'source code', {'c': 5, 'sh': 'doc'}], ['parse', 190, 80, 130, 60, 'parser', {'c': 2, 'i': 'Reads the whole file. Any syntax error stops everything here.'}],
                     ['ast', 360, 80, 120, 60, 'syntax tree', {'c': 3, 'sh': 'pill'}], ['bc', 520, 20, 160, 60, 'bytecode', {'c': 0, 'sub': 'interpreter runs it', 'i': 'V8 calls this interpreter Ignition. It starts quickly.'}],
                     ['jit', 520, 140, 160, 60, 'optimised machine code', {'c': 1, 'sub': 'JIT compiler', 'i': 'Hot functions are compiled again into fast code. V8 calls this TurboFan.'}],
                     ['out', 740, 80, 140, 60, 'output', {'c': 4, 'sh': 'screen'}]],
               'e': [['src', 'parse'], ['parse', 'ast'], ['ast', 'bc'], ['bc', 'jit', {'t': 'hot code'}], ['jit', 'bc', {'t': 'deoptimise', 'd': 1, 'cv': 30}], ['bc', 'out'], ['jit', 'out']],
               'st': [[['src', 'parse', 'src>parse'], 'The engine reads all the text first.'], [['ast', 'parse>ast'], 'It builds a tree that describes the program.'],
                      [['bc', 'ast>bc'], 'The interpreter turns the tree into bytecode and starts running at once.'], [['jit', 'bc>jit'], 'Functions that run many times are compiled into fast machine code.'],
                      [['jit>bc'], 'If an assumption breaks, for example a number suddenly becomes a string, the fast code is thrown away.'], [['out', 'bc>out', 'jit>out'], 'Either way, the result is the same output. Only the speed changes.']]},
}

INFO = {'title': 'From a text file to a working page', 'panels': [
    panel([['e', '📝'], ['t', 'console.log("Hi")', {'b': 1}]], 'You write text', 'JavaScript starts as plain text in a .js file.', 'Any editor works. VS Code adds colours, hints and a terminal.'),
    panel([['e', '⚙️'], ['t', 'parse, compile, run', {'b': 1}]], 'The engine runs it', 'V8 or another engine reads the text and runs it.', 'A syntax error stops everything before the first line runs.'),
    panel([['e', '🖥️'], ['t', 'Hi', {'b': 1}]], 'Something happens', 'A line is printed, a page changes, or a server answers.', 'Where it runs decides what it can do: pages in a browser, files and servers in Node.js.'),
    panel([['e', '🧪'], ['t', '✓ 5 passed', {'b': 1}]], 'Tests check it', 'Testers use the same language to check that it all works.', 'Playwright, Cypress, Jest and node:test are written in JavaScript too.')],
    'remember': 'Same language in the page, on the server and in the tests.'}

REAL = [
    ['🛒', 'An online shop', 'When you change the quantity in a cart, JavaScript in the page recalculates the total without reloading.'],
    ['🔧', 'A build pipeline', 'Node.js scripts run linters, bundle the code and start the test suite on every pull request.'],
    ['🤖', 'Nightly regression', 'A Playwright suite written in TypeScript logs in, buys a product and checks the receipt in three browsers.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to JavaScript. This chapter shows where it runs, how to set it up, how to print and how to read errors.',
        'JavaScript में आपका स्वागत है। यह अध्याय बताता है कि यह कहाँ चलता है, इसे कैसे set up करें, कैसे print करें और errors कैसे पढ़ें।',
        'JavaScript ಗೆ ಸ್ವಾಗತ. ಇದು ಎಲ್ಲಿ ಓಡುತ್ತದೆ, ಹೇಗೆ set up ಮಾಡುವುದು, ಹೇಗೆ print ಮಾಡುವುದು ಮತ್ತು errors ಹೇಗೆ ಓದುವುದು ಎಂದು ಈ ಅಧ್ಯಾಯ ತೋರಿಸುತ್ತದೆ.',
        'JavaScript କୁ ସ୍ୱାଗତ। ଏହା କେଉଁଠି ଚାଲେ, କିପରି set up କରିବେ, କିପରି print କରିବେ ଏବଂ errors କିପରି ପଢ଼ିବେ, ଏହି ଅଧ୍ୟାୟ ଦେଖାଏ।',
        'مرحبًا بك في JavaScript. يوضح هذا الفصل أين تعمل، وكيف تجهزها، وكيف تطبع النتائج، وكيف تقرأ الأخطاء.',
        'Willkommen bei JavaScript. Dieses Kapitel zeigt, wo es läuft, wie man es einrichtet, wie man ausgibt und wie man Fehler liest.'),
    say('what-is-js', 'What JavaScript is', 'JavaScript is the language of the web. Engines such as V8 run it in browsers, and Node.js runs it on servers and in test tools.',
        'JavaScript web की भाषा है। V8 जैसे engines इसे browser में चलाते हैं, और Node.js इसे servers और test tools में चलाता है।',
        'JavaScript ವೆಬ್‌ನ ಭಾಷೆ. V8 ನಂತಹ engines ಇದನ್ನು browser ನಲ್ಲಿ ಓಡಿಸುತ್ತವೆ, Node.js ಇದನ್ನು servers ಮತ್ತು test tools ನಲ್ಲಿ ಓಡಿಸುತ್ತದೆ.',
        'JavaScript ହେଉଛି web ର ଭାଷା। V8 ପରି engines ଏହାକୁ browser ରେ ଚଲାନ୍ତି, ଏବଂ Node.js ଏହାକୁ servers ଓ test tools ରେ ଚଲାଏ।',
        'JavaScript هي لغة الويب. محركات مثل V8 تشغلها في المتصفح، وNode.js يشغلها على الخوادم وفي أدوات الاختبار.',
        'JavaScript ist die Sprache des Webs. Engines wie V8 führen es im Browser aus, und Node.js führt es auf Servern und in Testwerkzeugen aus.'),
    say('setup', 'Setting up', 'Install Node.js, pick the LTS release for projects, and check it with node minus v. A version manager such as nvm switches versions.',
        'Node.js install करें, projects के लिए LTS release चुनें, और node -v से जाँचें। nvm जैसा version manager versions बदलता है।',
        'Node.js install ಮಾಡಿ, projects ಗಾಗಿ LTS release ಆಯ್ಕೆ ಮಾಡಿ, node -v ಮೂಲಕ ಪರಿಶೀಲಿಸಿ. nvm ನಂತಹ version manager versions ಬದಲಾಯಿಸುತ್ತದೆ.',
        'Node.js install କରନ୍ତୁ, projects ପାଇଁ LTS release ବାଛନ୍ତୁ, ଏବଂ node -v ରେ ଯାଞ୍ଚ କରନ୍ତୁ। nvm ପରି version manager versions ବଦଳାଏ।',
        'ثبّت Node.js، واختر إصدار LTS للمشاريع، وتحقق منه بالأمر node -v. مدير الإصدارات مثل nvm ينقلك بين الإصدارات.',
        'Installiere Node.js, nimm für Projekte die LTS-Version und prüfe sie mit node -v. Ein Versionsmanager wie nvm wechselt zwischen Versionen.'),
    say('first-program', 'First program', 'A program is a list of statements that run from top to bottom. console dot log prints values, and a return value must start on the same line as return.',
        'Program statements की list है जो ऊपर से नीचे चलती है। console.log values print करता है, और return value return वाली line पर ही शुरू होनी चाहिए।',
        'Program ಮೇಲಿನಿಂದ ಕೆಳಗೆ ಓಡುವ statements ಪಟ್ಟಿ. console.log values print ಮಾಡುತ್ತದೆ, return value return ಇರುವ ಸಾಲಿನಲ್ಲೇ ಶುರುವಾಗಬೇಕು.',
        'Program ହେଉଛି ଉପରୁ ତଳକୁ ଚାଲୁଥିବା statements ର ତାଲିକା। console.log values print କରେ, ଏବଂ return value return ଥିବା ଧାଡ଼ିରେ ହିଁ ଆରମ୍ଭ ହେବା ଉଚିତ।',
        'البرنامج قائمة من التعليمات تعمل من الأعلى إلى الأسفل. console.log يطبع القيم، ويجب أن تبدأ القيمة المرجعة على نفس سطر return.',
        'Ein Programm ist eine Liste von Anweisungen, die von oben nach unten laufen. console.log gibt Werte aus, und ein Rückgabewert muss in der Zeile von return beginnen.'),
    say('console', 'The console', 'The console can log, warn, show tables, group lines, count and time code. Test runners print their findings there too.',
        'Console log, warn, tables, groups, count और time कर सकता है। Test runners भी अपने नतीजे वहीं print करते हैं।',
        'Console log, warn, tables, groups, count ಮತ್ತು time ಮಾಡಬಹುದು. Test runners ಕೂಡ ತಮ್ಮ ಫಲಿತಾಂಶಗಳನ್ನು ಅಲ್ಲಿ print ಮಾಡುತ್ತವೆ.',
        'Console log, warn, tables, groups, count ଏବଂ time କରିପାରେ। Test runners ମଧ୍ୟ ସେଠାରେ ଫଳାଫଳ print କରନ୍ତି।',
        'يمكن لـ console أن يسجل ويحذر ويعرض جداول ويجمع الأسطر ويعد ويقيس الوقت. وأدوات الاختبار تطبع نتائجها هناك أيضًا.',
        'Die Konsole kann loggen, warnen, Tabellen zeigen, Zeilen gruppieren, zählen und Zeit messen. Testrunner geben dort auch ihre Ergebnisse aus.'),
    say('browser', 'In the page', 'In a browser, JavaScript reads and changes the page through the DOM. Test tools use the same selectors and can send JavaScript into the page.',
        'Browser में JavaScript DOM के ज़रिए page पढ़ता और बदलता है। Test tools वही selectors इस्तेमाल करते हैं और page में JavaScript भेज सकते हैं।',
        'Browser ನಲ್ಲಿ JavaScript DOM ಮೂಲಕ page ಓದುತ್ತದೆ ಮತ್ತು ಬದಲಾಯಿಸುತ್ತದೆ. Test tools ಅದೇ selectors ಬಳಸುತ್ತವೆ ಮತ್ತು page ಗೆ JavaScript ಕಳುಹಿಸಬಹುದು.',
        'Browser ରେ JavaScript DOM ମାଧ୍ୟମରେ page ପଢ଼େ ଓ ବଦଳାଏ। Test tools ସେହି selectors ବ୍ୟବହାର କରନ୍ତି ଏବଂ page କୁ JavaScript ପଠାଇପାରନ୍ତି।',
        'في المتصفح، تقرأ JavaScript الصفحة وتغيرها عبر DOM. أدوات الاختبار تستخدم نفس المحددات ويمكنها إرسال JavaScript إلى الصفحة.',
        'Im Browser liest und ändert JavaScript die Seite über das DOM. Testwerkzeuge nutzen dieselben Selektoren und können JavaScript in die Seite schicken.'),
    say('how-it-runs', 'How it runs', 'The engine parses the whole file, compiles it and runs it on one thread. Strict mode turns silent mistakes into errors.',
        'Engine पूरी file parse करता है, compile करता है और एक thread पर चलाता है। Strict mode चुपचाप होने वाली गलतियों को errors बना देता है।',
        'Engine ಸಂಪೂರ್ಣ file parse ಮಾಡಿ, compile ಮಾಡಿ ಒಂದೇ thread ನಲ್ಲಿ ಓಡಿಸುತ್ತದೆ. Strict mode ಮೌನ ತಪ್ಪುಗಳನ್ನು errors ಆಗಿ ಮಾಡುತ್ತದೆ.',
        'Engine ପୂରା file parse କରେ, compile କରେ ଏବଂ ଗୋଟିଏ thread ରେ ଚଲାଏ। Strict mode ନୀରବ ଭୁଲକୁ errors କରିଦିଏ।',
        'يحلل المحرك الملف كله ويترجمه ويشغله على خيط واحد. الوضع الصارم يحول الأخطاء الصامتة إلى أخطاء ظاهرة.',
        'Die Engine parst die ganze Datei, kompiliert sie und führt sie auf einem Thread aus. Der Strict Mode macht stille Fehler sichtbar.'),
    say('errors', 'Reading errors', 'Every error has a name, a message and a stack trace. Read the name, find the first line in your own file, then print the value that was missing.',
        'हर error का name, message और stack trace होता है। Name पढ़ें, अपनी file की पहली line ढूँढें, फिर जो value नहीं थी उसे print करें।',
        'ಪ್ರತಿ error ಗೆ name, message ಮತ್ತು stack trace ಇರುತ್ತದೆ. Name ಓದಿ, ನಿಮ್ಮ file ನ ಮೊದಲ ಸಾಲು ಹುಡುಕಿ, ಇಲ್ಲದ value ಯನ್ನು print ಮಾಡಿ.',
        'ପ୍ରତ୍ୟେକ error ର name, message ଓ stack trace ଥାଏ। Name ପଢ଼ନ୍ତୁ, ନିଜ file ର ପ୍ରଥମ ଧାଡ଼ି ଖୋଜନ୍ତୁ, ତାପରେ ନଥିବା value print କରନ୍ତୁ।',
        'لكل خطأ اسم ورسالة وتتبع للمكدس. اقرأ الاسم، وابحث عن أول سطر في ملفك، ثم اطبع القيمة التي كانت مفقودة.',
        'Jeder Fehler hat einen Namen, eine Nachricht und einen Stacktrace. Lies den Namen, finde die erste Zeile in deiner Datei und gib den fehlenden Wert aus.'),
    say('scenario', 'Scenario', 'A short script turns a list of test results into a morning summary, and the built in node test runner checks that the summary is right.',
        'एक छोटा script test results की list को सुबह की summary में बदलता है, और built in node test runner जाँचता है कि summary सही है।',
        'ಒಂದು ಚಿಕ್ಕ script test results ಪಟ್ಟಿಯನ್ನು ಬೆಳಗಿನ summary ಆಗಿ ಮಾಡುತ್ತದೆ, built in node test runner summary ಸರಿಯೇ ಎಂದು ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        'ଏକ ଛୋଟ script test results ତାଲିକାକୁ ସକାଳର summary କରେ, ଏବଂ built in node test runner summary ଠିକ୍ କି ନାହିଁ ଯାଞ୍ଚ କରେ।',
        'سكربت قصير يحول قائمة نتائج الاختبارات إلى ملخص صباحي، ومشغل الاختبارات المدمج في Node يتحقق من صحة الملخص.',
        'Ein kurzes Skript macht aus einer Liste von Testergebnissen eine Morgenübersicht, und der eingebaute Node-Testrunner prüft, ob sie stimmt.'),
    say('practice', 'Hands-on', 'Now write code yourself. Each exercise runs real tests in your browser and tells you which cases pass.',
        'अब खुद code लिखें। हर exercise आपके browser में असली tests चलाती है और बताती है कि कौन से cases pass हुए।',
        'ಈಗ ನೀವೇ code ಬರೆಯಿರಿ. ಪ್ರತಿ exercise ನಿಮ್ಮ browser ನಲ್ಲಿ ನಿಜವಾದ tests ಓಡಿಸಿ ಯಾವ cases pass ಆಗಿವೆ ಎಂದು ಹೇಳುತ್ತದೆ.',
        'ଏବେ ନିଜେ code ଲେଖନ୍ତୁ। ପ୍ରତ୍ୟେକ exercise ଆପଣଙ୍କ browser ରେ ପ୍ରକୃତ tests ଚଲାଏ ଏବଂ କେଉଁ cases pass ହେଲା କହେ।',
        'الآن اكتب الكود بنفسك. كل تمرين يشغل اختبارات حقيقية في متصفحك ويخبرك بالحالات التي نجحت.',
        'Jetzt schreibst du selbst Code. Jede Übung führt echte Tests in deinem Browser aus und zeigt, welche Fälle bestehen.'),
]

QUIZ = [
    quiz('e', 'Which program runs JavaScript outside the browser on servers and CI machines?', ['Node.js', 'Java Virtual Machine', 'Python', 'The DOM'], 0,
         'It is built on the V8 engine.', 'Node.js puts the V8 engine outside the browser and adds files, servers and processes. Deno and Bun do the same job.'),
    quiz('e', 'What does this print?', ['5 1', '"5" "1"', '51', 'An error'], 0, 'console.log separates its values with a space.',
         'console.log prints each value with one space between them, so you see <code>5 1</code>.', code='console.log(2 + 3, 1);'),
    quiz('e', 'Which console method shows an array of objects as rows and columns?', ['console.table', 'console.group', 'console.dir', 'console.count'], 0,
         'Think of a spreadsheet.', '<code>console.table</code> draws a table with one row per item and one column per property.'),
    quiz('m', 'What does this function return?', ['{ name: "Asha" }', 'undefined', 'null', 'A SyntaxError'], 1,
         'Look at what follows return on the same line.', 'Automatic semicolon insertion puts a semicolon right after <code>return</code>, so the function returns <code>undefined</code>.',
         code='function f() {\n  return\n  { name: "Asha" };\n}\nconsole.log(f());'),
    quiz('m', 'Which script tag downloads in parallel and runs after the HTML is parsed, in document order?', ['&lt;script defer&gt;', '&lt;script async&gt;', 'A classic &lt;script&gt;', '&lt;script nomodule&gt;'], 0,
         'async runs in whatever order the files arrive.', '<code>defer</code> keeps the order and waits for parsing. Module scripts behave the same way by default.'),
    quiz('m', 'A test fails with "TypeError: Cannot read properties of undefined (reading \'total\')". What is the most likely cause?', ['The object you read total from is undefined', 'total is spelled wrong in the HTML', 'The test runner is broken', 'The number is too large'], 0,
         'Read the error name and the word after "of".', 'The value before <code>.total</code> was <code>undefined</code>, for example an API response without the field you expected.'),
    quiz('h', 'In which kind of file is strict mode switched on without writing "use strict"?', ['An ES module such as a .mjs file', 'Any .js file', 'Only files in node_modules', 'Only files run by npm'], 0,
         'Modules were added in ES2015 with stricter rules.', 'ES modules and class bodies are always strict. Classic scripts and CommonJS files need the directive.'),
    quiz('h', 'A file has a missing closing bracket on line 40. What happens to the console.log on line 1?', ['It never runs', 'It runs, then the error appears', 'It runs twice', 'It depends on the browser'], 0,
         'When is the whole file read?', 'The engine parses the entire file before running anything. A <code>SyntaxError</code> stops the file before line 1 runs.'),
    quiz('h', 'Inside page.evaluate in Playwright, which of these can the code use?', ['document and window of the page', 'Variables declared in the test file around it', 'The Node.js fs module', 'The test runner\'s expect function'], 0,
         'The function is sent to the browser and run there.', 'The callback is serialised and run inside the page, so it sees the page\'s globals. Values from the test must be passed as an argument.'),
    quiz('x', 'Which engine runs JavaScript in Node.js, Chrome and Deno?', ['V8', 'SpiderMonkey', 'JavaScriptCore', 'Chakra'], 0,
         'Google started it in 2008.', 'V8 powers Chrome, Edge, Node.js and Deno. Firefox uses SpiderMonkey and Safari and Bun use JavaScriptCore.'),
    quiz('x', 'A proposal is at TC39 stage 3. What does that usually mean?', ['The design is done and engines are implementing it', 'It is already in every browser', 'It was rejected', 'Only Node.js supports it'], 0,
         'Stage 4 means it is in the standard.', 'Stage 3 means the design is final and implementations are under way. Stage 4 needs two shipping implementations and joins the next edition.'),
    quiz('x', 'Why do teams pin the Node.js version in .nvmrc or engines?', ['So every laptop and CI machine runs the same version', 'To make npm install faster', 'Because Node.js only allows one version per computer', 'To turn on strict mode'], 0,
         'Think about "passes locally, fails in CI".', 'Different Node.js versions can behave differently or lack features. Pinning removes one source of tests that pass on one machine and fail on another.'),
]

CALC = [
    calc('e', 'How many lines does this program print?', '3', 'Count the console.log calls that run.', ['Each <code>console.log</code> call prints one line.', 'There are three calls, so three lines.'],
         code='console.log("a");\nconsole.log("b", "c");\nconsole.log(`d ${1 + 1}`);'),
    calc('e', 'What is the last line printed?', 'retry: 3', 'console.count prints the label and how many times it has been called.', ['Calls one, two and three print <code>retry: 1</code>, <code>retry: 2</code> and <code>retry: 3</code>.'],
         code='for (let i = 0; i < 3; i++) {\n  console.count("retry");\n}', alt=['3']),
    calc('m', 'ES2015 is the 6th edition of ECMAScript (ES6). Which edition number is ES2026?', '17', 'One edition per year.', ['<span class="eq">2026 - 2015 = 11</span>', '<span class="eq">6 + 11 = 17</span>']),
    calc('m', 'What does this print?', 'Total: 6 items', 'Work out the template literal.', ['<code>a.length</code> is 3 and <code>a.length * 2</code> is 6.', 'The text becomes <code>Total: 6 items</code>.'],
         code='const a = [1, 2, 3];\nconsole.log(`Total: ${a.length * 2} items`);'),
    calc('h', 'A test suite has 40 tests that take 1.5 s each. They run one after another. How many seconds does the run take?', '60', 'Multiply.', ['<span class="eq">40 × 1.5 = 60</span>'], alt=['60 s', '60s']),
    calc('h', 'The same 40 tests are split over 4 parallel workers evenly. How many seconds now?', '15', 'Each worker gets a quarter of the tests.', ['<span class="eq">40 ÷ 4 = 10 tests per worker</span>', '<span class="eq">10 × 1.5 = 15 s</span>'], alt=['15 s', '15s']),
    calc('x', 'A suite replaces 25 fixed waits of 2000 ms with auto-waits that take 300 ms on average. How many seconds does one run save?', '42.5', 'Work out the saving per wait first.',
         ['<span class="eq">2000 - 300 = 1700 ms saved per wait</span>', '<span class="eq">25 × 1700 = 42500 ms</span>', '<span class="eq">42500 ms = 42.5 s</span>'], alt=['42.5 s']),
    calc('x', 'What does this print?', '3', 'Only one line prints. Which value does it print?', ['<code>console.assert</code> prints only when its condition is false. <code>2 > 1</code> is true, so nothing prints.', 'The last line prints <code>x.length</code>, which is 3.'],
         code='const x = ["a", "b", "c"];\nconsole.assert(2 > 1, "never shown");\nconsole.log(x.length);'),
]

EX = [
    ex('greet', 'e', 'Say hello', '<p>Write <code>greet(name)</code> that returns the text <code>Hello, NAME!</code> using a template literal.</p>',
       'function greet(name) {\n  // return the greeting\n}\n',
       [('greet("Asha")', 'Hello, Asha!'), ('greet("QA team")', 'Hello, QA team!'), ('greet("")', 'Hello, !')],
       'function greet(name) {\n  return `Hello, ${name}!`;\n}', hint='Backticks and <code>${name}</code>.',
       why='A template literal places the value of <code>name</code> straight into the text.'),
    ex('seconds', 'm', 'Milliseconds to seconds', '<p>Test runners report time in milliseconds. Write <code>toSeconds(ms)</code> that returns a string with two decimals and an <code>s</code>, such as <code>"2.31 s"</code>.</p>',
       'function toSeconds(ms) {\n  \n}\n',
       [('toSeconds(2310)', '2.31 s'), ('toSeconds(0)', '0.00 s'), ('toSeconds(1005)', '1.00 s'), ('toSeconds(61500)', '61.50 s')],
       'function toSeconds(ms) {\n  return `${(ms / 1000).toFixed(2)} s`;\n}', hint='<code>toFixed(2)</code> gives exactly two decimals.',
       why='Divide by 1000 to get seconds, then <code>toFixed(2)</code> rounds and pads to two decimals.'),
    ex('summary', 'h', 'Count the results', '<p>Write <code>summarize(results)</code>. Each result has a <code>status</code> of <code>"passed"</code>, <code>"failed"</code> or <code>"skipped"</code>. Return an object with all three counts, even when a count is zero.</p>',
       'function summarize(results) {\n  \n}\n',
       [('summarize([{status:"passed"},{status:"failed"},{status:"passed"}])', {'passed': 2, 'failed': 1, 'skipped': 0}),
        ('summarize([])', {'passed': 0, 'failed': 0, 'skipped': 0}), ('summarize([{status:"skipped"}])', {'passed': 0, 'failed': 0, 'skipped': 1})],
       'function summarize(results) {\n  const out = { passed: 0, failed: 0, skipped: 0 };\n  for (const r of results) out[r.status]++;\n  return out;\n}',
       hint='Start with an object that already has all three keys set to 0.', why='Starting with every key at zero means an empty run still reports all three counts.'),
    ex('stack-line', 'x', 'Find the line in a stack trace', '<p>Write <code>firstLine(stack, file)</code>. It gets the text of a stack trace and a file name, and returns the line number (a number) of the first frame in that file, or <code>null</code> when the file is not in the trace.</p><p>A frame looks like <code>    at login (tests/login.spec.js:12:5)</code>.</p>',
       'function firstLine(stack, file) {\n  \n}\n',
       [('firstLine("Error: x\\n    at a (node:internal/x:1:1)\\n    at login (tests/login.spec.js:12:5)\\n    at run (tests/login.spec.js:40:3)", "login.spec.js")', 12),
        ('firstLine("TypeError: y\\n    at file:///app/cart.js:7:19", "cart.js")', 7), ('firstLine("Error\\n    at x (a.js:1:1)", "b.js")', None)],
       'function firstLine(stack, file) {\n  for (const line of stack.split("\\n")) {\n    const at = line.indexOf(file + ":");\n    if (at !== -1) {\n      return Number(line.slice(at + file.length + 1).split(":")[0]);\n    }\n  }\n  return null;\n}',
       hint='Split the text on <code>"\\n"</code>, find the line that contains <code>file + ":"</code>, then take the number after it.',
       why='Each stack frame ends with file, line and column separated by colons. The first match is the frame closest to where the error was thrown.'),
]

T = {
    'slug': 'js-getting-started', 'title': 'Getting Started with JavaScript', 'short': 'Getting started', 'emoji': '🚀', 'module': MODULE, 'minutes': 14,
    'lead': 'What JavaScript is, where it runs, how to set up Node.js, how to print with the console, how a page loads scripts and how to read the errors you will meet every day.',
    'desc': 'What JavaScript is, engines and runtimes, installing Node.js, the console, scripts in a page, strict mode and reading error messages.',
    'summary': 'What JavaScript is and where it runs, ECMAScript and TC39, engines and runtimes, installing Node.js and VS Code, your first program, the console toolbox, script loading with defer and async, strict mode and how to read errors and stack traces.',
    'keywords': ['JavaScript', 'introduction', 'ECMAScript', 'Node.js', 'console', 'DevTools', 'strict mode', 'error messages', 'stack trace', 'script tag', 'first program'],
    'qa_intro': 'Parts marked 🧪 QA essential are what you need before writing Playwright, Cypress, WebdriverIO or Selenium tests in JavaScript. Press "Show the QA path only" to hide the rest.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
