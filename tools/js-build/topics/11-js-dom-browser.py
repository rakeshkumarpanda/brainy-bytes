# Chapter 11: the DOM, selectors and XPath, changing the page, events, forms, shadow DOM, iframes, observers, storage and cookies.
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg

MODULE = ('⏳', 'Async and the platform', 'js-platform', 'Promises and the event loop, the browser DOM, and HTTP from both sides: everything a UI or API test waits for.')

SHOP = '''
<!doctype html>
<html>
<body>
  <header><nav aria-label="Main"><a href="/">Home</a> <a href="/deals" class="hot">Deals</a></nav></header>
  <main id="products">
    <article class="card" data-test="product" data-sku="PEN-01">
      <h2>Gel pen</h2><span class="price">₹20</span>
      <button type="button" class="add">Add to cart</button>
    </article>
    <article class="card sold-out" data-test="product" data-sku="BOOK-07">
      <h2>Notebook</h2><span class="price">₹250</span>
      <button type="button" class="add" disabled>Sold out</button>
    </article>
    <article class="card" data-test="product" data-sku="MUG-03">
      <h2>Coffee mug</h2><span class="price">₹199</span>
      <button type="button" class="add">Add to cart</button>
    </article>
  </main>
  <p id="cart-count">0</p>
</body>
</html>
'''

FORM = '''
<!doctype html>
<html>
<body>
  <form id="signup" novalidate>
    <label for="email">Email</label>
    <input id="email" name="email" type="email" required>
    <label for="age">Age</label>
    <input id="age" name="age" type="number" min="18" max="120">
    <label><input type="checkbox" name="terms" id="terms" required> I accept the terms</label>
    <select id="plan" name="plan">
      <option value="free">Free</option>
      <option value="pro" selected>Pro</option>
    </select>
    <button>Create account</button>
  </form>
</body>
</html>
'''

CODES = {
    'raf': show('''
// 1. Animate with requestAnimationFrame: the browser calls you right before it paints
const box = document.querySelector(".progress");
let width = 0;
function frame() {
  width += 2;
  box.style.width = width + "%";
  if (width < 100) requestAnimationFrame(frame);   // once per screen refresh, paused in hidden tabs
}
requestAnimationFrame(frame);

// 2. Layout thrashing: reading a size right after a write forces a layout every time
for (const row of rows) {
  row.style.height = "40px";        // write
  total += row.offsetHeight;        // read, so the browser must lay out the page now
}
// Better: read everything first, then write everything
const heights = rows.map(r => r.offsetHeight);
rows.forEach(r => (r.style.height = "40px"));

// 3. IntersectionObserver: load images or more results only when they scroll into view
const io = new IntersectionObserver(entries => {
  for (const e of entries) if (e.isIntersecting) { e.target.src = e.target.dataset.src; io.unobserve(e.target); }
});
document.querySelectorAll("img[data-src]").forEach(img => io.observe(img));

// 4. A long task blocks all of this. Give the browser a turn in long loops.
let done = 0;
for (const item of hugeList) {
  process(item);
  if (++done % 50 === 0) await scheduler.yield();   // Chrome and Edge, or await new Promise(r => setTimeout(r))
}
''', 'Working with the rendering loop', note='Browser code, shown here'),
    'tree': dom(SHOP, '''
console.log(document.title === "", document.body.children.length);

const main = document.getElementById("products");
const firstCard = main.querySelector(".card");               // the first match
const allCards = main.querySelectorAll(".card");              // a static NodeList
console.log(firstCard.querySelector("h2").textContent, allCards.length);

// Walk around the tree
const price = firstCard.querySelector(".price");
console.log(price.parentElement.dataset.sku);                 // up
console.log(price.previousElementSibling.textContent);        // sideways
console.log(price.closest("main").id);                        // nearest ancestor that matches
console.log([...allCards].map(c => c.dataset.sku));
''', 'Finding elements and walking the tree'),
    'selectors': dom(SHOP, '''
const q = s => document.querySelectorAll(s).length;

console.log("by tag:            ", q("article"));
console.log("by class:          ", q(".card"));
console.log("two classes:       ", q(".card.sold-out"));
console.log("attribute:         ", q('[data-test="product"]'));
console.log("attribute prefix:  ", q('[data-sku^="PEN"]'));
console.log("child of:          ", q("main > article"));
console.log("not:               ", q(".card:not(.sold-out)"));
console.log("nth:               ", document.querySelector(".card:nth-of-type(3) h2").textContent);
console.log("has (parent by child):", q("article:has(button:disabled)"));
console.log("enabled buttons:   ", q("button.add:enabled"));
''', 'CSS selectors for finding elements'),
    'xpath': dom(SHOP, '''
function xpath(expr, context = document) {
  const r = document.evaluate(expr, context, null, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
  return Array.from({ length: r.snapshotLength }, (_, i) => r.snapshotItem(i));
}

// Find by visible text, which CSS cannot do
console.log(xpath("//h2[text()='Coffee mug']").length);
// Go up to the card that contains that heading, then down to its button
console.log(xpath("//h2[text()='Coffee mug']/ancestor::article//button")[0].textContent);
// Contains, and an index
console.log(xpath("//button[contains(., 'Sold')]").map(b => b.disabled));
console.log(xpath("(//span[@class='price'])[last()]")[0].textContent);
''', 'XPath, used by Selenium and others'),
    'change': dom(SHOP, '''
const card = document.querySelector('[data-sku="PEN-01"]');

card.querySelector("h2").textContent = "Gel pen (blue)";   // safe: plain text only
card.classList.add("in-cart");
card.classList.toggle("highlight");
card.setAttribute("aria-label", "Gel pen, in cart");
card.dataset.qty = "2";                                    // becomes data-qty="2"
console.log(card.className, card.getAttribute("data-qty"));

const badge = document.createElement("span");
badge.className = "badge";
badge.textContent = "New";
card.prepend(badge);
console.log(card.firstElementChild.outerHTML);

const userInput = '<img src=x onerror="alert(1)">';
const safe = document.createElement("p");
safe.textContent = userInput;                              // shown as text, never run
console.log(safe.innerHTML);

document.querySelector(".sold-out").remove();
console.log(document.querySelectorAll(".card").length);
''', 'Changing text, classes, attributes and elements'),
    'events': dom(SHOP, '''
const count = document.querySelector("#cart-count");

// One listener on the parent handles every button, even ones added later
document.querySelector("#products").addEventListener("click", event => {
  const button = event.target.closest("button.add");
  if (!button || button.disabled) return;
  const sku = button.closest("[data-sku]").dataset.sku;
  count.textContent = Number(count.textContent) + 1;
  console.log(`added ${sku}, target was <${event.target.tagName.toLowerCase()}>, listener on #${event.currentTarget.id}`);
});

document.querySelector('[data-sku="PEN-01"] button').click();
document.querySelector('[data-sku="MUG-03"] button').click();
document.querySelector('[data-sku="BOOK-07"] button').click();   // disabled: click() does nothing
console.log("cart count:", count.textContent);

// A link whose default action is stopped
const deals = document.querySelector("a.hot");
deals.addEventListener("click", e => { e.preventDefault(); console.log("navigation prevented"); });
deals.click();

// Custom events let parts of a page talk to each other
document.addEventListener("cart:changed", e => console.log("custom event:", e.detail));
document.dispatchEvent(new CustomEvent("cart:changed", { detail: { items: 2 } }));
console.log("isTrusted for script events:", new MouseEvent("click").isTrusted);
''', 'Listening for events and event delegation'),
    'forms': dom(FORM, '''
const form = document.querySelector("#signup");
const email = form.elements.email;

email.value = "not-an-email";
form.elements.age.value = "15";
console.log("valid form:", form.checkValidity());
for (const field of form.elements) {
  if (!field.name || field.validity.valid) continue;
  const problem = ["valueMissing", "typeMismatch", "rangeUnderflow", "rangeOverflow"].find(k => field.validity[k]);
  console.log(`  ${field.name}: ${problem}`);
}

email.value = "asha@shop.example";
form.elements.age.value = "29";
form.elements.terms.checked = true;
form.elements.plan.value = "free";
console.log("valid form:", form.checkValidity());

form.addEventListener("submit", e => {
  e.preventDefault();
  console.log("submitted:", Object.fromEntries(new FormData(form)));
});
form.requestSubmit();
''', 'Form values and built in validation'),
    'shadow': dom('''
<!doctype html>
<html><body>
  <user-card name="Asha"></user-card>
  <iframe id="pay"></iframe>
</body></html>
''', '''
class UserCard extends HTMLElement {
  connectedCallback() {
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<p class="name">${this.getAttribute("name")}</p><button>Follow</button>`;
  }
}
customElements.define("user-card", UserCard);

console.log("normal query finds:", document.querySelector("user-card .name"));
const host = document.querySelector("user-card");
console.log("through shadowRoot:", host.shadowRoot.querySelector(".name").textContent);

// An iframe has its own document. You must step into it first.
const frame = document.querySelector("#pay");
frame.contentDocument.body.innerHTML = "<button id='pay-now'>Pay ₹499</button>";   // the provider's page
console.log("button in main page:", document.querySelector("#pay-now"));
console.log("button in iframe:", frame.contentDocument.querySelector("#pay-now").textContent);
''', 'Shadow DOM and iframes', play=False),
    'observer': dom('''
<!doctype html>
<html><body><div id="results"></div></body></html>
''', '''
// Resolve when an element matching the selector exists, or reject after a timeout
function waitForElement(selector, timeout = 1000) {
  return new Promise((resolve, reject) => {
    const found = document.querySelector(selector);
    if (found) return resolve(found);
    const observer = new MutationObserver(() => {
      const el = document.querySelector(selector);
      if (el) { observer.disconnect(); clearTimeout(timer); resolve(el); }
    });
    observer.observe(document.body, { childList: true, subtree: true });
    const timer = setTimeout(() => { observer.disconnect(); reject(new Error(`${selector} not found in ${timeout} ms`)); }, timeout);
  });
}

// The "app" renders results after a fake network delay
setTimeout(() => {
  document.querySelector("#results").innerHTML = '<ul class="list"><li>Gel pen</li><li>Fountain pen</li></ul>';
}, 200);

const list = await waitForElement(".list");
console.log("appeared with", list.children.length, "items");
await waitForElement(".no-such-thing", 300).catch(e => console.log(e.message));
''', 'Waiting for an element with MutationObserver'),
    'storage': dom('<!doctype html><html><body></body></html>', '''
localStorage.setItem("theme", "dark");
localStorage.setItem("cart", JSON.stringify([{ sku: "PEN-01", qty: 2 }]));   // only strings are stored
console.log(localStorage.getItem("theme"), localStorage.length);
console.log(JSON.parse(localStorage.getItem("cart"))[0].qty);
console.log(localStorage.getItem("missing"));

sessionStorage.setItem("step", "3");          // cleared when the tab closes
console.log(sessionStorage.getItem("step"));

localStorage.removeItem("theme");
localStorage.clear();
console.log(localStorage.length);
''', 'localStorage and sessionStorage'),
    'cookies': dom('<!doctype html><html><body></body></html>', '''
document.cookie = "consent=yes; path=/; max-age=31536000; SameSite=Lax";
document.cookie = "lang=hi; path=/";
document.cookie = `recent=${encodeURIComponent("pen, mug")}; path=/`;
console.log(document.cookie);

const cookies = Object.fromEntries(document.cookie.split("; ").map(c => {
  const i = c.indexOf("=");
  return [c.slice(0, i), decodeURIComponent(c.slice(i + 1))];
}));
console.log(cookies.recent);

document.cookie = "lang=; path=/; max-age=0";    // delete by expiring it
console.log(document.cookie.includes("lang"));
''', 'Reading and writing cookies', play=False),
    'pw-state': show('''
// Log in once, save cookies and localStorage, reuse them in every test
// auth.setup.js
import { test as setup } from "@playwright/test";
setup("log in", async ({ page }) => {
  await page.goto("/login");
  await page.getByLabel("Email").fill(process.env.TEST_USER);
  await page.getByLabel("Password").fill(process.env.TEST_PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.context().storageState({ path: ".auth/user.json" });
});

// in a test: read and change browser state directly
await page.evaluate(() => localStorage.setItem("onboarding-done", "true"));
const cookies = await page.context().cookies();
await page.context().addCookies([{ name: "consent", value: "yes", url: "https://shop.example" }]);
''', 'Browser state in Playwright', note='Runs for real in {{ch:js-ui-automation}}', result='Tests start already logged in, which saves the login steps in every test and keeps them independent.'),
    'scenario': dom('''
<!doctype html>
<html><body>
<table id="orders">
  <thead><tr><th>Order</th><th>Item</th><th>Qty</th><th>Price</th><th>Line total</th></tr></thead>
  <tbody>
    <tr><td>#1042</td><td>Gel pen</td><td>3</td><td>₹20.00</td><td>₹60.00</td></tr>
    <tr><td>#1043</td><td>Coffee mug</td><td>2</td><td>₹199.00</td><td>₹398.00</td></tr>
    <tr><td>#1044</td><td>Notebook</td><td>1</td><td>₹250.00</td><td>₹250.00</td></tr>
    <tr><td>#1045</td><td>Desk lamp</td><td>2</td><td>₹1,299.00</td><td>₹2,589.00</td></tr>
  </tbody>
  <tfoot><tr><td colspan="4">Total</td><td>₹3,297.00</td></tr></tfoot>
</table>
</body></html>
''', '''
const money = text => Number(text.replace(/[^\\d.]/g, ""));
const headers = [...document.querySelectorAll("#orders thead th")].map(th => th.textContent);
const rows = [...document.querySelectorAll("#orders tbody tr")].map(tr =>
  Object.fromEntries([...tr.cells].map((td, i) => [headers[i], td.textContent])));

const problems = [];
for (const r of rows) {
  const expected = Number(r.Qty) * money(r.Price);
  if (expected !== money(r["Line total"])) {
    problems.push(`${r.Order}: ${r.Qty} x ${r.Price} should be ${expected}, page shows ${r["Line total"]}`);
  }
}
const sum = rows.reduce((s, r) => s + money(r["Line total"]), 0);
const shownTotal = money(document.querySelector("#orders tfoot td:last-child").textContent);
if (sum !== shownTotal) problems.push(`total: rows add up to ${sum}, footer shows ${shownTotal}`);

console.log(rows.length, "rows checked");
console.log(problems.length ? problems : "all good");
''', 'Check every row of an order table'),
}

