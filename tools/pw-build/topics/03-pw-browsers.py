from pkit import part, say, quiz, calc, panel, four, one, js, ts, py, jv, shown, walk, step, table, tip, by, viz, figure

MODULE = ('🌐', 'Browser handling', 'pw-browser', 'Browsers, contexts, pages, devices and tabs, then navigation, frames, dialogs, downloads, uploads and events.')

EXEC_POM = '''<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.brainy</groupId>
  <artifactId>scripts</artifactId>
  <version>1.0.0</version>
  <properties>
    <maven.compiler.release>21</maven.compiler.release>
    <project.build.sourceEncoding>UTF-8</project.build.sourceEncoding>
  </properties>
  <dependencies>
    <dependency>
      <groupId>com.microsoft.playwright</groupId>
      <artifactId>playwright</artifactId>
      <version>1.63.0</version>
    </dependency>
  </dependencies>
  <build>
    <plugins>
      <plugin>
        <groupId>org.codehaus.mojo</groupId>
        <artifactId>exec-maven-plugin</artifactId>
        <version>3.5.1</version>
        <configuration><mainClass>com.brainy.Main</mainClass></configuration>
      </plugin>
    </plugins>
  </build>
</project>'''

MAIN = 'src/main/java/com/brainy/Main.java'
NO_INFO = [(r'(?m)^\[INFO\].*\n', '')]


def script(java, py_code, js_code, ts_code, label, result):
    """A plain script, not a test, in all four languages."""
    return four(label,
                java=jv({MAIN: java}, cmd='mvn -q compile exec:java', pom_xml=EXEC_POM, options=False, replace=NO_INFO),
                py=py({'main.py': py_code}, ini=None, cmd='python main.py'),
                js=js({'main.mjs': js_code}, config=None, cmd='node main.mjs'),
                ts=ts({'main.ts': ts_code}, cmd='node main.ts', shown_cmd='npx tsc -p . && node main.ts'),
                result=result)


LAUNCH_JS = '''import { chromium } from 'playwright';

const browser = await chromium.launch({
  headless: true,      // no window. Use false to watch it work
  slowMo: 100,         // wait 100 ms before every action
  args: ['--lang=en-GB'],
});
console.log('Browser type:', browser.browserType().name());
console.log('Version:', browser.version());
console.log('Connected:', browser.isConnected());
console.log('Contexts so far:', browser.contexts().length);
await browser.close();
console.log('Connected after close:', browser.isConnected());'''

LAUNCH_TS = LAUNCH_JS.replace("import { chromium } from 'playwright';", "import { chromium, type Browser } from 'playwright';").replace('const browser = await', 'const browser: Browser = await')

LAUNCH_PY = '''from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(
        headless=True,      # no window. Use False to watch it work
        slow_mo=100,        # wait 100 ms before every action
        args=["--lang=en-GB"],
    )
    print("Browser type:", browser.browser_type.name)
    print("Version:", browser.version)
    print("Connected:", browser.is_connected())
    print("Contexts so far:", len(browser.contexts))
    browser.close()
    print("Connected after close:", browser.is_connected())'''

LAUNCH_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import java.util.List;

public class Main {
  public static void main(String[] args) {
    try (Playwright playwright = Playwright.create()) {
      Browser browser = playwright.chromium().launch(new BrowserType.LaunchOptions()
          .setHeadless(true)          // no window. Use false to watch it work
          .setSlowMo(100)             // wait 100 ms before every action
          .setArgs(List.of("--lang=en-GB")));
      System.out.println("Browser type: " + browser.browserType().name());
      System.out.println("Version: " + browser.version());
      System.out.println("Connected: " + browser.isConnected());
      System.out.println("Contexts so far: " + browser.contexts().size());
      browser.close();
      System.out.println("Connected after close: " + browser.isConnected());
    }
  }
}'''

ISO_TS = '''import { test, expect } from '@playwright/test';

test('two shoppers in one browser', async ({ browser }) => {
  // Each context is a separate, empty browser profile.
  const ashaContext = await browser.newContext();
  const guestContext = await browser.newContext();
  const asha = await ashaContext.newPage();
  const guest = await guestContext.newPage();

  await asha.goto('/login');
  await asha.getByLabel('Email').fill('asha@shop.example');
  await asha.getByLabel('Password').fill('s3cret');
  await asha.getByRole('button', { name: 'Sign in' }).click();
  await expect(asha.getByText('Hello, Asha')).toBeVisible();

  await guest.goto('/products');
  await expect(guest.getByRole('link', { name: 'Sign in' })).toBeVisible();
  console.log('Asha cookies:', (await ashaContext.cookies()).length);
  console.log('Guest cookies:', (await guestContext.cookies()).length);

  await ashaContext.close();
  await guestContext.close();
});'''

ISO_PY = '''from playwright.sync_api import expect


def test_two_shoppers_in_one_browser(new_context):
    # Each context is a separate, empty browser profile.
    asha_context = new_context()
    guest_context = new_context()
    asha = asha_context.new_page()
    guest = guest_context.new_page()

    asha.goto("/login")
    asha.get_by_label("Email").fill("asha@shop.example")
    asha.get_by_label("Password").fill("s3cret")
    asha.get_by_role("button", name="Sign in").click()
    expect(asha.get_by_text("Hello, Asha")).to_be_visible()

    guest.goto("/products")
    expect(guest.get_by_role("link", name="Sign in")).to_be_visible()
    print("Asha cookies:", len(asha_context.cookies()))
    print("Guest cookies:", len(guest_context.cookies()))'''

ISO_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class ContextTest {
  @Test
  void twoShoppersInOneBrowser(Browser browser) {
    // Each context is a separate, empty browser profile.
    BrowserContext ashaContext = browser.newContext();
    BrowserContext guestContext = browser.newContext();
    Page asha = ashaContext.newPage();
    Page guest = guestContext.newPage();

    asha.navigate("http://localhost:4173/login");
    asha.getByLabel("Email").fill("asha@shop.example");
    asha.getByLabel("Password").fill("s3cret");
    asha.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in")).click();
    assertThat(asha.getByText("Hello, Asha")).isVisible();

    guest.navigate("http://localhost:4173/products");
    assertThat(guest.getByRole(AriaRole.LINK, new Page.GetByRoleOptions().setName("Sign in"))).isVisible();
    System.out.println("Asha cookies: " + ashaContext.cookies().size());
    System.out.println("Guest cookies: " + guestContext.cookies().size());

    ashaContext.close();
    guestContext.close();
  }
}'''

EMU_TS = '''import { test, expect } from '@playwright/test';

test.use({
  viewport: { width: 390, height: 844 },
  locale: 'de-DE',
  timezoneId: 'Asia/Kolkata',
  colorScheme: 'dark',
  hasTouch: true,
});

test('the shop sees a German phone user in India', async ({ page }) => {
  await page.goto('/about-you');
  for (const id of ['width', 'lang', 'tz', 'price', 'touch']) {
    console.log(id.padEnd(6), await page.locator('#' + id).textContent());
  }
  const dark = await page.evaluate(() => matchMedia('(prefers-color-scheme: dark)').matches);
  console.log('dark  ', dark);
  await expect(page.locator('#lang')).toHaveText('de-DE');
});'''

EMU_PY = '''import pytest
from playwright.sync_api import Page, expect


@pytest.mark.browser_context_args(
    viewport={"width": 390, "height": 844},
    locale="de-DE",
    timezone_id="Asia/Kolkata",
    color_scheme="dark",
    has_touch=True,
)
def test_the_shop_sees_a_german_phone_user_in_india(page: Page):
    page.goto("/about-you")
    for id in ["width", "lang", "tz", "price", "touch"]:
        print(id.ljust(6), page.locator("#" + id).text_content())
    dark = page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches")
    print("dark  ", dark)
    expect(page.locator("#lang")).to_have_text("de-DE")'''

EMU_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import com.microsoft.playwright.junit.Options;
import com.microsoft.playwright.junit.OptionsFactory;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.ColorScheme;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(EmulationTest.GermanPhone.class)
public class EmulationTest {
  public static class GermanPhone implements OptionsFactory {
    @Override
    public Options getOptions() {
      return new Options().setHeadless(true).setBaseUrl("http://localhost:4173")
          .setContextOptions(new Browser.NewContextOptions()
              .setViewportSize(390, 844)
              .setLocale("de-DE")
              .setTimezoneId("Asia/Kolkata")
              .setColorScheme(ColorScheme.DARK)
              .setHasTouch(true));
    }
  }

  @Test
  void theShopSeesAGermanPhoneUserInIndia(Page page) {
    page.navigate("/about-you");
    for (String id : new String[] {"width", "lang", "tz", "price", "touch"}) {
      System.out.println(String.format("%-6s ", id) + page.locator("#" + id).textContent());
    }
    Object dark = page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches");
    System.out.println("dark   " + dark);
    assertThat(page.locator("#lang")).hasText("de-DE");
  }
}'''

GEO_TS = '''import { test, expect } from '@playwright/test';

