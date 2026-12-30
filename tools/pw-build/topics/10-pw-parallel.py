from pkit import part, say, quiz, calc, panel, four, one, js, ts, py, jv, shown, table, tip, by, pom

MODULE = ('🧪', 'The test runner', 'pw-runner', 'Organising, configuring and running tests: tags, parameters, config, fixtures and hooks, parallel runs, retries, timeouts and sharding.')

JAVA_TRIM = [(r'(?ms)^\tat .*?(?=^\[INFO\]|^\[ERROR\]|^\[WARNING\]|^Run \d|\Z)', ''), (r'(?m)^\[ERROR\] (Please refer|To see the full|Re-run Maven|For more information|-> \[Help|\s*$).*\n?', ''),
             (r'(?m)^\[ERROR\] Failed to execute goal.*\n', ''), (r'(?ms)^\[INFO\] \n\[INFO\] Results:.*?(?=^\[ERROR\] Tests run:|^\[WARNING\] Tests run:)', '')]

# ---------- the shop tests every example in this chapter runs ----------
PAR_CONFIG = '''import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  reporter: 'list',
  fullyParallel: true,              // every test can run at the same time as any other
  workers: 2,                       // two worker processes, each with its own browser
  use: { baseURL: 'http://localhost:4173' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});'''

PAR_PRODUCTS_TS = '''import { test, expect } from '@playwright/test';

test('shows five products', async ({ page }, testInfo) => {
  console.log(`${testInfo.title} on worker ${testInfo.parallelIndex}`);
  await page.goto('/products');
  await expect(page.getByRole('listitem')).toHaveCount(5);
});

test('finds the lamp', async ({ page }, testInfo) => {
  console.log(`${testInfo.title} on worker ${testInfo.parallelIndex}`);
  await page.goto('/products');
  await page.getByPlaceholder('Search products').fill('lamp');
  await expect(page.getByRole('listitem')).toHaveCount(1);
});'''

PAR_ORDERS_TS = '''import { test, expect } from '@playwright/test';

test('page 1 shows five orders', async ({ page }, testInfo) => {
  console.log(`${testInfo.title} on worker ${testInfo.parallelIndex}`);
  await page.goto('/orders');
  await expect(page.getByRole('row')).toHaveCount(6);        // a header row and five orders
});

test('page 2 is the last page', async ({ page }, testInfo) => {
  console.log(`${testInfo.title} on worker ${testInfo.parallelIndex}`);
  await page.goto('/orders');
  await page.getByRole('button', { name: 'Next' }).click();
  await expect(page.getByText('Page 2 of 2')).toBeVisible();
});'''

PAR_PRODUCTS_PY = '''from playwright.sync_api import Page, expect


def test_shows_five_products(page: Page):
    page.goto("/products")
    expect(page.get_by_role("listitem")).to_have_count(5)


def test_finds_the_lamp(page: Page):
    page.goto("/products")
    page.get_by_placeholder("Search products").fill("lamp")
    expect(page.get_by_role("listitem")).to_have_count(1)'''

PAR_ORDERS_PY = '''from playwright.sync_api import Page, expect


def test_page_1_shows_five_orders(page: Page):
    page.goto("/orders")
    expect(page.get_by_role("row")).to_have_count(6)        # a header row and five orders


def test_page_2_is_the_last_page(page: Page):
    page.goto("/orders")
    page.get_by_role("button", name="Next").click()
    expect(page.get_by_text("Page 2 of 2")).to_be_visible()'''

JUNIT_PARALLEL = '''# Run test classes at the same time, on 2 threads. Tests inside one class stay in order.
junit.jupiter.execution.parallel.enabled = true
junit.jupiter.execution.parallel.mode.default = same_thread
junit.jupiter.execution.parallel.mode.classes.default = concurrent
junit.jupiter.execution.parallel.config.strategy = fixed
junit.jupiter.execution.parallel.config.fixed.parallelism = 2'''

PAR_PRODUCTS_JAVA = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class ProductsTest {
  @Test
  void showsFiveProducts(Page page) {
    System.out.println("showsFiveProducts on " + Thread.currentThread().getName());
    page.navigate("/products");
    assertThat(page.getByRole(AriaRole.LISTITEM)).hasCount(5);
  }

  @Test
  void findsTheLamp(Page page) {
    System.out.println("findsTheLamp on " + Thread.currentThread().getName());
    page.navigate("/products");
    page.getByPlaceholder("Search products").fill("lamp");
    assertThat(page.getByRole(AriaRole.LISTITEM)).hasCount(1);
  }
}'''

PAR_ORDERS_JAVA = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class OrdersTest {
  @Test
  void pageOneShowsFiveOrders(Page page) {
    System.out.println("pageOneShowsFiveOrders on " + Thread.currentThread().getName());
    page.navigate("/orders");
    assertThat(page.getByRole(AriaRole.ROW)).hasCount(6);        // a header row and five orders
  }

  @Test
  void pageTwoIsTheLastPage(Page page) {
    System.out.println("pageTwoIsTheLastPage on " + Thread.currentThread().getName());
    page.navigate("/orders");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Next")).click();
    assertThat(page.getByText("Page 2 of 2")).isVisible();
  }
}'''

# ---------- tests that share data: locks, xdist groups, @ResourceLock ----------
LOCK_TS = '''import { test, expect } from '@playwright/test';

// Both tests count the people in the shop, so they must not run at the same time.
test('add Meera', { lock: 'people' }, async ({ request }) => {
  console.log('add Meera: start');
  const before = (await (await request.get('/api/people')).json()).length;
  await request.post('/api/people', { data: { name: 'Meera', email: 'meera@shop.example' } });
  const after = (await (await request.get('/api/people')).json()).length;
  expect(after).toBe(before + 1);
  console.log('add Meera: done');
});

test('add Chen', { lock: 'people' }, async ({ request }) => {
  console.log('add Chen: start');
  const before = (await (await request.get('/api/people')).json()).length;
  await request.post('/api/people', { data: { name: 'Chen', email: 'chen@shop.example' } });
  const after = (await (await request.get('/api/people')).json()).length;
  expect(after).toBe(before + 1);
  console.log('add Chen: done');
});

test('shows five products', async ({ page }) => {        // no lock, runs alongside
  console.log('products: start');
  await page.goto('/products');
  await expect(page.getByRole('listitem')).toHaveCount(5);
  console.log('products: done');
});'''

LOCK_CONFIG = PAR_CONFIG.replace('workers: 2,                       // two worker processes, each with its own browser',
                                 'workers: 3,')

LOCK_PY = '''import pytest
from playwright.sync_api import Page, expect


# Both tests count the people in the shop. The same group keeps them on one worker, one after the other.
@pytest.mark.xdist_group("people")
def test_add_meera(page: Page):
    before = len(page.request.get("/api/people").json())
    page.request.post("/api/people", data={"name": "Meera", "email": "meera@shop.example"})
    assert len(page.request.get("/api/people").json()) == before + 1


@pytest.mark.xdist_group("people")
def test_add_chen(page: Page):
    before = len(page.request.get("/api/people").json())
    page.request.post("/api/people", data={"name": "Chen", "email": "chen@shop.example"})
    assert len(page.request.get("/api/people").json()) == before + 1


def test_shows_five_products(page: Page):          # no group, runs on any worker
    page.goto("/products")
    expect(page.get_by_role("listitem")).to_have_count(5)'''

JUNIT_LOCK = '''junit.jupiter.execution.parallel.enabled = true
junit.jupiter.execution.parallel.mode.default = same_thread
junit.jupiter.execution.parallel.mode.classes.default = concurrent
junit.jupiter.execution.parallel.config.strategy = fixed
junit.jupiter.execution.parallel.config.fixed.parallelism = 3'''

LOCK_JAVA_MEERA = '''package com.brainy;

import com.google.gson.JsonParser;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.RequestOptions;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.parallel.ResourceLock;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;

@UsePlaywright(ShopOptions.class)
public class AddMeeraTest {
  @Test
  @ResourceLock("people")              // never at the same time as another test holding "people"
  void addMeera(Page page) {
    System.out.println("add Meera: start");
    int before = JsonParser.parseString(page.request().get("/api/people").text()).getAsJsonArray().size();
    page.request().post("/api/people", RequestOptions.create().setData(Map.of("name", "Meera", "email", "meera@shop.example")));
    int after = JsonParser.parseString(page.request().get("/api/people").text()).getAsJsonArray().size();
    assertEquals(before + 1, after);
    System.out.println("add Meera: done");
  }
}'''