PARTS = [
    part('dom', '🌳', 'The DOM tree', '''
<h3>The family tree on the wall</h3>
<p>In a hallway in Levoča hangs a family tree. At the top is one couple, below them their children, below those the grandchildren. If you want to know who the mother of little Adam is, you go one line up. If you want to know his sisters, you go sideways. And if you are looking for everybody called Eva, you go through the whole thing from the top.</p>
<p>When a browser loads a page, it draws such a tree. At the top is the document, below it the body, below that a header and a main part, below that the products, and in each one a heading, a price and a button. This tree is called the <b>DOM</b>, the document object model. Every box in it is an <b>element</b>, an object with properties and methods.</p>
<p>What you see on the screen is only a painting of this tree. JavaScript never touches the painting. It changes the tree, and the browser paints anew.</p>
[[tree]]
<p>The page contains three products. <code>querySelector(".card")</code> finds the first, <code>querySelectorAll</code> finds all three. Then the program goes for a walk, starting from the price of the pen. <code>parentElement</code> goes up and finds the card with its number PEN-01. <code>previousElementSibling</code> goes sideways and finds the heading. <code>closest("main")</code> climbs until it meets something that matches.</p>
<div class="tw"><table class="jt"><tr><th>Method</th><th>Returns</th></tr>
<tr><td><code>getElementById("x")</code></td><td>one element or <code>null</code></td></tr>
<tr><td><code>querySelector(css)</code></td><td>the first match or <code>null</code></td></tr>
<tr><td><code>querySelectorAll(css)</code></td><td>a NodeList of every match, possibly empty</td></tr>
<tr><td><code>el.closest(css)</code></td><td>the element itself or its nearest ancestor that matches</td></tr>
<tr><td><code>parentElement</code>, <code>children</code>, <code>nextElementSibling</code></td><td>neighbours in the tree</td></tr>
</table></div>
<p class="key">The browser keeps the page as a tree of objects. JavaScript searches this tree, walks through it and changes it, and the screen follows.</p>
<p>The word <code>null</code> in the table deserves attention. If nothing is found, there is no error at first. The error comes with the next step, when you want to read the text of something that does not exist. &ldquo;Cannot read properties of null&rdquo; on a web page therefore nearly always means: my search has found nothing.</p>
''', qa=True, qa_why='Every locator in Selenium, Playwright and Cypress finds nodes in this tree.',
        kw=['DOM', 'document', 'element', 'node', 'tree', 'getElementById', 'querySelector', 'querySelectorAll', 'closest', 'NodeList', 'parentElement']),
    part('selectors', '🎯', 'Selectors and locators', '''
<h3>Describing a house to the postman</h3>
<p>&ldquo;The third house on the left.&rdquo; That works until somebody builds a new one in front. &ldquo;The house with the green door.&rdquo; Better, until it is painted. &ldquo;The house where the Novák family lives.&rdquo; That remains right even if the whole street is rebuilt.</p>
<p>To find an element you need a description too, a <b>selector</b>. The same language is used for the design of pages: a word for the kind of element, a dot for the class, a hash for the id, square brackets for attributes.</p>
[[selectors]]
<p>Go down the list. <code>article</code> finds all three products by their kind, <code>.card</code> by their class. <code>.card.sold-out</code> requires both classes at the same time, so only one is left. <code>[data-sku^="PEN"]</code> asks for an attribute that begins with PEN. <code>:not(...)</code> excludes something. And <code>article:has(button:disabled)</code> turns the question around: give me the card that contains a switched off button. For a long time that was not possible in CSS.</p>
[[xpath]]
<p><b>XPath</b> is an older language for the same purpose. It can do two things that are otherwise difficult: search by visible text and go upwards. The second example reads: find the heading &ldquo;Coffee mug&rdquo;, go up to the article, then down to the button. You will meet it mainly in older Selenium projects.</p>
<h3>Which description lasts</h3>
<div class="tw"><table class="jt"><tr><th>Locator</th><th>Example</th><th>Stability</th></tr>
<tr><td>Role and name (what a user sees)</td><td><code>getByRole("button", { name: "Add to cart" })</code></td><td>best: survives layout and styling changes</td></tr>
<tr><td>Label or text</td><td><code>getByLabel("Email")</code>, <code>getByText("Deals")</code></td><td>good, changes with the wording</td></tr>
<tr><td>Test id</td><td><code>[data-test="product"]</code>, <code>getByTestId</code></td><td>good, made for tests</td></tr>
<tr><td>Short CSS</td><td><code>.card .price</code></td><td>fair, breaks when classes change</td></tr>
<tr><td>Long CSS or XPath by position</td><td><code>/html/body/main/article[3]/button</code></td><td>poor, breaks with any layout change</td></tr>
</table></div>
<p>The table is sorted like the three descriptions of the house. At the top stands what a person would say: &ldquo;the button with the words Add to cart&rdquo;. At the bottom stands &ldquo;the third house on the left&rdquo;. The lower you go, the more often your test breaks without the shop being broken.</p>
<p class="key">A selector describes an element by kind, class, attribute or place. Choose what a user would recognise, because names last longer than positions.</p>
<p>A good test for a locator is the question: what would have to happen for this to be wrong. If the answer is &ldquo;somebody inserts a banner&rdquo;, it is too weak. If the answer is &ldquo;the button has a different meaning now&rdquo;, it is right, because then the test should fail.</p>
''', qa=['Playwright', 'Selenium', 'Cypress', 'WebdriverIO'], qa_why='Choosing stable locators decides how often your UI tests break.',
        kw=['CSS selector', 'locator', 'XPath', 'attribute selector', ':has', ':not', 'nth-of-type', 'data-test', 'data-testid', 'getByRole', 'getByText', 'stable locators', 'ancestor']),
    part('change', '✏️', 'Changing the page', '''
<h3>Rewriting the notice board</h3>
<p>On the notice board of a sports club you can cross out the time and write a new one. You can put a red pin next to it. You can hang up a new sheet or take an old one down. These four actions exist in the DOM too.</p>
[[change]]
<p>The text of the pen is changed with <code>textContent</code>. With <code>classList</code> classes are added or switched, which mostly means a different appearance. <code>dataset.qty</code> writes an attribute that begins with <code>data-</code>. Then a new element is created. It exists at first only in memory, like a sheet in your hand. Only <code>prepend</code> pins it to the board. At the end a card is removed, and two remain.</p>
<p>The middle part is the most important one in this chapter. Somebody has typed something into a form that looks like HTML. If you set it as <code>textContent</code>, it is treated as text. The output shows <code>&amp;lt;img</code>, so the pointed bracket has been made harmless. If you wrote the same thing into <code>innerHTML</code>, the browser would build a real element from it, and foreign code could run on your page. This is called <b>cross site scripting</b>, XSS for short.</p>
<p>Think of the notice board. Whoever hangs up a sheet with &ldquo;please open the safe&rdquo; on it has only hung up a sheet. It becomes dangerous only if the caretaker obeys everything that hangs there.</p>
<div class="tw"><table class="jt"><tr><th>Property</th><th>Reads or writes</th></tr>
<tr><td><code>textContent</code></td><td>all text, including hidden elements, fast</td></tr>
<tr><td><code>innerText</code></td><td>only the text a user can see, with layout applied (what Selenium's <code>getText()</code> returns)</td></tr>
<tr><td><code>innerHTML</code></td><td>the HTML inside the element</td></tr>
<tr><td><code>value</code></td><td>what is typed in an input, select or textarea</td></tr>
</table></div>
<p class="key">Change text with textContent, looks with classList and structure with append and remove. Never put text from users into innerHTML.</p>
<p>The first two rows of the table are easily confused. <code>textContent</code> reads everything that stands in the tree, even hidden things. <code>innerText</code> reads only what a person can see. If a test finds a text that is not on the screen, this is often the reason.</p>
<div class="qa-box">Testers deliberately type <code>&lt;script&gt;</code> and <code>&lt;img onerror&gt;</code> payloads into forms to check that the page shows them as text. If an alert pops up, you found an XSS bug.</div>
''', kw=['textContent', 'innerText', 'innerHTML', 'classList', 'setAttribute', 'dataset', 'createElement', 'append', 'remove', 'XSS', 'cross site scripting']),
    part('events', '🖱️', 'Events', '''
<h3>Knocking on the door of a flat</h3>
<p>Somebody rings the bell of flat 7. The sound travels: first the front door opens, then the stairwell, then the flat. When the person inside says something, it goes the opposite way: out of the flat, through the stairwell, down to the street. Whoever sits in the stairwell hears everything, no matter which flat was meant.</p>
<p>A click is an <b>event</b>. It travels from the very top of the tree down to the element that was clicked. This is the <b>capture</b> phase. Then it climbs up again, and this is the <b>bubble</b> phase. Whoever listens on the way hears it.</p>
<div class="viz" data-viz="bubble"></div>
<p>Press Play, or click the button inside the boxes. Then switch on <code>stopPropagation</code> and watch how the journey ends at the card. The document no longer learns anything of the click. This is rarely a good idea, because others may be waiting for it.</p>
[[events]]
<p>The program uses the stairwell. Instead of hanging a listener on every button, it hangs one single one on the list of products. When a click arrives, it asks: did you come from a button with the class add. <code>event.target</code> is the place where the click happened, <code>event.currentTarget</code> is where the listener is sitting. This is called <b>event delegation</b>. It has a wonderful side effect. If more products are loaded later, their buttons work at once, because the listener in the stairwell was there before.</p>
<p>The sold out notebook has a switched off button, and nothing happens. The link is stopped with <code>preventDefault</code>, so the browser does not leave the page. At the end the program sends an event it has invented itself.</p>
<p class="key">An event travels down to the clicked element and back up again. One listener on a parent can therefore serve all its children, even later ones.</p>
<div class="warn">Events created by scripts have <code>isTrusted</code> set to false, and <code>element.click()</code> skips the checks a real user goes through: it works on hidden or covered buttons. That is why Playwright and Selenium move a real mouse and check that the element is visible and not covered before clicking, and why <code>{ force: true }</code> clicks can hide real bugs.</div>
<p>The last line of the output, <code>false</code>, is about this. The browser knows whether a finger clicked or a line of code. For a test this makes a big difference. A real person cannot press a button that is covered by an advertisement.</p>
''', qa=['Playwright', 'Selenium', 'Cypress'], qa_why='Understanding bubbling and trusted events explains "element click intercepted" errors and why forced clicks hide bugs.',
        kw=['event', 'addEventListener', 'click', 'capture', 'bubble', 'event delegation', 'target', 'currentTarget', 'preventDefault', 'stopPropagation', 'CustomEvent', 'dispatchEvent', 'isTrusted', 'force click']),
    part('forms', '📝', 'Forms and validation', '''
<h3>At the registration desk</h3>
<p>At a registration desk somebody looks over the sheet before accepting it. &ldquo;Your date of birth is missing here. And this is no email address.&rdquo; That saves both sides a journey. The clerk in the back office will look at it again anyway, but the simplest mistakes never get that far.</p>
<p>The browser brings such a person along. You say in the HTML what is required: <code>required</code>, <code>type="email"</code>, <code>min="18"</code>. JavaScript can ask at any time whether everything is right.</p>
[[forms]]
<p>In the first round there are three mistakes, and each has a name. <code>typeMismatch</code>: this does not look like an address. <code>rangeUnderflow</code>: 15 is less than 18. <code>valueMissing</code>: the tick is missing. With these names you can write your own friendly sentences instead of the standard ones.</p>
<p>In the second round everything is right. <code>FormData</code> collects all fields that have a <code>name</code>. Look closely at the result. The age is <code>'29'</code>, a text. The ticked box delivers <code>'on'</code>. What comes from a form always has to be converted before you calculate with it.</p>
<p class="key">HTML attributes give simple checks for free, JavaScript reads the result by name, and FormData collects all values as text.</p>
<div class="qa-box">Form testing checklist: required fields, wrong formats, boundary values (17, 18, 120, 121 for an age between 18 and 120), very long text, leading and trailing spaces, pasted text, the Enter key, double submit, and the error message text. Always check the server rejects bad data too, because client side checks are easy to skip.</div>
<p>The last sentence in the box is the most important. The check in the browser is a courtesy to honest visitors. Somebody with bad intentions leaves it out and sends whatever they like straight to the server. So the server must check everything again. The person at the front desk is friendly. The one in the back has to be strict.</p>
''', qa=True, qa_why='Forms are the most tested part of any web app, and their validation rules are the source of many test cases.',
        kw=['form', 'input', 'value', 'checked', 'select', 'validation', 'checkValidity', 'validity', 'required', 'FormData', 'submit', 'requestSubmit', 'boundary values']),
    part('advanced', '🧱', 'Shadow DOM, iframes and observers', '''
<h3>A room within the room</h3>
<p>In a department store there is a small shop of a watchmaker. It has its own door, its own till and its own order. If you ask the staff of the department store for the red screwdriver, they do not find it. It is in there, and they do not look in there. You have to go through the door first.</p>
<p>On web pages there are two such rooms. The <b>shadow root</b> belongs to a <b>web component</b>, that is, an element somebody has built themselves. The <b>iframe</b> is a complete page within a page, often from a different company, for example for payment.</p>
[[shadow]]
<p>The normal search finds <code>null</code> both times, although the name and the button are clearly visible. Only through <code>host.shadowRoot</code> and through <code>frame.contentDocument</code> do you get inside. If a test cannot find something that you can see with your own eyes, ask first: is there a room around it.</p>
<div class="tw"><table class="jt"><tr><th>Tool</th><th>Shadow DOM</th><th>Iframes</th></tr>
<tr><td>Playwright</td><td>pierced automatically by most locators</td><td><code>page.frameLocator("#pay").getByRole(...)</code></td></tr>
<tr><td>Selenium</td><td><code>element.getShadowRoot()</code></td><td><code>driver.switchTo().frame(...)</code>, then back with <code>defaultContent()</code></td></tr>
<tr><td>Cypress</td><td><code>.shadow()</code> or <code>includeShadowDom</code></td><td>needs a helper or plugin, same origin only</td></tr>
</table></div>
<h3>Sitting by the door instead of running back and forth</h3>
<p>A child waits for the postman. It can run to the letterbox every minute. Or it sits down on the stairs and hears the flap.</p>
[[observer]]
<p>A <b>MutationObserver</b> sits on the stairs. The browser calls it whenever something in the tree changes. <code>waitForElement</code> looks once at the beginning, in case the element is already there. If not, the observer takes over. As soon as the list appears, it stops watching and delivers the result. If nothing comes within the limit, there is an error with a clear sentence.</p>
<p>Notice the <code>disconnect()</code>. Whoever forgets it leaves a child sitting on the stairs forever.</p>
<p class="key">Shadow roots and iframes are separate rooms that a normal search does not enter. A MutationObserver reports changes in the tree, so you do not have to look again and again.</p>
''', qa=['Playwright', 'Selenium', 'Cypress'], qa_why='Elements inside shadow roots and iframes are the most common reason a correct looking locator finds nothing.',
        kw=['shadow DOM', 'shadowRoot', 'web components', 'custom elements', 'iframe', 'contentDocument', 'frameLocator', 'switchTo frame', 'MutationObserver', 'wait for element']),
    part('rendering', '🎨', 'How the browser draws the page', '''
<h3>The stage set between two scenes</h3>
<p>In the theatre nobody paints the scenery while the actor is speaking. The curtain falls, the stagehands change everything that is on their list, and the curtain rises. The audience never sees half a wall.</p>
<p>The browser works in the same way. You change the tree in ten places, and nothing happens on the screen yet. When your code is finished, the browser goes through its stations and shows the new picture. On most screens it does this 60 times a second.</p>
<div class="viz" data-viz="flow" data-k="render"></div>
<ol class="steps">
<li><b>Parse</b> the HTML into the DOM and the CSS into the CSSOM.</li>
<li><b>Style</b>: work out which CSS rules apply to every element.</li>
<li><b>Layout</b> (also called reflow): work out the size and position of every box.</li>
<li><b>Paint</b>: fill in the pixels for text, colours, borders and images, in layers.</li>
<li><b>Composite</b>: put the layers together on the screen, often on the GPU.</li>
</ol>
<p>Follow the stations. From HTML and CSS come two trees. In <b>style</b> it is worked out which rule applies to whom. In <b>layout</b> every box gets its place and its size. In <b>paint</b> the colours are filled in. In <b>composite</b> the layers are put on top of each other.</p>
<p>Not every change needs all the stations. If you widen a wall, all the furniture has to be moved. If you paint it blue, the furniture can stay where it is. If you only slide a finished cardboard cloud from left to right, nobody needs a brush. That is why animations with <code>transform</code> and <code>opacity</code> are so smooth, and animations with <code>width</code> are not.</p>
[[raf]]
<p>There are four habits in this example. The first: for movements use <code>requestAnimationFrame</code>, then you are called exactly before each picture. The second: do not take turns writing and reading. If you ask for a height immediately after a change, the browser has to work out everything at once in order to answer. With a hundred rows it does so a hundred times. Read everything first, then write everything.</p>
<p>The third: load pictures only when they come into view. The fourth: give the browser a turn in long loops, otherwise the curtain stays down.</p>
<div class="tw"><table class="jt"><tr><th>Tool</th><th>When your code runs</th><th>Typical use</th></tr>
<tr><td><code>requestAnimationFrame</code></td><td>just before the next paint</td><td>smooth animations, measuring after a change</td></tr>
<tr><td><code>IntersectionObserver</code></td><td>when an element enters or leaves the visible area</td><td>lazy images, infinite scroll, "seen" analytics</td></tr>
<tr><td><code>ResizeObserver</code></td><td>when an element changes size</td><td>charts that redraw to fit</td></tr>
<tr><td><code>MutationObserver</code></td><td>after DOM changes, as a microtask</td><td>waiting for elements, as shown above</td></tr>
<tr><td><code>requestIdleCallback</code></td><td>when the browser has nothing else to do</td><td>sending analytics, warming caches</td></tr></table></div>
<p class="key">The browser collects changes and then runs style, layout, paint and composite. Moving with transform is cheap, changing sizes is expensive.</p>
<div class="qa-box">Many "element not clickable" and "element is not stable" errors come from this pipeline: the element exists in the DOM but is still moving, hidden behind another layer or not laid out yet. Playwright waits for an element to be visible, stable and able to receive events before clicking. Visual regression tests compare the result of paint and composite, so they need fonts loaded and animations turned off.</div>
''', qa=['Playwright', 'Cypress', 'Selenium'], qa_why='Clicks fail on elements that are still moving or covered, and visual tests compare painted pixels.',
        kw=['rendering pipeline', 'critical rendering path', 'DOM', 'CSSOM', 'style', 'layout', 'reflow', 'paint', 'composite', 'requestAnimationFrame', 'layout thrashing', 'IntersectionObserver', 'ResizeObserver', 'requestIdleCallback', 'scheduler.yield', 'element is not stable', 'visual regression']),
    part('storage', '🍪', 'Storage and cookies', '''
<h3>The drawer, the slip and the wristband</h3>
<p>A hotel remembers things in three ways. In the room there is a drawer in which your things lie until you clear it out. At the reception there is a slip that is thrown away when you check out. And on your arm you wear a band that you show every time you go to the pool or the restaurant.</p>
<p>The browser has the same three. <code>localStorage</code> is the drawer. <code>sessionStorage</code> is the slip that disappears with the tab. <b>Cookies</b> are the wristband. They are sent along to the server with every request, without your doing anything.</p>
[[storage]]
<p>All of these stores accept only text. That is why the cart is packed with <code>JSON.stringify</code> and unpacked with <code>JSON.parse</code>. If you ask for something that is not there, you get <code>null</code>.</p>
[[cookies]]
<p>A cookie is a small line with a name, a value and a few conditions: for which pages it applies, how long, and whether it may be sent along to other sites. Reading them is awkward. You get everything in one long text and have to take it apart yourself. Deleting works by setting the lifetime to 0.</p>
<div class="warn">Cookies marked <code>HttpOnly</code> cannot be read from JavaScript at all, which protects session tokens from XSS. Test tools read them through the browser instead, for example <code>context.cookies()</code> in Playwright.</div>
<p>For this reason a login never belongs in <code>localStorage</code>. The drawer can be opened by any code running on the page, including foreign code. The wristband with <code>HttpOnly</code> can be seen only by the hotel.</p>
[[pw-state]]
<p class="key">localStorage stays, sessionStorage ends with the tab, and cookies travel to the server with every request. Logins belong in HttpOnly cookies.</p>
''', qa=['Playwright', 'Cypress', 'Selenium'], qa_why='Seeding storage and cookies skips slow login screens and sets up feature flags and consent banners.',
        kw=['localStorage', 'sessionStorage', 'cookie', 'document.cookie', 'HttpOnly', 'SameSite', 'storageState', 'session', 'login state']),
    part('scenario', '🎬', 'Real world scenario: check an order table', '''
<h3>Checking the bill at the restaurant</h3>
<p>Four people, one long bill. One of you looks at the bottom: 86.40, that sounds about right. Another one goes through it line by line: &ldquo;Two coffees at 3.20 are 6.40. It says 4.60 here.&rdquo; The sum at the bottom had been correct, namely the correct sum of wrong lines.</p>
<div class="scenario"><b>The situation</b>A customer says the order history shows wrong amounts. You must check every row: quantity times price must equal the line total, and the lines must add up to the footer total.</div>
[[scenario]]
<p>First the headings of the table are read. Then each row becomes an object with these headings as keys: <code>r.Qty</code>, <code>r.Price</code>. This looks like a detour. But if a column for the discount is added tomorrow, the check still works. With &ldquo;the third cell&rdquo; it would now be calculating with the wrong number.</p>
<p>After that quantity times price is worked out for each row. In row #1045 it should be 2598, and on the page stands 2,589. Two digits were swapped. The check of the total finds nothing, because the footer correctly adds up what stands there. This is the bill in the restaurant.</p>
<h3>A second example: the seating chart in Sighișoara</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Ioana runs a small puppet theatre in Sighișoara with 48 seats. On her page visitors click on a seat, and it turns red. Her nephew Radu has built it, with a listener on each seat. In December Ioana adds a second evening. The seats are loaded when somebody chooses the date, and now none of them reacts to a click.</p>
<p>Radu looks at the page and sees 48 beautiful seats. In the tree they are there too. Then it dawns on him: he hung up the listeners when the page was opened. The new seats came later, and nobody told them anything. He removes the 48 listeners and puts a single one on the hall. Now it no longer matters when a seat arrives.</p>
<p>A week later a visitor enters a rather strange name in the booking form, with pointed brackets in it. On the list at the entrance a large picture appears where the name should be. Nothing bad has happened, somebody wanted to make a joke. Radu turns pale all the same, because it could have been something else. He searches for <code>innerHTML</code> in his code and finds it in three places. In all three he only wanted to show text. He writes <code>textContent</code> instead and tries it again with the joker&rsquo;s name. This time it stands there letter by letter, brackets and all.</p>
<h3>A wrong belief: what I see is what is there</h3>
<p>On a page there are things you see and cannot find, namely in a shadow root or an iframe. There are things you find and cannot see, because they are hidden. And there are things that are there and visible, and still cannot be clicked, because something transparent is lying on top. Whoever builds or tests pages looks at both, the picture and the tree. Press F12 and go to the Elements tab. There stands the truth.</p>
<p class="key">Turn table rows into objects by their headings and check every line as well as the total, because a correct sum can be made of wrong lines.</p>
<h3>What you should take with you</h3>
<p>The page is a tree, and the screen is only its picture. You search by what a person would recognise. You change text as text. You listen on a parent, because clicks climb upwards. You check forms at the front for politeness and at the back for safety. And you leave the painting to the browser, which does it in its own rhythm, provided you leave it enough air.</p>
<p>Something for today: open any shop, press F12 and type <code>document.querySelectorAll("button").length</code> in the console. Then try to find a selector that hits exactly one of these buttons, without using its position. Reload the page and check whether your selector still works.</p>
''', qa=True, kw=['table', 'rows', 'cells', 'scrape', 'data validation', 'totals', 'price parsing', 'UI data check']),
]

