# Chapter 21: browser automation with Playwright, Selenium WebDriver, Cypress and WebdriverIO, run against a small demo shop.
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from kit import part, run, dom, test, show, say, quiz, calc, ex, panel, pkg
from shop_app import SHOP_FILES

MODULE = ('🧪', 'Testing with JavaScript', 'js-testing', 'Unit tests, API tests and browser automation with node:test, Jest, Vitest, Mocha, supertest, Playwright, Selenium and Cypress.')

PW = [(r' \(\d+(\.\d+)?m?s\)', ''), (r'\((\d+(\.\d+)?)m?s\)\s*$', '(3.1s)'), (r'(passed|failed|flaky) \([\d.]+m?s\)', r'\1 (3.1s)'),
      (r'\n\s+at .*\n', '\n'), (r'Error Context: .*\n', ''), (r'\n\s+attachment #\d[\s\S]*?─+\n', '\n')]
MOCHA = [(r' \(\d+ms\)', ''), (r'passing \(\d+m?s\)', 'passing (4s)')]


def pw_config(port, use='', extra=''):
    """A Playwright config for the demo shop. Each example gets its own port so they can run side by side."""
    return f'''
import {{ defineConfig, devices }} from "@playwright/test";

export default defineConfig({{
  testDir: "tests",
  reporter: "list",
  workers: 1,                       // one worker keeps the output in the same order on this page
  use: {{ baseURL: "http://localhost:{port}"{use} }},
  projects: [{{ name: "chromium", use: {{ ...devices["Desktop Chrome"] }} }}],
  webServer: {{
    command: "node server.js",
    url: "http://localhost:{port}",
    env: {{ PORT: "{port}" }},
    reuseExistingServer: !process.env.CI,
  }},{extra}
}});
'''


def shop(port, tests, use='', extra='', more=None):
    files = {'package.json': pkg('shop-e2e', 'module', {'test': 'playwright test'}), **SHOP_FILES,
             'playwright.config.js': pw_config(port, use, extra)}
    files.update(tests)
    files.update(more or {})
    return files


LOGIN_STEPS = '''
  await page.getByLabel("Email").fill("asha@shop.example");
  await page.getByLabel("Password").fill("s3cret");
  await page.getByRole("button", { name: "Sign in" }).click();'''

SELENIUM_DRIVER_ESM = r'''
// One place that knows how to start Chrome for every Selenium test.
// Selenium Manager downloads a matching chromedriver by itself. CI machines
// can point CHROMEDRIVER and CHROME_BIN at fixed copies instead.
import { Builder } from "selenium-webdriver";
import chrome from "selenium-webdriver/chrome.js";

export async function buildDriver() {
  const options = new chrome.Options().addArguments("--headless=new", "--no-sandbox", "--window-size=1280,800");
  if (process.env.CHROME_BIN) options.setChromeBinaryPath(process.env.CHROME_BIN);
  const builder = new Builder().forBrowser("chrome").setChromeOptions(options);
  if (process.env.CHROMEDRIVER) builder.setChromeService(new chrome.ServiceBuilder(process.env.CHROMEDRIVER));
  return builder.build();
}
'''