LOCK_JAVA_CHEN = (LOCK_JAVA_MEERA.replace('AddMeeraTest', 'AddChenTest').replace('addMeera', 'addChen')
                  .replace('Meera', 'Chen').replace('meera@', 'chen@'))

LOCK_JAVA_PRODUCTS = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class ProductsTest {
  @Test                                // no lock, runs alongside
  void showsFiveProducts(Page page) {
    System.out.println("products: start");
    page.navigate("/products");
    assertThat(page.getByRole(AriaRole.LISTITEM)).hasCount(5);
    System.out.println("products: done");
  }
}'''

# ---------- retries ----------
RETRY_CONFIG = '''import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  reporter: 'list',
  retries: 2,                       // a failed test gets up to 2 more tries
  use: { baseURL: 'http://localhost:4173' },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});'''

RETRY_TS = '''import { test, expect } from '@playwright/test';

test('the offer shows up', async ({ page }, testInfo) => {
  console.log(`attempt ${testInfo.retry + 1}`);
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Load offers' }).click();
  // Flaky on purpose: the first try waits only 0.5 s, but the offer needs 1.2 s.
  const wait = testInfo.retry === 0 ? 500 : 5_000;
  await expect(page.getByTestId('offer')).toBeVisible({ timeout: wait });
});'''

RETRY_PY = '''from playwright.sync_api import Page, expect


def test_the_offer_shows_up(page: Page, request):
    attempt = request.node.execution_count          # set by pytest-rerunfailures
    print(f"\\nattempt {attempt}")
    page.goto("/widgets")
    page.get_by_role("button", name="Load offers").click()
    # Flaky on purpose: the first try waits only 0.5 s, but the offer needs 1.2 s.
    wait = 500 if attempt == 1 else 5_000
    expect(page.get_by_test_id("offer")).to_be_visible(timeout=wait)'''

RETRY_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import com.microsoft.playwright.assertions.LocatorAssertions;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.*;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

// Surefire reruns this class from the start, so it opens and closes Playwright itself.
public class OfferTest {
  private static int attempt = 0;      // the rerun happens in the same JVM
  static Playwright playwright;
  static Browser browser;
  BrowserContext context;
  Page page;

  @BeforeAll
  static void launch() {
    playwright = Playwright.create();
    browser = playwright.chromium().launch();
  }

  @BeforeEach
  void newPage() {
    context = browser.newContext(new Browser.NewContextOptions().setBaseURL("http://localhost:4173"));
    page = context.newPage();
  }

  @Test
  void theOfferShowsUp() {
    attempt++;
    System.out.println("attempt " + attempt);
    page.navigate("/widgets");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Load offers")).click();
    // Flaky on purpose: the first try waits only 0.5 s, but the offer needs 1.2 s.
    double wait = attempt == 1 ? 500 : 5_000;
    assertThat(page.getByTestId("offer")).isVisible(new LocatorAssertions.IsVisibleOptions().setTimeout(wait));
  }

  @AfterEach
  void closeContext() {
    context.close();
  }

  @AfterAll
  static void close() {
    playwright.close();
  }
}'''

# ---------- timeouts ----------
TIME_CONFIG = '''import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  reporter: 'list',
  timeout: 30_000,                  // each test, with its hooks and fixtures
  expect: { timeout: 5_000 },       // each expect check
  use: {
    baseURL: 'http://localhost:4173',
    actionTimeout: 10_000,          // each click, fill, check and so on
    navigationTimeout: 15_000,      // each goto
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
});'''

TIME_TS = '''import { test, expect } from '@playwright/test';

test('waits long enough for the offer', async ({ page }) => {
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Load offers' }).click();
  await expect(page.getByTestId('offer')).toHaveText('Buy 2 mugs, get 1 free');   // the 5 s default is enough
});

test('gives up too early', async ({ page }) => {
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Load offers' }).click();
  await expect(page.getByTestId('offer')).toBeVisible({ timeout: 1_000 });        // 1 s, but the offer needs 1.2 s
});

test('a slow test gets more time', async ({ page }) => {
  test.slow();                                  // three times the test timeout: 90 s
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Pay now' }).click({ timeout: 3_000 });  // this click only
  await expect(page.getByText('Payment done')).toBeVisible();
});'''

TIME_CONFTEST = '''import pytest
from playwright.sync_api import Page, expect

expect.set_options(timeout=5_000)                   # each expect check


@pytest.fixture(autouse=True)
def timeouts(page: Page):
    page.set_default_timeout(10_000)                # each click, fill, check and so on
    page.set_default_navigation_timeout(15_000)     # each goto'''

TIME_PY = '''from playwright.sync_api import Page, expect


def test_waits_long_enough_for_the_offer(page: Page):
    page.goto("/widgets")
    page.get_by_role("button", name="Load offers").click()
    expect(page.get_by_test_id("offer")).to_have_text("Buy 2 mugs, get 1 free")   # the 5 s default is enough


def test_gives_up_too_early(page: Page):
    page.goto("/widgets")
    page.get_by_role("button", name="Load offers").click()
    expect(page.get_by_test_id("offer")).to_be_visible(timeout=1_000)            # 1 s, but the offer needs 1.2 s


def test_a_click_with_its_own_timeout(page: Page):
    page.goto("/widgets")
    page.get_by_role("button", name="Pay now").click(timeout=3_000)              # this click only
    expect(page.get_by_text("Payment done")).to_be_visible()'''

TIME_JAVA = '''package com.brainy;

import com.microsoft.playwright.Locator;
import com.microsoft.playwright.Page;
import com.microsoft.playwright.assertions.LocatorAssertions;
import com.microsoft.playwright.assertions.PlaywrightAssertions;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.*;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
@Timeout(30)                                          // each test, in seconds
public class TimeoutsTest {
  @BeforeAll
  static void expectTimeout() {
    PlaywrightAssertions.setDefaultAssertionTimeout(5_000);   // each assertThat check
  }

  @BeforeEach
  void timeouts(Page page) {
    page.setDefaultTimeout(10_000);                   // each click, fill, check and so on
    page.setDefaultNavigationTimeout(15_000);         // each navigate
  }

  @Test
  @Order(1)
  void waitsLongEnoughForTheOffer(Page page) {
    page.navigate("/widgets");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Load offers")).click();
    assertThat(page.getByTestId("offer")).hasText("Buy 2 mugs, get 1 free");   // the 5 s default is enough
  }

  @Test
  @Order(2)
  void givesUpTooEarly(Page page) {
    page.navigate("/widgets");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Load offers")).click();
    assertThat(page.getByTestId("offer")).isVisible(new LocatorAssertions.IsVisibleOptions().setTimeout(1_000));
  }

  @Test
  @Order(3)
  void aClickWithItsOwnTimeout(Page page) {
    page.navigate("/widgets");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Pay now")).click(new Locator.ClickOptions().setTimeout(3_000));
    assertThat(page.getByText("Payment done")).isVisible();
  }
}'''

# ---------- sharding ----------
SHARD_CONFIG = PAR_CONFIG.replace("reporter: 'list',", "reporter: 'list',").replace('workers: 2,                       // two worker processes, each with its own browser',
                                                                                  'workers: 1,')

