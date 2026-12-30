from pkit import part, say, quiz, calc, panel, four, one, js, ts, py, jv, shown, walk, step, table, tip, by, viz, figure, real_file, PYTEST_INI

MODULE = ('🚀', 'Getting started', 'pw-start', 'What Playwright is, how one line of a test travels to the browser, and the tools you get in Java, Python, JavaScript and TypeScript.')

CLI_POM = '''<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>com.brainy</groupId>
  <artifactId>shop-tests</artifactId>
  <version>1.0.0</version>
  <properties>
    <maven.compiler.release>21</maven.compiler.release>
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
      </plugin>
    </plugins>
  </build>
</project>'''

NO_FALLBACK = [(r'(?m)^  Download fallback.*\n', '')]

JAVA_CLI = 'mvn -q exec:java -D exec.mainClass=com.microsoft.playwright.CLI -D exec.args="{}"'

# A small suite with two tests, used to show how to run only one of them.
SUITE_TS = '''import { test, expect } from '@playwright/test';

test('a customer can sign in', async ({ page }) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill('asha@shop.example');
  await page.getByLabel('Password').fill('s3cret');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('Hello, Asha')).toBeVisible();
});

test('the products page has a title', async ({ page }) => {
  await page.goto('/products');
  await expect(page).toHaveTitle('Products · Brainy Shop');
});'''

SUITE_PY = '''from playwright.sync_api import Page, expect


def test_a_customer_can_sign_in(page: Page):
    page.goto("/login")
    page.get_by_label("Email").fill("asha@shop.example")
    page.get_by_label("Password").fill("s3cret")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_text("Hello, Asha")).to_be_visible()


def test_the_products_page_has_a_title(page: Page):
    page.goto("/products")
    expect(page).to_have_title("Products · Brainy Shop")'''

SUITE_JAVA = '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class ShopTest {
  @Test
  void aCustomerCanSignIn(Page page) {
    page.navigate("/login");
    page.getByLabel("Email").fill("asha@shop.example");
    page.getByLabel("Password").fill("s3cret");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in")).click();
    assertThat(page.getByText("Hello, Asha")).isVisible();
  }

  @Test
  void theProductsPageHasATitle(Page page) {
    page.navigate("/products");
    assertThat(page).hasTitle("Products · Brainy Shop");
  }
}'''

CG = {k: real_file(f'codegen-{k}.txt') for k in ('ts', 'py', 'java', 'js-library')}

CLEAN_TS = '''import { test, expect } from '@playwright/test';

test('a customer can sign in', async ({ page }) => {
  await page.goto('/login');
  await page.getByRole('textbox', { name: 'Email' }).fill('asha@shop.example');
  await page.getByRole('textbox', { name: 'Password' }).fill('s3cret');
  await page.getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByText('Hello, Asha')).toBeVisible();
});'''

SCAFFOLD_RUN_TS = '''import { test, expect } from '@playwright/test';

test('has title', async ({ page }) => {
  await page.goto('/');

  // Expect a title "to contain" a substring.
  await expect(page).toHaveTitle(/Brainy Shop/);
});

test('get started link', async ({ page }) => {
  await page.goto('/');

  // Click the products link.
  await page.getByRole('link', { name: 'Products' }).first().click();

  // Expects page to have a heading with the name of Products.
  await expect(page.getByRole('heading', { name: 'Products' })).toBeVisible();
});'''

SCAFFOLD_CFG = real_file('init/playwright.config.ts').replace("    // baseURL: 'http://localhost:3000',", "    baseURL: 'http://localhost:4173',")

CODES = {
    'version': four('Check what is installed',
                    java=jv({}, cmd=JAVA_CLI.format('--version'), pom_xml=CLI_POM, options=False, show=['pom.xml']),
                    py=py({}, ini=None, cmd='pip list 2>/dev/null | grep -i playwright && python -m playwright --version', show=[]),
                    js=js({}, config=None, cmd='npx playwright --version', show=[]),
                    result='The Java and Python packages carry the same driver as the npm package, so all three print the same Playwright version. In Java the command line tool is the class <code>com.microsoft.playwright.CLI</code>, which Maven runs for you.'),
    'browsers': four('Where the browsers live',
                     java=jv({}, cmd=JAVA_CLI.format('install --dry-run chromium'), pom_xml=CLI_POM, options=False, show=[], replace=NO_FALLBACK),
                     py=py({}, ini=None, cmd='playwright install --dry-run chromium', show=[], replace=NO_FALLBACK),
                     js=js({}, config=None, cmd='npx playwright install --dry-run chromium', show=[], replace=NO_FALLBACK),
                     result='<code>--dry-run</code> shows what would be downloaded and where, without downloading. On this build machine the variable <code>PLAYWRIGHT_BROWSERS_PATH</code> points to <code>/opt/pw-browsers</code>. On your own computer the default is <code>~/.cache/ms-playwright</code> on Linux, <code>~/Library/Caches/ms-playwright</code> on macOS and <code>%USERPROFILE%\\AppData\\Local\\ms-playwright</code> on Windows. Since version 1.57, Chromium means a Chrome for Testing build, and headless runs use the smaller Chrome Headless Shell.'),
    'scaffold': one('The test that npm init playwright wrote, pointed at the shop',
                    ts({'example.spec.ts': SCAFFOLD_RUN_TS}, config=SCAFFOLD_CFG.replace("reporter: 'html'", "reporter: 'list'").replace(
                        """    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },

    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
""", ''), show=['tests/example.spec.ts', 'playwright.config.ts']),
                    result='The two starter tests visit playwright.dev, so here they were changed to visit the shop, and the config got a <code>baseURL</code>. The Firefox and WebKit projects were removed for this run because only Chromium is installed on the build machine. With all three projects, each test runs three times, once per browser.'),
    'codegen': four('What codegen recorded, run as it is',
                    java=jv({'src/test/java/TestExample.java': CG['java']}),
                    py=py({'test_example.py': CG['py']}),
                    js=js({'example.spec.js': CG['ts']}),
                    ts=ts({'example.spec.ts': CG['ts']}),
                    result='This is exactly the code codegen wrote while the build clicked and typed into the recording browser. It runs and passes, but it has no check at the end. A test without a check only proves that nothing crashed.'),
    'clean': four('The same test after a clean up',
                  java=jv({'SignInTest.java': '''package com.brainy;

import com.microsoft.playwright.Page;
import com.microsoft.playwright.junit.UsePlaywright;
import com.microsoft.playwright.options.AriaRole;
import org.junit.jupiter.api.Test;

import static com.microsoft.playwright.assertions.PlaywrightAssertions.assertThat;

@UsePlaywright(ShopOptions.class)
public class SignInTest {
  @Test
  void aCustomerCanSignIn(Page page) {
    page.navigate("/login");
    page.getByRole(AriaRole.TEXTBOX, new Page.GetByRoleOptions().setName("Email")).fill("asha@shop.example");
    page.getByRole(AriaRole.TEXTBOX, new Page.GetByRoleOptions().setName("Password")).fill("s3cret");
    page.getByRole(AriaRole.BUTTON, new Page.GetByRoleOptions().setName("Sign in")).click();
    assertThat(page.getByText("Hello, Asha")).isVisible();
  }
}'''}),
                  py=py({'test_sign_in.py': '''from playwright.sync_api import Page, expect