CODES = {
    'shop-app': show(SHOP_FILES['site/index.html'], 'The demo shop page (site/index.html)', lang='html', note='The app under test',
                     result='A login form, a product list that loads after 600 ms, a cart and a Place order button. server.js serves it with Express and a small API.'),
    'pw-first': test(shop(4301, {'tests/shop.spec.js': '''
import { test, expect } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.goto("/");
});

test("wrong password shows an error", async ({ page }) => {
  await page.getByLabel("Email").fill("asha@shop.example");
  await page.getByLabel("Password").fill("wrong");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert")).toHaveText("Wrong email or password");
});

test("log in, add two products and place an order", async ({ page }) => {''' + LOGIN_STEPS + '''
  await expect(page.getByText("Hello, asha")).toBeVisible();

  // The list arrives 600 ms later. No sleep: the assertion keeps retrying.
  const products = page.getByTestId("product");
  await expect(products).toHaveCount(3);
  await products.filter({ hasText: "Coffee mug" }).getByRole("button", { name: "Add to cart" }).click();
  await products.filter({ hasText: "Gel pen" }).getByRole("button").click();

  await expect(page.getByTestId("cart-count")).toHaveText("2");
  await expect(page.locator("#total")).toHaveText("₹219");
  await page.getByRole("button", { name: "Place order" }).click();
  await expect(page.getByText(/^Order \\d+ placed$/)).toBeVisible();
});
'''}), 'npx playwright test', 'A first Playwright suite', show=['playwright.config.js', 'tests/shop.spec.js'], replace=PW),
    'pw-strict': test(shop(4302, {'tests/strict.spec.js': '''
import { test, expect } from "@playwright/test";

test("a locator that matches two elements", async ({ page }) => {
  await page.goto("/");''' + LOGIN_STEPS + '''
  await page.getByTestId("product").first().getByRole("button").click();
  await expect(page.getByRole("status")).toHaveText("");   // which status?
});
'''}), 'npx playwright test', 'Strict mode stops an ambiguous locator', show=['tests/strict.spec.js'], expect='fail',
        replace=PW + [(r'\n\s+Call log:[\s\S]*?(?=\n\s+\d+ \|)', '\n'), (r'\n\s+\d+ \|[\s\S]*?(?=\n\n)', ''), (r'\n  1 failed[\s\S]*', '\n  1 failed'), (r'\n    \n', '\n')]),
    'pw-network': test(shop(4303, {'tests/network.spec.js': '''
import { test, expect } from "@playwright/test";

async function logIn(page) {
  await page.goto("/");''' + LOGIN_STEPS + '''
}

test("shows a friendly message when the products API fails", async ({ page }) => {
  await page.route("**/api/products", route => route.fulfill({ status: 503, body: "down" }));
  await logIn(page);
  await expect(page.getByText("Could not load products. Try again later.")).toBeVisible();
});

test("renders whatever the API returns, even a huge price", async ({ page }) => {
  await page.route("**/api/products", route =>
    route.fulfill({ json: [{ id: 9, name: "Gold watch", price: 1234567 }] }));
  await logIn(page);
  await expect(page.getByTestId("product")).toHaveText(/Gold watch\\s*₹12,34,567/);
});

test("sends the right order to the server", async ({ page }) => {
  await logIn(page);
  await page.getByTestId("product").filter({ hasText: "Desk lamp" }).getByRole("button").click();
  const [request] = await Promise.all([
    page.waitForRequest("**/api/orders"),
    page.getByRole("button", { name: "Place order" }).click(),
  ]);
  expect(request.postDataJSON()).toEqual({ items: [3] });
  await expect(page.getByText("Order 1042 placed")).toBeVisible();
});
'''}), 'npx playwright test', 'Mock, break and spy on the network', show=['tests/network.spec.js'], replace=PW),
    'pw-pom': test(shop(4304, {
        'pages/shop.page.js': '''
import { expect } from "@playwright/test";

export class ShopPage {
  constructor(page) {
    this.page = page;
    this.products = page.getByTestId("product");
    this.cartCount = page.getByTestId("cart-count");
    this.total = page.locator("#total");
    this.placeOrder = page.getByRole("button", { name: "Place order" });
  }
  async open() {
    await this.page.goto("/");
  }
  async logIn(email, password) {
    await this.page.getByLabel("Email").fill(email);
    await this.page.getByLabel("Password").fill(password);
    await this.page.getByRole("button", { name: "Sign in" }).click();
    await expect(this.products.first()).toBeVisible();   // wait until the shop is ready
  }
  async add(name) {
    await this.products.filter({ hasText: name }).getByRole("button", { name: "Add to cart" }).click();
  }
}
''',
        'fixtures.js': '''
import { test as base } from "@playwright/test";
import { ShopPage } from "./pages/shop.page.js";

// A fixture builds what a test needs and hands it over as a parameter
export const test = base.extend({
  shop: async ({ page }, use) => {
    const shop = new ShopPage(page);
    await shop.open();
    await shop.logIn("asha@shop.example", "s3cret");
    await use(shop);                       // the test runs here
    // anything after use() is clean up
  },
});
export { expect } from "@playwright/test";
''',
        'tests/cart.spec.js': '''
import { test, expect } from "../fixtures.js";

test("one item", async ({ shop }) => {
  await shop.add("Gel pen");
  await expect(shop.total).toHaveText("₹20");
});

test("totals use Indian digit grouping", async ({ shop }) => {
  await shop.add("Desk lamp");
  await shop.add("Desk lamp");
  await expect(shop.cartCount).toHaveText("2");
  await expect(shop.total).toHaveText("₹2,598");
});

for (const [name, price] of [["Gel pen", "₹20"], ["Coffee mug", "₹199"], ["Desk lamp", "₹1,299"]]) {
  test(`price of ${name}`, async ({ shop }) => {
    await expect(shop.products.filter({ hasText: name }).locator(".price")).toHaveText(price);
  });
}
'''}), 'npx playwright test', 'Page objects and fixtures', show=['pages/shop.page.js', 'fixtures.js', 'tests/cart.spec.js'], replace=PW),
    'pw-flaky': test(shop(4305, {'tests/retry.spec.js': '''
import { test, expect } from "@playwright/test";

test("fails on the first try, passes on the retry", async ({ page }, testInfo) => {
  await page.goto("/");
  // Simulate a hiccup: the first attempt sees a different heading
  const expected = testInfo.retry === 0 ? "Demo Shop!" : "Demo Shop";
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(expected, { timeout: 1000 });
});
'''}, extra='\n  retries: 1,                       // try a failed test once more\n'), 'npx playwright test', 'Retries and flaky tests', show=['tests/retry.spec.js'],
        replace=PW + [(r'\n\s+Call log:[\s\S]*?(?=\n\s+\d+ \|)', '\n'), (r'\n\s+\d+ \|[\s\S]*?(?=\n\n)', ''), (r'\n\s+Retry #1[\s\S]*?(?=\n\n  1 flaky)', ''), (r'\n    \n', '\n')]),
    'pw-cli': show('''
npx playwright test                          # everything, headless
npx playwright test tests/cart.spec.js       # one file
npx playwright test -g "Indian digit"        # tests whose title matches
npx playwright test --grep @smoke            # tags in titles or { tag: "@smoke" }
npx playwright test --project=firefox        # one browser from the config
npx playwright test --headed --workers=1     # watch it in a real window
npx playwright test --debug                  # step through with the inspector
npx playwright test --ui                     # UI mode: time travel through each step
npx playwright test --last-failed            # only what failed last time
npx playwright test --repeat-each=20         # hunt for flakiness
npx playwright test --shard=2/4              # one quarter of the suite, for CI
npx playwright show-report                   # open the HTML report
npx playwright show-trace trace.zip          # open a recorded trace
npx playwright codegen http://localhost:4173 # record actions into code
''', 'Running Playwright in different ways', lang='bash', note='Reference'),
    'selenium': test({
        'package.json': pkg('shop-selenium', 'module', {'test': 'mocha --timeout 30000 "selenium/**/*.spec.js"'}),
        **SHOP_FILES,
        'selenium/driver.js': SELENIUM_DRIVER_ESM,
        'selenium/pages/ShopPage.js': '''
import { By, until } from "selenium-webdriver";

export class ShopPage {
  static EMAIL = By.name("email");
  static PASSWORD = By.name("password");
  static SIGN_IN = By.css("#login button");
  static ALERT = By.css("[role=alert]");
  static CART_COUNT = By.css("[data-testid=cart-count]");
  static TOTAL = By.id("total");
  static addButtonFor = name => By.xpath(`//li[h2='${name}']//button`);

  constructor(driver, baseUrl) {
    this.driver = driver;
    this.baseUrl = baseUrl;
  }
  async open() {
    await this.driver.get(this.baseUrl);
  }
  async logIn(email, password) {
    await this.driver.findElement(ShopPage.EMAIL).sendKeys(email);
    await this.driver.findElement(ShopPage.PASSWORD).sendKeys(password);
    await this.driver.findElement(ShopPage.SIGN_IN).click();
  }
  async add(name) {
    // Explicit wait: the products arrive after a delay
    const button = await this.driver.wait(until.elementLocated(ShopPage.addButtonFor(name)), 5000);
    await this.driver.wait(until.elementIsVisible(button), 5000);
    await button.click();
  }
  async cartCount(expected) {
    const el = await this.driver.findElement(ShopPage.CART_COUNT);
    await this.driver.wait(until.elementTextIs(el, expected), 5000);
    return el.getText();
  }
  async alertText() {
    const el = await this.driver.wait(until.elementLocated(ShopPage.ALERT), 5000);
    await this.driver.wait(until.elementIsVisible(el), 5000);
    return el.getText();
  }
}
''',
        'selenium/shop.spec.js': '''
import { expect } from "chai";
import { buildDriver } from "./driver.js";
import { ShopPage } from "./pages/ShopPage.js";
import { startShop } from "../server.js";

describe("demo shop with Selenium WebDriver", function () {
  let driver, server, shop;

  before(async () => {
    server = await startShop();                       // any free port
    driver = await buildDriver();
  });
  beforeEach(async () => {
    shop = new ShopPage(driver, `http://localhost:${server.address().port}`);
    await shop.open();
  });
  after(async () => {
    await driver?.quit();                             // always close the browser
    server?.close();
  });

  it("shows an error for a wrong password", async () => {
    await shop.logIn("asha@shop.example", "wrong");
    expect(await shop.alertText()).to.equal("Wrong email or password");
  });

  it("adds two products to the cart", async () => {
    await shop.logIn("asha@shop.example", "s3cret");
    await shop.add("Coffee mug");
    await shop.add("Desk lamp");
    expect(await shop.cartCount("2")).to.equal("2");
    expect(await driver.findElement(ShopPage.TOTAL).getText()).to.equal("₹1,498");
  });

  it("can read the page title and take a screenshot", async () => {
    expect(await driver.getTitle()).to.equal("Demo Shop");
    const png = await driver.takeScreenshot();         // base64 text of a PNG image
    expect(Buffer.from(png, "base64").subarray(1, 4).toString()).to.equal("PNG");
  });
});
''',
    }, 'npm test', 'Selenium WebDriver with Mocha, explicit waits and a page object', show=['selenium/driver.js', 'selenium/pages/ShopPage.js', 'selenium/shop.spec.js'], replace=MOCHA),
    'cypress': show('''
// cypress/e2e/shop.cy.js
describe("demo shop", () => {
  beforeEach(() => {
    cy.intercept("GET", "/api/products").as("products");   // watch the request
    cy.visit("/");
  });

  it("logs in and orders", () => {
    cy.get("input[name=email]").type("asha@shop.example");
    cy.get("input[name=password]").type("s3cret");
    cy.contains("button", "Sign in").click();
    cy.wait("@products").its("response.statusCode").should("eq", 200);

    cy.contains("[data-testid=product]", "Coffee mug").find("button").click();
    cy.get("[data-testid=cart-count]").should("have.text", "1");    // retries until true
    cy.contains("button", "Place order").click();
    cy.contains(/^Order \\d+ placed$/).should("be.visible");
  });

  it("shows a message when the API fails", () => {
    cy.intercept("GET", "/api/products", { statusCode: 503 });
    cy.login("asha@shop.example", "s3cret");                       // a custom command, see below
    cy.contains("Could not load products").should("be.visible");
  });
});

// cypress/support/commands.js
Cypress.Commands.add("login", (email, password) => {
  cy.get("input[name=email]").type(email);
  cy.get("input[name=password]").type(password);
  cy.contains("button", "Sign in").click();
});
''', 'The same tests in Cypress', note='Shown only: Cypress needs its own app download, which this page build cannot fetch',
        result='Run with npx cypress open (interactive) or npx cypress run (headless, for CI). Commands are queued and retried automatically, and are never awaited.'),
    'wdio': show('''
// test/specs/shop.e2e.js (WebdriverIO with Mocha)
import { browser, $, $$, expect } from "@wdio/globals";

describe("demo shop", () => {
  it("adds a product", async () => {
    await browser.url("/");
    await $("input[name=email]").setValue("asha@shop.example");
    await $("input[name=password]").setValue("s3cret");
    await $("button=Sign in").click();                          // button with this text
    await expect($$("[data-testid=product]")).toBeElementsArrayOfSize(3);
    await $("//li[h2='Gel pen']//button").click();
    await expect($("[data-testid=cart-count]")).toHaveText("1");
  });
});
// npx wdio run wdio.conf.js --spec test/specs/shop.e2e.js
''', 'The same test in WebdriverIO', note='Reference'),
    'ci': show('''
# .github/workflows/e2e.yml
name: e2e
on: [pull_request]
jobs:
  playwright:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        shard: [1, 2, 3, 4]
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with: { node-version: 24, cache: npm }
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: npx playwright test --shard=${{ matrix.shard }}/4
        env: { BASE_URL: "${{ vars.STAGING_URL }}" }
      - uses: actions/upload-artifact@v7
        if: ${{ !cancelled() }}
        with: { name: "report-${{ matrix.shard }}", path: playwright-report/ }
''', 'Browser tests in CI', lang='yaml', note='Reference', result='Four machines each run a quarter of the suite. The HTML report, with traces of failed tests, is kept for every run.'),
}