CODES = {
    'workers': four('Four tests, two at a time',
                    java=jv({'ProductsTest.java': PAR_PRODUCTS_JAVA, 'OrdersTest.java': PAR_ORDERS_JAVA,
                             'src/test/resources/junit-platform.properties': JUNIT_PARALLEL},
                            show=['src/test/resources/junit-platform.properties', 'src/test/java/com/brainy/ProductsTest.java', 'src/test/java/com/brainy/OrdersTest.java']),
                    py=py({'test_products.py': PAR_PRODUCTS_PY, 'test_orders.py': PAR_ORDERS_PY}, cmd='pytest -n 2 -v'),
                    js=js({'products.spec.js': PAR_PRODUCTS_TS, 'orders.spec.js': PAR_ORDERS_TS}, config=PAR_CONFIG,
                          show=['playwright.config.js', 'tests/products.spec.js', 'tests/orders.spec.js']),
                    ts=ts({'products.spec.ts': PAR_PRODUCTS_TS, 'orders.spec.ts': PAR_ORDERS_TS}, config=PAR_CONFIG,
                          show=['playwright.config.ts', 'tests/products.spec.ts', 'tests/orders.spec.ts']),
                    result='Four tests ran on two workers at once, and the output shows which worker took which test. Each worker has its own browser, and each test still gets its own fresh page, so the tests cannot see each other. In Playwright Test the workers are separate processes. pytest-xdist also starts processes, named gw0 and gw1. JUnit uses threads inside one JVM, so each class gets its own Playwright on its own thread.'),
    'lock': four('Two tests that must not run at the same time',
                 java=jv({'AddMeeraTest.java': LOCK_JAVA_MEERA, 'AddChenTest.java': LOCK_JAVA_CHEN, 'ProductsTest.java': LOCK_JAVA_PRODUCTS,
                          'src/test/resources/junit-platform.properties': JUNIT_LOCK},
                         show=['src/test/java/com/brainy/AddMeeraTest.java', 'src/test/java/com/brainy/ProductsTest.java']),
                 py=py({'test_people.py': LOCK_PY}, cmd='pytest -n 3 --dist loadgroup -v'),
                 js=js({'people.spec.js': LOCK_TS}, config=LOCK_CONFIG),
                 ts=ts({'people.spec.ts': LOCK_TS}, config=LOCK_CONFIG),
                 result='The two tests that count people never overlapped: one finished before the other started, while the products test ran next to them. Playwright Test calls this a test lock (new in version 1.63). JUnit has the same idea in @ResourceLock. pytest-xdist has no lock, but a group sends tests to one worker, which runs them one after the other.'),
    'retry': four('A flaky test that passes on the second try',
                  java=jv({'OfferTest.java': RETRY_JAVA}, cmd='mvn test -Dsurefire.rerunFailingTestsCount=2', replace=JAVA_TRIM),
                  py=py({'test_offer.py': RETRY_PY}, cmd='pytest -v -s --reruns 2'),
                  js=js({'offer.spec.js': RETRY_TS}, config=RETRY_CONFIG),
                  ts=ts({'offer.spec.ts': RETRY_TS}, config=RETRY_CONFIG),
                  result='The first try failed, the retry passed, and the run still passed. Each runner marks the test so you notice: Playwright Test says <b>1 flaky</b>, pytest says <b>1 rerun</b> and Surefire says <b>Flakes: 1</b>. A flaky test is a bug in the test or the app, and the retry only hides it until someone fixes it. In our run, a Surefire rerun of a class that uses @UsePlaywright failed with <b>Playwright connection closed</b>, so the Java version opens and closes Playwright in its own @BeforeAll and @AfterAll.'),
    'timeouts': four('Timeouts that are long enough, and one that is too short',
                     java=jv({'TimeoutsTest.java': TIME_JAVA}, expect='fail', replace=JAVA_TRIM),
                     py=py({'conftest.py': TIME_CONFTEST, 'test_timeouts.py': TIME_PY}, expect='fail', show=['conftest.py', 'tests/test_timeouts.py']),
                     js=js({'timeouts.spec.js': TIME_TS}, config=TIME_CONFIG, expect='fail'),
                     ts=ts({'timeouts.spec.ts': TIME_TS}, config=TIME_CONFIG, expect='fail'),
                     result='The offer appears 1.2 s after the click. The default check waits up to 5 s, so the first test passed. The second test allowed only 1 s and failed, and the error names the timeout it used. The Pay now button is disabled for 1 s, and the click waited for it inside its own 3 s limit.'),
    'shard': four('Split the suite in two, as two CI machines would',
                  java=jv({'ProductsTest.java': PAR_PRODUCTS_JAVA, 'OrdersTest.java': PAR_ORDERS_JAVA}, cmd='mvn test -Dtest=ProductsTest',
                          show=['src/test/java/com/brainy/ProductsTest.java', 'src/test/java/com/brainy/OrdersTest.java']),
                  py=py({'test_products.py': PAR_PRODUCTS_PY, 'test_orders.py': PAR_ORDERS_PY}, cmd='pytest --splits 2 --group 1 -v && pytest --splits 2 --group 2 -v'),
                  js=js({'products.spec.js': PAR_PRODUCTS_TS, 'orders.spec.js': PAR_ORDERS_TS}, config=SHARD_CONFIG,
                        cmd='npx playwright test --shard=1/2 && npx playwright test --shard=2/2'),
                  ts=ts({'products.spec.ts': PAR_PRODUCTS_TS, 'orders.spec.ts': PAR_ORDERS_TS}, config=SHARD_CONFIG,
                        cmd='npx playwright test --shard=1/2 && npx playwright test --shard=2/2'),
                  result='Each command ran half of the suite, the way two CI machines would, one command each. Playwright Test splits with --shard. pytest needs a plugin, and pytest-split is shown here. Maven has no shard option, so teams give each machine its own classes with -Dtest, or its own tags with -Dgroups. The other machine would run mvn test -Dtest=OrdersTest.'),
}

DG = {
    'split': {'t': 'Shards on machines, workers inside each machine', 'w': 900, 'h': 250,
              'n': [['suite', 20, 93, 130, 64, '400 tests', {'c': 5, 'sub': 'the whole suite', 'i': 'The full suite, too slow to run on one machine.'}],
                    ['s1', 190, 20, 150, 64, 'shard 1/2', {'c': 2, 'sub': 'machine A', 'i': 'One CI machine runs --shard=1/2, about half of the tests.'}],
                    ['s2', 190, 166, 150, 64, 'shard 2/2', {'c': 2, 'sub': 'machine B', 'i': 'A second CI machine runs --shard=2/2 at the same time.'}],
                    ['w1', 380, 20, 160, 64, '4 workers', {'c': 1, 'sub': 'on machine A', 'i': 'Inside the machine, workers run tests in parallel, each with its own browser.'}],
                    ['w2', 380, 166, 160, 64, '4 workers', {'c': 1, 'sub': 'on machine B', 'i': 'The second machine has its own workers.'}],
                    ['blob', 580, 93, 140, 64, 'blob reports', {'c': 3, 'sub': 'one per shard', 'i': 'Each shard saves its results as a blob report.'}],
                    ['one', 760, 93, 120, 64, 'one report', {'c': 0, 'sub': 'merge-reports', 'i': 'A last job merges the blob reports into one HTML report.'}]],
              'e': [['suite', 's1'], ['suite', 's2'], ['s1', 'w1'], ['s2', 'w2'], ['w1', 'blob'], ['w2', 'blob'], ['blob', 'one']],
              'st': [[['suite'], 'The suite has 400 tests.'],
                     [['s1', 's2', 'suite>s1', 'suite>s2'], 'Sharding splits it between two machines.'],
                     [['w1', 'w2', 's1>w1', 's2>w2'], 'Each machine runs its half on several workers at once.'],
                     [['blob', 'w1>blob', 'w2>blob'], 'Each shard writes a blob report.'],
                     [['one', 'blob>one'], 'merge-reports joins them into one report for the whole run.']]},
}