test.describe('with the location shared', () => {
  test.use({
    geolocation: { latitude: 28.6139, longitude: 77.209 },   // New Delhi
    permissions: ['geolocation'],
  });

  test('finds stores near New Delhi', async ({ page }) => {
    await page.goto('/about-you');
    await page.getByRole('button', { name: 'Find stores near me' }).click();
    await expect(page.locator('#where')).toHaveText('28.6139, 77.2090');
  });
});

test('location blocked when permission is not granted', async ({ page }) => {
  await page.goto('/about-you');
  await page.getByRole('button', { name: 'Find stores near me' }).click();
  await expect(page.locator('#where')).toContainText('blocked');
});'''

GEO_PY = '''import pytest
from playwright.sync_api import Page, expect


@pytest.mark.browser_context_args(
    geolocation={"latitude": 28.6139, "longitude": 77.209},   # New Delhi
    permissions=["geolocation"],
)
def test_finds_stores_near_new_delhi(page: Page):
    page.goto("/about-you")
    page.get_by_role("button", name="Find stores near me").click()
    expect(page.locator("#where")).to_have_text("28.6139, 77.2090")


def test_location_blocked_when_permission_is_not_granted(page: Page):
    page.goto("/about-you")
    page.get_by_role("button", name="Find stores near me").click()
    expect(page.locator("#where")).to_contain_text("blocked")'''

GEO_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class LocationTest {
  @Test
  void findsStoresNearNewDelhi(Browser browser) {
    BrowserContext context = browser.newContext(new Browser.NewContextOptions()
        .setGeolocation(28.6139, 77.209)                 // New Delhi
        .setPermissions(java.util.List.of("geolocation")));
    Page page = context.newPage();
    page.navigate("http://localhost:4173/about-you");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Find stores near me")).click();
    assertThat(page.locator("#where")).hasText("28.6139, 77.2090");
    context.close();
  }

  @Test
  void locationBlockedWhenPermissionIsNotGranted(Page page) {
    page.navigate("/about-you");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Find stores near me")).click();
    assertThat(page.locator("#where")).containsText("blocked");
  }
}'''

DEV_TS = '''import { test, expect, devices } from '@playwright/test';

test.use({ ...devices['Pixel 7'] });

test('the shop on a Pixel 7', async ({ page }) => {
  await page.goto('/about-you');
  console.log('width ', await page.locator('#width').textContent());
  console.log('touch ', await page.locator('#touch').textContent());
  console.log('mobile', await page.evaluate(() => /Mobile/.test(navigator.userAgent)));
  await expect(page.locator('#touch')).toHaveText('yes');
});'''

DEV_PY = '''from playwright.sync_api import Page, expect


def test_the_shop_on_a_pixel_7(page: Page):
    page.goto("/about-you")
    print("width ", page.locator("#width").text_content())
    print("touch ", page.locator("#touch").text_content())
    print("mobile", page.evaluate("/Mobile/.test(navigator.userAgent)"))
    expect(page.locator("#touch")).to_have_text("yes")'''

DEV_JAVA = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.Options;
import com.microsoft.playwright.junit.OptionsFactory;
import com.microsoft.playwright.junit.UsePlaywright;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(DeviceTest.Pixel.class)
public class DeviceTest {
  public static class Pixel implements OptionsFactory {
    @Override
    public Options getOptions() {
      return new Options().setHeadless(true).setBaseUrl("http://localhost:4173").setDeviceName("Pixel 7");
    }
  }

  @Test
  void theShopOnAPixel7(Page page) {
    page.navigate("/about-you");
    System.out.println("width  " + page.locator("#width").textContent());
    System.out.println("touch  " + page.locator("#touch").textContent());
    System.out.println("mobile " + page.evaluate("/Mobile/.test(navigator.userAgent)"));
    assertThat(page.locator("#touch")).hasText("yes");
  }
}'''

TABS_TS = '''import { test, expect } from '@playwright/test';

test('help opens in a new tab', async ({ page }) => {
  await page.goto('/widgets');
  // Start waiting for the new tab before the click that opens it.
  const popupPromise = page.waitForEvent('popup');
  await page.getByRole('link', { name: 'Open help in a new tab' }).click();
  const help = await popupPromise;

  await expect(help).toHaveTitle('Help · Brainy Shop');
  console.log('Tabs open:', page.context().pages().length);
  await help.close();
  console.log('Tabs open:', page.context().pages().length);
});

test('the chat window is a popup', async ({ page }) => {
  await page.goto('/widgets');
  const popupPromise = page.waitForEvent('popup');
  await page.getByRole('button', { name: 'Open chat window' }).click();
  const chat = await popupPromise;
  await expect(chat.getByRole('heading')).toHaveText('Chat with us');
});'''

TABS_PY = '''from playwright.sync_api import Page, expect


def test_help_opens_in_a_new_tab(page: Page):
    page.goto("/widgets")
    # Start waiting for the new tab before the click that opens it.
    with page.expect_popup() as popup_info:
        page.get_by_role("link", name="Open help in a new tab").click()
    help = popup_info.value

    expect(help).to_have_title("Help · Brainy Shop")
    print("Tabs open:", len(page.context.pages))
    help.close()
    print("Tabs open:", len(page.context.pages))


def test_the_chat_window_is_a_popup(page: Page):
    page.goto("/widgets")
    with page.expect_popup() as popup_info:
        page.get_by_role("button", name="Open chat window").click()
    expect(popup_info.value.get_by_role("heading")).to_have_text("Chat with us")'''

TABS_JAVA = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class TabsTest {
  @Test
  void helpOpensInANewTab(Page page) {
    page.navigate("/widgets");
    // waitForPopup runs the click and waits for the new tab it opens.
    Page help = page.waitForPopup(() ->
        page.getByRole(AriaRole.LINK, new Page.GetByRoleOptions().setName("Open help in a new tab")).click());

    assertThat(help).hasTitle("Help · Brainy Shop");
    System.out.println("Tabs open: " + page.context().pages().size());
    help.close();
    System.out.println("Tabs open: " + page.context().pages().size());
  }

  @Test
  void theChatWindowIsAPopup(Page page) {
    page.navigate("/widgets");
    Page chat = page.waitForPopup(() ->
        page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Open chat window")).click());
    assertThat(chat.getByRole(AriaRole.HEADING)).hasText("Chat with us");
  }
}'''

PERSIST_JS = '''import { chromium } from 'playwright';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const profile = mkdtempSync(join(tmpdir(), 'shop-profile-'));

// First visit: a real profile folder on disk, like a person's Chrome profile.
let context = await chromium.launchPersistentContext(profile);
let page = context.pages()[0];
await page.goto('http://localhost:4173/');
await page.evaluate(() => localStorage.setItem('theme', 'dark'));
await context.close();

// Second visit with the same folder: the data is still there.
context = await chromium.launchPersistentContext(profile);
page = context.pages()[0];
await page.goto('http://localhost:4173/');
console.log('theme =', await page.evaluate(() => localStorage.getItem('theme')));
await context.close();'''

PERSIST_TS = PERSIST_JS.replace('let context = await', 'let context: BrowserContext = await').replace("import { chromium } from 'playwright';", "import { chromium, type BrowserContext } from 'playwright';")

PERSIST_PY = '''import tempfile
from playwright.sync_api import sync_playwright

profile = tempfile.mkdtemp(prefix="shop-profile-")

with sync_playwright() as p:
    # First visit: a real profile folder on disk, like a person's Chrome profile.
    context = p.chromium.launch_persistent_context(profile)
    page = context.pages[0]
    page.goto("http://localhost:4173/")
    page.evaluate("localStorage.setItem('theme', 'dark')")
    context.close()

    # Second visit with the same folder: the data is still there.
    context = p.chromium.launch_persistent_context(profile)
    page = context.pages[0]
    page.goto("http://localhost:4173/")
    print("theme =", page.evaluate("localStorage.getItem('theme')"))
    context.close()'''

PERSIST_JAVA = '''package com.brainy;

import com.microsoft.playwright.*;
import java.nio.file.Files;
import java.nio.file.Path;

public class Main {
  public static void main(String[] args) throws Exception {
    Path profile = Files.createTempDirectory("shop-profile-");
    try (Playwright playwright = Playwright.create()) {
      // First visit: a real profile folder on disk, like a person's Chrome profile.
      BrowserContext context = playwright.chromium().launchPersistentContext(profile, new BrowserType.LaunchPersistentContextOptions());
      Page page = context.pages().get(0);
      page.navigate("http://localhost:4173/");
      page.evaluate("localStorage.setItem('theme', 'dark')");
      context.close();

      // Second visit with the same folder: the data is still there.
      context = playwright.chromium().launchPersistentContext(profile, new BrowserType.LaunchPersistentContextOptions());
      page = context.pages().get(0);
      page.navigate("http://localhost:4173/");
      System.out.println("theme = " + page.evaluate("localStorage.getItem('theme')"));
      context.close();
    }
  }
}'''