PARTS = [
    part('tools', '🧭', 'The tools and how they drive a browser', '''
<h3>The driving lesson</h3>
<p>In a driving school car the instructor can make the learner drive in different ways. He can sit beside them and take hold of the wheel himself. He can stand at the edge of the car park and give instructions by radio, one after the other, and wait for each &ldquo;done&rdquo;. Or he can explain the entire route beforehand, and the learner drives it off from memory. The car goes round the same block in all three cases. But when something unexpected happens, each way behaves differently.</p>
<p><b>UI automation</b> means that a program operates a real browser as a person would. It opens a page, types, clicks and looks at what is shown. There are four well-known tools for this in JavaScript, and they differ mainly in where the instructor is sitting.</p>
<div class="viz" data-viz="flow" data-k="drivers"></div>
<p>Follow the lines in the picture. Playwright has a direct wire into the browser and a constant connection. Selenium speaks an official language, WebDriver, with a small driver program, and that passes it on to the browser. Cypress sits inside the browser itself, right beside your page. Click on the boxes to read the details.</p>
<div class="tw"><table class="jt"><tr><th></th><th>Playwright</th><th>Selenium WebDriver</th><th>Cypress</th><th>WebdriverIO</th></tr>
<tr><td>Talks to the browser</td><td>its own protocol (CDP for Chromium, patched Firefox and WebKit)</td><td>W3C WebDriver through a driver program, BiDi coming</td><td>runs inside the browser next to your app</td><td>WebDriver or BiDi</td></tr>
<tr><td>Browsers</td><td>Chromium, Firefox, WebKit</td><td>every major browser, also real Safari and mobile through Appium</td><td>Chromium family, Firefox, WebKit (experimental)</td><td>all, plus mobile through Appium</td></tr>
<tr><td>Waiting</td><td>auto-waits for every action and assertion</td><td>explicit waits you write</td><td>retries commands and assertions</td><td>auto-waits on actions</td></tr>
<tr><td>Languages</td><td>JS, TS, Python, Java, .NET</td><td>JS, Java, Python, C#, Ruby</td><td>JS, TS</td><td>JS, TS</td></tr>
<tr><td>Async style</td><td><code>await</code> everything</td><td><code>await</code> everything</td><td>chained commands, no await</td><td><code>await</code> everything</td></tr>
<tr><td>Extras</td><td>API testing, traces, network mocking, parallel by default</td><td>Grid for many machines, the longest history</td><td>time travel debugger, network stubs</td><td>huge plugin set, mobile and desktop apps</td></tr>
</table></div>
<p>From the seat comes nearly everything else. Whoever stands outside can control several windows and several browsers. Whoever sits inside sees every movement of the page immediately but finds it hard to look into another tab. And an official language is understood by every browser, even on a real phone.</p>
<p>If you are free to choose and starting anew, Playwright is a good first choice for web pages. If your company has two thousand Selenium tests, then Selenium is the right one, and you will find everything you need for it here.</p>
[[shop-app]]
<p>This is the shop on which everything in the chapter is tried out. Log in, wait for three products, fill the cart, place an order. Pay attention to two things. The list arrives only after 600 milliseconds, and this small delay is where most tests stumble. And the elements have names: labels on the fields, <code>aria-label</code> on the lists, roles for messages. Such names help people with screen readers, and they help your tests to find things.</p>
<p class="key">All the tools operate a real browser. Where they sit, outside with a wire, outside with an official language or inside the page, explains their strengths and limits.</p>
''', qa=['Playwright', 'Selenium', 'Cypress', 'WebdriverIO'], qa_why='Picking a tool and understanding how it reaches the browser is the first decision in every UI automation project.',
        kw=['UI automation', 'end to end', 'Playwright', 'Selenium', 'WebDriver', 'Cypress', 'WebdriverIO', 'CDP', 'BiDi', 'Appium', 'browser driver', 'tool comparison']),
    part('playwright', '🎭', 'Playwright: locators and web first assertions', '''
<h3>Meeting under the clock</h3>
<p>&ldquo;Meet me at the station.&rdquo; With that, two people can miss each other for an hour. &ldquo;Under the big clock in the main hall&rdquo; is better. And best of all is a description that still holds if the kiosk next to it has moved. Whoever says &ldquo;at the third pillar from the left&rdquo; is standing in the wrong place after the next renovation.</p>
<p>In a test you have to describe every element. In Playwright such a description is called a <b>locator</b>. The good ones say what a person sees: the field with the label &ldquo;Email&rdquo;, the button &ldquo;Sign in&rdquo;. The bad ones count pillars: the second button in the third box.</p>
<p>A locator is a recipe and not a find. Nothing is searched for when you write it down. Only when you click or check does Playwright look, and it looks anew each time. So it does not matter if the page has rebuilt the button in the meantime.</p>
[[pw-first]]
<p>In the configuration Playwright starts the server by itself. After that the tests read like instructions to a person. Fill in the email. Fill in the password. Click on &ldquo;Sign in&rdquo;. Then comes an expectation: the message must say &ldquo;Wrong email or password&rdquo;.</p>
<p>The second test plays the good case from logging in to ordering. Look at <code>products.filter({ hasText: "Coffee mug" })</code>. First come all the products, then only the one with the mug, and within it the button. If somebody sorts the list differently tomorrow, this still fits. The total of 219 rupees is 199 for the mug and 20 for the pen.</p>
<h3>At the bus stop</h3>
<p>And now the question with which you can recognise good tests: how do they wait. Somebody goes to the bus stop. They could say: &ldquo;I will wait ten minutes, and then I will get on.&rdquo; If the bus comes after two, they stand about for eight for no reason. If it comes after eleven, they step into the void. A sensible person waits until the bus is there.</p>
<div class="viz" data-viz="wait"></div>
<p>In the animation you move a slider for when the button appears. The left side sleeps for a fixed 2,000 milliseconds. The right side waits for the button itself, for at most five seconds. Set it to 300, and you see how much time sleeping wastes. Set it to 2,500, and sleeping misses the button. The right side is correct in both cases.</p>
<p>Playwright waits like this everywhere. Before a click it checks whether the element is visible, enabled and standing still. And <code>await expect(products).toHaveCount(3)</code> asks again and again until there are three, or until time is up. That is why there is no sleep anywhere in the test, although the list comes late.</p>
<h3>If two people answer to the name</h3>
[[pw-strict]]
<p>You call &ldquo;Maria&rdquo; in a full room, and two women turn round. If you now simply give one of them the envelope, you have a fifty per cent chance. Playwright refuses instead. This is <b>strict mode</b>. In the example <code>getByRole("status")</code> finds two elements, because <code>&lt;output&gt;</code> counts as a status as well. The message lists both and even suggests how you could name them more exactly.</p>
<p>It is annoying in the first moment and saves you a lot later. A tool that takes the first one it finds would carry on, green and wrong.</p>
<div class="tip">The error lists both matches and suggests a precise locator. Fix it by narrowing: <code>getByText(/^Order \\d+ placed$/)</code>, <code>getByRole("status").filter({ hasText: "Order" })</code> or a test id.</div>
<p class="key">Describe elements as a person sees them. Wait for the thing itself and never for a fixed time. If a description fits two elements, make it more precise.</p>
''', qa=['Playwright'], qa_why='Locators and auto-waiting assertions are the core of every Playwright test.',
        kw=['Playwright', 'page', 'locator', 'getByRole', 'getByLabel', 'getByText', 'getByTestId', 'filter', 'hasText', 'expect', 'toHaveText', 'toHaveCount', 'toBeVisible', 'auto-waiting', 'strict mode', 'web first assertions']),
    part('network', '🛰️', 'Controlling the network', '''
<h3>The power cut on order</h3>
<p>A hotel would like to know whether its staff can cope with a power cut. Waiting until one happens is not a plan. So the technician switches off the mains at eleven in the morning, announced beforehand, and everybody looks at what happens: do the emergency lights come on, does the door open, does the receptionist know what to do.</p>
<p>With a web page there are also states that you cannot simply order. The server is down. The list is empty. A price has seven digits. In a test you can bring them about yourself, because Playwright sits between the page and the network. With <code>page.route</code> you say: if somebody asks for this address, do not pass it on, answer with this.</p>
[[pw-network]]
<p>The first test gives the page a 503 for the products. Now it must show a friendly sentence and not remain empty or turn in circles for ever. Many teams have never seen this message of theirs before the first real breakdown.</p>
<p>The second supplies a single gold watch for 1,234,567 rupees. The page has to show <code>₹12,34,567</code>, with the commas where they belong in India. No real product costs that much, but it could happen.</p>
<p>The third goes in the other direction. It leaves the answer alone and looks at what the page sends. When &ldquo;Place order&rdquo; is clicked, exactly <code>{ items: [3] }</code> must go out. Notice that waiting and clicking begin together, in <code>Promise.all</code>. If you clicked first and then began to wait, the request might already be over. You would be standing on the platform while the train is pulling out.</p>
<div class="qa-box">Mocked tests check how the UI behaves, not whether the backend works. Keep a few tests that use the real API end to end, and use mocks for the error and edge cases. Cypress does the same with <code>cy.intercept</code>.</div>
<p class="key">Answer requests yourself in order to see errors, empty lists and extreme values. Keep some tests with the real server, because an invented answer only proves that the page copes with inventions.</p>
<p>The sentence in the box about the real server is important. If the backend renames a field, all the tests with invented answers stay green. They are still playing the old piece.</p>
''', qa=['Playwright', 'Cypress'], qa_why='Network mocking makes error states testable and UI tests independent of backend data.',
        kw=['page.route', 'route.fulfill', 'network mocking', 'waitForRequest', 'waitForResponse', 'postDataJSON', 'error state', 'cy.intercept', 'stub API']),
    part('framework', '🏗️', 'Page objects, fixtures and retries', '''
<h3>The recipe that says &ldquo;make a shortcrust pastry&rdquo;</h3>
<p>In a good cookbook the shortcrust pastry is described once, on page 12. The apple tart, the quiche and the lemon tart all only say: &ldquo;Make a shortcrust pastry, see page 12.&rdquo; If the author notices that ten grams more butter are better, she changes one page and not thirty.</p>
<p>In test suites the login is this pastry. If the eleven lines stand in two hundred tests, and one day the button is called &ldquo;Log in&rdquo; instead of &ldquo;Sign in&rdquo;, you have two hundred repairs.</p>
<p>That is why there are <b>page objects</b>, as you know them from {{ch:js-oop}}: a class for each page that knows where things are and what you can do there. And there are <b>fixtures</b>. A fixture prepares something before the test and hands it over ready, like a kitchen in which the dough is already standing in the fridge.</p>
[[pw-pom]]
<p><code>ShopPage</code> knows all the locators and has three abilities: open, log in, put something in the cart. In <code>fixtures.js</code> a page is opened and logged in, then comes <code>use(shop)</code>. At this point the test runs. Whatever is written below it would be tidying up.</p>
<p>Look at how short the tests have become. &ldquo;One item&rdquo;: put in a gel pen, the total must be ₹20. Someone who cannot program can read this. The word <code>shop</code> in the brackets is enough to get a shop with a logged in customer.</p>
<p>At the bottom there is a loop that turns three price lines into three tests, each with its own name.</p>
<h3>The step that creaks only sometimes</h3>
[[pw-flaky]]
<p>There are stairs with one step that creaks sometimes. Not always, only sometimes. You get used to it, and one day it breaks.</p>
<p>A test that sometimes passes and sometimes does not, without anybody changing anything, is called <b>flaky</b>. Playwright can repeat a failed test. In this example, staged on purpose, it fails the first time and passes the second. The important thing is the last line: it is not counted as passed but listed as &ldquo;flaky&rdquo;. The step has creaked, and it is written down.</p>
<div class="warn">Retries keep a pipeline green while you investigate, they are not a fix. With <code>trace: "on-first-retry"</code>, Playwright records a trace of the retry: every action, DOM snapshot, network call and console message, which usually shows the cause in minutes.</div>
<p>The recording mentioned in the box, the <b>trace</b>, is one of the best features. You can leaf through the test like a flip book: before the click, after the click, which requests were on their way, what was in the console. With this many a riddle is solved in five minutes that you could never reproduce on your own computer.</p>
[[pw-cli]]
<p>Of these commands you need three every day: a single file, <code>--ui</code> for watching and rewinding, and <code>--last-failed</code> after a repair. With <code>--repeat-each=20</code> you have a suspicious test run twenty times and see whether the step creaks.</p>
<p class="key">What many tests need stands in one place, in page objects and fixtures. Repeating is a plaster and not a cure, so write down flaky tests and find the cause.</p>
''', qa=['Playwright'], qa_why='Fixtures, page objects and honest flaky reporting are what keep large UI suites maintainable.',
        kw=['page object', 'fixture', 'test.extend', 'use', 'retries', 'flaky', 'trace', 'testInfo.retry', 'grep', 'headed', 'debug', 'UI mode', 'codegen', 'shard', 'repeat-each']),
    part('selenium', '🚗', 'Selenium WebDriver', '''
<h3>Orders by radio</h3>
<p>A crane driver up in the cabin does not see everything. A colleague on the ground gives him instructions by radio. &ldquo;Left.&rdquo; Pause. &ldquo;Stop.&rdquo; Pause. &ldquo;Down.&rdquo; Each instruction goes up, is carried out, and a confirmation comes back. The colleague must never forget the pause. If he says &ldquo;let go&rdquo; before the load is on the ground, it goes wrong.</p>
<p><b>Selenium WebDriver</b> works like that. Each line sends a command to a small driver program, and that moves the browser. The language in between is an official standard, and that is why it works with every big browser, also with a real Safari and in many programming languages.</p>
<p>But Selenium does not wait by itself. If you look for a button that comes in half a second, it says: not there. That is why you need <b>explicit waits</b>: <code>driver.wait(until…)</code>, wait until this has happened, for at most so long.</p>
[[selenium]]
<p><code>driver.js</code> is the only place that knows how Chrome is started. Today Selenium Manager fetches the right driver by itself, and this used to be the most unpopular part of the whole thing.</p>
<p>In the page object, the places stand at the top as fixed values, by name, by CSS or by XPath. The method <code>add</code> shows the rhythm: wait until the button exists, wait until it is visible, then click. In Playwright all of this was contained in a single <code>click()</code>.</p>
<p><code>cartCount</code> waits until the number is the expected one, instead of just reading it off. If you read immediately after clicking, you might still catch the old number.</p>
<p>In the tests, <code>after</code> closes the browser, no matter how things have turned out. If you forget this, twenty invisible browsers are running on the build machine by the evening. The last test takes a screenshot and checks bytes 1 to 3 for the letters PNG, as you know it from {{ch:js-binary-streams}}.</p>
<div class="tw"><table class="jt"><tr><th>Need</th><th>Selenium</th></tr>
<tr><td>Find</td><td><code>By.id</code>, <code>By.css</code>, <code>By.xpath</code>, <code>By.name</code>, <code>By.linkText</code></td></tr>
<tr><td>Wait</td><td><code>until.elementLocated</code>, <code>elementIsVisible</code>, <code>elementTextIs</code>, <code>titleIs</code>, <code>urlContains</code></td></tr>
<tr><td>Act</td><td><code>click()</code>, <code>sendKeys()</code>, <code>clear()</code>, <code>driver.actions()</code> for hover and drag</td></tr>
<tr><td>Frames and windows</td><td><code>switchTo().frame()</code>, <code>switchTo().window()</code>, <code>switchTo().alert()</code></td></tr>
<tr><td>Many machines</td><td>Selenium Grid: <code>new Builder().usingServer(gridUrl)</code></td></tr>
</table></div>
<div class="warn">Avoid <code>driver.manage().setTimeouts({ implicit })</code> together with explicit waits. Mixing the two makes waits add up in surprising ways. Pick explicit waits.</div>
<p class="key">Selenium sends single commands in an official language and does not wait by itself. Before everything that comes later there must be an explicit wait.</p>
<p>There is a common misunderstanding behind the warning. An implicit wait is a general order: &ldquo;always search for up to ten seconds.&rdquo; An explicit one is a particular one. If you give both, the two times can interfere with each other, and a check that something has gone suddenly takes ten seconds longer.</p>
''', qa=['Selenium'], qa_why='Many enterprise suites are Selenium, and its explicit waits and locators are the base of every WebDriver tool.',
        kw=['Selenium', 'WebDriver', 'selenium-webdriver', 'chromedriver', 'By', 'xpath', 'css', 'driver.wait', 'until', 'explicit wait', 'implicit wait', 'sendKeys', 'Grid', 'Mocha', 'screenshot']),
    part('cypress', '🌲', 'Cypress and WebdriverIO', '''
<h3>A list on the fridge</h3>
<p>Someone writes on a list: boil water, put in the pasta, wait ten minutes, drain. They write without boiling. Only when the list is finished does somebody begin to work through it from the top.</p>
<p>A test in <b>Cypress</b> is such a list. <code>cy.get(…)</code> does not do anything immediately. It writes a line on the list. When your function is finished, Cypress works through it, line by line, and repeats each query until it fits or the time is up.</p>
<p>This explains two things that confuse everybody who comes from Playwright. There is no <code>await</code>, because you are only writing. And you cannot put an element into a variable and use it in the next line, because at this moment it does not exist yet.</p>
[[cypress]]
<p><code>cy.intercept</code> with <code>.as("products")</code> gives a request a name, and <code>cy.wait("@products")</code> waits for precisely this one. It is a clean way: no guessing, but waiting for a certain event. In the second test the same function supplies an error 503.</p>
<p>At the bottom is a command of its own, <code>cy.login</code>. That is the shortcrust pastry from page 12 again, in the style of Cypress.</p>
<p><b>WebdriverIO</b> goes back to the official language but brings friendlier handles with it. <code>$</code> finds one element, <code>$$</code> finds many, and the waiting is built in. Together with Appium it can also control apps on real phones, and that is often the reason why teams choose it.</p>
[[wdio]]
<p>Compare the line with the button: <code>$("button=Sign in")</code> means a button with exactly this text. The expectations read nearly the same as with Playwright. The idea is the same everywhere, only the handles look different.</p>
<p class="key">Cypress commands are lines on a list that is worked through later, so no await and no elements in variables. WebdriverIO combines the official language with built-in waiting.</p>
''', qa=['Cypress', 'WebdriverIO'], qa_why='Cypress is widely used by front end teams and its command queue works differently from every other tool.',
        kw=['Cypress', 'cy.get', 'cy.contains', 'cy.intercept', 'cy.wait', 'alias', 'custom command', 'should', 'command queue', 'WebdriverIO', 'wdio', '$', '$$', 'Appium']),
    part('scenario', '🎬', 'Real world scenario: a UI suite in CI', '''
<h3>Four inspectors for one building</h3>
<p>If one inspector has to check a building with forty floors, it takes all day. Four inspectors with ten floors each are finished in two hours. If the first finds a fault on floor 3, the others should not go home. Otherwise you learn about floor 27 only next week.</p>
<div class="scenario"><b>The situation</b>The team wants every pull request checked by the browser suite in under ten minutes, with a report anyone can open when something fails.</div>
[[ci]]
<p>The file does exactly this. <code>matrix</code> with four shards starts four machines, and each takes a quarter of the tests. This is called <b>sharding</b>. <code>fail-fast: false</code> keeps the others working if one of them has already found something. And the report is uploaded in any case, unless somebody has stopped the run.</p>
<p>The report contains the recordings of the failed tests. Whoever sees a red cross in the morning opens it and leafs through what the browser saw.</p>
<div class="qa-box">A healthy UI suite: tests independent of each other, data created through the API rather than the UI, stable locators, no fixed sleeps, network mocks only for edge cases, flaky tests tracked and fixed within days, and the slowest tests reviewed every sprint.</div>
<p>In this list there is one sentence that saves more time than all the others: create the data through the interface of the server and not by clicking. If a test wants to check whether an order can be cancelled, it first needs an order. Clicking it together takes 20 seconds and can fail in ten places. With one request it is there in 50 milliseconds.</p>
<h3>A second example: the ferry timetable of Lastovo</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Petra and Dinko look after the website of a small ferry company for the island of Lastovo. You can see the timetable there and reserve a place for a car. Before each summer they click through everything by hand, for two whole days, with a list on paper.</p>
<p>Dinko writes the first automatic tests. After a week there are thirty. After two weeks he switches them off again. Every morning four or five are red, and it is never the same ones. &ldquo;The page is all right,&rdquo; he says, &ldquo;it is the tests.&rdquo;</p>
<p>Petra looks at them with him. In nineteen of the thirty tests there is a <code>sleep(3000)</code>. On his computer that was enough. On the build machine the timetable sometimes takes four seconds. So they throw out every sleep and instead wait for the row with the departure at 14:30. In eight tests a button is described with &ldquo;the fourth in the table&rdquo;. In May a new departure was added, and since then the fourth has been a different one. Now it says: the row with 14:30, and in it the button &ldquo;Reserve&rdquo;.</p>
<p>A last one stays red, about once in fifty runs. They have it run a hundred times and look at the recording. The page shows the button before it has loaded how many places are left. Whoever clicks very quickly gets the message &ldquo;sold out&rdquo;, although there are eleven places. This was not a mistake of the test. Customers with a fast finger had had this as well, and three had written an angry letter. Nobody had been able to explain it.</p>
<p>This summer they no longer click for two days. They still go through the page once by hand, for an hour. In doing so Petra notices that the yellow writing cannot be read in sunlight. No test would have told her that.</p>
<h3>A wrong belief: then we automate everything</h3>
<p>Browser tests are the most expensive tests there are. They are slow, they need care, and they break when somebody moves a button. Take them for the few paths that must never break: log in, search, buy, pay. The many small rules belong further down, in the tests from {{ch:js-unit-testing}} and {{ch:js-api-testing}}. And looking at it with your own eyes remains, for a program does not notice that something is ugly.</p>
<p class="key">Split the suite over several machines, let all of them finish and always keep the report. Create data through the interface, and use the browser only for what has to be seen.</p>
<h3>What you should take with you</h3>
<p>The four tools sit in different places, and from that follow their peculiarities. Describe things as people see them. Wait for the bus and not for the clock. Pull the plug yourself in order to see the emergency lights. Write the pastry down once. Take a creaking step seriously. And send four inspectors through the building, but only to the floors that matter.</p>
<p>Something for today: take a test of yours that contains a fixed pause, and replace it by waiting for something visible. If you do not have any tests yet, go through a page you like and write down for five elements how you would describe them to a person on the telephone. These are your first locators.</p>
''', qa=True, kw=['CI', 'GitHub Actions', 'shard', 'matrix', 'HTML report', 'trace', 'artifact', 'playwright install', 'pipeline', 'flaky tests', 'test strategy']),
]