INFO = {'title': 'The page is a tree you can query', 'panels': [
    panel([['e', '🌳'], ['t', 'document → body → main → article', {'b': 1, 'size': 11}]], 'The DOM', 'HTML becomes a tree of objects.', 'Scripts and test tools both work on this tree.'),
    panel([['e', '🎯'], ['t', 'getByRole("button")', {'b': 1}]], 'Locators', 'Find elements the way a user would.', 'Roles and test ids survive redesigns. Long paths do not.'),
    panel([['e', '🖱️'], ['t', 'capture ↓ target ↑ bubble', {'b': 1}]], 'Events', 'Clicks travel down and back up.', 'One listener on a parent can handle all its children.'),
    panel([['e', '🍪'], ['t', 'cookies, localStorage', {'b': 1}]], 'State', 'The browser remembers things for each site.', 'Tests seed it to skip logins and banners.')],
    'remember': 'Find with stable locators, act like a user, and check what the user would see.'}

REAL = [
    ['🛒', 'Add to cart', 'A product grid with 200 items uses one delegated click listener instead of 200, and its buttons carry data-test attributes for the test suite.'],
    ['💳', 'A payment iframe', 'The card form comes from the payment provider inside an iframe, so the checkout test switches into the frame to fill it.'],
    ['🧾', 'Report checks', 'A nightly script opens the admin dashboard and checks that every table row adds up, catching a rounding bug before customers do.'],
]