MULTI_CFG = '''import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  use: { baseURL: 'http://localhost:4173' },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'firefox', use: { ...devices['Desktop Firefox'] } },
    { name: 'webkit', use: { ...devices['Desktop Safari'] } },
    { name: 'mobile', use: { ...devices['iPhone 15'] } },
    { name: 'edge', use: { ...devices['Desktop Edge'], channel: 'msedge' } },
  ],
});'''

CODES = {
    'launch': script(LAUNCH_JAVA, LAUNCH_PY, LAUNCH_JS, LAUNCH_TS, 'Launch a browser with options',
                     'The browser reports its type and its real version, here Chrome for Testing 153. After <code>close()</code> the connection is gone, and every page and context inside it is closed too.'),
    'iso': four('Two shoppers in one browser, kept apart',
                java=jv({'ContextTest.java': ISO_JAVA}),
                py=py({'test_contexts.py': ISO_PY}, cmd='pytest -v -s'),
                js=js({'contexts.spec.js': ISO_TS}),
                ts=ts({'contexts.spec.ts': ISO_TS}),
                result='Asha signed in inside her own context and got a session cookie. The guest context, in the same browser, has no cookie and still sees the Sign in link. In Playwright Test, a context you create from the <code>browser</code> fixture gets the same <code>use</code> options as the built in one, such as <code>baseURL</code>. The Python <code>new_context</code> fixture does the same and closes the contexts for you. In Java, a context you create yourself starts with default options, so the Java version uses full addresses.'),
    'emu': four('Pretend to be a German phone user in India',
                java=jv({'EmulationTest.java': EMU_JAVA}),
                py=py({'test_emulation.py': EMU_PY}, cmd='pytest -v -s'),
                js=js({'emulation.spec.js': EMU_TS}),
                ts=ts({'emulation.spec.ts': EMU_TS}),
                result='The page read 390 px, de-DE, a touch screen and dark mode, and the time zone as Asia/Calcutta, which is the older name Chromium still reports for Asia/Kolkata. It also formatted the euro price the German way, with a comma for decimals. All of it came from the context options. Nothing on the computer changed.'),
    'geo': four('Location and permissions',
                java=jv({'LocationTest.java': GEO_JAVA}),
                py=py({'test_location.py': GEO_PY}),
                js=js({'location.spec.js': GEO_TS}),
                ts=ts({'location.spec.ts': GEO_TS}),
                result='With the <code>geolocation</code> permission granted, the browser answers with the fake position at once. Without it, the request is refused, so the same page also lets you test the unhappy path.'),
    'device': four('Emulate a phone from the device list',
                   java=jv({'DeviceTest.java': DEV_JAVA}),
                   py=py({'test_device.py': DEV_PY}, cmd='pytest -v -s --device "Pixel 7"', ini='[pytest]\naddopts = --base-url http://localhost:4173'),
                   js=js({'device.spec.js': DEV_TS}),
                   ts=ts({'device.spec.ts': DEV_TS}),
                   result='One name sets the screen size, the pixel ratio, the user agent, touch and the mobile flag. Look at the width: 981 px, not 412. The About you page has no <code>&lt;meta name="viewport"&gt;</code> tag, so the phone lays it out at desktop width and zooms out, exactly like a real phone does. Emulation found a real mobile bug in the practice shop. Python takes the device on the command line with <code>--device</code>, Java takes it with <code>setDeviceName</code> in the options, and JavaScript spreads it into <code>test.use</code>.'),
    'tabs': four('New tabs and pop up windows',
                 java=jv({'TabsTest.java': TABS_JAVA}),
                 py=py({'test_tabs.py': TABS_PY}, cmd='pytest -v -s'),
                 js=js({'tabs.spec.js': TABS_TS}),
                 ts=ts({'tabs.spec.ts': TABS_TS}),
                 result='A link with <code>target="_blank"</code> and a <code>window.open</code> call both create a popup page. You start waiting before the click, then use the new page like any other. Both tabs live in the same context, so they share the login.'),
    'persist': script(PERSIST_JAVA, PERSIST_PY, PERSIST_JS, PERSIST_TS, 'A persistent profile that survives a restart',
                      'A persistent context keeps cookies and storage in a folder on disk, like a real Chrome profile. Tests normally avoid this, because a fresh context per test is what keeps tests independent. It is useful for browser extensions and for scripts that must stay signed in.'),
    'multi': one('One suite, many browsers and devices',
                 shown({'playwright.config.ts': MULTI_CFG}, 'ts', 'npx playwright test --project=firefox',
                       'Every test runs once per project, so this config runs each test five times. <code>--project</code> picks one. This file is shown and not run here, because only Chromium is installed on the build machine of this page.')),
}