DG = {
    'drivers': {'t': 'How each tool reaches the browser', 'w': 900, 'h': 320,
                'n': [['pw', 20, 20, 190, 56, 'Playwright test', {'c': 2}], ['se', 20, 130, 190, 56, 'Selenium test', {'c': 1}], ['cy', 20, 240, 190, 56, 'Cypress test', {'c': 3}],
                      ['cdp', 300, 20, 220, 56, 'CDP or Playwright protocol', {'c': 0, 'sh': 'pill', 'i': 'One fast, two way connection. Events such as network calls flow back to the test.'}],
                      ['drv', 300, 130, 220, 56, 'chromedriver', {'c': 0, 'sub': 'W3C WebDriver over HTTP', 'i': 'Each command is an HTTP request to the driver, which then controls the browser.'}],
                      ['inb', 300, 240, 220, 56, 'runs inside the page', {'c': 0, 'sh': 'pill', 'i': 'The test code is loaded into the browser next to the app.'}],
                      ['br', 640, 110, 230, 100, 'Browser', {'c': 4, 'sh': 'screen', 'sub': 'your web app'}]],
                'e': [['pw', 'cdp'], ['cdp', 'br'], ['se', 'drv'], ['drv', 'br'], ['cy', 'inb'], ['inb', 'br']],
                'st': [[['pw', 'cdp', 'br', 'pw>cdp', 'cdp>br'], 'Playwright keeps one connection open and hears every event, which makes auto-waiting and network control cheap.'],
                       [['se', 'drv', 'br', 'se>drv', 'drv>br'], 'Selenium sends standard WebDriver commands to a driver program. It works with every browser vendor, and each command is a round trip.'],
                       [['cy', 'inb', 'br', 'cy>inb', 'inb>br'], 'Cypress runs inside the browser itself, so it sees the app directly but lives within the browser\'s rules, for example one tab at a time.']]},
}