DG = {
    'render': {'t': 'From HTML text to pixels on the screen', 'w': 960, 'h': 250,
               'n': [['html', 20, 30, 120, 50, 'HTML', {'c': 5, 'sh': 'doc'}], ['css', 20, 150, 120, 50, 'CSS', {'c': 5, 'sh': 'doc'}],
                     ['dom', 180, 30, 120, 50, 'DOM tree', {'c': 2, 'i': 'The page as a tree of element objects. JavaScript reads and changes this.'}],
                     ['cssom', 180, 150, 120, 50, 'CSSOM', {'c': 2, 'i': 'All the CSS rules as objects.'}],
                     ['style', 340, 90, 120, 50, 'Style', {'c': 3, 'i': 'Matches the rules to every element and computes its final styles.'}],
                     ['layout', 500, 90, 120, 50, 'Layout', {'c': 0, 'sub': 'size and position', 'i': 'Works out where every box goes. Changing width, height or fonts restarts from here.'}],
                     ['paint', 660, 90, 120, 50, 'Paint', {'c': 4, 'sub': 'pixels in layers', 'i': 'Draws text, colours, borders and images. Changing a colour restarts from here.'}],
                     ['comp', 820, 90, 120, 50, 'Composite', {'c': 1, 'sub': 'GPU', 'i': 'Puts the layers together. transform and opacity changes can skip straight to this step.'}],
                     ['js', 500, 195, 280, 44, 'your JavaScript changes the DOM or styles', {'c': 6, 'sh': 'pill'}]],
               'e': [['html', 'dom'], ['css', 'cssom'], ['dom', 'style'], ['cssom', 'style'], ['style', 'layout'], ['layout', 'paint'], ['paint', 'comp'],
                     ['js', 'layout', {'t': 'width', 'd': 1}], ['js', 'paint', {'t': 'color', 'd': 1}], ['js', 'comp', {'t': 'transform', 'd': 1}]],
               'st': [[['html', 'css', 'dom', 'cssom', 'html>dom', 'css>cssom'], 'The browser parses HTML into the DOM and CSS into the CSSOM.'],
                      [['style', 'dom>style', 'cssom>style'], 'Style matches every rule to every element.'],
                      [['layout', 'style>layout'], 'Layout works out the size and position of each box.'],
                      [['paint', 'layout>paint'], 'Paint fills in the pixels, in layers.'],
                      [['comp', 'paint>comp'], 'Composite puts the layers on the screen. One full pass fits in about 16 ms on a 60 Hz screen.'],
                      [['js', 'js>layout', 'js>paint', 'js>comp'], 'A change from JavaScript restarts the pipeline. Size changes need layout again, colour changes only paint, transform and opacity only composite.']]},
}