PARTS = [
    part('workers', '👷', 'Workers: tests at the same time', '''
<h3>A second till</h3>
<p>Forty people are standing at one till in the supermarket. You can ask the cashier to work faster. That helps a little. Or a second till opens, and a third, and suddenly it goes quickly, although nobody is working faster than before.</p>
<p>A suite with 400 tests that take 2 seconds each needs 800 seconds, so more than 13 minutes. In four queues next to each other it is a bit more than 3. Each till is called a worker. It is a helper of its own with a browser of its own, and it takes one test after another.</p>
<p><div class="viz" data-viz="pwpar"></div></p>
<p>Try it. Here there are four files with three tests each, and together they need 52 seconds. With two workers it takes 36. Now push the workers up to 4: 21 seconds. And now to 6. Still 21! Two of the tills are standing empty. Why? The file &ldquo;checkout&rdquo; alone takes 21 seconds, and it goes to one worker as a whole.</p>
<p>Now tick the box &ldquo;fullyParallel&rdquo;. With four workers it is 15. Because now each test may be taken on its own, and the long file is spread over several tills. This is as if the person with the three full trolleys were allowed to share them out.</p>
[[workers]]
<p>Here is the real thing. Four tests, two workers. In the output you can see who took which. The order is mixed up, and that is right. Nobody waits for the others.</p>
''' + str(table(['', 'Playwright Test', 'pytest', 'JUnit 5'], [
    ['how', 'built in, worker processes', 'the pytest-xdist plugin, worker processes', 'built in, threads in one JVM'],
    ['turn it on', 'on by default, per file', 'pytest -n 4, or -n auto', 'junit-platform.properties'],
    ['how many', 'workers: 4, or --workers=4', '-n 4', 'config.fixed.parallelism = 4'],
    ['tests inside one file', 'in order, unless fullyParallel: true', 'spread over workers', 'in order, unless mode.default = concurrent'],
    ['turn it off', '--workers=1', 'leave out -n', 'parallel.enabled = false'],
])) + '''
<p>The three ways look different, but the question is always the same: how many, and what is one piece of work, a file or a single test?</p>
<p>In the first row you see something that surprises many people: some use processes and others threads. For you there is only one difference that counts. Two processes are like two flats. Whatever is lying on the table in one can&rsquo;t be seen from the other. Two threads are two people in the same flat. If one of them moves the chair, the other falls over. That is why in Java each class needs its own Playwright, while in the other languages it happens by itself.</p>
<p>How many tills should you open? Not a hundred. Each browser needs memory and computing power. If too many are running, they all get slower, and the tests begin to fail because everything takes too long. As a start, take about half as many as your computer has cores. Then try two more. If the time doesn&rsquo;t fall any further, go back.</p>
<p>And think of the other side too. Ten workers are ten customers who are all clicking at the same time. If your test server is a small old computer in the cellar, it will be the first to give up.</p>
''' + str(tip('Playwright Test runs files in parallel and the tests inside a file in order. fullyParallel: true lets every test run on any worker, which balances the load better.', 'tip')) + '''
<p class="key">Workers run tests side by side, each with its own browser. The longest single piece decides when you have finished, so let tests and not whole files be spread. More workers than the machine can carry make everything slower.</p>
''', easy=True, kw=['parallel', 'workers', 'fullyParallel', 'pytest-xdist', '-n', 'junit-platform.properties', 'threads']),

    part('isolation', '🧱', 'Parallel tests must not share data', '''
<h3>Two people and one shopping list</h3>
<p>Two flatmates share a shopping list on the fridge. One of them counts: four things on it. He goes to fetch a bag. In the meantime the other writes &ldquo;milk&rdquo; on it. The first comes back, counts again: five. &ldquo;I haven&rsquo;t written anything! The list is broken!&rdquo;</p>
<p>The list isn&rsquo;t broken. There were two people at the same list.</p>
<p>Each test has its own page and its own cookies. On this side nothing can happen. But behind the page there is a server, and this has only one database. If two tests work with the same customer, the same order or the same file, they stand together at the fridge. And the nasty thing about it: it doesn&rsquo;t happen every time. Only when the second one comes just while the first is fetching the bag. That can be one day in ten.</p>
<p>The best way out is simple: each gets a list of their own. The test creates its own customer, with a name that nobody else has. &ldquo;Customer 7f3a&rdquo; and &ldquo;Customer 91bc&rdquo; never get in each other&rsquo;s way. This is worth more than all the tricks that follow.</p>
<p>How do you make a name that nobody else has? The simplest thing is to put a random piece or the exact time behind it, for example &ldquo;Meera 1767089123&rdquo;. It doesn&rsquo;t look pretty, but it can&rsquo;t collide with anything. And if you find such a customer in the database later, you even know from the number when the test was running. Some people also put the number of the worker into it. That is good for things of which there are only a few: worker 0 always uses the first of the four test accounts, worker 1 the second. Then each has their own, and there is no quarrel.</p>
<p>But sometimes there is only one. One setting that applies to the whole shop. One counter that counts everybody. Then you have to say: these two not at the same time, please.</p>
[[lock]]
<p>Both tests count the people in the shop, add one and count again. It has to be exactly one more. If they ran at the same time, it could be two. So both have the same lock, &ldquo;people&rdquo;. Whoever has the key goes in, the other waits outside. You can see it in the output: Meera starts, Meera is done, only then does Chen start. The third test, about the products, has no lock and simply runs alongside.</p>
<p><div class="only-js only-ts"><p>The lock is quite new in Playwright Test, it came with version 1.63. Before that people put such tests in one file and switched it to &ldquo;one after another&rdquo;.</p></div></p>
<p><div class="only-py"><p>In Python there is no lock but something similar: both tests get the same group name, and all the tests of a group go to the same worker. That one can only do one thing at a time anyway. It only works if you add <code>--dist loadgroup</code>.</p></div></p>
<p><div class="only-java"><p>In JUnit this is called <code>@ResourceLock</code>. You write the same word above both tests, and JUnit makes sure that they don&rsquo;t meet.</p></div></p>
''' + str(tip("Playwright Test also has a serial mode, test.describe.configure({ mode: 'serial' }), where the tests in a file run in order and the rest are skipped after a failure. The Playwright docs advise against it: isolated tests are faster and easier to retry.", 'warn')) + '''
<p>How do you find out whether your tests are standing at the same fridge? Run each one alone. Then all together. If one is green alone and red together with others, then this is it. Another way is to mix up the order. A test that needs another one to have run before is a mistake that is only waiting.</p>
<p class="key">Cookies and pages are separate anyway, data on the server isn&rsquo;t. Give each test its own data with a unique name. Only if there really is just one of something do you lock it, so that two tests don&rsquo;t use it at the same time.</p>
''', kw=['isolation', 'shared state', 'lock', 'ResourceLock', 'xdist_group', 'loadgroup', 'serial']),

    part('retries', '🔁', 'Retries and flaky tests', '''
<h3>The car that starts on the second try</h3>
<p>In the morning you turn the key. Nothing. You turn it again, and it starts. You drive to work. Is the car all right?</p>
<p>It took you to work. But next month, in the rain, at night, it will not start the second time either. A sensible person drives to work and makes an appointment with the garage.</p>
<p>A test that is sometimes red and sometimes green without anybody having changed anything is called flaky. And turning the key again is called a retry.</p>
<p><div class="viz" data-viz="pwretry"></div></p>
<p>Press Run 20 times. With 15 per cent and one retry you will probably see a few yellow ones and hardly any red. Below it says how likely it is that both tries fail: 15 per cent of 15 per cent, so about 2.25. Now put the retries on 0. Suddenly about three of twenty are red. Nothing about the test has changed, only what you see of it.</p>
<p>Why is this so important? Suppose you have 100 tests, and each of them fails in only one out of a hundred cases. That sounds splendid. But the chance that all of them are green is then only about 37 per cent. So two out of three runs are red without anything being broken. After a week nobody looks any more. And when something really is broken, nobody notices it.</p>
[[retry]]
<p>This test is unsteady on purpose. On the first try it waits half a second, but the offer needs 1.2. Red. On the second it waits longer. Green. And now pay attention to the last line: it doesn&rsquo;t say &ldquo;passed&rdquo;, it says &ldquo;flaky&rdquo;. The runner doesn&rsquo;t sweep it under the carpet. The run is green, but there is a yellow note on it.</p>
''' + str(table(['', 'Playwright Test', 'pytest', 'JUnit 5 with Maven'], [
    ['set retries', 'retries: 2, or --retries=2', 'the pytest-rerunfailures plugin, --reruns 2', 'mvn test -Dsurefire.rerunFailingTestsCount=2'],
    ['which try is this', 'testInfo.retry, starts at 0', 'request.node.execution_count, starts at 1', 'not given, count it yourself'],
    ['how it is reported', 'flaky', 'rerun', 'Flakes'],
    ['fail the run on flaky tests', '--fail-on-flaky-tests', 'not built in', 'not built in'],
])) + '''
<p>What is usually behind it? Most of it you already know. A value that was read once instead of a check that waits. Two tests at the same fridge. A fixed pause. Now and then it is the page itself: a button that can already be pressed before the program behind it is ready. A quick customer has the same problem then, and the test was the first to notice.</p>
''' + str(tip('Most teams turn retries on only in CI, for example retries: process.env.CI ? 2 : 0, and keep a list of flaky tests to fix. A retry also records a trace in Playwright Test when trace is on-first-retry, which is often the fastest way to find the cause.', 'pro')) + '''
<p>Make a rule for your team: whoever sees a yellow one writes it on a list. Once a week somebody takes the top one. In this way it stays at three and doesn&rsquo;t become sixty.</p>
<p class="key">A test that is red and green with the same code is flaky. A retry keeps the run going and reports it. The cause is still there, so write it down and repair it.</p>
''', kw=['retries', 'flaky', 'rerun', 'reruns', 'rerunFailingTestsCount', 'testInfo.retry']),

    part('timeouts', '⏱️', 'Timeouts', '''
<h3>The clocks at a conference</h3>
<p>At a conference each speaker has five minutes. The whole morning has three hours. And at noon the building closes, whatever happens. These are three clocks, one inside the other. If a speaker doesn&rsquo;t stop, the small clock rings first. If all the speakers are slow, the large one does.</p>
<p>In a test there are clocks like these as well. Without them a broken test would sit there for ever and wait.</p>
<p><div class="viz" data-viz="pwtime"></div></p>
<p>At the beginning the page needs 7 seconds here, and the test fails. Not because of the large clock of 30 seconds but because of the small one: the check only looks for 5. Push the expect timeout to 8, and it passes. Now set the test timeout to 5. It is red again, although the check would have waited long enough, because this time the clock for the whole test rang first. Read the sentence below the boxes each time. It says which clock rang.</p>
''' + str(table(['Limit', 'Default', 'Playwright Test', 'Python', 'Java'], [
    ['one test', '30 s', 'timeout: 30_000, test.setTimeout(), test.slow()', 'not built in (the pytest-timeout plugin adds it)', 'JUnit @Timeout(30)'],
    ['one expect check', '5 s', 'expect: { timeout: 5_000 }', 'expect.set_options(timeout=5_000)', 'PlaywrightAssertions.setDefaultAssertionTimeout(5_000)'],
    ['one action', 'no limit in Playwright Test, 30 s in the libraries', 'use: { actionTimeout }', 'page.set_default_timeout()', 'page.setDefaultTimeout()'],
    ['one navigation', 'no limit in Playwright Test, 30 s in the libraries', 'use: { navigationTimeout }', 'page.set_default_navigation_timeout()', 'page.setDefaultNavigationTimeout()'],
    ['the whole run', 'no limit', 'globalTimeout', 'not built in', 'not built in'],
])) + '''
<p>Memorise two numbers: 30 seconds for the entire test, 5 for a check. You won&rsquo;t need more in the beginning.</p>
[[timeouts]]
<p>The offer comes after 1.2 seconds. The first test keeps to the usual 5 seconds and passes. The second gives it only 1 second and fails, and in the message it says exactly that: &ldquo;Timeout: 1000ms&rdquo;. The third is about a click that may take up to 3 seconds. It needed one.</p>
<p>When a clock rings, first look at which one it is. &ldquo;Test timeout of 30000ms exceeded&rdquo; means: altogether it took too long, perhaps because of many small things. &ldquo;Timeout 5000ms&rdquo; with a check means: this one thing didn&rsquo;t come.</p>
''' + str(tip('When a check times out, the fix is almost never a bigger number. Ask what the page was waiting for. A longer timeout is right only when the app really is that slow, such as a report that takes 20 s to build.', 'tip')) + '''
<p>And here is the temptation: turning everything up to 60 seconds, then there is peace. But if something is really broken then, each red test needs a whole minute. Fifty of them are nearly an hour in which you are waiting for bad news. Short clocks are kind. They tell you quickly.</p>
<p class="key">The whole test may take 30 seconds, a check looks for 5. Read which clock rang before you change a number. Usually the page is waiting for something else, and not the clock that is too short.</p>
''', kw=['timeout', 'expect timeout', 'actionTimeout', 'navigationTimeout', 'test.slow', 'setTimeout', 'globalTimeout', '@Timeout']),

    part('sharding', '🍕', 'Sharding across machines', '''
<h3>Marking exams with four people</h3>
<p>A teacher has 120 exams on the desk. With both hands she is no faster than with one. So she phones three colleagues. Each takes 30 home. The next morning they put the piles together and write one list.</p>
<p>At some point a computer is full. More workers don&rsquo;t help any more, because it is already panting. Then you take a second computer. This is called sharding: each machine gets a part of the pile.</p>
<div class="viz" data-viz="flow" data-k="split"></div>
<p>Press Play. The pile of 400 is divided into two. On each machine four workers are running. So that makes eight tills in two supermarkets. At the end there are two half reports, and they are put together into one.</p>
[[shard]]
<p>Here both halves run one after the other so that you can see it. In real life the two commands run on two machines at the same time. &ldquo;Part 1 of 2&rdquo; takes two tests, &ldquo;part 2 of 2&rdquo; the other two. No machine needs to know about the other one. Each works out for itself which its share is, and because they calculate in the same way, nothing is forgotten and nothing is done twice.</p>
<p>Why is it divided by number and not by time? Because on the first run nobody knows how long each one takes. Think of the exams again: if one colleague gets the 30 with the long essays, she is still sitting there at midnight while the others have been asleep for a long time. In the end the slowest pile decides. So look at the times of the parts after the first run. If one of them always needs twice as long, then there are a few heavy ones in it, and it pays to split those up.</p>
''' + str(tip('Shards are balanced by test count, not by time. With fullyParallel: true, Playwright Test splits single tests, so the shards come out even. Without it, whole files are split, so keep files a similar size. pytest-split can balance by recorded durations.', 'pro')) + '''
<p>When is it worth it? A second machine also has to be started, the project has to be loaded onto it, the browsers installed. That quickly takes a minute or two. If your tests need four minutes, you gain next to nothing. If they need forty, you gain a lot. First use the workers of one machine properly, and only then fetch the colleagues.</p>
<p>In chapter 18 you will see how the half reports are put together, and in chapter 17 how GitHub starts several machines at the same time.</p>
<h3>A second example: the ferry company of Naxos</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Greek island of Naxos, Eleni and Stavros look after the booking page of a small ferry company. They have 240 tests, and these take 26 minutes. In winter that didn&rsquo;t bother anybody. In May they change something every day.</p>
<p>Stavros switches on eight workers. Four minutes! Then he looks more closely: 31 are red. He starts it again: 27 are red, but different ones. He switches back to one: all green. &ldquo;Parallel doesn&rsquo;t work for us,&rdquo; he says.</p>
<p>Eleni takes one of the red ones and reads it. It books a seat on the boat to Paros and checks that there is one seat fewer. The next one does the same. And the next. All 40 booking tests use the same boat on the same day. As long as they were standing in a queue, nobody noticed. Now eight of them are pulling at one boat.</p>
<p>They give each test a boat of its own, with an invented name. It takes a day and a half. 28 of the 31 are green afterwards.</p>
<p>The other three stay stubborn. They change the general exchange rate, and there is only one of those. These get a lock.</p>
<p>Then there are still two that are red now and then. Stavros would like to set retries to 3. Eleni agrees to 1, and only on the server, and she hangs a sheet of paper on the wall. On it are the two names. For one it is a pause of two seconds. For the other they search for a whole week. In the end it is the page: if you press &ldquo;Book&rdquo; twice quickly, you have two tickets. Eleni looks in the complaints of last summer. There were nine, and to each she had written: &ldquo;You must have clicked twice by mistake.&rdquo;</p>
<p>In June it takes three and a half minutes. &ldquo;We could take a second machine too,&rdquo; says Stavros. &ldquo;For what?&rdquo; asks Eleni. &ldquo;I&rsquo;d only just have got up.&rdquo;</p>
<h3>A wrong belief: running in parallel makes tests unreliable</h3>
<p>It is the other way round. The tests were unreliable before, only nobody could see it, because they were always standing in line in the same order. Side by side the hidden connections come to light. This is unpleasant for a few days. But afterwards you have tests that you can start one at a time, in any order, on any computer. And now and then you find in passing that two real customers would also get in each other&rsquo;s way.</p>
<h3>What you should take with you</h3>
<p>Open a few tills, and let single tests be spread and not whole files. Give each test its own data, and lock only what exists only once. A retry gets you to work, but the car goes to the garage. Know the two clocks, 30 and 5 seconds, and read which one rang. Only when one machine is really full do you take a second.</p>
<p>Something for today: open the animation with the four files again and find out from which number of workers on nothing more is gained, once with and once without the tick. Then explain to somebody why that is so.</p>
<p class="key">Sharding spreads the suite over several machines, and each works out its own share. It is worth it only when one machine is full and the run is long, because each additional machine has to be set up first.</p>
''', kw=['shard', 'sharding', '--shard', 'pytest-split', 'merge-reports', 'blob', 'CI machines']),
]