INFO = {'title': 'A robot user with a checklist', 'panels': [
    panel([['e', '🎯'], ['t', 'getByRole("button", { name })', {'b': 1, 'size': 11}]], 'Find', 'Locate elements like a user would.', 'Roles, labels and test ids, filtered to one card.'),
    panel([['e', '⏳'], ['t', 'await expect(...).toHaveText()', {'b': 1, 'size': 11}]], 'Wait', 'Retry until true, never sleep.', 'Selenium needs explicit waits, Playwright and Cypress retry for you.'),
    panel([['e', '🛰️'], ['t', 'page.route(...)', {'b': 1}]], 'Control', 'Mock the network for edge cases.', 'Errors, empty lists and huge values on demand.'),
    panel([['e', '📊'], ['t', 'trace + report', {'b': 1}]], 'Explain', 'Failures come with evidence.', 'Traces, screenshots and flaky reports in CI.')],
    'remember': 'Stable locators, assertions that wait, independent tests and evidence for every failure.'}

REAL = [
    ['🛒', 'Checkout guard', 'An online store runs 30 Playwright journeys on every pull request. A broken coupon field was caught before it cost a weekend of sales.'],
    ['🏦', 'A bank on Selenium', 'A bank keeps 2,000 Selenium tests on a Grid of Chrome, Firefox, Edge and Safari machines because its customers use all four.'],
    ['⚛️', 'A front end team', 'A React team writes Cypress tests next to its components and stubs every API with cy.intercept to test each state of the UI.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter automates a small shop with Playwright and Selenium, shows the same tests in Cypress and WebdriverIO, and covers locators, waits, network control, fixtures, retries and CI.',
        'यह अध्याय एक छोटी shop को Playwright और Selenium से automate करता है, वही tests Cypress और WebdriverIO में दिखाता है।',
        'ಈ ಅಧ್ಯಾಯ ಒಂದು ಚಿಕ್ಕ shop ಅನ್ನು Playwright ಮತ್ತು Selenium ಮೂಲಕ automate ಮಾಡುತ್ತದೆ, ಅದೇ tests Cypress ಮತ್ತು WebdriverIO ನಲ್ಲಿ ತೋರಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ ଏକ ଛୋଟ shop କୁ Playwright ଓ Selenium ରେ automate କରେ, ସେହି tests Cypress ଓ WebdriverIO ରେ ଦେଖାଏ।',
        'يؤتمت هذا الفصل متجرًا صغيرًا باستخدام Playwright وSelenium، ويعرض الاختبارات نفسها في Cypress وWebdriverIO.',
        'Dieses Kapitel automatisiert einen kleinen Shop mit Playwright und Selenium und zeigt dieselben Tests in Cypress und WebdriverIO.'),
    say('tools', 'The tools', 'Playwright talks to the browser over one fast connection, Selenium through a driver program, and Cypress runs inside the browser.',
        'Playwright एक तेज connection से browser से बात करता है, Selenium driver program से, और Cypress browser के अंदर चलता है।',
        'Playwright ಒಂದು ವೇಗದ connection ಮೂಲಕ, Selenium driver program ಮೂಲಕ browser ಜೊತೆ ಮಾತನಾಡುತ್ತವೆ, Cypress browser ಒಳಗೆ ಓಡುತ್ತದೆ.',
        'Playwright ଏକ ଦ୍ରୁତ connection ରେ, Selenium driver program ରେ browser ସହ କଥା ହୁଏ, ଏବଂ Cypress browser ଭିତରେ ଚାଲେ।',
        'يتصل Playwright بالمتصفح عبر اتصال سريع واحد، وSelenium عبر برنامج تشغيل، ويعمل Cypress داخل المتصفح.',
        'Playwright spricht über eine schnelle Verbindung mit dem Browser, Selenium über ein Treiberprogramm, Cypress läuft im Browser.'),
    say('playwright', 'Playwright', 'Locators are looked up again on every use, actions wait for the element, and assertions retry until they pass. Strict mode refuses ambiguous locators.',
        'Locators हर बार फिर से खोजे जाते हैं, actions element का इंतज़ार करते हैं, और assertions pass होने तक retry करते हैं।',
        'Locators ಪ್ರತಿ ಬಾರಿ ಮತ್ತೆ ಹುಡುಕಲ್ಪಡುತ್ತವೆ, actions element ಗಾಗಿ ಕಾಯುತ್ತವೆ, assertions pass ಆಗುವವರೆಗೆ retry ಮಾಡುತ್ತವೆ.',
        'Locators ପ୍ରତ୍ୟେକ ଥର ପୁଣି ଖୋଜାଯାଏ, actions element ପାଇଁ ଅପେକ୍ଷା କରନ୍ତି, assertions pass ପର୍ଯ୍ୟନ୍ତ retry କରନ୍ତି।',
        'يبحث عن المحددات من جديد في كل استخدام، وتنتظر الأفعال العنصر، وتعيد التأكيدات المحاولة حتى تنجح.',
        'Locators werden bei jeder Nutzung neu gesucht, Aktionen warten auf das Element, Assertions wiederholen bis zum Erfolg.'),
    say('network', 'Network', 'page route answers requests with fake data or errors, and wait for request checks what the page sends.',
        'page.route requests का जवाब नकली data या errors से देता है, और waitForRequest जांचता है कि page क्या भेजता है।',
        'page.route requests ಗೆ ನಕಲಿ data ಅಥವಾ errors ಉತ್ತರಿಸುತ್ತದೆ, waitForRequest page ಕಳುಹಿಸುವುದನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        'page.route requests କୁ ନକଲି data କିମ୍ବା errors ରେ ଉତ୍ତର ଦିଏ, waitForRequest page ଯାହା ପଠାଏ ତାହା ଯାଞ୍ଚ କରେ।',
        'يجيب page.route الطلبات ببيانات مزيفة أو أخطاء، ويفحص waitForRequest ما ترسله الصفحة.',
        'page.route beantwortet Anfragen mit Schein-Daten oder Fehlern, waitForRequest prüft, was die Seite sendet.'),
    say('framework', 'Framework', 'Page objects hold the steps, fixtures prepare what a test needs, and retries report flaky tests honestly. Traces show the cause.',
        'Page objects steps रखते हैं, fixtures test की ज़रूरत तैयार करते हैं, और retries flaky tests को ईमानदारी से बताते हैं।',
        'Page objects steps ಇಡುತ್ತವೆ, fixtures test ಗೆ ಬೇಕಾದದ್ದನ್ನು ಸಿದ್ಧಪಡಿಸುತ್ತವೆ, retries flaky tests ಅನ್ನು ಪ್ರಾಮಾಣಿಕವಾಗಿ ತಿಳಿಸುತ್ತವೆ.',
        'Page objects steps ରଖନ୍ତି, fixtures test ର ଆବଶ୍ୟକତା ପ୍ରସ୍ତୁତ କରନ୍ତି, retries flaky tests କୁ ସଚ୍ଚୋଟ ଭାବେ ଜଣାନ୍ତି।',
        'تحفظ كائنات الصفحات الخطوات، وتجهز التجهيزات ما يحتاجه الاختبار، وتبلغ إعادة المحاولة عن الاختبارات المتقلبة بصدق.',
        'Page Objects halten die Schritte, Fixtures bereiten vor, Wiederholungen melden wackelige Tests ehrlich.'),
    say('selenium', 'Selenium', 'Selenium sends each command to a driver program. Await every call and use explicit waits for anything that appears later.',
        'Selenium हर command driver program को भेजता है। हर call को await करें और बाद में आने वाली चीज़ों के लिए explicit waits इस्तेमाल करें।',
        'Selenium ಪ್ರತಿ command ಅನ್ನು driver program ಗೆ ಕಳುಹಿಸುತ್ತದೆ. ಪ್ರತಿ call await ಮಾಡಿ, explicit waits ಬಳಸಿ.',
        'Selenium ପ୍ରତ୍ୟେକ command driver program କୁ ପଠାଏ। ପ୍ରତ୍ୟେକ call await କରନ୍ତୁ ଏବଂ explicit waits ବ୍ୟବହାର କରନ୍ତୁ।',
        'يرسل Selenium كل أمر إلى برنامج تشغيل. انتظر كل استدعاء واستخدم الانتظار الصريح لكل ما يظهر لاحقًا.',
        'Selenium schickt jeden Befehl an ein Treiberprogramm. Jeden Aufruf awaiten und explizite Wartezeiten nutzen.'),
    say('cypress', 'Cypress', 'Cypress queues commands and retries them inside the browser, so you never await them. WebdriverIO wraps WebDriver with built in waiting.',
        'Cypress commands को queue करता है और browser के अंदर retry करता है, इसलिए उन्हें कभी await न करें।',
        'Cypress commands ಅನ್ನು queue ಮಾಡಿ browser ಒಳಗೆ retry ಮಾಡುತ್ತದೆ, ಆದ್ದರಿಂದ ಅವನ್ನು await ಮಾಡಬೇಡಿ.',
        'Cypress commands କୁ queue କରି browser ଭିତରେ retry କରେ, ତେଣୁ ସେଗୁଡ଼ିକୁ await କରନ୍ତୁ ନାହିଁ।',
        'يضع Cypress الأوامر في طابور ويعيد محاولتها داخل المتصفح، فلا تنتظرها أبدًا. ويغلف WebdriverIO بروتوكول WebDriver مع انتظار مدمج.',
        'Cypress reiht Befehle ein und wiederholt sie im Browser, daher nie await. WebdriverIO umhüllt WebDriver mit eingebautem Warten.'),
    say('scenario', 'Scenario', 'Split the suite into shards across machines, let every shard finish, and keep the report and traces for every run.',
        'Suite को machines में shards में बांटें, हर shard पूरा होने दें, और हर run की report और traces रखें।',
        'Suite ಅನ್ನು machines ನಲ್ಲಿ shards ಆಗಿ ವಿಭಜಿಸಿ, ಪ್ರತಿ shard ಮುಗಿಯಲಿ, report ಮತ್ತು traces ಇಡಿ.',
        'Suite କୁ machines ରେ shards ରେ ବାଣ୍ଟନ୍ତୁ, ପ୍ରତ୍ୟେକ shard ଶେଷ ହେବାକୁ ଦିଅନ୍ତୁ, report ଓ traces ରଖନ୍ତୁ।',
        'قسّم المجموعة على الأجهزة، ودع كل جزء ينتهي، واحتفظ بالتقرير والآثار لكل تشغيل.',
        'Teile die Suite auf Maschinen auf, lass jeden Teil fertig laufen und behalte Bericht und Traces.'),
    say('practice', 'Hands-on', 'Practise choosing a locator, writing a wait helper, a locator filter and a flaky test detector.',
        'Locator चुनना, wait helper लिखना, locator filter और flaky test detector का अभ्यास करें।',
        'Locator ಆಯ್ಕೆ, wait helper, locator filter ಮತ್ತು flaky test detector ಅಭ್ಯಾಸ ಮಾಡಿ.',
        'Locator ବାଛିବା, wait helper, locator filter ଓ flaky test detector ଅଭ୍ୟାସ କରନ୍ତୁ।',
        'تدرب على اختيار المحدد وكتابة دالة انتظار ومرشح محددات وكاشف للاختبارات المتقلبة.',
        'Übe Locator-Wahl, einen Warte-Helfer, einen Locator-Filter und einen Erkenner für wackelige Tests.'),
]