SAY = [
    say('top', 'Welcome', 'This chapter covers the DOM, selectors and XPath, changing the page, events, forms, shadow DOM, iframes, storage and cookies.',
        'यह अध्याय DOM, selectors और XPath, page बदलना, events, forms, shadow DOM, iframes, storage और cookies सिखाता है।',
        'ಈ ಅಧ್ಯಾಯ DOM, selectors ಮತ್ತು XPath, page ಬದಲಾವಣೆ, events, forms, shadow DOM, iframes, storage ಮತ್ತು cookies ಕಲಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ DOM, selectors ଓ XPath, page ବଦଳାଇବା, events, forms, shadow DOM, iframes, storage ଓ cookies ଶିଖାଏ।',
        'يتناول هذا الفصل DOM والمحددات وXPath وتغيير الصفحة والأحداث والنماذج وShadow DOM والإطارات والتخزين وملفات تعريف الارتباط.',
        'Dieses Kapitel behandelt das DOM, Selektoren und XPath, Seitenänderungen, Events, Formulare, Shadow DOM, iframes, Speicher und Cookies.'),
    say('dom', 'The DOM', 'The browser turns HTML into a tree of objects. querySelector, closest and the parent and child properties move around it.',
        'Browser HTML को objects के tree में बदलता है। querySelector, closest और parent, child properties उसमें घूमते हैं।',
        'Browser HTML ಅನ್ನು objects tree ಆಗಿ ಮಾಡುತ್ತದೆ. querySelector, closest ಮತ್ತು parent, child properties ಅದರಲ್ಲಿ ಚಲಿಸುತ್ತವೆ.',
        'Browser HTML କୁ objects ର tree କରେ। querySelector, closest ଓ parent, child properties ସେଥିରେ ଘୁରନ୍ତି।',
        'يحول المتصفح HTML إلى شجرة كائنات. تتنقل فيها querySelector وclosest وخصائص الأب والأبناء.',
        'Der Browser macht aus HTML einen Objektbaum. querySelector, closest und Eltern- und Kind-Eigenschaften bewegen sich darin.'),
    say('selectors', 'Selectors', 'CSS selectors and XPath find elements. Prefer roles, labels and test ids, because long paths break with every layout change.',
        'CSS selectors और XPath elements ढूंढते हैं। Roles, labels और test ids चुनें, क्योंकि लंबे paths हर layout बदलाव पर टूटते हैं।',
        'CSS selectors ಮತ್ತು XPath elements ಹುಡುಕುತ್ತವೆ. Roles, labels ಮತ್ತು test ids ಆಯ್ಕೆ ಮಾಡಿ, ಉದ್ದ paths layout ಬದಲಾದಾಗ ಮುರಿಯುತ್ತವೆ.',
        'CSS selectors ଓ XPath elements ଖୋଜନ୍ତି। Roles, labels ଓ test ids ବାଛନ୍ତୁ, ଲମ୍ବା paths layout ବଦଳିଲେ ଭାଙ୍ଗେ।',
        'تجد محددات CSS وXPath العناصر. فضّل الأدوار والتسميات ومعرفات الاختبار، لأن المسارات الطويلة تنكسر مع كل تغيير في التخطيط.',
        'CSS-Selektoren und XPath finden Elemente. Bevorzuge Rollen, Labels und Test-IDs, lange Pfade brechen bei jeder Layoutänderung.'),
    say('change', 'Changing the page', 'textContent writes safe plain text. innerHTML parses HTML, so user input there can cause cross site scripting.',
        'textContent सुरक्षित plain text लिखता है। innerHTML HTML parse करता है, इसलिए वहां user input से XSS हो सकता है।',
        'textContent ಸುರಕ್ಷಿತ plain text ಬರೆಯುತ್ತದೆ. innerHTML HTML parse ಮಾಡುತ್ತದೆ, ಅಲ್ಲಿ user input XSS ಉಂಟುಮಾಡಬಹುದು.',
        'textContent ସୁରକ୍ଷିତ plain text ଲେଖେ। innerHTML HTML parse କରେ, ତେଣୁ ସେଠାରେ user input XSS ଘଟାଇପାରେ।',
        'تكتب textContent نصًا آمنًا. أما innerHTML فتحلل HTML، لذا قد يسبب إدخال المستخدم فيها ثغرة XSS.',
        'textContent schreibt sicheren Text. innerHTML parst HTML, Nutzereingaben dort können Cross-Site-Scripting auslösen.'),
    say('events', 'Events', 'Events travel down to the target and bubble back up. One listener on a parent can handle all children. Script clicks skip real user checks.',
        'Events target तक नीचे जाते हैं और फिर ऊपर bubble होते हैं। Parent पर एक listener सभी children संभाल सकता है।',
        'Events target ವರೆಗೆ ಕೆಳಗೆ ಹೋಗಿ ಮತ್ತೆ ಮೇಲೆ bubble ಆಗುತ್ತವೆ. Parent ಮೇಲಿನ ಒಂದು listener ಎಲ್ಲ children ನೋಡಿಕೊಳ್ಳಬಹುದು.',
        'Events target ପର୍ଯ୍ୟନ୍ତ ତଳକୁ ଯାଇ ପୁଣି ଉପରକୁ bubble ହୁଅନ୍ତି। Parent ରେ ଗୋଟିଏ listener ସବୁ children ସମ୍ଭାଳିପାରେ।',
        'تنتقل الأحداث نزولًا إلى الهدف ثم تصعد. يمكن لمستمع واحد على الأب معالجة كل الأبناء. نقرات السكربت تتجاوز فحوص المستخدم الحقيقي.',
        'Events laufen zum Ziel hinab und steigen wieder auf. Ein Listener am Elternelement kann alle Kinder bedienen.'),
    say('forms', 'Forms', 'Fields hold their value, HTML attributes give free validation, and FormData collects every field. Test boundaries and the server too.',
        'Fields अपनी value रखते हैं, HTML attributes मुफ्त validation देते हैं, और FormData सब fields इकट्ठा करता है।',
        'Fields ತಮ್ಮ value ಇಡುತ್ತವೆ, HTML attributes ಉಚಿತ validation ಕೊಡುತ್ತವೆ, FormData ಎಲ್ಲ fields ಸಂಗ್ರಹಿಸುತ್ತದೆ.',
        'Fields ନିଜ value ରଖନ୍ତି, HTML attributes ମାଗଣା validation ଦିଅନ୍ତି, ଏବଂ FormData ସବୁ fields ସଂଗ୍ରହ କରେ।',
        'تحفظ الحقول قيمها، وتعطي سمات HTML تحققًا مجانيًا، وتجمع FormData كل الحقول. اختبر الحدود والخادم أيضًا.',
        'Felder halten ihren Wert, HTML-Attribute validieren kostenlos, FormData sammelt alle Felder. Teste Grenzwerte und den Server.'),
    say('advanced', 'Shadow DOM and iframes', 'Shadow roots and iframes hide elements from normal queries. Test tools have special ways to reach inside them.',
        'Shadow roots और iframes elements को सामान्य queries से छिपाते हैं। Test tools के पास अंदर पहुंचने के खास तरीके हैं।',
        'Shadow roots ಮತ್ತು iframes elements ಅನ್ನು ಸಾಮಾನ್ಯ queries ನಿಂದ ಮರೆಮಾಡುತ್ತವೆ. Test tools ಒಳಗೆ ತಲುಪಲು ವಿಶೇಷ ದಾರಿ ಹೊಂದಿವೆ.',
        'Shadow roots ଓ iframes elements କୁ ସାଧାରଣ queries ରୁ ଲୁଚାନ୍ତି। Test tools ଭିତରେ ପହଞ୍ଚିବାର ବିଶେଷ ଉପାୟ ଅଛି।',
        'تخفي جذور الظل والإطارات العناصر عن الاستعلامات العادية. لأدوات الاختبار طرق خاصة للوصول إليها.',
        'Shadow Roots und iframes verbergen Elemente vor normalen Abfragen. Testwerkzeuge haben eigene Wege hinein.'),
    say('storage', 'Storage', 'localStorage keeps strings, sessionStorage lasts for one tab, and cookies are sent with every request. Tests seed them to skip logins.',
        'localStorage strings रखता है, sessionStorage एक tab तक रहता है, और cookies हर request के साथ जाती हैं।',
        'localStorage strings ಇಡುತ್ತದೆ, sessionStorage ಒಂದು tab ವರೆಗೆ ಇರುತ್ತದೆ, cookies ಪ್ರತಿ request ಜೊತೆ ಹೋಗುತ್ತವೆ.',
        'localStorage strings ରଖେ, sessionStorage ଗୋଟିଏ tab ପର୍ଯ୍ୟନ୍ତ ରହେ, ଏବଂ cookies ପ୍ରତ୍ୟେକ request ସହ ଯାଏ।',
        'يحفظ localStorage النصوص، ويبقى sessionStorage لعلامة تبويب واحدة، وترسل ملفات الارتباط مع كل طلب.',
        'localStorage hält Texte, sessionStorage gilt für einen Tab, Cookies gehen mit jeder Anfrage mit. Tests setzen sie, um Logins zu sparen.'),
    say('rendering', 'Rendering', 'After your changes the browser runs style, layout, paint and composite. requestAnimationFrame runs before the next paint, and transform and opacity changes are the cheapest to animate.',
        'आपके बदलाव के बाद browser style, layout, paint और composite चलाता है। requestAnimationFrame अगले paint से पहले चलता है, और transform और opacity सबसे सस्ते animations हैं।',
        'ನಿಮ್ಮ ಬದಲಾವಣೆಯ ನಂತರ browser style, layout, paint ಮತ್ತು composite ಓಡಿಸುತ್ತದೆ. requestAnimationFrame ಮುಂದಿನ paint ಮೊದಲು ಓಡುತ್ತದೆ.',
        'ଆପଣଙ୍କ ପରିବର୍ତ୍ତନ ପରେ browser style, layout, paint ଓ composite ଚଲାଏ। requestAnimationFrame ପରବର୍ତ୍ତୀ paint ପୂର୍ବରୁ ଚାଲେ।',
        'بعد تغييراتك يجري المتصفح حساب الأنماط ثم التخطيط ثم الرسم ثم التركيب. تعمل requestAnimationFrame قبل الرسم التالي، وأرخص الحركات تكون بـ transform وopacity.',
        'Nach deinen Änderungen rechnet der Browser Stil, Layout, Paint und Composite. requestAnimationFrame läuft vor dem nächsten Paint, transform und opacity sind am günstigsten.'),
    say('scenario', 'Scenario', 'Read the table header, turn each row into an object, and check every line total and the footer total.',
        'Table header पढ़ें, हर row को object बनाएं, और हर line total और footer total जांचें।',
        'Table header ಓದಿ, ಪ್ರತಿ row ಅನ್ನು object ಮಾಡಿ, ಪ್ರತಿ line total ಮತ್ತು footer total ಪರಿಶೀಲಿಸಿ.',
        'Table header ପଢ଼ନ୍ତୁ, ପ୍ରତ୍ୟେକ row କୁ object କରନ୍ତୁ, ଏବଂ ପ୍ରତ୍ୟେକ line total ଓ footer total ଯାଞ୍ଚ କରନ୍ତୁ।',
        'اقرأ رأس الجدول وحوّل كل صف إلى كائن وتحقق من كل مجموع سطر ومن المجموع النهائي.',
        'Lies die Tabellenköpfe, mach aus jeder Zeile ein Objekt und prüfe jede Zeilensumme und die Gesamtsumme.'),
    say('practice', 'Hands-on', 'Practise building selectors, parsing cookies, working out an event path and checking a sorted price list.',
        'Selectors बनाना, cookies parse करना, event path निकालना और sorted price list जांचने का अभ्यास करें।',
        'Selectors ರಚನೆ, cookies parse, event path ಮತ್ತು sorted price list ಪರಿಶೀಲನೆ ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Selectors ତିଆରି, cookies parse, event path ଓ sorted price list ଯାଞ୍ଚ ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على بناء المحددات وتحليل ملفات الارتباط وتتبع مسار الحدث وفحص قائمة أسعار مرتبة.',
        'Übe Selektoren bauen, Cookies parsen, einen Event-Pfad bestimmen und eine sortierte Preisliste prüfen.'),
]