PARTS = [
    part('levels', '🏢', 'Browser, context and page', '''
<h3>The swimming pool with the changing cubicles</h3>
<p>A public swimming pool has one building. It takes a while to open it in the morning: switch on the pumps, warm up the water, unlock the doors. So it is done once a day and not for every guest.</p>
<p>Inside there are changing cubicles. Everybody gets one of their own. What you leave on the hook there, nobody else sees. When you go, the cubicle is empty again, and the next person finds nothing of yours. And in your cubicle there are several hooks, but they all belong to you.</p>
<p>Playwright has exactly these three levels, and nearly everything in this chapter is about keeping them apart.</p>
<ul>
<li><b>Browser</b>: the browser program that is running, such as Chromium. Starting it is slow, about half a second, so you start one and reuse it.</li>
<li><b>Browser context</b>: a brand new, empty browser profile inside that browser. It has its own cookies, storage, cache and permissions, like a fresh incognito window. Creating one takes a few milliseconds.</li>
<li><b>Page</b>: one tab inside a context. A context can have many pages, and they share the context's login.</li>
</ul>
<p>The building is the browser. It is slow to start, so you start it once. The cubicle is the context. That is the most important word in this chapter, and people who come from other tools often don&rsquo;t know it. The hook is the page, so a tab.</p>
''' + str(tip('Picture a shop with one building and many changing rooms. The building is the browser. Each changing room is a context: what one customer leaves in their room never appears in another room. The pages are the hangers in the room, all belonging to the same customer.', 'kid')) + '''
<p>What is on the shared shelf inside a cubicle? Above all the cookies. A cookie is a small slip of paper on which a website writes something down, for example &ldquo;this is Asha, she is signed in&rdquo;. The website puts it down with you, and with every further page it asks for it again. This is why you don&rsquo;t have to sign in again on every page. And this is why two tests that share a slip get in each other&rsquo;s way.</p>
''' + str(viz('pwctx')) + '''
<p>Build it yourself. Press the button for a new context twice. Now sign Asha in to the first. Then open a second page in the first context: she is signed in there as well. Then open one in the second: a stranger. Read the small lines about cookies in each box, that is where the difference is.</p>
<p>A test runner makes a new cubicle for every single test. You could think that is wasteful. But it takes only a few thousandths of a second, and in return you never have to ask yourself again what the test before left lying around.</p>
<p class="key">A browser is the building and is started once. A context is an empty cubicle of its own with its own cookies, and each test gets a new one. Pages in one context share the login.</p>
''', easy=True, kw=['browser', 'context', 'page', 'isolation', 'incognito']),

    part('launch', '🚀', 'Launching a browser', '''
<h3>Fetching the hire car yourself or having it brought</h3>
<p>You can fetch a hire car yourself. Then you choose the size, adjust the seat and bring it back in the evening with a full tank. Or somebody parks it in front of your door, and you only get in. The car is the same.</p>
<p>In a script you fetch the browser yourself. In a test you get it brought by the test runner. But even then you may say which car it should be.</p>
[[launch]]
<p>Read the output like a handover report. Which type, which version, connected: yes. No contexts yet, because nobody has gone into a cubicle. Then it is closed, and connected: no. Everything that was open inside is gone too.</p>
<p>The two options at the top are the ones that you will need most often. With <code>headless</code> you decide whether you see a window. With the slow motion you make the browser wait a moment before each action. Without it your test runs so quickly that you only see a flicker.</p>
''' + str(table(['Option', 'What it does', 'When you use it'], [
    ['headless', 'run without a window (the default)', 'always on CI, turn off to watch a test locally'],
    ['slowMo', 'pause before each action', 'to follow a test with your eyes or record a demo'],
    ['channel', 'use an installed branded browser: <code>chrome</code>, <code>msedge</code>, <code>chrome-beta</code>', 'when the team must test the exact browser users have'],
    ['args', 'extra command line switches for the browser', 'rare cases, such as a language or a fake camera'],
    ['executablePath', 'start a browser from a path you give', 'company images with their own browser build'],
    ['timeout', 'how long to wait for the browser to start', 'slow CI machines'],
])) + '''
<p>The third row is a question that comes up in every company: &ldquo;Our customers have Chrome. Why don&rsquo;t we test with Chrome?&rdquo; You can. Usually the version that Playwright brings along is enough, because the engine is the same. But if it is about something that only the real Chrome has, for instance certain film formats, then you take the installed one.</p>
<p>And a word about the last row. When a build server is very busy, a browser can need more than half a minute to start. If all your tests are red in the morning with the same message about launching, nothing is wrong with your shop. The machine is out of breath.</p>
<p><div class="only-java"><p>In Java you set all this in your options class if you use <code>@UsePlaywright</code>. The methods there are called <code>setHeadless</code>, <code>setChannel</code>, <code>setBrowserName</code> and <code>setLaunchOptions</code>.</p></div></p>
<p><div class="only-py"><p>In Python with pytest there are switches on the command line for it: <code>--headed</code>, <code>--slowmo</code>, <code>--browser</code> and <code>--browser-channel</code>. For everything else you override the fixture <code>browser_type_launch_args</code> in the file <code>conftest.py</code>.</p></div></p>
<p><div class="only-js only-ts"><p>In Playwright Test this belongs in the section <code>use</code> of the settings file: <code>headless</code>, <code>channel</code>, and slow motion inside <code>launchOptions</code>.</p></div></p>
<p class="key">In a script you start and close the browser yourself, in a test the runner does it. Headless, slow motion and the channel are the options that you need most.</p>
''', easy=True, kw=['launch', 'headless', 'slowMo', 'channel', 'chrome', 'msedge']),

    part('contexts', '🧳', 'Contexts keep tests apart', '''
<h3>Two people on one sofa</h3>
<p>Two sisters are sitting on the sofa with one laptop. One of them wants to see whether the birthday present that the other has hidden in the shop is still in the basket. She can&rsquo;t, because the laptop belongs to the other one, and everything on it is signed in as her. So she opens a private window. Now both are in the same shop, in the same browser, and they know nothing of each other.</p>
[[iso]]
<p>This is the sofa as a test. Two contexts, two pages. Asha signs in. The guest looks at the products and still has the link &ldquo;Sign in&rdquo; at the top. And the output says it quite dryly: Asha has one cookie, the guest none.</p>
<p>Pay attention to the first line of the test. It doesn&rsquo;t ask for a page but for the browser. With one page you have one cubicle. If you need two, you have to make them yourself, and then you also have to clear them away.</p>
''' + str(tip('Real projects use two contexts in one test for features with two people: a chat between a customer and a support agent, an admin approving an order while the customer waits, or two players in a game. Each person gets their own context.', 'pro')) + '''
<p>When do you need this in real life? As soon as two people have something to do with each other on a website. A seller ships something, and the buyer sees it. A teacher gives a mark, and only one pupil may see it. That last example is the most interesting one, because you check there that something is not visible. For this you need a second person who looks, and that person mustn&rsquo;t share a single cookie with the first.</p>
<p>If you come from an older tool, you know it differently. There you started a second browser. That took seconds and a lot of memory, and so hardly anybody did it. Here it is one line.</p>
<p class="key">Several contexts in one browser know nothing of each other. So one test can play two people at the same time, for example a buyer and a seller.</p>
''', kw=['newContext', 'cookies', 'isolation', 'multiple users']),

    part('emulate', '🎭', 'Pretend to be another user', '''
<h3>The actor with the box of costumes</h3>
<p>An actor has a box with him. He puts on a hat, sticks on a beard, speaks with a different accent, and the audience sees an old captain. Underneath it is the same man as before.</p>
<p>A website doesn&rsquo;t see you. It only sees what your browser says about you. How wide the screen is. Which language you prefer. What time it is where you are. Whether you like it dark. All of these are answers to questions that the page asks, and Playwright may answer them as it likes.</p>
[[emu]]
<p>Five costumes at once. A narrow screen, German, the clock in India, dark, and a finger instead of a mouse. Then the page is asked what it sees. Look at the price: 1.299,50 €. In German there is a point for the thousands and a comma for the cents, exactly the other way round from English. If a program reads such a price in the wrong way, a lamp for thirteen hundred euros costs one euro thirty. There have been real shops with this mistake.</p>
<p>The time zone says Calcutta although we had written Kolkata. That is the old name of the same city, and Chromium still uses it. Remember this in case you ever compare such a text and don&rsquo;t understand why the test is red.</p>
''' + str(table(['Option', 'Example', 'What the page sees'], [
    ['viewport', '390 × 844', '<code>innerWidth</code>, media queries'],
    ['locale', 'de-DE', '<code>navigator.language</code>, number and date formats'],
    ['timezoneId', 'Asia/Kolkata', 'dates and times'],
    ['colorScheme', 'dark', '<code>prefers-color-scheme</code>'],
    ['hasTouch, isMobile', 'true', 'touch events, mobile layout'],
    ['geolocation, permissions', 'New Delhi', 'the location API'],
    ['userAgent', 'any string', '<code>navigator.userAgent</code>'],
    ['offline', 'true', 'no network at all'],
])) + '''
<p>Which of these do you need every day? The size of the screen, certainly. The language, if your page has several. The time zone is the one that people forget most often. Imagine an appointment on the first of March at half past midnight. For somebody in another country it is still February. If your test always runs on a server in one country, you will never notice it.</p>
[[geo]]
<p>Here it is about the question that you know from your phone: &ldquo;This page would like to know where you are.&rdquo; The first test says yes and gives a place, New Delhi. The second says no. And the second is nearly the more important one. Most programmers try out a page on their own computer, where they once pressed &ldquo;allow&rdquo;. What happens if somebody says no, nobody has seen for months. Often it is an empty page.</p>
<p class="key">The context options decide what the website sees: size, language, time zone, dark mode, location and permissions. Nothing changes on your computer. Test the refusal as well.</p>
''', kw=['emulation', 'locale', 'timezone', 'viewport', 'dark mode', 'geolocation', 'permissions']),

    part('devices', '📱', 'Phones and tablets', '''
<h3>The flight simulator</h3>
<p>Pilots practise in a simulator. There are the same switches, the same view, the same warning sounds. They can practise there a hundred times how to land with one engine, and nobody gets hurt. But before they fly passengers, they sit in a real plane. Because in the simulator there is no draught.</p>
<p>Playwright has a simulator for phones. There are over two hundred of them in the list, and each name stands for a whole box of settings.</p>
[[device]]
<p>And here something exciting happened. The phone is 412 points wide. The page says 981. Is the simulator broken? No, it is doing exactly what a real phone does. If a page doesn&rsquo;t say that it is made for phones, then the phone assumes that it is an old page for large screens. So it lays it out wide and shows it shrunken, and you have to zoom in with two fingers. What is missing is a single line at the top of the page. The simulator had found a real mistake, in our own practice shop.</p>
''' + str(tip('Emulation catches most layout and touch bugs and costs nothing. Some bugs only show on real hardware, such as a keyboard covering a field or a slow phone. Many teams run emulated phones on every commit and real devices in a cloud service before a release.', 'warn')) + '''
<p>What can the simulator not do? It doesn&rsquo;t know that the keyboard pops up from below and covers half of the form. It doesn&rsquo;t know that the phone gets warm and slow after ten minutes. It doesn&rsquo;t know that somebody is standing on a bus and holding on with one hand. For these things take a real phone, not for every change, but before every larger release.</p>
<p class="key">A device name sets the size, touch, pixel density and identification of a phone in one go. This finds most mistakes in the layout, but it doesn&rsquo;t replace a real phone.</p>
''', kw=['devices', 'mobile', 'iPhone', 'Pixel', 'emulation']),

    part('tabs', '🗂️', 'New tabs and pop ups', '''
<h3>Catching the ball</h3>
<p>Somebody throws you a ball. If you only hold your hands up after they have thrown it, it is lying behind you. You have to be ready beforehand.</p>
<p>When you click on a link and a new window opens, this is the ball. It comes at some moment, perhaps immediately, perhaps after a second. If you click first and only then say &ldquo;now I&rsquo;m waiting for a new window&rdquo;, it may already have been there. And then you wait for a second one that never comes.</p>
[[tabs]]
<p>So the order is always: get ready, click, catch. In the code it looks a bit strange at first, because the waiting is above the click. Read it like this: &ldquo;I&rsquo;m holding my hands up. Now throw. Ah, there it is.&rdquo; What you have caught is a quite normal page, with everything that a page can do.</p>
<p>The output shows two tabs and then one, because the test closes the second again. Both are in the same cubicle. If Asha is signed in on the first, she is on the second as well.</p>
<p><div class="only-java"><p>In Java the click is inside the brackets of <code>page.waitForPopup(...)</code>. In this way you can&rsquo;t get the order wrong at all. What you get back is the new page.</p></div></p>
<p><div class="only-py"><p>In Python the click is in a <code>with page.expect_popup() as info:</code> block. Hands up at the beginning of the block, throw inside it, and afterwards the page is in <code>info.value</code>.</p></div></p>
<p><div class="only-js only-ts"><p>In JavaScript the first line has no <code>await</code>, and that is on purpose. With <code>await</code> you would stand there with your hands up, and nobody would ever throw, because the click only comes in the next line. You keep the promise, click, and then await the promise.</p></div></p>
<p>You will see this pattern again with downloads, with messages from the server and with small question windows. If you have understood it once, you have understood all of them. If you want to catch every new page, no matter which page it was opened from, then wait at the context and not at the page.</p>
<p class="key">First get ready, then click, then catch. The new window is a normal page and shares the login with the first.</p>
''', kw=['popup', 'new tab', 'waitForPopup', 'expect_popup', 'window.open']),

    part('browsers', '🦊', 'Chromium, Firefox and WebKit', '''
<h3>Three cooks and one recipe</h3>
<p>Give the same recipe to three cooks, and you get three soups. All three have done what it says. But &ldquo;a pinch&rdquo; was more for one of them than for the others, and &ldquo;simmer&rdquo; means something different to each.</p>
<p>A website is a recipe. The browser cooks a page from it. There are three large kitchens in the world: Chromium, which is inside Chrome and Edge, Firefox, and WebKit, which is inside Safari. On an iPhone nearly everybody uses the third one, even if the icon says something else.</p>
[[multi]]
<p>In this settings file there are five entries. Each test is run once for each entry. You write it once and get five results. With <code>--project</code> you choose a single one.</p>
''' + str(table(['', '☕ Java', '🐍 Python', '🟨🔷 Playwright Test'], [
    ['pick the engine', '<code>playwright.firefox()</code> or <code>setBrowserName("firefox")</code>', '<code>--browser firefox</code>', 'a project with <code>devices[\'Desktop Firefox\']</code>'],
    ['all three in one run', 'a parameterized test or three Maven runs', '<code>--browser chromium --browser firefox --browser webkit</code>', 'three projects in the config'],
    ['branded Chrome or Edge', '<code>setChannel("chrome")</code>', '<code>--browser-channel chrome</code>', '<code>channel: \'chrome\'</code>'],
])) + '''
<p>Do you really need all three every time? Many teams do it in two steps. With each change only Chromium runs, that is quick. During the night, or before a release, all three run. In this way you don&rsquo;t wait, and still you notice on the next morning that a date field in Safari looks different.</p>
''' + str(tip('WebKit on Windows and Linux is the engine of Safari, not Safari itself. It catches most Safari bugs. For the last few percent, teams run a small smoke suite on real Safari on a Mac.', 'tip')) + '''
<p>What kind of mistakes are these? Often dates and times that one browser reads and another doesn&rsquo;t. Buttons that stay grey. A menu that opens behind the picture. They are rarely spectacular. But for a person with an iPhone who can&rsquo;t press the button, it makes no difference that it works everywhere else.</p>
<p class="key">The same tests run in Chromium, Firefox and WebKit, one entry in the settings for each. With every change one is often enough, before a release take all three.</p>
''', kw=['firefox', 'webkit', 'safari', 'projects', 'cross browser']),

    part('lifecycle', '♻️', 'Profiles, closing and remote browsers', '''
<h3>The guest book and the open door</h3>
<p>In most hotels you get a room that looks as if nobody had ever been there. But some guests have been coming for twenty years, and for them there is a room in which their slippers are still standing. This is nice for the guest. For somebody who wants to check whether the rooms are clean, it is no use at all.</p>
[[persist]]
<p>Here the slippers stay. The test chooses a folder on the disk, changes the colours of the shop to dark, closes everything and comes back. And it is still dark. The browser has put its notes in the folder, just as your own does.</p>
<p>For tests that is nearly always wrong, because then the first leaves something for the second. But there are two cases in which you need it. Additions for the browser, for example an ad blocker, only work with a real profile. And if you write a small script for yourself that gets your bills from a page every month, you don&rsquo;t want to sign in again each time.</p>
<ul>
<li><b>Connect to a browser that is already running.</b> <code>chromium.connectOverCDP(url)</code> attaches to a Chrome started with a remote debugging port, for example to automate a browser that a person already signed into.</li>
<li><b>Run browsers on another machine.</b> <code>launchServer()</code> starts a browser that others connect to with <code>browserType.connect(wsEndpoint)</code>. Cloud grids and the Playwright Docker image use this.</li>
</ul>
<p>The two ways in this list are about browsers that you haven&rsquo;t started yourself. The first joins one that is already running. The second uses one that is running on another machine, perhaps in a cloud with fifty others next to it. You don&rsquo;t need either of them at the beginning. But if somebody in your company says &ldquo;our browsers are in the grid&rdquo;, you know now what that means.</p>
''' + str(tip('Close what you open. In a test runner the fixtures close contexts and pages for you. In a script, close the browser at the end, or use try with resources in Java and a with block in Python, so a crash does not leave browser processes running on the machine.', 'tip')) + '''
<p>And please lock up. A script that crashes in the middle may leave a browser running that nobody can see. After a day there are forty of them, and the computer is groaning. The forms that close by themselves at the end, whatever happens, are the best protection against it.</p>
<h3>A second example: the ferry timetable of Lerwick</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Lerwick on Shetland, Inga looks after the website of a small boat that goes to an island with birds. Tourists come from everywhere. On the page there is a table with the departures and a button for booking.</p>
<p>In May an email comes from a couple in Canada. They had been standing at the harbour at nine o&rsquo;clock, and nobody was there. Inga looks at their booking. They had booked for two in the afternoon. She asks for a photo of their screen. It says there: &ldquo;Departure 9:00 AM.&rdquo; The page had been so kind as to convert the time to theirs.</p>
<p>Inga had tried it out a hundred times. But always at her own desk, with her own clock.</p>
<p>Her friend Magnus writes a test for her. He puts on four costumes. One from Canada, one from Japan, one from Germany, one from Shetland. All four open the same page, and in each it must say 14:00. The first time only one of four is green, the one from Shetland. After an hour Inga has changed the page, and all four are.</p>
<p>&ldquo;Then we could also do the phone,&rdquo; says Magnus. He takes one with a small screen. The table is so wide that the button for booking is outside on the right. Inga has a phone like that herself. She takes it out of her pocket and looks. &ldquo;It&rsquo;s there,&rdquo; she says. &ldquo;You just have to push it over.&rdquo; &ldquo;Did you know that when you opened it for the first time?&rdquo; asks Magnus. She doesn&rsquo;t say anything.</p>
<p>In the last test there are two people. A German books the last seat. A Japanese woman has had the page open since yesterday and presses the button now. Both had seen &ldquo;1 seat left&rdquo;. For this Magnus needs two cubicles in one browser. The result is that the boat has thirteen passengers for twelve seats.</p>
<p>&ldquo;Has that ever happened?&rdquo; he asks. Inga thinks of a day last August. &ldquo;I thought I&rsquo;d miscounted,&rdquo; she says.</p>
<h3>A wrong belief: if it works in my browser, it works</h3>
<p>Your browser has been with you for years. It knows who you are, it once got the permission, it has half of the pictures stored, it has your language and your clock and your large screen. There is hardly a worse place for finding out how the page looks to a stranger. An empty context is that stranger. This is the reason why so many mistakes that only customers find show up straight away in a test: it isn&rsquo;t cleverer than you, it is only here for the first time.</p>
<h3>What you should take with you</h3>
<p>A browser is a building, a context is a cubicle, a page is a hook. Start the building once and give each test a cubicle of its own. With options you put on costumes, from the language to the location, and a device name is a whole costume at once. For everything that comes flying after a click: first hands up, then click. The three engines cook the same page differently. And a permanent profile is for scripts and additions and not for tests.</p>
<p>Something for today: open a page that you know well in a private window and make the window as narrow as a phone. Write down three things that look different from usual. Each of them is a test that you could write.</p>
<p class="key">A permanent profile keeps cookies between two runs and is meant for scripts and browser additions. Tests take a fresh context, and everything that was opened is closed at the end.</p>
''', kw=['launchPersistentContext', 'profile', 'connectOverCDP', 'launchServer', 'close']),
]