QUIZ = [
    quiz('e', 'Which Playwright locator is preferred for a button labelled "Sign in"?', ['page.getByRole("button", { name: "Sign in" })', 'page.locator("form > button:nth-child(3)")', 'page.locator("//html/body/form/button")', 'page.locator(".btn")'], 0, 'What does a user see?', 'Role and accessible name survive layout and style changes.'),
    quiz('e', 'Which tool runs its test code inside the browser?', ['Cypress', 'Selenium', 'Playwright', 'WebdriverIO'], 0, 'Same loop as the app.', 'Cypress loads the test into the browser next to the application.'),
    quiz('e', 'What does await expect(locator).toHaveText("2") do when the text is still "1"?', ['Keeps retrying until it becomes "2" or times out', 'Fails at once', 'Waits a fixed 5 seconds', 'Throws a syntax error'], 0, 'Web first assertions.', 'It polls the page until the condition is met, up to the timeout.'),
    quiz('m', 'In Selenium, the product list appears after 600 ms. What should you use?', ['driver.wait(until.elementLocated(...))', 'A fixed sleep of 1 second', 'Nothing, Selenium waits by itself', 'driver.refresh()'], 0, 'Explicit waits.', 'Selenium does not auto-wait, so wait for the exact condition you need.'),
    quiz('m', 'What does strict mode in Playwright do?', ['Fails when a locator matches more than one element', 'Makes tests run slower', 'Turns on JavaScript strict mode', 'Blocks network calls'], 0, 'Ambiguity.', 'It refuses to guess which element you meant.'),
    quiz('m', 'Why use page.route in a UI test?', ['To return fake data or errors for edge cases', 'To change the page URL', 'To speed up the browser', 'To log in'], 0, 'Control the network.', 'It lets you test error and empty states without breaking the real backend.'),
    quiz('h', 'A Playwright test failed once, then passed on retry. How is it reported?', ['As flaky', 'As passed, with no trace', 'As failed', 'It is hidden'], 0, 'Honest reporting.', 'Playwright marks it flaky so the team can investigate.'),
    quiz('h', 'Why do you never write await before cy.get in Cypress?', ['Commands are queued, not promises', 'Cypress has no async code', 'await is slower', 'It is not allowed in JavaScript'], 0, 'Command queue.', 'Cypress schedules commands and runs them in order itself.'),
    quiz('h', 'What does a Playwright fixture defined with test.extend give a test?', ['A ready made object, such as a logged in page object, with clean up after', 'A faster browser', 'A mock server', 'Retries'], 0, 'Set up and tear down.', 'Code before use() prepares, code after use() cleans up.'),
    quiz('x', 'Why mix implicit and explicit waits in Selenium carefully?', ['Their timeouts can stack and make waits unpredictable', 'Implicit waits are deprecated', 'Explicit waits only work in Chrome', 'They cannot be mixed in JavaScript'], 0, 'Two waiting mechanisms.', 'The Selenium docs advise not to mix them because of unpredictable wait times.'),
    quiz('x', 'Which statement about locators in Playwright is true?', ['A locator is resolved again on every use, so it never goes stale', 'A locator holds one element forever', 'Locators only work with CSS', 'A locator throws if the element is not there yet'], 0, 'Recipe, not element.', 'This is why Playwright avoids the stale element errors common in Selenium.'),
    quiz('x', 'fail-fast: false in a CI matrix means?', ['Every shard runs to the end even if one fails', 'Tests never fail', 'The job retries forever', 'Shards share one machine'], 0, 'See all failures.', 'Otherwise one failing shard cancels the others and hides their results.'),
]