def test_a_customer_can_sign_in(page: Page):
    page.goto("/login")
    page.get_by_role("textbox", name="Email").fill("asha@shop.example")
    page.get_by_role("textbox", name="Password").fill("s3cret")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_text("Hello, Asha")).to_be_visible()'''}),
                  js=js({'sign-in.spec.js': CLEAN_TS}),
                  ts=ts({'sign-in.spec.ts': CLEAN_TS}),
                  result='Four changes: a clear test name, a relative address that uses the base URL from the config, no extra <code>click</code> before <code>fill</code> (fill focuses the box by itself), and a check at the end.'),
    'pick': four('Run only one test from a file',
                 java=jv({'ShopTest.java': SUITE_JAVA}, cmd='mvn test -Dtest="ShopTest#aCustomerCanSignIn"'),
                 py=py({'test_shop.py': SUITE_PY}, cmd='pytest -v -k sign_in'),
                 js=js({'shop.spec.js': SUITE_TS}, cmd='npx playwright test -g "sign in"'),
                 ts=ts({'shop.spec.ts': SUITE_TS}, cmd='npx playwright test -g "sign in"'),
                 result='Each runner picks tests by name. Playwright Test uses <code>-g</code> (grep) with part of the title. pytest uses <code>-k</code> with part of the function name, and reports the other test as deselected. Maven Surefire uses <code>-Dtest=Class#method</code>.'),
    'list': four('List the tests without running them',
                 java=jv({'ShopTest.java': SUITE_JAVA}, cmd='mvn -q test-compile && find target/test-classes -name "*Test.class"', show=[]),
                 py=py({'test_shop.py': SUITE_PY}, cmd='pytest --collect-only -q', show=[]),
                 js=js({'shop.spec.js': SUITE_TS}, cmd='npx playwright test --list', show=[]),
                 ts=ts({'shop.spec.ts': SUITE_TS}, cmd='npx playwright test --list', show=[]),
                 result='Listing is a quick way to check that a filter or a tag selects the tests you expect before a long run. Maven has no list option, so the Java tab compiles the tests and shows the compiled test classes.'),
}

TREES = {
    'init': {'t': 'What npm init playwright created', 's': 'These are the real files from running npm init playwright@latest with TypeScript and the GitHub Actions option. Click a file to read it.',
             'files': [
                 {'p': 'my-tests/', 'why': 'your project folder'},
                 {'p': 'my-tests/.github/', 'why': ''},
                 {'p': 'my-tests/.github/workflows/', 'why': ''},
                 {'p': 'my-tests/.github/workflows/playwright.yml', 'why': 'A GitHub Actions pipeline. On every push and pull request it installs the packages and browsers, runs the tests and uploads the HTML report.', 'body': real_file('init/.github/workflows/playwright.yml')},
                 {'p': 'my-tests/tests/', 'why': 'every test file lives here'},
                 {'p': 'my-tests/tests/example.spec.ts', 'why': 'Two starter tests. A file ending in .spec.ts or .test.ts is picked up as a test file.', 'body': real_file('init/tests/example.spec.ts')},
                 {'p': 'my-tests/.gitignore', 'why': 'Keeps reports, results and saved logins out of Git.', 'body': real_file('init/.gitignore')},
                 {'p': 'my-tests/package.json', 'why': 'Lists @playwright/test and @types/node as development packages.', 'body': real_file('init/package.json')},
                 {'p': 'my-tests/playwright.config.ts', 'why': 'All settings in one place: where the tests are, parallel runs, retries on CI, the reporter, trace and one project per browser.', 'body': real_file('init/playwright.config.ts')},
             ]},
    'py': {'t': 'A Python project with pytest-playwright', 's': 'pip does not create files, so this is the layout teams usually start with. Click a file to read it.',
           'files': [
               {'p': 'shop-tests/', 'why': 'your project folder'},
               {'p': 'shop-tests/tests/', 'why': 'pytest collects files named test_*.py'},
               {'p': 'shop-tests/tests/test_sign_in.py', 'why': 'A test is a function whose name starts with test_. It asks for the page fixture.', 'body': SUITE_PY},
               {'p': 'shop-tests/.venv/', 'why': 'the virtual environment, never committed'},
               {'p': 'shop-tests/pytest.ini', 'why': 'pytest settings. addopts adds options to every run, here the base URL.', 'body': PYTEST_INI},
               {'p': 'shop-tests/requirements.txt', 'why': 'The exact package versions, so every machine installs the same ones.', 'body': 'playwright==1.63.0\npytest==9.1.1\npytest-playwright==0.10.0'},
           ]},
    'java': {'t': 'A Java project with Maven and JUnit 5', 's': 'The standard Maven layout. Test code goes in src/test/java. Click a file to read it.',
             'files': [
                 {'p': 'shop-tests/', 'why': 'your project folder'},
                 {'p': 'shop-tests/src/', 'why': ''},
                 {'p': 'shop-tests/src/test/', 'why': ''},
                 {'p': 'shop-tests/src/test/java/', 'why': 'Maven compiles and runs tests from here'},
                 {'p': 'shop-tests/src/test/java/com/', 'why': ''},
                 {'p': 'shop-tests/src/test/java/com/brainy/', 'why': 'the package of your tests'},
                 {'p': 'shop-tests/src/test/java/com/brainy/ShopOptions.java', 'why': 'Shared settings for @UsePlaywright: headless and the base URL.', 'body': __import__('pkit').SHOP_OPTIONS},
                 {'p': 'shop-tests/src/test/java/com/brainy/ShopTest.java', 'why': 'A JUnit 5 test class. Surefire runs classes whose names end in Test.', 'body': SUITE_JAVA},
                 {'p': 'shop-tests/pom.xml', 'why': 'Maven reads this: the Playwright and JUnit dependencies and the Surefire plugin that runs the tests.', 'body': __import__('pkit').pom('junit')},
             ]},
}

PARTS = [
    part('need', '🧰', 'What you need before you start', '''
<h3>Before you light the stove</h3>
<p>You want to bake a cake and have already cracked the eggs when you notice that there is no baking tin in the house. This isn&rsquo;t a disaster. But it would have taken one minute to look first.</p>
<p>For Playwright you need three things before anything else. A runtime, that is the program which understands your programming language. A package tool, which fetches ready-made parts from the internet. And an editor in which you write.</p>
''' + str(table(['', '☕ Java', '🐍 Python', '🟨 JavaScript and 🔷 TypeScript'], [
    ['Runtime', 'Java 8 or later (this page uses Java 21)', 'Python 3.8 or later (this page uses 3.13, and the newest pytest needs 3.10)', 'Node.js 22, 24 or 26'],
    ['Package tool', 'Maven or Gradle', 'pip, Poetry or uv', 'npm, yarn or pnpm'],
    ['Editor most teams use', 'IntelliJ IDEA', 'PyCharm or VS Code', 'VS Code with the Playwright extension'],
    ['Operating system', 'Windows 11, macOS 14 or later, Debian 12 or 13, Ubuntu 22.04, 24.04 or 26.04', 'same', 'same'],
])) + '''
<p>Only look at your own column. The runtime is the most important row. If you have an older version, things may work at first and then suddenly fail with a strange message, because a newer word isn&rsquo;t known yet. So have a look now and not after an hour of searching.</p>
''' + str(tip('Install the runtime first and check it from a terminal: <code>java -version</code>, <code>python --version</code> or <code>node --version</code>. If the command is not found, the runtime is not on your PATH yet, and nothing below will work.', 'kid')) + '''
<p>The terminal is the window in which you type commands instead of clicking. If you have never used it, don&rsquo;t be afraid of it. You only need to be able to do three things in it: change to a folder with <code>cd</code>, type a command and press Enter, and read what comes back. The last one is the most important. Most people see red text and close the window. But usually the first or the last line says exactly what is missing.</p>
<p>&ldquo;Command not found&rdquo; is the message that nearly everybody gets once. It doesn&rsquo;t mean that the program isn&rsquo;t there. It means that the terminal doesn&rsquo;t know where to look. The list of places where it looks is called PATH. It is like with a telephone book: the person exists, but they aren&rsquo;t listed. Often it is enough to close the terminal and open it again after the installation.</p>
<p class="key">Install the runtime of your language first and check it in the terminal with its version command. Only when it answers does the rest make sense.</p>
''', easy=True, kw=['requirements', 'node version', 'python version', 'java version', 'install']),

    part('install', '📦', 'Install Playwright in your language', '''