INFO = {'title': 'One browser, many clean rooms', 'panels': [
    panel([['e', '🌐'], ['t', 'browser', {'b': 1}]], 'Browser', 'Start once, about 0.5 s.', 'Shared by many tests.'),
    panel([['e', '🧳'], ['t', 'context', {'b': 1}]], 'Context', 'A fresh, empty profile.', 'Its own cookies, storage and permissions.'),
    panel([['e', '📄'], ['t', 'page', {'b': 1}]], 'Page', 'One tab.', 'Tabs in a context share the login.'),
    panel([['e', '📱'], ['t', 'devices[...]', {'b': 1}]], 'Emulation', 'Size, locale, time zone, location.', 'Set on the context, nothing on your computer changes.')],
    'remember': 'Start one browser, give every test a new context, and set what the site should see, such as a phone or a German user, with context options.'}

REAL = [
    ['💬', 'Support chat', 'A test opens two contexts, one signed in as a customer and one as a support agent, and checks that a message typed by one appears for the other.'],
    ['🌍', 'A shop in five countries', 'The same checkout test runs with five locales and time zones, and checks the currency format and the delivery date shown to each country.'],
    ['📱', 'Mobile first launch', 'Before a mobile redesign goes live, the team adds Pixel 7 and iPhone 15 projects to the config, and the whole suite runs on both every night.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter covers browsers, contexts and pages, launch options, emulating users and devices, new tabs and pop ups, the three browser engines, and persistent profiles.',
        'यह अध्याय browsers, contexts और pages, launch options, users और devices की नकल, नए tabs और pop ups, तीन browser engines और persistent profiles समझाता है।',
        'ಈ ಅಧ್ಯಾಯ browsers, contexts ಮತ್ತು pages, launch options, users ಮತ್ತು devices ಅನುಕರಣೆ, ಹೊಸ tabs ಮತ್ತು pop ups, ಮೂರು browser engines ಮತ್ತು persistent profiles ವಿವರಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ browsers, contexts ଓ pages, launch options, users ଓ devices ର ନକଲ, ନୂଆ tabs ଓ pop ups, ତିନୋଟି browser engines ଏବଂ persistent profiles ବୁଝାଏ।',
        'يغطي هذا الفصل المتصفحات والسياقات والصفحات وخيارات التشغيل ومحاكاة المستخدمين والأجهزة والتبويبات والنوافذ المنبثقة ومحركات المتصفح الثلاثة والملفات الشخصية الدائمة.',
        'Dieses Kapitel behandelt Browser, Kontexte und Seiten, Startoptionen, die Emulation von Nutzern und Geräten, neue Tabs und Pop-ups, die drei Browser-Engines und dauerhafte Profile.'),
    say('levels', 'Browser, context, page', 'A browser is the running program. A context is a fresh, empty profile with its own cookies and storage. A page is one tab. Test runners give every test a new context.',
        'Browser चलता हुआ program है। Context एक नया, खाली profile है जिसकी अपनी cookies और storage होती है। Page एक tab है। Test runners हर टेस्ट को नया context देते हैं।',
        'Browser ಚಲಿಸುತ್ತಿರುವ program. Context ತನ್ನದೇ cookies ಮತ್ತು storage ಇರುವ ಹೊಸ ಖಾಲಿ profile. Page ಒಂದು tab. Test runners ಪ್ರತಿ ಟೆಸ್ಟ್‌ಗೆ ಹೊಸ context ನೀಡುತ್ತವೆ.',
        'Browser ଚାଲୁଥିବା program। Context ନିଜର cookies ଓ storage ଥିବା ଏକ ନୂଆ ଖାଲି profile। Page ଗୋଟିଏ tab। Test runners ପ୍ରତ୍ୟେକ ଟେଷ୍ଟକୁ ନୂଆ context ଦିଅନ୍ତି।',
        'المتصفح هو البرنامج العامل. السياق ملف شخصي جديد فارغ له ملفات تعريف الارتباط والتخزين الخاصة به. الصفحة تبويب واحد. تعطي مشغّلات الاختبار كل اختبار سياقًا جديدًا.',
        'Der Browser ist das laufende Programm. Ein Kontext ist ein frisches, leeres Profil mit eigenen Cookies und eigenem Speicher. Eine Seite ist ein Tab. Test Runner geben jedem Test einen neuen Kontext.'),
    say('launch', 'Launching', 'Launch options control the browser: headless, slow motion, a branded channel such as Chrome or Edge, extra arguments and the start timeout. In test runners you set them in the config or options.',
        'Launch options browser को नियंत्रित करते हैं: headless, slow motion, Chrome या Edge जैसा channel, extra arguments और start timeout। Test runners में इन्हें config या options में रखते हैं।',
        'Launch options browser ನಿಯಂತ್ರಿಸುತ್ತವೆ: headless, slow motion, Chrome ಅಥವಾ Edge ನಂತಹ channel, extra arguments ಮತ್ತು start timeout. Test runners ನಲ್ಲಿ ಇವುಗಳನ್ನು config ಅಥವಾ options ನಲ್ಲಿ ಇಡುತ್ತೇವೆ.',
        'Launch options browser କୁ ନିୟନ୍ତ୍ରଣ କରନ୍ତି: headless, slow motion, Chrome ବା Edge ଭଳି channel, extra arguments ଓ start timeout। Test runners ରେ ଏଗୁଡ଼ିକ config ବା options ରେ ରଖାଯାଏ।',
        'تتحكم خيارات التشغيل بالمتصفح: الوضع بدون واجهة والحركة البطيئة والقناة مثل Chrome أو Edge والوسائط الإضافية ومهلة البدء. في مشغّلات الاختبار تضعها في الإعدادات أو الخيارات.',
        'Startoptionen steuern den Browser: headless, Zeitlupe, ein Kanal wie Chrome oder Edge, zusätzliche Argumente und das Start-Timeout. In Test Runnern setzt du sie in der Konfiguration oder den Optionen.'),
    say('contexts', 'Contexts keep tests apart', 'Two contexts in one browser share nothing. Asha signs in inside one context while the other stays a guest. Use this for features with two people, such as a chat.',
        'एक browser के दो contexts कुछ साझा नहीं करते। Asha एक context में sign in करती है जबकि दूसरा guest रहता है। दो लोगों वाली सुविधाओं जैसे chat के लिए इसका उपयोग करें।',
        'ಒಂದೇ browser ನ ಎರಡು contexts ಏನನ್ನೂ ಹಂಚಿಕೊಳ್ಳುವುದಿಲ್ಲ. Asha ಒಂದು context ನಲ್ಲಿ sign in ಮಾಡಿದರೆ ಇನ್ನೊಂದು guest ಆಗಿಯೇ ಇರುತ್ತದೆ. chat ನಂತಹ ಇಬ್ಬರ ಸೌಲಭ್ಯಗಳಿಗೆ ಇದನ್ನು ಬಳಸಿ.',
        'ଗୋଟିଏ browser ର ଦୁଇଟି contexts କିଛି ବାଣ୍ଟନ୍ତି ନାହିଁ। Asha ଗୋଟିଏ context ରେ sign in କଲେ ଅନ୍ୟଟି guest ରହେ। chat ଭଳି ଦୁଇଜଣଙ୍କ ସୁବିଧା ପାଇଁ ଏହା ବ୍ୟବହାର କରନ୍ତୁ।',
        'سياقان في متصفح واحد لا يتشاركان شيئًا. تسجّل Asha الدخول في سياق بينما يبقى الآخر ضيفًا. استخدم ذلك للميزات التي تحتاج شخصين مثل الدردشة.',
        'Zwei Kontexte in einem Browser teilen nichts. Asha meldet sich in einem Kontext an, während der andere Gast bleibt. Nutze das für Funktionen mit zwei Personen, zum Beispiel einen Chat.'),
    say('emulate', 'Emulation', 'Context options change what the site sees: screen size, language, time zone, dark mode, touch, location and permissions. Nothing on your computer changes.',
        'Context options बदलते हैं कि site क्या देखती है: screen size, भाषा, time zone, dark mode, touch, location और permissions। आपके computer पर कुछ नहीं बदलता।',
        'Context options site ನೋಡುವುದನ್ನು ಬದಲಾಯಿಸುತ್ತವೆ: screen size, ಭಾಷೆ, time zone, dark mode, touch, location ಮತ್ತು permissions. ನಿಮ್ಮ computer ನಲ್ಲಿ ಏನೂ ಬದಲಾಗುವುದಿಲ್ಲ.',
        'Context options site କଣ ଦେଖେ ତାହା ବଦଳାନ୍ତି: screen size, ଭାଷା, time zone, dark mode, touch, location ଓ permissions। ଆପଣଙ୍କ computer ରେ କିଛି ବଦଳେ ନାହିଁ।',
        'تغيّر خيارات السياق ما يراه الموقع: حجم الشاشة واللغة والمنطقة الزمنية والوضع الداكن واللمس والموقع والأذونات. لا يتغير شيء على حاسوبك.',
        'Kontextoptionen ändern, was die Seite sieht: Bildschirmgröße, Sprache, Zeitzone, Dunkelmodus, Touch, Standort und Berechtigungen. Auf deinem Computer ändert sich nichts.'),
    say('devices', 'Phones and tablets', 'Playwright has more than 200 device profiles such as iPhone 15 and Pixel 7. One name sets size, pixel ratio, user agent and touch. It is emulation, not a real phone.',
        'Playwright में 200 से ज़्यादा device profiles हैं जैसे iPhone 15 और Pixel 7। एक नाम size, pixel ratio, user agent और touch तय करता है। यह नकल है, असली phone नहीं।',
        'Playwright ನಲ್ಲಿ iPhone 15 ಮತ್ತು Pixel 7 ನಂತಹ 200 ಕ್ಕೂ ಹೆಚ್ಚು device profiles ಇವೆ. ಒಂದು ಹೆಸರು size, pixel ratio, user agent ಮತ್ತು touch ಹೊಂದಿಸುತ್ತದೆ. ಇದು ಅನುಕರಣೆ, ನಿಜವಾದ phone ಅಲ್ಲ.',
        'Playwright ରେ iPhone 15 ଓ Pixel 7 ଭଳି 200 ରୁ ଅଧିକ device profiles ଅଛି। ଗୋଟିଏ ନାମ size, pixel ratio, user agent ଓ touch ସେଟ କରେ। ଏହା ନକଲ, ପ୍ରକୃତ phone ନୁହେଁ।',
        'يملك Playwright أكثر من 200 ملف جهاز مثل iPhone 15 وPixel 7. اسم واحد يضبط الحجم ونسبة البكسل ووكيل المستخدم واللمس. إنها محاكاة وليست هاتفًا حقيقيًا.',
        'Playwright hat über 200 Geräteprofile wie iPhone 15 und Pixel 7. Ein Name setzt Größe, Pixeldichte, User Agent und Touch. Das ist Emulation, kein echtes Telefon.'),
    say('tabs', 'New tabs and pop ups', 'When a click opens a new tab, start waiting for the popup before the click, then use the new page like any other. Tabs in one context share the login.',
        'जब click से नया tab खुले, तो click से पहले popup का इंतज़ार शुरू करें, फिर नए page को सामान्य page की तरह इस्तेमाल करें। एक context के tabs login साझा करते हैं।',
        'Click ನಿಂದ ಹೊಸ tab ತೆರೆದಾಗ, click ಗಿಂತ ಮೊದಲೇ popup ಗಾಗಿ ಕಾಯಲು ಆರಂಭಿಸಿ, ನಂತರ ಹೊಸ page ಅನ್ನು ಇತರ page ನಂತೆ ಬಳಸಿ. ಒಂದು context ನ tabs login ಹಂಚಿಕೊಳ್ಳುತ್ತವೆ.',
        'Click ରେ ନୂଆ tab ଖୋଲିଲେ, click ପୂର୍ବରୁ popup ପାଇଁ ଅପେକ୍ଷା ଆରମ୍ଭ କରନ୍ତୁ, ତାପରେ ନୂଆ page କୁ ଅନ୍ୟ page ଭଳି ବ୍ୟବହାର କରନ୍ତୁ। ଗୋଟିଏ context ର tabs login ବାଣ୍ଟନ୍ତି।',
        'عندما تفتح نقرة تبويبًا جديدًا، ابدأ انتظار النافذة المنبثقة قبل النقر، ثم استخدم الصفحة الجديدة كأي صفحة. تتشارك تبويبات السياق الواحد تسجيل الدخول.',
        'Wenn ein Klick einen neuen Tab öffnet, beginne vor dem Klick auf das Pop-up zu warten und nutze die neue Seite dann wie jede andere. Tabs in einem Kontext teilen die Anmeldung.'),
    say('browsers', 'Three engines', 'Playwright tests Chromium, Firefox and WebKit. In Playwright Test each engine is a project in the config. Python uses minus minus browser and Java uses the browser name option.',
        'Playwright Chromium, Firefox और WebKit टेस्ट करता है। Playwright Test में हर engine config का एक project है। Python minus minus browser और Java browser name option इस्तेमाल करता है।',
        'Playwright Chromium, Firefox ಮತ್ತು WebKit ಪರೀಕ್ಷಿಸುತ್ತದೆ. Playwright Test ನಲ್ಲಿ ಪ್ರತಿ engine config ನ ಒಂದು project. Python minus minus browser ಮತ್ತು Java browser name option ಬಳಸುತ್ತದೆ.',
        'Playwright Chromium, Firefox ଓ WebKit ପରୀକ୍ଷା କରେ। Playwright Test ରେ ପ୍ରତ୍ୟେକ engine config ର ଏକ project। Python minus minus browser ଓ Java browser name option ବ୍ୟବହାର କରେ।',
        'يختبر Playwright محركات Chromium وFirefox وWebKit. في Playwright Test كل محرك مشروع في الإعدادات. يستخدم Python الخيار ناقص ناقص browser وتستخدم Java خيار اسم المتصفح.',
        'Playwright testet Chromium, Firefox und WebKit. In Playwright Test ist jede Engine ein Projekt in der Konfiguration. Python nutzt minus minus browser und Java die Option für den Browsernamen.'),
    say('lifecycle', 'Profiles and remote browsers', 'A persistent context keeps data in a folder like a real profile. You can also connect to a running Chrome over CDP, or to a browser server on another machine. Always close what you open.',
        'Persistent context data को असली profile की तरह folder में रखता है। आप CDP से चल रहे Chrome से या दूसरी machine के browser server से भी जुड़ सकते हैं। जो खोलें उसे हमेशा बंद करें।',
        'Persistent context ನಿಜವಾದ profile ನಂತೆ data ಅನ್ನು folder ನಲ್ಲಿ ಇಡುತ್ತದೆ. CDP ಮೂಲಕ ಚಲಿಸುತ್ತಿರುವ Chrome ಗೆ ಅಥವಾ ಬೇರೆ machine ನ browser server ಗೆ ಸಂಪರ್ಕಿಸಬಹುದು. ತೆರೆದದ್ದನ್ನು ಯಾವಾಗಲೂ ಮುಚ್ಚಿ.',
        'Persistent context ପ୍ରକୃତ profile ଭଳି data କୁ folder ରେ ରଖେ। CDP ଦ୍ୱାରା ଚାଲୁଥିବା Chrome କିମ୍ବା ଅନ୍ୟ machine ର browser server ସହ ମଧ୍ୟ ଯୋଡ଼ିହେବ। ଯାହା ଖୋଲନ୍ତି ସବୁବେଳେ ବନ୍ଦ କରନ୍ତୁ।',
        'يحفظ السياق الدائم البيانات في مجلد مثل ملف شخصي حقيقي. يمكنك أيضًا الاتصال بمتصفح Chrome يعمل عبر CDP أو بخادم متصفح على جهاز آخر. أغلق دائمًا ما تفتحه.',
        'Ein dauerhafter Kontext speichert Daten in einem Ordner wie ein echtes Profil. Du kannst dich auch per CDP mit einem laufenden Chrome oder mit einem Browserserver auf einem anderen Rechner verbinden. Schließe immer, was du öffnest.'),
    say('practice', 'Playground labs', 'In the labs you make the page phone sized and check what the shop sees, and you sign in and check that the login reaches a second page in the same context.',
        'Labs में आप page को phone के आकार का बनाकर देखते हैं कि shop क्या देखती है, और sign in करके जाँचते हैं कि login उसी context के दूसरे page तक पहुँचता है।',
        'Labs ನಲ್ಲಿ ನೀವು page ಅನ್ನು phone ಗಾತ್ರಕ್ಕೆ ಮಾಡಿ shop ಏನು ನೋಡುತ್ತದೆ ಎಂದು ಪರಿಶೀಲಿಸುತ್ತೀರಿ, ಮತ್ತು sign in ಮಾಡಿ ಅದೇ context ನ ಇನ್ನೊಂದು page ಗೆ login ತಲುಪುತ್ತದೆಯೇ ಎಂದು ನೋಡುತ್ತೀರಿ.',
        'Labs ରେ ଆପଣ page କୁ phone ଆକାରର କରି shop କଣ ଦେଖେ ଯାଞ୍ଚ କରନ୍ତି, ଏବଂ sign in କରି ଦେଖନ୍ତି ଯେ login ସେହି context ର ଅନ୍ୟ page କୁ ପହଞ୍ଚେ।',
        'في المختبرات تجعل الصفحة بحجم الهاتف وتتحقق مما يراه المتجر، وتسجّل الدخول وتتحقق من أن تسجيل الدخول يصل إلى صفحة ثانية في السياق نفسه.',
        'In den Labs machst du die Seite so groß wie ein Telefon und prüfst, was der Shop sieht, und du meldest dich an und prüfst, dass die Anmeldung eine zweite Seite im selben Kontext erreicht.'),
]