INFO = {'title': 'Faster runs that stay honest', 'panels': [
    panel([['e', '👷'], ['t', 'workers', {'b': 1}]], 'Workers', 'Tests at the same time.', 'Each with its own browser.'),
    panel([['e', '🔒'], ['t', 'lock', {'b': 1}]], 'Isolation', 'No shared data.', 'Lock what must be shared.'),
    panel([['e', '🔁'], ['t', 'retries', {'b': 1}]], 'Retries', 'Try again on failure.', 'Flaky is still a bug.'),
    panel([['e', '🍕'], ['t', 'shard', {'b': 1}]], 'Shards', 'Split across machines.', 'Merge the reports.')],
    'remember': 'Parallel runs only work when every test can run alone, in any order, next to any other test.'}

REAL = [
    ['⏩', 'Minutes instead of an hour', 'A retail team turns on fullyParallel with 4 workers on each CI machine and splits the run into 2 shards. A suite that took most of an hour now finishes in a few minutes.'],
    ['🎲', 'The test that failed now and then', 'Two tests edit the same customer account. In order they pass, in parallel they fail now and then. Giving each test its own new customer removes the flake for good.'],
    ['📋', 'A flaky list, not a silent retry', 'A payments team keeps retries at 2 in CI, but any test reported as flaky gets a ticket the same day, with the trace from the retry attached.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter makes a suite fast without making it fragile: workers run tests at the same time, locks and groups protect shared data, retries catch flaky tests, timeouts stop hanging tests, and shards split the run across machines.',
        'यह अध्याय suite को तेज़ बनाता है बिना उसे कमज़ोर किए: workers tests को एक साथ चलाते हैं, locks और groups साझा data बचाते हैं, retries flaky tests पकड़ते हैं, timeouts अटके tests रोकते हैं, और shards run को कई machines में बाँटते हैं।',
        'ಈ ಅಧ್ಯಾಯ suite ಅನ್ನು ದುರ್ಬಲಗೊಳಿಸದೆ ವೇಗಗೊಳಿಸುತ್ತದೆ: workers tests ಅನ್ನು ಒಟ್ಟಿಗೆ ನಡೆಸುತ್ತವೆ, locks ಮತ್ತು groups ಹಂಚಿದ data ರಕ್ಷಿಸುತ್ತವೆ, retries flaky tests ಹಿಡಿಯುತ್ತವೆ, timeouts ಸಿಲುಕಿದ tests ನಿಲ್ಲಿಸುತ್ತವೆ, shards run ಅನ್ನು machines ನಡುವೆ ಹಂಚುತ್ತವೆ.',
        'ଏହି ଅଧ୍ୟାୟ suite କୁ ଦୁର୍ବଳ ନକରି ଦ୍ରୁତ କରେ: workers tests କୁ ଏକାସାଙ୍ଗରେ ଚଳାନ୍ତି, locks ଓ groups ବାଣ୍ଟିଥିବା data ରକ୍ଷା କରନ୍ତି, retries flaky tests ଧରନ୍ତି, timeouts ଅଟକିଥିବା tests ବନ୍ଦ କରନ୍ତି, ଏବଂ shards run କୁ machines ମଧ୍ୟରେ ବାଣ୍ଟନ୍ତି।',
        'يجعل هذا الفصل مجموعة الاختبارات سريعة دون أن تصبح هشة: العمال يشغلون الاختبارات معًا، والأقفال والمجموعات تحمي البيانات المشتركة، وإعادة المحاولة تكشف الاختبارات المتقلبة، والمهل توقف الاختبارات العالقة، والتقسيم يوزع التشغيل على عدة أجهزة.',
        'Dieses Kapitel macht eine Testsuite schnell, ohne sie anfällig zu machen: Worker führen Tests gleichzeitig aus, Locks und Gruppen schützen geteilte Daten, Wiederholungen entdecken wackelige Tests, Timeouts stoppen hängende Tests und Shards verteilen den Lauf auf mehrere Maschinen.'),
    say('workers', 'Workers', 'A worker is a process or thread with its own browser. Playwright Test has workers built in, pytest uses pytest-xdist with -n, and JUnit turns on parallel threads in junit-platform.properties.',
        'Worker एक process या thread है जिसका अपना browser होता है। Playwright Test में workers पहले से हैं, pytest में -n के साथ pytest-xdist, और JUnit में junit-platform.properties से parallel threads चालू होते हैं।',
        'Worker ಎಂದರೆ ತನ್ನದೇ browser ಇರುವ process ಅಥವಾ thread. Playwright Test ನಲ್ಲಿ workers ಮೊದಲೇ ಇವೆ, pytest ನಲ್ಲಿ -n ಜೊತೆ pytest-xdist, JUnit ನಲ್ಲಿ junit-platform.properties ಮೂಲಕ parallel threads.',
        'Worker ହେଉଛି ନିଜ browser ଥିବା ଏକ process ବା thread। Playwright Test ରେ workers ପୂର୍ବରୁ ଅଛି, pytest ରେ -n ସହ pytest-xdist, ଏବଂ JUnit ରେ junit-platform.properties ରୁ parallel threads।',
        'العامل عملية أو خيط له متصفحه الخاص. العمال مدمجون في Playwright Test، ويستخدم pytest الإضافة pytest-xdist مع -n، ويشغّل JUnit الخيوط المتوازية من junit-platform.properties.',
        'Ein Worker ist ein Prozess oder Thread mit eigenem Browser. Playwright Test hat Worker eingebaut, pytest nutzt pytest-xdist mit -n, und JUnit schaltet parallele Threads in junit-platform.properties ein.'),
    say('isolation', 'Isolation', 'Tests in parallel must not share data. Give each test its own data. When two tests must share something, a lock in Playwright Test, a ResourceLock in JUnit or an xdist group in pytest keeps them apart.',
        'Parallel tests को data साझा नहीं करना चाहिए। हर test को उसका अपना data दें। जब दो tests को कुछ साझा करना ही हो, तो Playwright Test में lock, JUnit में ResourceLock या pytest में xdist group उन्हें अलग रखता है।',
        'Parallel tests data ಹಂಚಿಕೊಳ್ಳಬಾರದು. ಪ್ರತಿ test ಗೆ ಅದರದೇ data ಕೊಡಿ. ಎರಡು tests ಏನನ್ನಾದರೂ ಹಂಚಿಕೊಳ್ಳಲೇಬೇಕಾದರೆ, Playwright Test ನ lock, JUnit ನ ResourceLock ಅಥವಾ pytest ನ xdist group ಅವುಗಳನ್ನು ಬೇರೆ ಇಡುತ್ತದೆ.',
        'Parallel tests data ବାଣ୍ଟିବା ଉଚିତ ନୁହେଁ। ପ୍ରତି test କୁ ତାର ନିଜ data ଦିଅନ୍ତୁ। ଦୁଇଟି tests କିଛି ବାଣ୍ଟିବାକୁ ପଡିଲେ, Playwright Test ର lock, JUnit ର ResourceLock ବା pytest ର xdist group ସେମାନଙ୍କୁ ଅଲଗା ରଖେ।',
        'يجب ألا تتشارك الاختبارات المتوازية البيانات. أعطِ كل اختبار بياناته الخاصة. وإذا اضطر اختباران إلى مشاركة شيء، فإن القفل في Playwright Test أو ResourceLock في JUnit أو مجموعة xdist في pytest يفصل بينهما.',
        'Parallele Tests dürfen keine Daten teilen. Gib jedem Test eigene Daten. Wenn zwei Tests etwas teilen müssen, hält ein Lock in Playwright Test, ein ResourceLock in JUnit oder eine xdist-Gruppe in pytest sie auseinander.'),
    say('retries', 'Retries', 'A retry runs a failed test again. If it passes, the runner calls it flaky. Retries keep the run green, but a flaky test is still a bug to fix.',
        'Retry fail हुए test को फिर चलाता है। अगर वह pass हो जाए, तो runner उसे flaky कहता है। Retries run को green रखते हैं, पर flaky test फिर भी ठीक करने वाला bug है।',
        'Retry fail ಆದ test ಅನ್ನು ಮತ್ತೆ ನಡೆಸುತ್ತದೆ. ಅದು pass ಆದರೆ runner ಅದನ್ನು flaky ಎನ್ನುತ್ತದೆ. Retries run ಅನ್ನು green ಆಗಿ ಇಡುತ್ತವೆ, ಆದರೆ flaky test ಇನ್ನೂ ಸರಿಪಡಿಸಬೇಕಾದ bug.',
        'Retry fail ହୋଇଥିବା test କୁ ପୁଣି ଚଳାଏ। ଯଦି ଏହା pass ହୁଏ, runner ଏହାକୁ flaky କହେ। Retries run କୁ green ରଖେ, କିନ୍ତୁ flaky test ତଥାପି ଠିକ କରିବାକୁ ଥିବା bug।',
        'إعادة المحاولة تشغّل الاختبار الفاشل مرة أخرى. إذا نجح، يسميه المشغّل متقلبًا. تبقي إعادة المحاولة التشغيل ناجحًا، لكن الاختبار المتقلب يظل خطأ يجب إصلاحه.',
        'Eine Wiederholung führt einen fehlgeschlagenen Test erneut aus. Besteht er dann, nennt der Runner ihn flaky. Wiederholungen halten den Lauf grün, aber ein wackeliger Test bleibt ein Fehler, den man beheben muss.'),
    say('timeouts', 'Timeouts', 'Every wait has a limit: 30 seconds for a test in Playwright Test, 5 seconds for an expect check, and limits for actions and navigation. When a check times out, first ask what the page was waiting for.',
        'हर wait की एक सीमा है: Playwright Test में test के लिए 30 seconds, expect check के लिए 5 seconds, और actions व navigation की सीमाएँ। जब check का समय खत्म हो, पहले पूछें कि page किसका इंतज़ार कर रहा था।',
        'ಪ್ರತಿ wait ಗೆ ಮಿತಿ ಇದೆ: Playwright Test ನಲ್ಲಿ test ಗೆ 30 seconds, expect check ಗೆ 5 seconds, actions ಮತ್ತು navigation ಗೆ ಮಿತಿಗಳು. Check ಸಮಯ ಮೀರಿದಾಗ, page ಯಾವುದಕ್ಕಾಗಿ ಕಾಯುತ್ತಿತ್ತು ಎಂದು ಮೊದಲು ಕೇಳಿ.',
        'ପ୍ରତି wait ର ଏକ ସୀମା ଅଛି: Playwright Test ରେ test ପାଇଁ 30 seconds, expect check ପାଇଁ 5 seconds, ଏବଂ actions ଓ navigation ପାଇଁ ସୀମା। Check ର ସମୟ ସରିଲେ, ପ୍ରଥମେ ପଚାରନ୍ତୁ page କାହା ପାଇଁ ଅପେକ୍ଷା କରୁଥିଲା।',
        'لكل انتظار حد: 30 ثانية للاختبار في Playwright Test، و5 ثوانٍ لفحص expect، وحدود للأفعال والتنقل. عندما تنتهي مهلة فحص، اسأل أولًا عمّا كانت الصفحة تنتظره.',
        'Jedes Warten hat ein Limit: 30 Sekunden für einen Test in Playwright Test, 5 Sekunden für eine expect-Prüfung und Limits für Aktionen und Navigation. Läuft eine Prüfung ab, frag zuerst, worauf die Seite gewartet hat.'),
    say('sharding', 'Sharding', 'Sharding splits the suite between machines. Playwright Test has --shard, pytest uses a plugin such as pytest-split, and Maven runs different classes or tags on each machine. The reports are merged at the end.',
        'Sharding suite को machines में बाँटता है। Playwright Test में --shard है, pytest में pytest-split जैसा plugin, और Maven हर machine पर अलग classes या tags चलाता है। आख़िर में reports जोड़े जाते हैं।',
        'Sharding suite ಅನ್ನು machines ನಡುವೆ ಹಂಚುತ್ತದೆ. Playwright Test ನಲ್ಲಿ --shard ಇದೆ, pytest ನಲ್ಲಿ pytest-split ನಂತಹ plugin, Maven ಪ್ರತಿ machine ನಲ್ಲಿ ಬೇರೆ classes ಅಥವಾ tags ನಡೆಸುತ್ತದೆ. ಕೊನೆಯಲ್ಲಿ reports ಸೇರಿಸಲಾಗುತ್ತದೆ.',
        'Sharding suite କୁ machines ମଧ୍ୟରେ ବାଣ୍ଟେ। Playwright Test ରେ --shard ଅଛି, pytest ରେ pytest-split ପରି plugin, ଏବଂ Maven ପ୍ରତି machine ରେ ଅଲଗା classes ବା tags ଚଳାଏ। ଶେଷରେ reports ଯୋଡାଯାଏ।',
        'التقسيم يوزع مجموعة الاختبارات على الأجهزة. في Playwright Test يوجد ‎--shard، ويستخدم pytest إضافة مثل pytest-split، ويشغّل Maven فئات أو وسومًا مختلفة على كل جهاز. وتُدمج التقارير في النهاية.',
        'Sharding verteilt die Suite auf mehrere Maschinen. Playwright Test hat --shard, pytest nutzt ein Plugin wie pytest-split, und Maven führt auf jeder Maschine andere Klassen oder Tags aus. Am Ende werden die Berichte zusammengeführt.'),
    say('practice', 'Playground labs', 'In the labs you fix a check whose timeout is too short, and give a click its own timeout while the Pay now button is still disabled.',
        'Labs में आप उस check को ठीक करते हैं जिसका timeout बहुत छोटा है, और Pay now button के disabled रहते click को उसका अपना timeout देते हैं।',
        'Labs ನಲ್ಲಿ ತುಂಬಾ ಚಿಕ್ಕ timeout ಇರುವ check ಅನ್ನು ಸರಿಪಡಿಸುತ್ತೀರಿ, ಮತ್ತು Pay now button disabled ಇರುವಾಗ click ಗೆ ಅದರದೇ timeout ಕೊಡುತ್ತೀರಿ.',
        'Labs ରେ ଆପଣ ବହୁତ ଛୋଟ timeout ଥିବା check ଠିକ କରନ୍ତି, ଏବଂ Pay now button disabled ଥିବାବେଳେ click କୁ ତାର ନିଜ timeout ଦିଅନ୍ତି।',
        'في المختبرات تصلح فحصًا مهلته قصيرة جدًا، وتعطي نقرة مهلتها الخاصة بينما زر Pay now ما زال معطلًا.',
        'In den Labs reparierst du eine Prüfung mit zu kurzem Timeout und gibst einem Klick einen eigenen Timeout, solange der Pay-now-Knopf noch deaktiviert ist.'),
]