<h3>The console and the games</h3>
<p>If you give a child a games console for its birthday and forget the games, it is a long afternoon. Playwright also comes in two parts, and the second one is forgotten again and again. The first part is the library, that is the program with which you give orders. The second part is the browsers. Playwright doesn&rsquo;t use the Chrome that is already on your computer. It brings its own.</p>
<p>Why this? Think of a recipe that says &ldquo;bake for 40 minutes&rdquo;. In your oven that is right, in the neighbour&rsquo;s it is too long. If everybody in the team used the browser that they happen to have, then a test would pass on one computer and fail on the other, and you would argue about it for two days. With browsers that Playwright brings along, everybody has the same oven.</p>
<div class="only-java">
<p><b>Java.</b> Add one dependency to <code>pom.xml</code>. Add JUnit 5 too if you want the <code>@UsePlaywright</code> annotation that gives each test a page.</p>
<pre class="src">''' + str('&lt;dependency&gt;') + '''
  &lt;groupId&gt;com.microsoft.playwright&lt;/groupId&gt;
  &lt;artifactId&gt;playwright&lt;/artifactId&gt;
  &lt;version&gt;1.63.0&lt;/version&gt;
&lt;/dependency&gt;</pre>
<p>Maven downloads the jar the first time you build. The first time your code calls <code>Playwright.create()</code>, it downloads the browsers too. To download them yourself, for example in a CI image, run the command line tool through Maven:</p>
<pre class="src">mvn exec:java -e -D exec.mainClass=com.microsoft.playwright.CLI -D exec.args="install --with-deps"</pre>
</div>
<div class="only-py">
<p><b>Python.</b> Make a virtual environment, install the pytest plugin, then download the browsers.</p>
<pre class="src">python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\\Scripts\\activate
pip install pytest-playwright     # installs playwright and pytest too
playwright install --with-deps    # downloads the browsers and the system libraries they need</pre>
</div>
<div class="only-js only-ts">
<p><b>JavaScript and TypeScript.</b> One command creates the project, asks four questions and downloads the browsers.</p>
<pre class="src">npm init playwright@latest</pre>
<p>It asks: TypeScript or JavaScript (TypeScript is the default), the name of the tests folder, whether to add a GitHub Actions workflow, and whether to install the browsers. In an existing project the same command adds Playwright to your <code>package.json</code>.</p>
</div>
<p>Take your time with these lines. In each language there are the same two steps, once the library and once the browsers. In Java the second happens by itself the first time. In JavaScript the command asks you. In Python you type it yourself.</p>
<p><div class="only-py"><p>The first line in Python deserves a word of its own. A virtual environment is a small room that belongs only to this project. What you install there doesn&rsquo;t get in the way of anything else on your computer. If you forget to go in, you install everything in the hall, and at some point two projects are arguing over which version is lying about there.</p></div></p>
<h3>Is it there</h3>
[[version]]
<p>This is the baker&rsquo;s look into the oven. One command, one number. If it comes, the first part is done. On a team it is worth comparing this number with the others. If two people have different ones, that already explains half of all &ldquo;but it works on my machine&rdquo;.</p>
[[browsers]]
<p>With <code>--dry-run</code> nothing is downloaded. It only says what it would do and where it would put it. Look at the numbers. The browser has a version, and the folder has a number of its own, 1243. This number belongs to exactly this Playwright version. The folder isn&rsquo;t in your project but in one place for all of them, because a browser takes up several hundred megabytes and you don&rsquo;t want to have it five times.</p>
<p>You will find two Chromes there. One is complete with a window. The other is smaller and has no window at all, it is for the runs where nobody is watching. That is why the start is so quick.</p>
''' + str(tip('Keep one Playwright version per project and update on purpose. Each Playwright release expects its own browser builds. After you update the package, run the install command again, or the tests stop with an error that says the browser executable does not exist.', 'warn')) + '''
<p>You will see this message about the missing browser at some point, everybody does. &ldquo;Executable doesn&rsquo;t exist&rdquo;. It sounds like a broken computer. It only means: the console was renewed and the games weren&rsquo;t. Run the install command once more.</p>
<p class="key">There are two parts to install, the library and the browsers that belong to it. After each update of the library the browsers have to be installed again.</p>
''', easy=True, kw=['install', 'npm init playwright', 'pip install pytest-playwright', 'maven dependency', 'playwright install', 'with-deps']),

    part('project', '🗂️', 'The files of a new project', '''
<h3>A kitchen in which you find everything</h3>
<p>In a strange kitchen you open five drawers before you find a spoon. But after a while you notice that nearly all kitchens are alike. Cutlery is at the top near the table. Pots are at the bottom near the stove. Rubbish is under the sink.</p>
<p>A project has drawers as well, and they are alike everywhere too. If you know them once, you will find your way around in every company on the first day.</p>
<div class="only-js only-ts">''' + str(viz('pwtree', k='init')) + '''</div>
<div class="only-py">''' + str(viz('pwtree', k='py')) + '''</div>
<div class="only-java">''' + str(viz('pwtree', k='java')) + '''</div>
<p>Click on the files in the picture, one after another. You don&rsquo;t have to understand every line. Ask only one question for each: what would I come here for? For example, you go to the settings file to change the address of the website. You go to the tests folder to write a new test. And you hardly ever go to the folder with the results by hand, it is made anew each time.</p>
[[scaffold]]
<p>This is the test that you get as a present when you create a new project. In the settings file nearly everything is explained by a comment. Four of the lines are worth a closer look, because you will change them soon.</p>
<p><code>baseURL</code> is the front of every address. After that you only write <code>/login</code> in your tests, and if the test shop moves, you change one single line. <code>retries</code> says how often a failed test may try again, here twice on the build server and not at all with you. <code>workers</code> says how many run at the same time. And <code>projects</code> is the list of browsers. If there are three in it, each test runs three times.</p>
<p>Did you notice in the output that both tests ran at the same time, with two workers? Nobody had to ask for that.</p>
<ul>
<li><b>Tests live in their own folder</b>: <code>tests/</code>, or <code>src/test/java</code> in Maven.</li>
<li><b>A naming rule tells the runner what is a test</b>: <code>*.spec.ts</code>, <code>test_*.py</code>, or a class ending in <code>Test</code>.</li>
<li><b>Settings live in one file</b>: <code>playwright.config.ts</code>, <code>pytest.ini</code> and <code>conftest.py</code>, or an options class in Java.</li>
</ul>
<p>The second point is a trap for beginners. You write a wonderful test, you start it, and it says &ldquo;no tests found&rdquo;. Nearly always the file has the wrong name. The runner doesn&rsquo;t look into every file. It goes by the name on the door, and if it says <code>signin.ts</code> there instead of <code>signin.spec.ts</code>, it walks past.</p>
<p class="key">Tests are in a folder of their own, a naming rule says which files are tests, and the settings are in one place. This is so in every language.</p>
''', easy=True, kw=['project structure', 'playwright.config.ts', 'pytest.ini', 'pom.xml', 'scaffold']),

    part('codegen', '🎬', 'Record a test with codegen', '''
<h3>Somebody writes along while you show it</h3>
<p>An old carpenter is supposed to pass on how he makes a drawer. He isn&rsquo;t good at writing. So the apprentice sits next to him with a notepad and writes down each movement. Afterwards there are eight pages. It says there that he scratched his ear and that he had picked up the wrong chisel first. But everything that matters is in it too.</p>
<p>Codegen is this apprentice. You start it, a browser opens, and next to it a second window. Whatever you do in the browser, it writes down as code, in your language, line by line, while you are watching.</p>
<pre class="src">''' + str(by(java='mvn exec:java -e -D exec.mainClass=com.microsoft.playwright.CLI -D exec.args="codegen --target java-junit http://localhost:4173/login"',
         py='playwright codegen --target python-pytest http://localhost:4173/login',
         js='npx playwright codegen http://localhost:4173/login')) + '''</pre>