QUIZ = [
    quiz(1, 'What is a browser context?', ['A new browser program', 'A fresh, empty profile with its own cookies and storage', 'One HTML element', 'A test file'], 1,
         'Think of an incognito window.', 'A context is an isolated profile inside a running browser. Creating one is fast.'),
    quiz(1, 'Why do test runners give each test a new context?', ['It is faster than a new page', 'So tests never share cookies or logins and can run in any order', 'Browsers need it', 'To use less memory'], 1,
         'Independence.', 'A fresh context per test keeps tests independent and safe to run in parallel.'),
    quiz(1, 'Which option shows the browser window?', ['slowMo', 'headless: false', 'channel', 'devtools'], 1,
         'Headless means no window.', 'Set <code>headless</code> to false (or pass <code>--headed</code>) to see the window.'),
    quiz(1, 'Two pages in the same context: what do they share?', ['Nothing', 'Cookies and storage, so the login', 'Only the URL', 'Only the title'], 1,
         'They are tabs of the same profile.', 'Pages in one context share cookies and storage, like tabs of one browser window.'),
    quiz(2, 'How does a test check a German user without changing the computer?', ['Install a German Windows', 'Set locale to de-DE in the context options', 'Use a VPN', 'Change the server'], 1,
         'The context controls what the page sees.', 'The <code>locale</code> option changes <code>navigator.language</code> and number and date formatting for that context.'),
    quiz(2, 'When must you start waiting for a popup?', ['After the click', 'Before the click that opens it', 'Any time', 'After the page loads'], 1,
         'Events can fire very fast.', 'Start waiting first, then click, so the popup event cannot happen before you are listening.'),
    quiz(2, 'In Python, which fixture creates extra contexts that keep the base URL?', ['context', 'browser', 'new_context', 'make_context'], 2,
         'It is a function you call.', '<code>new_context()</code> uses the browser context args, including the base URL, and closes the contexts after the test.'),
    quiz(2, 'Without the geolocation permission, what did the About you page show after clicking Find stores near me?', ['New Delhi', 'blocked', 'Nothing happens', 'An error in the test'], 1,
         'The browser refuses to share the position.', 'The location request is refused and the page shows that it was blocked.'),
    quiz(2, 'Which Java option emulates a Pixel 7 with @UsePlaywright?', ['setDevice("Pixel 7")', 'setDeviceName("Pixel 7")', 'setMobile(true)', 'devices.get("Pixel 7")'], 1,
         'It takes a device name.', 'The JUnit Options class has <code>setDeviceName</code>.'),
    quiz(3, 'What is a persistent context good for?', ['Every normal test', 'Browser extensions and scripts that must keep a real profile', 'Faster tests', 'Parallel runs'], 1,
         'It keeps data on disk between runs.', 'Persistent contexts are for profiles that must survive, such as extension testing. Normal tests want a fresh context.'),
    quiz(3, 'In Playwright Test, a test creates its own context with <code>browser.newContext()</code>. Which settings does it get?', ['None, always the defaults', 'The use options from the config, such as baseURL and locale', 'Only the viewport', 'The settings of the last test'], 1,
         'The build of this page checked this with a real run.', 'Playwright Test applies the <code>use</code> options to contexts created from the <code>browser</code> fixture too. In Java, a context you create yourself starts with default options.'),
    quiz(3, 'Which call attaches to a Chrome that is already running with a debugging port?', ['chromium.launch()', 'chromium.connectOverCDP(url)', 'chromium.attach()', 'browser.newContext()'], 1,
         'CDP is the Chrome DevTools Protocol.', '<code>connectOverCDP</code> connects to an existing Chromium based browser.'),
]