QUIZ = [
    quiz('m', 'Which CSS change is cheapest to animate?', ['transform', 'width', 'top with position absolute', 'font-size'], 0, 'It can skip layout and paint.', 'transform and opacity can be handled in the composite step, often on the GPU.'),
    quiz('h', 'Why is reading offsetHeight right after setting a style inside a loop slow?', ['Each read forces the browser to run layout immediately', 'offsetHeight is a network call', 'It clears the cache', 'It is not slow'], 0, 'Layout thrashing.', 'Batch the reads first and the writes second, so layout runs once.'),
    quiz('e', 'What does document.querySelector(".card") return when nothing matches?', ['null', 'an empty array', 'undefined', 'It throws'], 0, 'One element or nothing.', 'querySelector returns null, querySelectorAll returns an empty NodeList.'),
    quiz('e', 'Which selector matches <button data-test="buy">?', ['[data-test="buy"]', '#buy', '.buy', 'button:buy'], 0, 'Attribute selectors use square brackets.', 'The attribute and its value go inside brackets.'),
    quiz('e', 'Which property is safe for showing user input as text?', ['textContent', 'innerHTML', 'outerHTML', 'insertAdjacentHTML'], 0, 'No HTML parsing.', 'textContent never turns the text into elements, so scripts cannot sneak in.'),
    quiz('m', 'A click on a button inside a list fires a listener on the list. Which property points to the button?', ['event.target', 'event.currentTarget', 'this', 'event.list'], 0, 'Where the click started.', 'currentTarget is the list, where the listener sits. target is the clicked element.'),
    quiz('m', 'Which locator is most stable across a redesign?', ['getByRole("button", { name: "Checkout" })', '/html/body/div[2]/div/button[3]', '.btn.btn-primary.mt-2', 'div > div > button'], 0, 'What does the user see?', 'Role and accessible name stay the same when markup and styling change.'),
    quiz('m', 'An age field allows 18 to 120. Which values are classic boundary tests?', ['17, 18, 120, 121', '0 and 1000 only', '50 only', '18 and 120 only'], 0, 'Just inside and just outside each edge.', 'Boundary value analysis tests both sides of every limit.'),
    quiz('h', 'Why can document.querySelector not find a button inside a web component?', ['It is inside a shadow root', 'Buttons cannot be queried', 'Web components are iframes', 'It has no id'], 0, 'Encapsulation.', 'Shadow DOM hides its inner tree from document level queries.'),
    quiz('h', 'Why does Selenium need driver.switchTo().frame() for a payment form?', ['The form is in an iframe with its own document', 'The form is hidden', 'Payments need HTTPS', 'Selenium cannot type numbers'], 0, 'A separate document.', 'Commands run in one document at a time, so the driver must switch into the frame.'),
    quiz('h', 'What is true of a cookie marked HttpOnly?', ['document.cookie cannot read it', 'It is never sent to the server', 'It expires immediately', 'It only works on HTTP, not HTTPS'], 0, 'Protection against XSS.', 'The browser sends it with requests but hides it from page scripts.'),
    quiz('x', 'Why is a { force: true } click risky in a test?', ['It clicks even if the element is hidden or covered, so it can pass when users would fail', 'It is slower', 'It clicks twice', 'It only works in Chrome'], 0, 'Actionability checks.', 'Forcing skips the visibility and overlay checks that represent a real user.'),
    quiz('x', 'What does this print?', ['"string"', '"number"', '"object"', '"undefined"'], 0, 'Storage only keeps text.', 'Values are converted to strings, so use JSON for anything else.', code='localStorage.setItem("n", 5);\nconsole.log(typeof localStorage.getItem("n"));'),
    quiz('x', 'Which XPath finds the card article that contains the heading "Coffee mug"?', ["//h2[text()='Coffee mug']/ancestor::article", "//article[text()='Coffee mug']", "//h2/../..[@mug]", "article > h2:Coffee mug"], 0, 'Find the heading, then go up.', 'The ancestor axis walks up the tree, which CSS cannot do.'),
]