<p>One command and the address from which you want to begin. That is all.</p>
''' + str(figure('codegen-start.jpg', 'The Brainy Shop sign in page on the left and an almost empty Playwright Inspector on the right', 'Codegen just started. The recording browser is on the left, the Inspector on the right. The small toolbar over the page has buttons to pick a locator and to add checks.')) + '''
<div class="only-ts only-js">''' + str(figure('codegen-ts.jpg', 'The products page after signing in, with the recorded TypeScript test in the Inspector', 'After typing the email and password and clicking Sign in. The Inspector shows the recorded Playwright Test code.')) + '''</div>
<div class="only-py">''' + str(figure('codegen-py.jpg', 'The products page after signing in, with the recorded pytest code in the Inspector', 'The same recording with the target set to Pytest.')) + '''</div>
<div class="only-java">''' + str(figure('codegen-java.jpg', 'The products page after signing in, with the recorded JUnit code in the Inspector', 'The same recording with the target set to Java JUnit.')) + '''</div>
<p>On the left the page, on the right the writer. At the top there is a small bar with two buttons that are easy to miss. With one you point at something and get its name in code, without anything being clicked. With the other you add a check: &ldquo;this text has to be there&rdquo;. Use it. Otherwise your apprentice only writes down movements and never whether the drawer fits in the end.</p>
[[codegen]]
<p>This is what came out of it. It works. But read it like a text by somebody who writes down everything. First it clicks into the field, then it fills it in. The click isn&rsquo;t necessary, because filling in goes to the field by itself. The test is called &ldquo;test&rdquo;. And at the end it presses the button, and that is it. Whether anybody was signed in, nobody has looked.</p>
[[clean]]
<p>Now the same thing tidied up. Half the lines, a name that says something, and at the end a check. It took two minutes. This is how you should think of codegen: it writes the first draft and you write the text.</p>
''' + str(tip('Codegen picks locators the same way you should: role and accessible name first, then label, placeholder or text, and a test id only when nothing better exists. When the recorded locator looks odd, the page itself is often missing a label, which is worth reporting to the developers.', 'pro')) + '''
<p>Here is a use that many people overlook. When you come to a page that you don&rsquo;t know, let codegen run and click on the difficult things. It shows you what it would call them. If a strange, long name comes out, then the page itself has a weakness. A field without a label is hard to find for your test, and it is just as hard for a blind person whose computer reads the page aloud. Tell the developers. You will be doing a favour to more than your test.</p>
<p class="key">Codegen writes code while you click. Take it as a first draft, give the test a good name, remove what is superfluous and add a check at the end.</p>
''', easy=True, kw=['codegen', 'record', 'inspector', 'target', 'python-pytest', 'java-junit']),

    part('run', '▶️', 'Running tests from the terminal', '''
<h3>The remote control</h3>
<p>With a new television nobody reads the thick manual. You find out how to switch it on, how to make it louder and how to change the channel. After a week you know six buttons, and with these you get by for years.</p>
<p>There are about eight commands for running tests, and you need three of them every day.</p>
''' + str(table(['I want to', '☕ Java (Maven)', '🐍 Python (pytest)', '🟨🔷 Playwright Test'], [
    ['run every test', '<code>mvn test</code>', '<code>pytest</code>', '<code>npx playwright test</code>'],
    ['run one file', '<code>mvn test -Dtest=ShopTest</code>', '<code>pytest tests/test_shop.py</code>', '<code>npx playwright test tests/shop.spec.ts</code>'],
    ['run tests by name', '<code>-Dtest="ShopTest#signIn"</code>', '<code>-k sign_in</code>', '<code>-g "sign in"</code>'],
    ['see the browser', '<code>setHeadless(false)</code> in the options', '<code>--headed</code>', '<code>--headed</code>'],
    ['slow every action down', '<code>setSlowMo(500)</code> in the launch options', '<code>--slowmo 500</code>', '<code>launchOptions: { slowMo: 500 }</code> in the config'],
    ['pick a browser', '<code>setBrowserName("firefox")</code>', '<code>--browser firefox</code>', '<code>--project=firefox</code>'],
    ['debug step by step', '<code>PWDEBUG=1 mvn test</code>', '<code>PWDEBUG=1 pytest -s</code>', '<code>--debug</code> or <code>--ui</code>'],
    ['run 4 at a time', 'JUnit parallel settings', '<code>-n 4</code> (pytest-xdist)', '<code>--workers=4</code>'],
])) + '''
<p>The first is for in between: run everything. The second and the third you need while you are working on something. If you are just building the page for signing in, you don&rsquo;t want to wait for two hundred other tests. The fourth is for watching. With &ldquo;headed&rdquo; a window appears, and you see the browser at work. It is so quick that you hardly notice anything, that is what &ldquo;slow every action down&rdquo; is for.</p>
<p>And then there is the button for when nothing works any more. In debug mode Playwright stops at every step and waits for you. You can look around on the page, go one step further, look again. There is a chapter of its own about this, chapter 13.</p>
[[pick]]
<p>Two tests in the file, only one runs. You write part of the name, and everything that contains this part takes part. Now you see why it was worth giving good names. If your tests are called &ldquo;test1&rdquo; to &ldquo;test40&rdquo;, this doesn&rsquo;t help you at all.</p>
[[list]]
<p>This command runs nothing. It only shows what would be run. It sounds useless until the first time that you start a filter, wait for twenty minutes and then see that three tests were missing. So look at the list first and then run it.</p>
<p class="key">You need three commands every day, for all tests, for one file and for one name. The headed and debug options are for watching and for searching.</p>
''', kw=['run tests', 'cli', 'headed', 'grep', '-k', '-Dtest', 'list', 'debug']),

    part('ide', '🧑‍💻', 'Your editor', '''
<h3>A well-lit workbench</h3>
<p>You can sharpen a knife on a doorstep. But somebody who does it every day will at some point put up a bench with good light, with everything within reach.</p>
<ul>
<li><b>VS Code with the Playwright Test extension</b> (JavaScript and TypeScript). It adds a Testing panel to run or debug one test with a click, a <b>Show browser</b> option, <b>Pick locator</b> to hover the page and copy a locator, and <b>Record new</b> to start codegen inside the editor. Since version 1.56 it can also set up the Playwright test agents.</li>
<li><b>IntelliJ IDEA</b> (Java). JUnit and TestNG tests get a green run button next to every method. Add <code>PWDEBUG=1</code> to the run configuration to open the Inspector.</li>
<li><b>PyCharm or VS Code with the Python extension</b> (Python). Both understand pytest, so every <code>test_</code> function gets a run button. Set the interpreter to the project's <code>.venv</code>.</li>
</ul>
<p>What is the advantage over the terminal? Next to each test there is a small green triangle. One click, and exactly this one runs. If it fails, the red is right at the line where it happened. And while you are writing, the editor suggests what is possible at this point. You don&rsquo;t have to know whether it is called <code>getByRole</code> or <code>getByRoles</code>. You type <code>get</code>, and there is the list.</p>
''' + str(tip('Turn on format on save and a linter in your editor from day one. In TypeScript, the ESLint rule <code>@typescript-eslint/no-floating-promises</code> catches a missing <code>await</code>, the bug from chapter 1, before you even run the test.', 'pro')) + '''
<p>A linter is somebody who looks over your shoulder and says: &ldquo;You&rsquo;ve forgotten something there.&rdquo; For the forgotten <code>await</code> that is worth gold, because this mistake doesn&rsquo;t show any red line by itself. The test simply does strange things. The linter sees it before you even start.</p>
<p>But don&rsquo;t spend your first day decorating the bench. An editor, the extension, and off you go. You will notice yourself what you are missing.</p>
<p class="key">Any editor will do, but one that shows a run button next to each test and suggests the commands saves you time every day.</p>
''', easy=True, kw=['vs code', 'extension', 'intellij', 'pycharm', 'pick locator']),

    part('update', '🔄', 'Updating Playwright safely', '''