CALC = [
    calc(1, 'A config has 3 browser projects and 2 phone projects. A suite has 10 tests. How many test runs?', 50, 'projects times tests', ['3 + 2 = 5 projects', '5 × 10 = 50 runs']),
    calc(1, 'A context holds 3 pages. You close 1. How many pages are left?', 2, '3 minus 1', ['3 - 1 = 2 pages']),
    calc(2, 'slowMo is 100 ms and a test has 12 actions. How many seconds of extra waiting does slowMo add?', 1.2, '12 × 100 ms', ['12 × 100 = 1200 ms', '1200 ms = 1.2 s']),
    calc(2, 'A new context takes 8 ms and a new browser takes 600 ms. How many contexts can you create in the time of one browser start?', 75, '600 ÷ 8', ['600 ÷ 8 = 75 contexts']),
    calc(2, 'A shop supports 4 locales and 3 screen sizes. A checkout test must run once for each pair. How many runs?', 12, '4 × 3', ['4 locales × 3 sizes = 12 runs']),
    calc(3, 'The iPhone 15 profile has a viewport 393 px wide and a device scale factor of 3. How many real pixels wide is a screenshot?', 1179, '393 × 3', ['393 × 3 = 1179 pixels']),
    calc(3, 'A chat test needs a customer and an agent. 6 chat tests each use 2 contexts. How many contexts are created?', 12, '6 × 2', ['6 tests × 2 contexts = 12 contexts']),
    calc(3, 'Running 200 tests in 3 engines takes 30 minutes. Running only Chromium on each commit and all three at night: how many minutes does one commit run take?', 10,
         'one third of the time', ['3 engines take 30 minutes', '1 engine takes 30 ÷ 3 = 10 minutes']),
]