CALC = [
    calc('e', 'A suite has 240 UI tests of 30 seconds each. How many minutes does it take on one worker?', '120', 'Seconds to minutes.', ['<span class="eq">240 × 30 = 7200</span> s', '<span class="eq">7200 ÷ 60 = 120</span> min']),
    calc('e', 'The same suite split over 4 shards. How many minutes?', '30', 'Divide.', ['<span class="eq">120 ÷ 4 = 30</span>']),
    calc('m', 'Two Desk lamps at ₹1,299. What total should the cart show, without the symbol and commas?', '2598', 'Multiply.', ['<span class="eq">2 × 1299 = 2598</span>, shown as ₹2,598.']),
    calc('m', 'A fixed sleep of 3 s is used 50 times, but the page is ready after 0.8 s on average. How many seconds are wasted per run?', '110', 'Waste per sleep times count.', ['<span class="eq">3 − 0.8 = 2.2</span>', '<span class="eq">2.2 × 50 = 110</span>']),
    calc('h', 'A test passes 47 times out of 50 runs with --repeat-each=50. What is its failure rate in percent?', '6', '3 failures out of 50.', ['<span class="eq">3 ÷ 50 × 100 = 6</span>']),
    calc('h', 'With a failure rate of 6% per test and retries: 1, what is the chance a run still fails? Give the percent with one decimal.', '0.4', 'Both attempts must fail.', ['<span class="eq">0.06 × 0.06 = 0.0036</span>', 'That is 0.36%, about 0.4%.'], alt=['0.36']),
    calc('x', 'A suite has 200 tests, each with a 1% chance of a random failure. What is the chance, in percent rounded to a whole number, that at least one fails?', '87', 'One minus the chance that all pass.', ['<span class="eq">0.99<sup>200</sup> ≈ 0.134</span>', '<span class="eq">1 − 0.134 = 0.866</span>, about 87%.']),
    calc('x', 'Three projects (chromium, firefox, webkit) times 4 shards. How many CI jobs?', '12', 'Multiply.', ['<span class="eq">3 × 4 = 12</span>']),
]