QUIZ = [
    quiz(1, 'What runs tests at the same time in Playwright Test?', ['hooks', 'workers', 'fixtures', 'shards only'], 1,
         'Each has its own browser.', 'Workers are separate processes that run tests in parallel.'),
    quiz(1, 'How do you run pytest on 4 workers?', ['pytest --workers 4', 'pytest -n 4 with pytest-xdist', 'pytest --parallel', 'pytest -p 4'], 1,
         'The plugin is pytest-xdist.', 'pytest-xdist adds -n, for example -n 4 or -n auto.'),
    quiz(1, 'What is a flaky test?', ['a slow test', 'a test that passes and fails on the same code', 'a skipped test', 'a test without checks'], 1,
         'Same code, different result.', 'Flaky means the result changes between runs without any code change.'),
    quiz(1, 'What is the default expect timeout?', ['1 s', '5 s', '30 s', 'no limit'], 1,
         'Look at the timeouts table.', 'Each expect check retries for up to 5 seconds by default.'),
    quiz(2, 'In Playwright Test, how do tests inside one file run by default?', ['all at once', 'in order, in one worker', 'randomly', 'one per machine'], 1,
         'Files run in parallel, tests inside a file do not.', 'Without fullyParallel, a file runs its tests in order in one worker.'),
    quiz(2, 'Where does JUnit 5 turn on parallel runs?', ['pom.xml only', 'junit-platform.properties', 'playwright.config', '@Parallel on each test'], 1,
         'A properties file in src/test/resources.', 'junit.jupiter.execution.parallel.enabled = true in junit-platform.properties.'),
    quiz(2, 'How does Playwright Test report a test that failed and then passed on retry?', ['passed', 'failed', 'flaky', 'skipped'], 2,
         'Read the retry example.', 'It is counted as flaky, and the run still passes.'),
    quiz(2, 'Two tests change the same customer and fail only in parallel. What is the best fix?', ['more retries', 'a longer timeout', 'give each test its own customer', 'run with one worker'], 2,
         'Remove the shared data.', 'Isolated data removes the cause. Locks or one worker only hide it and slow the run.'),
    quiz(2, 'Which JUnit annotation stops two tests from running at the same time?', ['@Order', '@ResourceLock', '@Timeout', '@Disabled'], 1,
         'It names a shared resource.', '@ResourceLock("people") lets only one test at a time hold that resource.'),
    quiz(3, 'What does --shard=2/3 do?', ['runs 2 of 3 retries', 'runs the second third of the suite', 'uses 2 workers out of 3', 'runs every test twice'], 1,
         'Index over total.', 'It runs shard 2 of 3, the second part of the suite.'),
    quiz(3, 'Which reporter do shards use so their results can be merged?', ['list', 'dot', 'blob', 'line'], 2,
         'Then run merge-reports.', 'Each shard writes a blob report, and npx playwright merge-reports joins them.'),
    quiz(3, 'A check timed out waiting for a button. What should you do first?', ['double every timeout', 'find out why the button did not appear in time', 'add retries', 'add a sleep'], 1,
         'A bigger number usually hides the cause.', 'Find the cause: a wrong locator, a missing step or a real slow page.'),
]