<h3>The service for the car</h3>
<p>There are people who take their car to the garage once a year, and people who wait until something smokes. For the first it is a small bill and an hour of waiting. For the second it is a tow truck.</p>
<p>Playwright gets a new version about once a month. New browsers are in it, because Chrome, Firefox and Safari carry on as well. If you stay on an old version for two years, you are testing with a browser that none of your customers has any more.</p>
''' + str(table(['Language', 'Update the package', 'Then'], [
    ['☕ Java', 'change <code>&lt;version&gt;</code> in pom.xml', 'run the tests. The new browsers download on first use, or run the CLI <code>install</code> command'],
    ['🐍 Python', '<code>pip install -U pytest-playwright playwright</code>', '<code>playwright install --with-deps</code>'],
    ['🟨🔷 JavaScript and TypeScript', '<code>npm install -D @playwright/test@latest</code>', '<code>npx playwright install --with-deps</code>'],
])) + '''
<p>There are always two steps, the library and then the browsers. You already know why. Do it on a branch, that is on a copy of the project where you can try something out without disturbing the others. Let all the tests run. If they are green, take it over. If three are red, you have time to look at them in peace.</p>
''' + str(tip('Pin exact versions in your project (no ^ in package.json, == in requirements.txt). Then a teammate and the CI server always run the same Playwright, and an update is a change you can see and review.', 'tip')) + '''
<p>Why pin the exact number? Imagine it says &ldquo;at least 1.63&rdquo; in the project. Your colleague installs it a week after you and gets 1.64. The build server gets 1.65 the next night. Now three machines are testing with three different browsers, and nobody decided that. With an exact number an update is a line that somebody changed, on a certain day, with their name next to it.</p>
<h3>A second example: the community choir&rsquo;s ticket page</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Llangollen in Wales, Angharad runs the ticket page for a choir. It has 60 members and gives four concerts a year. Two people help her, Idris, who used to be a teacher, and Betsan, who is still at school.</p>
<p>They want to test the page before each concert. Angharad sets it up on her computer, and it runs. She sends the folder to the others. &ldquo;Just start it.&rdquo; In the evening Idris calls. &ldquo;It says command not found.&rdquo; He had never installed Python. The next day he calls again. &ldquo;Now it says executable doesn&rsquo;t exist.&rdquo; He had installed the library but not the browsers. &ldquo;Why didn&rsquo;t you tell me?&rdquo; &ldquo;I didn&rsquo;t know any more that I&rsquo;d done it,&rdquo; says Angharad.</p>
<p>So the three write a page, six lines long. Install this. Type that, then a number must appear. Type this, it takes three minutes, get yourself a cup of tea. Type that, then it must say &ldquo;2 passed&rdquo;. Betsan, who has done nothing so far, has to do it by the page alone, without asking. She gets stuck at line four, because there is a folder missing in it. They correct line four.</p>
<p>Idris doesn&rsquo;t like programming. But he likes codegen. He clicks his way through a ticket purchase as he would with his sister, and code appears on the right. He sends it to Angharad every time. There are always things in it like &ldquo;clicks into the empty area&rdquo;. Once he had looked up the weather in the middle. She crosses it out and adds the last line, the one that checks. &ldquo;You always write the same thing at the end,&rdquo; he says. &ldquo;Without that I only know that you were there,&rdquo; says Angharad.</p>
<p>In autumn it suddenly fails for Betsan, and only for her. They compare line by line. It takes an hour until one of them thinks of asking for the version. She had a new laptop and had installed everything fresh, so she had a newer one. Since then the exact number has been on the page. And on the first Sunday after each concert, when nothing is urgent, they all three update together.</p>
<h3>A wrong belief: you have to understand everything before you can start</h3>
<p>The settings file has eighty lines, there are four commands with ten options each, and there is a whole page about each option. Nobody in your team knows all of it. The people who wrote it look things up as well. You need one test that runs. Then change one thing and see what happens. In this way you know after a week which five lines are important for you, and the rest you will find when you need it.</p>
<h3>What you should take with you</h3>
<p>First the runtime, then the library, then the browsers, and after each step a command that shows whether it is there. A project has a folder for tests, a naming rule and one place for settings. Codegen writes a draft, and you make a test out of it by giving it a name and a check. For every day you need three commands. And pin the version, and update on purpose, regularly and in small steps.</p>
<p>Something for today: install Playwright in your language and get one test to run. Write down each step on a sheet of paper, including the mistakes. This sheet will save the next person in your team half a day.</p>
<p class="key">Update about once a month on a branch, first the library and then the browsers, run all the tests and only then take it over. Pin the exact version.</p>
''', kw=['update', 'upgrade', 'version', 'release notes']),
]

INFO = {'title': 'From nothing to a running test', 'panels': [
    panel([['e', '🧰'], ['t', 'java · python · node', {'b': 1}]], 'Runtime', 'Install your language first.', 'Check it with a version command.'),
    panel([['e', '📦'], ['t', 'install the package', {'b': 1}]], 'Package', 'Maven, pip or npm.', 'Pin the exact version.'),
    panel([['e', '🌐'], ['t', 'playwright install', {'b': 1}]], 'Browsers', 'Playwright brings its own.', '--with-deps adds the Linux libraries.'),
    panel([['e', '🎬'], ['t', 'codegen', {'b': 1}]], 'Record', 'Click around, get code.', 'Then clean it up and add a check.')],
    'remember': 'Install the runtime, the Playwright package and its browsers, record a first draft with codegen, then turn it into a real test with a clear name and a check.'}

REAL = [
    ['🆕', 'First day in a QA team', 'A new tester clones the repository, runs the install command from the README and then the whole suite. If that takes more than ten minutes to get working, the team writes the missing steps into the README.'],
    ['🔁', 'A monthly update', 'One person updates Playwright on a branch every month, runs the suite in CI and reads the release notes, so the team never falls a year behind and faces one huge jump.'],
    ['🎬', 'Learning a new page fast', 'A tester has to cover a new checkout screen. Five minutes of codegen gives working locators for every field, and the next half hour goes into good checks and test data.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter installs Playwright in Java, Python, JavaScript and TypeScript, explains the project files, records a test with codegen and shows how to run tests from the terminal.',
        'यह अध्याय Java, Python, JavaScript और TypeScript में Playwright install करता है, project की files समझाता है, codegen से टेस्ट रिकॉर्ड करता है और terminal से टेस्ट चलाना दिखाता है।',
        'ಈ ಅಧ್ಯಾಯ Java, Python, JavaScript ಮತ್ತು TypeScript ನಲ್ಲಿ Playwright install ಮಾಡುತ್ತದೆ, project files ವಿವರಿಸುತ್ತದೆ, codegen ಮೂಲಕ ಟೆಸ್ಟ್ ರೆಕಾರ್ಡ್ ಮಾಡುತ್ತದೆ ಮತ್ತು terminal ನಿಂದ ಟೆಸ್ಟ್ ನಡೆಸುವುದನ್ನು ತೋರಿಸುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ Java, Python, JavaScript ଓ TypeScript ରେ Playwright install କରେ, project files ବୁଝାଏ, codegen ଦ୍ୱାରା ଟେଷ୍ଟ ରେକର୍ଡ କରେ ଏବଂ terminal ରୁ ଟେଷ୍ଟ ଚଳାଇବା ଦେଖାଏ।',
        'يثبّت هذا الفصل Playwright في Java وPython وJavaScript وTypeScript، ويشرح ملفات المشروع، ويسجّل اختبارًا باستخدام codegen، ويبيّن كيفية تشغيل الاختبارات من الطرفية.',
        'Dieses Kapitel installiert Playwright in Java, Python, JavaScript und TypeScript, erklärt die Projektdateien, nimmt einen Test mit Codegen auf und zeigt, wie man Tests im Terminal startet.'),
    say('need', 'What you need', 'You need Java 8 or later, Python 3.8 or later, or Node.js 22, 24 or 26, plus a package tool such as Maven, pip or npm, and a good editor.',
        'आपको Java 8 या नया, Python 3.8 या नया, या Node.js 22, 24 या 26 चाहिए, साथ में Maven, pip या npm जैसा package tool और एक अच्छा editor।',
        'ನಿಮಗೆ Java 8 ಅಥವಾ ಹೊಸದು, Python 3.8 ಅಥವಾ ಹೊಸದು, ಅಥವಾ Node.js 22, 24 ಅಥವಾ 26, ಜೊತೆಗೆ Maven, pip ಅಥವಾ npm ನಂತಹ package tool ಮತ್ತು ಒಳ್ಳೆಯ editor ಬೇಕು.',
        'ଆପଣଙ୍କୁ Java 8 କିମ୍ବା ନୂଆ, Python 3.8 କିମ୍ବା ନୂଆ, କିମ୍ବା Node.js 22, 24 ବା 26, ସହିତ Maven, pip ବା npm ଭଳି package tool ଏବଂ ଏକ ଭଲ editor ଦରକାର।',
        'تحتاج إلى Java 8 أو أحدث، أو Python 3.8 أو أحدث، أو Node.js 22 أو 24 أو 26، مع أداة حزم مثل Maven أو pip أو npm، ومحرر جيد.',
        'Du brauchst Java 8 oder neuer, Python 3.8 oder neuer oder Node.js 22, 24 oder 26, dazu ein Paketwerkzeug wie Maven, pip oder npm und einen guten Editor.'),
    say('install', 'Install Playwright', 'In Java add the Maven dependency. In Python run pip install pytest-playwright and then playwright install. In JavaScript and TypeScript run npm init playwright at latest. Then check the version.',
        'Java में Maven dependency जोड़ें। Python में pip install pytest-playwright और फिर playwright install चलाएँ। JavaScript और TypeScript में npm init playwright at latest चलाएँ। फिर version जाँचें।',
        'Java ದಲ್ಲಿ Maven dependency ಸೇರಿಸಿ. Python ನಲ್ಲಿ pip install pytest-playwright ಮತ್ತು ನಂತರ playwright install ನಡೆಸಿ. JavaScript ಮತ್ತು TypeScript ನಲ್ಲಿ npm init playwright at latest ನಡೆಸಿ. ನಂತರ version ಪರಿಶೀಲಿಸಿ.',
        'Java ରେ Maven dependency ଯୋଡନ୍ତୁ। Python ରେ pip install pytest-playwright ଏବଂ ପରେ playwright install ଚଳାନ୍ତୁ। JavaScript ଓ TypeScript ରେ npm init playwright at latest ଚଳାନ୍ତୁ। ତାପରେ version ଯାଞ୍ଚ କରନ୍ତୁ।',
        'في Java أضف اعتمادية Maven. في Python شغّل pip install pytest-playwright ثم playwright install. في JavaScript وTypeScript شغّل npm init playwright at latest. ثم تحقق من الإصدار.',
        'In Java fügst du die Maven-Abhängigkeit hinzu. In Python führst du pip install pytest-playwright und dann playwright install aus. In JavaScript und TypeScript führst du npm init playwright at latest aus. Danach prüfst du die Version.'),
    say('project', 'Project files', 'A project keeps tests in their own folder, uses a naming rule so the runner finds them, and keeps all settings in one file such as playwright config, pytest ini or an options class.',
        'Project में टेस्ट अलग folder में रहते हैं, एक naming rule से runner उन्हें ढूँढता है, और सारी settings एक file में रहती हैं जैसे playwright config, pytest ini या options class।',
        'Project ನಲ್ಲಿ ಟೆಸ್ಟ್‌ಗಳು ಪ್ರತ್ಯೇಕ folder ನಲ್ಲಿರುತ್ತವೆ, naming rule ಮೂಲಕ runner ಅವುಗಳನ್ನು ಹುಡುಕುತ್ತದೆ ಮತ್ತು ಎಲ್ಲಾ settings playwright config, pytest ini ಅಥವಾ options class ನಂತಹ ಒಂದೇ file ನಲ್ಲಿರುತ್ತವೆ.',
        'Project ରେ ଟେଷ୍ଟ ଅଲଗା folder ରେ ରହେ, naming rule ଦ୍ୱାରା runner ସେମାନଙ୍କୁ ଖୋଜେ, ଏବଂ ସବୁ settings playwright config, pytest ini ବା options class ଭଳି ଗୋଟିଏ file ରେ ରହେ।',
        'يحتفظ المشروع بالاختبارات في مجلد خاص، ويستخدم قاعدة تسمية ليجدها المشغّل، ويضع كل الإعدادات في ملف واحد مثل playwright config أو pytest ini أو صنف الخيارات.',
        'Ein Projekt hält die Tests in einem eigenen Ordner, nutzt eine Namensregel, damit der Runner sie findet, und bündelt alle Einstellungen in einer Datei wie playwright config, pytest ini oder einer Options-Klasse.'),
    say('codegen', 'Codegen', 'Codegen records what you do in a browser and writes it as code in your language. Use it as a first draft, then remove extra clicks, use the base URL and add a check at the end.',
        'Codegen ब्राउज़र में आपके काम रिकॉर्ड करके आपकी भाषा में code लिखता है। इसे पहला draft मानें, फिर फालतू clicks हटाएँ, base URL इस्तेमाल करें और अंत में check जोड़ें।',
        'Codegen ಬ್ರೌಸರ್‌ನಲ್ಲಿ ನೀವು ಮಾಡುವುದನ್ನು ರೆಕಾರ್ಡ್ ಮಾಡಿ ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ code ಬರೆಯುತ್ತದೆ. ಅದನ್ನು ಮೊದಲ draft ಆಗಿ ಬಳಸಿ, ಹೆಚ್ಚುವರಿ clicks ತೆಗೆದು, base URL ಬಳಸಿ, ಕೊನೆಗೆ check ಸೇರಿಸಿ.',
        'Codegen ବ୍ରାଉଜରରେ ଆପଣ ଯାହା କରନ୍ତି ତାହା ରେକର୍ଡ କରି ଆପଣଙ୍କ ଭାଷାରେ code ଲେଖେ। ଏହାକୁ ପ୍ରଥମ draft ଭାବେ ନିଅନ୍ତୁ, ଅଧିକ clicks ହଟାନ୍ତୁ, base URL ବ୍ୟବହାର କରନ୍ତୁ ଏବଂ ଶେଷରେ check ଯୋଡନ୍ତୁ।',
        'يسجّل codegen ما تفعله في المتصفح ويكتبه شيفرة بلغتك. استخدمه كمسودة أولى، ثم احذف النقرات الزائدة واستخدم العنوان الأساسي وأضف تحققًا في النهاية.',
        'Codegen zeichnet auf, was du im Browser tust, und schreibt es als Code in deiner Sprache. Nutze es als ersten Entwurf, entferne dann überflüssige Klicks, verwende die Basis-URL und füge am Ende eine Prüfung hinzu.'),
    say('run', 'Running tests', 'Run all tests with mvn test, pytest or npx playwright test. Pick tests by name with minus D test, minus k or minus g, and list them first to check your filter.',
        'सारे टेस्ट mvn test, pytest या npx playwright test से चलाएँ। नाम से टेस्ट चुनने के लिए minus D test, minus k या minus g लगाएँ, और filter जाँचने के लिए पहले उनकी सूची देखें।',
        'ಎಲ್ಲಾ ಟೆಸ್ಟ್‌ಗಳನ್ನು mvn test, pytest ಅಥವಾ npx playwright test ಮೂಲಕ ನಡೆಸಿ. ಹೆಸರಿನಿಂದ ಆಯ್ಕೆ ಮಾಡಲು minus D test, minus k ಅಥವಾ minus g ಬಳಸಿ, filter ಪರಿಶೀಲಿಸಲು ಮೊದಲು ಪಟ್ಟಿ ನೋಡಿ.',
        'ସବୁ ଟେଷ୍ଟ mvn test, pytest ବା npx playwright test ରେ ଚଳାନ୍ତୁ। ନାମ ଅନୁସାରେ ବାଛିବାକୁ minus D test, minus k ବା minus g ବ୍ୟବହାର କରନ୍ତୁ, ଏବଂ filter ଯାଞ୍ଚ ପାଇଁ ପ୍ରଥମେ ତାଲିକା ଦେଖନ୍ତୁ।',
        'شغّل كل الاختبارات بـ mvn test أو pytest أو npx playwright test. اختر الاختبارات بالاسم باستخدام ناقص D test أو ناقص k أو ناقص g، واعرض قائمتها أولًا للتحقق من المرشح.',
        'Starte alle Tests mit mvn test, pytest oder npx playwright test. Wähle Tests per Name mit minus D test, minus k oder minus g und liste sie vorher auf, um deinen Filter zu prüfen.'),
    say('ide', 'Your editor', 'VS Code has a Playwright extension with run buttons, pick locator and record. IntelliJ suits Java and PyCharm suits Python, and both give every test a run button.',
        'VS Code में Playwright extension है जिसमें run buttons, pick locator और record हैं। Java के लिए IntelliJ और Python के लिए PyCharm अच्छे हैं, दोनों हर टेस्ट को run button देते हैं।',
        'VS Code ನಲ್ಲಿ run buttons, pick locator ಮತ್ತು record ಇರುವ Playwright extension ಇದೆ. Java ಗೆ IntelliJ ಮತ್ತು Python ಗೆ PyCharm ಸೂಕ್ತ, ಎರಡೂ ಪ್ರತಿ ಟೆಸ್ಟ್‌ಗೆ run button ನೀಡುತ್ತವೆ.',
        'VS Code ରେ run buttons, pick locator ଓ record ଥିବା Playwright extension ଅଛି। Java ପାଇଁ IntelliJ ଓ Python ପାଇଁ PyCharm ଉପଯୁକ୍ତ, ଦୁହେଁ ପ୍ରତ୍ୟେକ ଟେଷ୍ଟକୁ run button ଦିଅନ୍ତି।',
        'يحتوي VS Code على إضافة Playwright فيها أزرار تشغيل واختيار المحدد والتسجيل. يناسب IntelliJ لغة Java ويناسب PyCharm لغة Python، وكلاهما يعطي كل اختبار زر تشغيل.',
        'VS Code hat eine Playwright-Erweiterung mit Startknöpfen, Pick Locator und Aufnahme. IntelliJ passt zu Java und PyCharm zu Python, und beide geben jedem Test einen Startknopf.'),
    say('update', 'Updating safely', 'Update Playwright on a branch, install the matching browsers again, run the whole suite and read the release notes. Pin exact versions so everyone runs the same one.',
        'Playwright को branch पर update करें, matching browsers फिर से install करें, पूरा suite चलाएँ और release notes पढ़ें। Exact versions pin करें ताकि सब एक ही version चलाएँ।',
        'Playwright ಅನ್ನು branch ನಲ್ಲಿ update ಮಾಡಿ, ಹೊಂದುವ browsers ಮತ್ತೆ install ಮಾಡಿ, ಪೂರ್ಣ suite ನಡೆಸಿ ಮತ್ತು release notes ಓದಿ. ಎಲ್ಲರೂ ಒಂದೇ version ನಡೆಸಲು exact versions pin ಮಾಡಿ.',
        'Playwright କୁ branch ରେ update କରନ୍ତୁ, ମେଳ ଖାଉଥିବା browsers ପୁଣି install କରନ୍ତୁ, ପୂରା suite ଚଳାନ୍ତୁ ଏବଂ release notes ପଢ଼ନ୍ତୁ। ସମସ୍ତେ ଏକା version ଚଳାଇବା ପାଇଁ exact versions pin କରନ୍ତୁ।',
        'حدّث Playwright في فرع منفصل، وثبّت المتصفحات المطابقة مرة أخرى، وشغّل كل الاختبارات واقرأ ملاحظات الإصدار. ثبّت الإصدارات بدقة ليعمل الجميع على الإصدار نفسه.',
        'Aktualisiere Playwright auf einem Branch, installiere die passenden Browser erneut, führe die ganze Suite aus und lies die Release Notes. Lege exakte Versionen fest, damit alle dieselbe nutzen.'),
    say('practice', 'Playground labs', 'In the labs you clean up a recorded test and write a search test, then run them against the practice shop in your language.',
        'Labs में आप एक रिकॉर्ड किया गया टेस्ट साफ़ करते हैं और एक search टेस्ट लिखते हैं, फिर उन्हें अपनी भाषा में practice shop पर चलाते हैं।',
        'Labs ನಲ್ಲಿ ನೀವು ರೆಕಾರ್ಡ್ ಮಾಡಿದ ಟೆಸ್ಟ್ ಸ್ವಚ್ಛಗೊಳಿಸಿ ಒಂದು search ಟೆಸ್ಟ್ ಬರೆಯುತ್ತೀರಿ, ನಂತರ ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ practice shop ಮೇಲೆ ನಡೆಸುತ್ತೀರಿ.',
        'Labs ରେ ଆପଣ ଏକ ରେକର୍ଡ ହୋଇଥିବା ଟେଷ୍ଟ ସଫା କରନ୍ତି ଏବଂ ଏକ search ଟେଷ୍ଟ ଲେଖନ୍ତି, ତାପରେ ନିଜ ଭାଷାରେ practice shop ଉପରେ ଚଳାନ୍ତି।',
        'في المختبرات تنظّف اختبارًا مسجّلًا وتكتب اختبار بحث، ثم تشغّلهما على متجر التدريب بلغتك.',
        'In den Labs räumst du einen aufgenommenen Test auf und schreibst einen Suchtest, dann führst du beide in deiner Sprache gegen den Übungsshop aus.'),
]

QUIZ = [
    quiz(1, 'Which command creates a new JavaScript or TypeScript Playwright project?', ['npm install playwright', 'npm init playwright@latest', 'npx create-react-app', 'playwright new'], 1,
         'It asks four questions.', '<code>npm init playwright@latest</code> creates the config, a tests folder, an example test and optionally a GitHub Actions workflow.'),
    quiz(1, 'In Python, which package gives you the page fixture for pytest?', ['playwright-pytest', 'pytest-playwright', 'pytest-browser', 'selenium'], 1,
         'The plugin name starts with pytest.', '<code>pytest-playwright</code> installs Playwright and adds fixtures such as <code>page</code>, <code>context</code> and <code>browser</code>.'),
    quiz(1, 'What does playwright install --with-deps add on Linux?', ['Node.js', 'The operating system libraries the browsers need', 'Java', 'VS Code'], 1,
         'deps means dependencies.', 'It installs the browsers and the system libraries such as fonts and graphics libraries that the browsers need.'),
    quiz(1, 'Which file name will Playwright Test pick up as a test file?', ['login.ts', 'login.spec.ts', 'spec-login.ts', 'login.test.txt'], 1,
         'Look at the starter test.', 'By default Playwright Test runs files ending in <code>.spec</code> or <code>.test</code> with a JavaScript or TypeScript extension.'),
    quiz(2, 'Codegen wrote <code>click()</code> and then <code>fill()</code> on the same box. Why can you delete the click?', ['click is slower', 'fill focuses the box by itself', 'click is not allowed', 'fill clicks twice'], 1,
         'What does fill do first?', '<code>fill</code> waits for the box, focuses it and types the value, so a click before it adds nothing.'),
    quiz(2, 'How do you run only the tests whose names contain sign_in with pytest?', ['pytest -g sign_in', 'pytest -k sign_in', 'pytest --only sign_in', 'pytest sign_in'], 1,
         'pytest uses one letter for keyword expressions.', '<code>-k</code> selects tests by a keyword expression on their names.'),
    quiz(2, 'How do you run the Java test method signIn in class ShopTest with Maven?', ['mvn test -k signIn', 'mvn test -Dtest="ShopTest#signIn"', 'mvn signIn', 'mvn test --grep signIn'], 1,
         'Surefire reads a system property.', 'Maven Surefire takes <code>-Dtest=Class#method</code>.'),
    quiz(2, 'You updated Playwright and now tests fail saying the browser executable does not exist. What is missing?', ['A reboot', 'Installing the browsers for the new version', 'A new config file', 'Java 21'], 1,
         'Each version expects its own browser builds.', 'Run the install command again after every update so the matching browser builds are downloaded.'),
    quiz(2, 'Which target makes codegen write pytest code?', ['python', 'python-async', 'python-pytest', 'pytest'], 2,
         'The list of targets is in codegen --help.', '<code>--target python-pytest</code> writes a pytest test. <code>python</code> writes a plain script.'),
    quiz(3, 'Since version 1.57, what does Playwright run when you ask for headless Chromium?', ['Full Chromium', 'Chrome Headless Shell', 'Firefox', 'Edge'], 1,
         'Look at the dry run output.', 'Playwright now uses Chrome for Testing builds. Headed runs use chrome and headless runs use the smaller chrome-headless-shell.'),
    quiz(3, 'Why pin exact versions such as playwright==1.63.0?', ['It is faster', 'Every machine and the CI server run the same version, and updates become visible changes', 'pip needs it', 'It downloads fewer browsers'], 1,
         'Think about a teammate installing a month later.', 'Without a pin, a fresh install can bring a newer version than yours, and the suite behaves differently on different machines.'),
    quiz(3, 'Which environment variable tells Playwright where browsers are installed?', ['PW_HOME', 'PLAYWRIGHT_BROWSERS_PATH', 'BROWSER_DIR', 'PWDEBUG'], 1,
         'It appears in the dry run explanation.', '<code>PLAYWRIGHT_BROWSERS_PATH</code> overrides the default cache folder. <code>PWDEBUG</code> turns on the Inspector.'),
]

CALC = [
    calc(1, 'A suite has 2 tests and the scaffolded config has 3 browser projects. How many test runs does npx playwright test make?', 6, '2 × 3', ['2 tests × 3 projects', '= 6 runs']),
    calc(1, 'pytest found 2 tests and -k selected 1. How many were deselected?', 1, '2 minus 1', ['2 collected', '1 selected', '2 - 1 = 1 deselected']),
    calc(2, 'Chromium, Firefox and WebKit together download about 450 MB. A CI job installs them on every run, 40 runs a day. About how many GB a day is that?', 18,
         '450 × 40, then divide by 1000', ['450 MB × 40 = 18000 MB', '18000 ÷ 1000 = 18 GB a day, which is why CI images and caches matter']),
    calc(2, 'Recording a test with codegen took 4 minutes and cleaning it up took 6. Writing it by hand would take 25 minutes. How many minutes did codegen save?', 15,
         '25 minus the total of the two', ['4 + 6 = 10 minutes', '25 - 10 = 15 minutes saved']),
    calc(2, 'Playwright releases about one minor version a month. A team that never updates is how many versions behind after 2 years?', 24, '12 a year', ['12 × 2 = 24 versions behind']),
    calc(3, 'The codegen recording has 6 lines in the test body. Clean up removes the 2 extra clicks and adds 1 check. How many lines are left?', 5,
         '6 minus 2 plus 1', ['6 - 2 = 4', '4 + 1 = 5 lines']),
    calc(3, 'A team of 8 testers each loses 15 minutes a week to a missing install step in the README. How many hours a month (4 weeks) is that?', 8,
         '8 × 15 × 4 minutes, then divide by 60', ['8 × 15 = 120 minutes a week', '120 × 4 = 480 minutes', '480 ÷ 60 = 8 hours']),
    calc(3, 'A config sets 4 workers and the suite has 20 tests of equal length, 30 seconds each. About how many seconds does the run take?', 150,
         '20 tests share 4 workers', ['20 ÷ 4 = 5 tests per worker', '5 × 30 s = 150 s']),
]

LABS = [
    {'id': 'cleanup', 'title': 'Clean up a recorded test', 'name': 'a customer can sign in',
     'task': 'This is the code codegen recorded. Remove the two extra <code>click()</code> lines, use the relative address <code>/login</code> and add a check that <b>Hello, Asha</b> is visible.',
     'goal': 'The recorded test is cleaned up and ends with a check.', 'start': '/login',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('test', async ({ page }) => {
  await page.goto('http://localhost:4173/login');
  await page.getByRole('textbox', { name: 'Email' }).click();
  await page.getByRole('textbox', { name: 'Email' }).fill('asha@shop.example');
  await page.getByRole('textbox', { name: 'Password' }).click();
  await page.getByRole('textbox', { name: 'Password' }).fill('s3cret');
  await page.getByRole('button', { name: 'Sign in' }).click();
});'''},
     'answer': {'ts': CLEAN_TS},
     'hint': '<code>fill</code> focuses the box by itself, so the clicks on the text boxes can go. End with <code>expect(page.getByText(\'Hello, Asha\')).toBeVisible()</code>.',
     'why': 'A recorded test is a draft. A good test has a clear name, uses the base URL so it can run against any environment, and ends with a check.',
     'check': [['ctx.loggedIn', 'Asha is signed in'], ["!/textbox[^\\n]*\\.click\\(/.test(ctx.code)", 'No extra clicks on the text boxes'], ["/Hello, Asha/.test(ctx.code)", 'The test checks the greeting']]},
    {'id': 'search', 'title': 'Search for a product', 'name': 'search finds the mug',
     'task': 'Open <code>/products</code>, type <b>mug</b> into the box with the placeholder <b>Search products</b>, and check that <b>Coffee mug</b> is visible and <b>Gel pen</b> is not.',
     'goal': 'The search shows the mug and hides the pen.', 'start': '/products',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('search finds the mug', async ({ page }) => {
  await page.goto('/products');
  // type into the search box, then check what is shown
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('search finds the mug', async ({ page }) => {
  await page.goto('/products');
  await page.getByPlaceholder('Search products').fill('mug');
  await expect(page.getByText('Coffee mug')).toBeVisible();
  await expect(page.getByText('Gel pen')).toBeHidden();
});'''},
     'hint': 'Use <code>getByPlaceholder</code> for the search box. To check that something is gone, use <code>toBeHidden()</code>.',
     'why': 'Checking what disappears is as important as checking what appears. A search that shows everything would pass the first check but fail the second.',
     'check': [["ctx.url.includes('/products')", 'The test opened the products page'], ["/[Hh]idden|isHidden|not_to_be_visible|ToBeHiddenAsync/.test(ctx.code)", 'The test checks that the pen is hidden']]},
]

T = {
    'slug': 'pw-setup', 'title': 'Installing Playwright and your first project', 'short': 'Install and set up', 'emoji': '🧰', 'module': MODULE, 'minutes': 18,
    'lead': 'Install Playwright in Java, Python, JavaScript and TypeScript, walk through the files of a new project, record a test with codegen and run tests from the terminal like you will every day at work.',
    'desc': 'Requirements, installing Playwright with Maven, pip and npm, browser downloads, the files of a new project, codegen with real screenshots, running and filtering tests, editors and safe updates.',
    'summary': 'Runtime and operating system requirements, installing with Maven, pip and npm init playwright, checking the version, where browsers are installed and Chrome for Testing, the real files of a scaffolded project and typical Python and Java layouts, codegen with real screenshots and the recorded code in four languages, cleaning up recorded code, running, filtering and listing tests, editors and updating safely.',
    'keywords': ['install', 'setup', 'npm init playwright', 'pytest-playwright', 'maven', 'playwright install', 'codegen', 'inspector', 'cli', 'vs code', 'project structure'],
    'plain': 'To start, you install your language, then the Playwright package, then the browsers it uses. Codegen can write a first test for you while you click around.',
    'parts': PARTS, 'codes': CODES, 'trees': TREES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'labs': LABS,
}