LABS = [
    {'id': 'phone', 'title': 'A phone sized screen', 'name': 'the shop on a narrow screen',
     'task': 'Make the page 390 pixels wide and 844 high with <code>setViewportSize</code>, open <code>/about-you</code>, and check that the shop reports a screen width of <b>390 px</b>.',
     'goal': 'The shop sees a 390 px wide screen.', 'start': '/about-you',
     'code': {'ts': """import { test, expect } from '@playwright/test';

test('the shop on a narrow screen', async ({ page }) => {
  // 1. set the viewport size
  // 2. open /about-you
  // 3. check the text of #width
});"""},
     'answer': {'ts': """import { test, expect } from '@playwright/test';

test('the shop on a narrow screen', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/about-you');
  await expect(page.locator('#width')).toHaveText('390 px');
});"""},
     'hint': '<code>page.setViewportSize({ width: 390, height: 844 })</code> in JavaScript, <code>page.set_viewport_size({"width": 390, "height": 844})</code> in Python and <code>page.setViewportSize(390, 844)</code> in Java.',
     'why': 'Changing the size of one page is quick for a single check. For a whole suite on phones, set the viewport or a device in the context options instead.',
     'check': [["ctx.url.includes('/about-you')", 'The test opened the About you page'], ["/390/.test(ctx.code)", 'The test sets a 390 px wide viewport']]},
    {'id': 'sharedlogin', 'title': 'The login follows you to another page', 'name': 'login is shared by the pages of a context',
     'task': 'Sign in as Asha, then open <code>/cart</code> in the same page and check that the header still says <b>Hello, Asha</b>. The cookie lives in the context, so every page of it is signed in.',
     'goal': 'Asha is still signed in on the cart page.', 'start': '/login',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('login is shared by the pages of a context', async ({ page }) => {
  await page.goto('/login');
  // sign in, then go to /cart and check the greeting
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('login is shared by the pages of a context', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('asha@shop.example');
  await page.getByLabel('Password').fill('s3cret');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('Hello, Asha')).toBeVisible();
  await page.goto('/cart');
  await expect(page.getByText('Hello, Asha')).toBeVisible();
});'''},
     'hint': 'Sign in exactly like in chapter 1, then <code>page.goto(\'/cart\')</code> and check the same greeting again.',
     'why': 'The login is stored in the context, not in the page. This is also why a fresh context per test means every test starts signed out.',
     'check': [['ctx.loggedIn', 'Asha is signed in'], ["ctx.url.includes('/cart')", 'The test went to the cart']]},
]

T = {
    'slug': 'pw-browsers', 'title': 'Browsers, contexts, pages and devices', 'short': 'Browsers and contexts', 'emoji': '🌐', 'module': MODULE, 'minutes': 20,
    'lead': 'Start browsers with the right options, keep tests apart with contexts, pretend to be a German phone user in India, handle new tabs and pop ups, and run in Chromium, Firefox and WebKit.',
    'desc': 'Browser, BrowserContext and Page, launch options, isolation with contexts, emulating locale, time zone, dark mode, location and devices, popups and tabs, cross browser projects and persistent profiles in four languages.',
    'summary': 'The browser, context and page levels with an interactive builder, launch options such as headless, slowMo and channel, two signed in users in one browser, context options for viewport, locale, time zone, colour scheme, touch, geolocation and permissions, device profiles, new tabs and popups, Chromium, Firefox and WebKit projects, persistent profiles, connectOverCDP and browser servers.',
    'keywords': ['browser', 'browser context', 'page', 'launch options', 'headless', 'emulation', 'devices', 'locale', 'timezone', 'geolocation', 'permissions', 'popup', 'new tab', 'firefox', 'webkit', 'persistent context'],
    'plain': 'A browser is the program, a context is a clean profile inside it, and a page is one tab. Each test gets its own clean profile, and you can make that profile look like any phone, country or language.',
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'labs': LABS,
}