EX = [
    ex('pick', 'e', 'Pick the best locator', '<p>Write <code>bestLocator(el)</code> for an element description like <code>{ role, name, testId, id, css }</code> (any may be missing). Return a Playwright locator string in this order of preference: <code>getByRole("role", { name: "name" })</code> when both role and name exist, then <code>getByTestId("x")</code>, then <code>locator("#id")</code>, then <code>locator("css")</code>.</p>',
       'function bestLocator(el) {\n  \n}\n',
       [('bestLocator({ role: "button", name: "Sign in", id: "go" })', 'getByRole("button", { name: "Sign in" })'), ('bestLocator({ role: "button", testId: "buy" })', 'getByTestId("buy")'),
        ('bestLocator({ id: "total", css: "output" })', 'locator("#total")'), ('bestLocator({ css: ".card .price" })', 'locator(".card .price")')],
       'function bestLocator(el) {\n  if (el.role && el.name) return `getByRole("${el.role}", { name: "${el.name}" })`;\n  if (el.testId) return `getByTestId("${el.testId}")`;\n  if (el.id) return `locator("#${el.id}")`;\n  return `locator("${el.css}")`;\n}',
       hint='A chain of <code>if</code> checks with early returns, most preferred first.', why='This is the order Playwright and Testing Library recommend, because it follows what users see.'),
    ex('wait', 'm', 'A waitFor helper', '<p>Write <code>async waitFor(check, { timeout = 1000, interval = 20 } = {})</code>. Call <code>check()</code> (it may be async) until it returns a truthy value, and return that value. If the timeout passes first, throw an Error with the message <code>"Timed out after 1000 ms"</code> (with the real timeout).</p>',
       'async function waitFor(check, { timeout = 1000, interval = 20 } = {}) {\n  \n}\n',
       [('(async () => { const start = Date.now(); return await waitFor(() => Date.now() - start > 100 && "ready"); })()', 'ready'),
        ('waitFor(() => false, { timeout: 100 }).catch(e => e.message)', 'Timed out after 100 ms')],
       'async function waitFor(check, { timeout = 1000, interval = 20 } = {}) {\n  const deadline = Date.now() + timeout;\n  while (Date.now() < deadline) {\n    const value = await check();\n    if (value) return value;\n    await new Promise(r => setTimeout(r, interval));\n  }\n  throw new Error(`Timed out after ${timeout} ms`);\n}',
       hint='A loop with a deadline, an <code>await</code> on the check and a short sleep between tries.', why='This is what <code>expect.poll</code>, Selenium waits and Cypress retries all do inside.'),
    ex('filter', 'h', 'filter({ hasText }) for cards', '<p>A page has product cards as objects <code>{ text, buttons }</code>. Write <code>filterCards(cards, hasText)</code> returning the cards whose text contains <code>hasText</code> (a string, case sensitive, or a RegExp). Then write <code>strictOne(list)</code> that returns the only item, or throws <code>"strict mode violation: N elements"</code> when the list does not have exactly one.</p>',
       'function filterCards(cards, hasText) {\n  \n}\n\nfunction strictOne(list) {\n  \n}\n',
       [('filterCards([{ text: "Gel pen ₹20" }, { text: "Coffee mug ₹199" }], "mug").length', 1), ('filterCards([{ text: "Gel pen" }, { text: "Fountain pen" }], /pen$/).length', 2),
        ('strictOne([{ text: "a" }]).text', 'a'), ('(() => { try { strictOne([1, 2]); } catch (e) { return e.message; } })()', 'strict mode violation: 2 elements')],
       'function filterCards(cards, hasText) {\n  return cards.filter(c => (hasText instanceof RegExp ? hasText.test(c.text) : c.text.includes(hasText)));\n}\n\nfunction strictOne(list) {\n  if (list.length !== 1) throw new Error(`strict mode violation: ${list.length} elements`);\n  return list[0];\n}',
       hint='<code>instanceof RegExp</code> tells the two kinds of filter apart.', why='Filtering, then insisting on exactly one match, is how Playwright keeps a test from clicking the wrong card.'),
    ex('flaky', 'x', 'Find the flaky tests', '<p>Write <code>flakyReport(runs)</code>. <code>runs</code> is a list of runs, each an object from test name to <code>"passed"</code> or <code>"failed"</code>. Return the names of tests that both passed and failed at least once, sorted, each with its failure rate in percent rounded to a whole number, like <code>"checkout (33%)"</code>.</p>',
       'function flakyReport(runs) {\n  \n}\n',
       [('flakyReport([{ login: "passed", checkout: "failed", search: "failed" }, { login: "passed", checkout: "passed", search: "failed" }, { login: "passed", checkout: "passed", search: "failed" }])', ['checkout (33%)']),
        ('flakyReport([{ a: "failed", b: "passed" }, { a: "passed", b: "failed" }])', ['a (50%)', 'b (50%)']), ('flakyReport([])', [])],
       'function flakyReport(runs) {\n  const stats = {};\n  for (const run of runs) {\n    for (const [name, status] of Object.entries(run)) {\n      stats[name] ??= { passed: 0, failed: 0 };\n      stats[name][status]++;\n    }\n  }\n  return Object.entries(stats)\n    .filter(([, s]) => s.passed > 0 && s.failed > 0)\n    .map(([name, s]) => `${name} (${Math.round((s.failed / (s.passed + s.failed)) * 100)}%)`)\n    .sort();\n}',
       hint='Count passes and failures per test first, then keep the ones with some of each.', why='A test that always fails is broken, not flaky. Only mixed results point at timing, data or environment problems.'),
]

T = {
    'slug': 'js-ui-automation', 'title': 'UI Automation: Playwright, Selenium, Cypress and WebdriverIO', 'short': 'UI automation', 'emoji': '🎭', 'module': MODULE, 'minutes': 26,
    'lead': 'Drive a real browser against a small demo shop. Playwright locators, auto-waiting assertions, strict mode, network mocking, page objects, fixtures and retries, all run for real, Selenium WebDriver with explicit waits and a page object, run for real in Chrome, plus the same tests in Cypress and WebdriverIO and a sharded CI set up.',
    'desc': 'Playwright, Selenium WebDriver, Cypress and WebdriverIO: locators, waits, strict mode, network mocking, page objects, fixtures, retries, flaky tests, traces and CI.',
    'summary': 'How each tool reaches the browser, a Playwright suite with role based locators and web first assertions, a strict mode failure, page.route for errors and fake data, waitForRequest, a page object with a fixture, retries that report flaky tests, the Playwright command line, Selenium WebDriver with Mocha, explicit waits, XPath and screenshots, the same tests in Cypress and WebdriverIO, and a sharded GitHub Actions workflow.',
    'keywords': ['UI automation', 'end to end', 'Playwright', 'Selenium', 'WebDriver', 'Cypress', 'WebdriverIO', 'locator', 'getByRole', 'auto-waiting', 'explicit wait', 'strict mode', 'page.route', 'cy.intercept', 'page object', 'fixture', 'retries', 'flaky', 'trace', 'shard', 'CI'],
    'qa_intro': 'The Playwright and Selenium tests on this page ran in a real Chromium against the demo shop when the page was built. Cypress is shown with the same tests so you can compare.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