CALC = [
    calc(1, '400 tests take 3 s each, one at a time. How many minutes is that?', 20, '400 × 3 / 60', ['400 × 3 = 1200 s', '1200 / 60 = 20 minutes']),
    calc(1, 'The same 400 tests on 4 workers. About how many minutes now?', 5, '20 / 4', ['20 minutes / 4 workers = 5 minutes']),
    calc(2, 'Split those 400 tests into 2 shards, each with 4 workers. About how many seconds?', 150, '400 × 3 / 8', ['2 × 4 = 8 workers in total', '1200 s / 8 = 150 s']),
    calc(2, 'A test fails twice and passes on the third try. How many retries did it use?', 2, 'tries minus the first', ['3 tries in total', 'the first is not a retry: 3 - 1 = 2']),
    calc(2, 'test.slow() triples the default test timeout of 30 s. How many seconds does the test get?', 90, '30 × 3', ['30 × 3 = 90 s']),
    calc(3, '200 tests, and 6 were flaky last week. What percent is that?', 3, '6 / 200 × 100', ['6 / 200 = 0.03', '× 100 = 3 %']),
    calc(3, 'With --shard=3/4 and 100 tests split evenly, how many tests does shard 3 run?', 25, '100 / 4', ['100 / 4 = 25']),
    calc(3, 'A check waits for an offer that appears after 1.2 s. What is the smallest whole number of seconds that works as its timeout?', 2, 'more than 1.2', ['1 s is too short', '2 s is the smallest whole number above 1.2']),
]