CALC = [
    calc('e', 'How many elements does document.querySelectorAll(".card") find on the shop page?', '3', 'Count the articles.', ['There are three article elements with class card.']),
    calc('e', 'How many of them match ".card:not(.sold-out)"?', '2', 'One card is sold out.', ['3 cards minus 1 sold out.']),
    calc('m', 'A click on the button in window > document > body > div.card > button with listeners in both phases on every level. How many listener calls happen?', '9', 'Down, target, up.', ['Capture: window, document, body, div.card is 4.', 'Target: 1.', 'Bubble: div.card, body, document, window is 4.', '<span class="eq">4 + 1 + 4 = 9</span>']),
    calc('m', 'Same click, but div.card calls stopPropagation in its bubble phase listener. How many listener calls happen now?', '6', 'Body, document and window miss the bubble.', ['Capture: 4 calls, target: 1 call.', 'Bubble: only div.card runs, 1 call.', '<span class="eq">4 + 1 + 1 = 6</span>']),
    calc('h', 'Row #1045 shows 2 × ₹1,299.00. What should the line total be?', '2598', 'Multiply.', ['<span class="eq">2 × 1299 = 2598</span>']),
    calc('h', 'The rows as shown add up to what amount?', '3297', 'Add the line totals.', ['<span class="eq">60 + 398 + 250 + 2589 = 3297</span>']),
    calc('x', 'If row #1045 were fixed, what would the correct order total be?', '3306', 'Replace 2589 with 2598.', ['<span class="eq">60 + 398 + 250 + 2598 = 3306</span>']),
    calc('x', 'An age field accepts 18 to 120. With boundary value analysis you test one below, on and one above each edge. How many values is that?', '6', 'Three per edge.', ['Lower edge: 17, 18, 19.', 'Upper edge: 119, 120, 121.']),
]