LABS = [
    {'id': 'offerwait', 'title': 'Fix a timeout that is too short', 'name': 'shows the offer',
     'task': 'On <code>/widgets</code> the test clicks <b>Load offers</b>, but the check gives up after 1 second and the offer needs 1.2 seconds. Change the check so it waits long enough, and check the offer says <b>Buy 2 mugs, get 1 free</b>.',
     'goal': 'The offer is on the page and the check passes.', 'start': '/widgets',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('shows the offer', async ({ page }) => {
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Load offers' }).click();
  await expect(page.getByTestId('offer')).toBeVisible({ timeout: 1000 });
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('shows the offer', async ({ page }) => {
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Load offers' }).click();
  await expect(page.getByTestId('offer')).toHaveText('Buy 2 mugs, get 1 free', { timeout: 3000 });
});'''},
     'hint': 'Remove the timeout to use the 5 s default, or give a value above 1200, such as <code>{ timeout: 3000 }</code>. Then check the text with <code>toHaveText</code>.',
     'why': 'The check retries until the offer appears or the time runs out. Any limit above 1.2 s passes. The default 5 s is the usual choice, and a custom value is for pages known to be slow.',
     'check': [["/Buy 2 mugs, get 1 free/.test(ctx.text)", 'The offer is on the page'], ["/Buy 2 mugs, get 1 free/.test(ctx.code)", 'The test checks the offer text']]},
    {'id': 'paytimeout', 'title': 'Give one click its own timeout', 'name': 'pays when the button is ready',
     'task': 'On <code>/widgets</code>, <b>Pay now</b> is disabled for the first second. Click it with its own timeout of 3 seconds, then check that <b>Payment done</b> appears.',
     'goal': 'The payment is done.', 'start': '/widgets',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('pays when the button is ready', async ({ page }) => {
  await page.goto('/widgets');
  // click Pay now with a 3 s timeout, then check the message
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('pays when the button is ready', async ({ page }) => {
  await page.goto('/widgets');
  await page.getByRole('button', { name: 'Pay now' }).click({ timeout: 3000 });
  await expect(page.getByText('Payment done')).toBeVisible();
});'''},
     'hint': "Actions take options too: <code>page.getByRole('button', { name: 'Pay now' }).click({ timeout: 3000 })</code>.",
     'why': 'The click waits until the button is enabled, which takes 1 s, well inside its 3 s limit. No sleep is needed, because waiting for an enabled button is part of every click.',
     'check': [["/Payment done/.test(ctx.text)", 'The payment is done'], ["/3000|3_000/.test(ctx.code)", 'The click has a 3 s timeout']]},
]

T = {
    'slug': 'pw-parallel', 'title': 'Parallel runs, retries, timeouts and sharding', 'short': 'Parallel and retries', 'emoji': '⚡', 'module': MODULE, 'minutes': 24,
    'lead': 'Run hundreds of tests in minutes without making them fragile. Workers run tests side by side, locks protect shared data, retries expose flaky tests, timeouts stop hanging ones, and shards split the run across machines.',
    'desc': 'Workers, fullyParallel, pytest-xdist and JUnit parallel threads, test locks, @ResourceLock and xdist groups, retries with pytest-rerunfailures and Surefire, flaky tests, test, expect, action and navigation timeouts, test.slow, sharding with --shard and pytest-split.',
    'summary': 'Four tests on two workers in each language, two tests kept apart with a lock, a flaky test that passes on retry, the five kinds of timeout with one that is too short, and a suite split into two shards.',
    'keywords': ['parallel', 'workers', 'fullyParallel', 'pytest-xdist', 'ResourceLock', 'lock', 'retries', 'flaky', 'reruns', 'timeout', 'expect timeout', 'actionTimeout', 'shard', 'pytest-split', 'merge-reports'],
    'plain': 'A big suite is slow when tests run one by one. Running them side by side, on one machine or many, makes it fast, as long as the tests do not get in each other\'s way.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'labs': LABS,
}