EX = [
    ex('selector', 'e', 'Build a CSS selector', '<p>Write <code>toSelector({ tag, id, classes, attrs })</code> that builds a CSS selector. Every key is optional. <code>attrs</code> is an object turned into <code>[name="value"]</code> parts. Order: tag, id, classes, attributes.</p>',
       'function toSelector({ tag = "", id, classes = [], attrs = {} }) {\n  \n}\n',
       [('toSelector({ tag: "button", classes: ["add", "primary"] })', 'button.add.primary'), ('toSelector({ id: "cart" })', '#cart'),
        ('toSelector({ tag: "article", attrs: { "data-test": "product", "data-sku": "PEN-01" } })', 'article[data-test="product"][data-sku="PEN-01"]')],
       'function toSelector({ tag = "", id, classes = [], attrs = {} }) {\n  let s = tag;\n  if (id) s += "#" + id;\n  for (const c of classes) s += "." + c;\n  for (const [k, v] of Object.entries(attrs)) s += `[${k}="${v}"]`;\n  return s;\n}',
       hint='Start with the tag and keep adding with <code>+=</code>.', why='Selector builders are common in page objects that take a product id and need its card.'),
    ex('cookies', 'm', 'Parse document.cookie', '<p>Write <code>parseCookies(text)</code> that turns <code>"a=1; recent=pen%2C%20mug"</code> into <code>{ a: "1", recent: "pen, mug" }</code>. Decode values with <code>decodeURIComponent</code>. An empty string gives an empty object.</p>',
       'function parseCookies(text) {\n  \n}\n',
       [('parseCookies("a=1; recent=pen%2C%20mug")', {'a': '1', 'recent': 'pen, mug'}), ('parseCookies("")', {}), ('parseCookies("token=abc==")', {'token': 'abc=='})],
       'function parseCookies(text) {\n  const out = {};\n  if (!text) return out;\n  for (const part of text.split("; ")) {\n    const i = part.indexOf("=");\n    out[part.slice(0, i)] = decodeURIComponent(part.slice(i + 1));\n  }\n  return out;\n}',
       hint='Split on <code>"; "</code>, then cut each part at the first <code>=</code>.', why='Tokens often end in <code>=</code>, so splitting at every <code>=</code> would break them.'),
    ex('path', 'h', 'The path of an event', '<p>Write <code>eventPath(parents, target)</code>. <code>parents</code> maps each node name to its parent name, and the top node has no entry. Return the list of <code>"capture:x"</code>, <code>"target:x"</code> and <code>"bubble:x"</code> steps in the order a click on <code>target</code> visits them.</p>',
       'function eventPath(parents, target) {\n  \n}\n',
       [('eventPath({ document: "window", body: "document", button: "body" }, "button")', ['capture:window', 'capture:document', 'capture:body', 'target:button', 'bubble:body', 'bubble:document', 'bubble:window']),
        ('eventPath({}, "window")', ['target:window'])],
       'function eventPath(parents, target) {\n  const up = [];\n  for (let n = parents[target]; n; n = parents[n]) up.push(n);\n  return [\n    ...up.toReversed().map(n => "capture:" + n),\n    "target:" + target,\n    ...up.map(n => "bubble:" + n),\n  ];\n}',
       hint='Collect the ancestors from the target upwards. Capture uses them reversed, bubble uses them as they are.', why='This is exactly the order the bubble animation shows, and the order your listeners run in.'),
    ex('sorted', 'x', 'Is the price list sorted?', '<p>A test reads price texts from a product grid after choosing "Price: low to high". Write <code>firstUnsorted(prices)</code> that returns the index of the first price that is lower than the one before it, or <code>-1</code> if the list is sorted. Prices look like <code>"₹1,299.00"</code>.</p>',
       'function firstUnsorted(prices) {\n  \n}\n',
       [('firstUnsorted(["₹20", "₹199.00", "₹1,299.00"])', -1), ('firstUnsorted(["₹99", "₹1,000", "₹250", "₹300"])', 2), ('firstUnsorted([])', -1), ('firstUnsorted(["₹5", "₹5"])', -1)],
       'function firstUnsorted(prices) {\n  const nums = prices.map(p => Number(p.replace(/[^\\d.]/g, "")));\n  for (let i = 1; i < nums.length; i++) {\n    if (nums[i] < nums[i - 1]) return i;\n  }\n  return -1;\n}',
       hint='Turn each text into a number first by removing everything except digits and the dot.', why='Compared as text, "₹1,000" sorts before "₹250", which is the classic bug in sort tests.'),
]

T = {
    'slug': 'js-dom-browser', 'title': 'The DOM and the Browser', 'short': 'DOM and browser', 'emoji': '🌐', 'module': MODULE, 'minutes': 23,
    'lead': 'How the page becomes a tree of objects, finding elements with CSS selectors and XPath, choosing stable locators, changing the page safely, events and delegation, forms and validation, shadow DOM, iframes, observers, the rendering pipeline with requestAnimationFrame, storage and cookies.',
    'desc': 'DOM tree, querySelector, CSS selectors, XPath, locator strategy, textContent and innerHTML, XSS, events, bubbling, delegation, forms, validation, shadow DOM, iframes, MutationObserver, rendering pipeline, layout, paint, requestAnimationFrame, IntersectionObserver, localStorage and cookies.',
    'summary': 'The DOM tree and how to move around it, CSS selectors including :has and attribute selectors, XPath by text and ancestor, which locators stay stable, textContent against innerHTML and XSS, events with capture and bubble, delegation and trusted events, form values and validation, shadow DOM and iframes in each test tool, waiting with MutationObserver, the rendering pipeline from style to composite with requestAnimationFrame, layout thrashing and IntersectionObserver, localStorage, sessionStorage and cookies, and checking every row of an order table.',
    'keywords': ['DOM', 'querySelector', 'CSS selector', 'XPath', 'locator', 'getByRole', 'data-test', 'textContent', 'innerHTML', 'XSS', 'event', 'bubbling', 'delegation', 'form validation', 'shadow DOM', 'iframe', 'MutationObserver', 'rendering', 'layout', 'paint', 'requestAnimationFrame', 'IntersectionObserver', 'localStorage', 'cookie'],
    'qa_intro': 'UI automation is the DOM driven from outside. Locators, events, frames, shadow roots and browser storage explain most of what makes UI tests pass, fail or flake.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
