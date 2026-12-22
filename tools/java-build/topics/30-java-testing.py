# Chapter 30: testing Java code with JUnit 6, AssertJ and Mockito. Why tests matter, the first test, reading a failure,
# the test lifecycle, nested and parameterized tests, fluent assertions, mocks and stubs, argument captors, test driven
# development, coverage and a regression test scenario. Every test here really runs on the JUnit Platform console launcher.
from kit import part, j, sh, show, say, quiz, calc, panel

MODULE = ('🛠️', 'Professional Java', 'projava', 'The tools of a working Java developer: dates and time zones, Maven and Gradle builds, tests with JUnit and Mockito, and the design patterns teams use every day.')

LIBS = 'junit.jar:mockito.jar:mockito-junit.jar:byte-buddy.jar:byte-buddy-agent.jar:objenesis.jar:assertj.jar'
RUN = (f'javac -d out -cp {LIBS} *.java 2>&1 && java -Xshare:off -javaagent:mockito.jar -cp out:{LIBS} org.junit.platform.console.ConsoleLauncher execute '
       '--scan-class-path --disable-banner --disable-ansi-colors --details=tree --exclude-engine=junit-vintage --exclude-engine=junit-platform-suite 2>&1 '
       '| grep -vE "containers|tests (found|started|aborted)|Test run finished|^\\s*$|MethodSource|\\[\\.\\.\\.\\]|^\\s+(java\\.base|jdk\\.|org\\.junit|org\\.mockito|org\\.assertj)"')
SHOWN = '$ javac -cp "libs/*" -d out *.java\n$ java -cp "out:libs/*" org.junit.platform.console.ConsoleLauncher execute --scan-class-path'


def jt(files, label, keep=None):
    """Compile the files with JUnit 6, Mockito and AssertJ and run every test class with the console launcher."""
    return sh(files, RUN, label, shown=SHOWN, keep=keep)


CART = '''import java.util.*;

public class Cart {
    private final Map<String, Integer> items = new LinkedHashMap<>();

    public void add(String item, int qty) {
        if (qty <= 0) throw new IllegalArgumentException("quantity must be positive: " + qty);
        items.merge(item, qty, Integer::sum);
    }

    public int count() {
        return items.values().stream().mapToInt(Integer::intValue).sum();
    }

    public List<String> names() {
        return List.copyOf(items.keySet());
    }
}
'''

PRICE_BUG = '''public class Price {
    /** Final price after a percentage discount, never below zero. */
    public static double afterDiscount(double price, int percent) {
        return price - percent;            // bug: subtracts rupees instead of a percentage
    }
}
'''
PRICE_OK = '''public class Price {
    /** Final price after a percentage discount, never below zero. */
    public static double afterDiscount(double price, int percent) {
        double cut = price * percent / 100.0;
        return Math.max(0, price - cut);
    }
}
'''
PRICE_TEST = '''import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertEquals;

class PriceTest {
    @Test
    void tenPercentOffAThousand() {
        assertEquals(900.0, Price.afterDiscount(1000, 10));
    }

    @Test
    void zeroPercentChangesNothing() {
        assertEquals(499.0, Price.afterDiscount(499, 0));
    }
}
'''

SHOP = '''public interface PaymentGateway {
    boolean charge(String card, double amount);
}
'''
MAIL = '''public interface Mailer {
    void send(String to, String text);
}
'''
ORDERS = '''public class OrderService {
    private final PaymentGateway gateway;
    private final Mailer mailer;

    public OrderService(PaymentGateway gateway, Mailer mailer) {
        this.gateway = gateway;
        this.mailer = mailer;
    }

    public String checkout(String email, String card, double amount) {
        if (!gateway.charge(card, amount)) {
            return "DECLINED";
        }
        mailer.send(email, "Paid " + amount + ". Thank you!");
        return "PAID";
    }
}
'''

CODES = {
    'first': jt({'Cart.java': CART, 'CartTest.java': '''import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class CartTest {
    @Test
    void newCartIsEmpty() {
        assertEquals(0, new Cart().count());
    }

    @Test
    void addingTheSameItemTwiceAddsUp() {
        Cart cart = new Cart();               // arrange
        cart.add("pen", 2);
        cart.add("pen", 3);                   // act
        assertEquals(5, cart.count());        // assert
    }

    @Test
    void zeroQuantityIsRejected() {
        Cart cart = new Cart();
        var e = assertThrows(IllegalArgumentException.class, () -> cart.add("pen", 0));
        assertEquals("quantity must be positive: 0", e.getMessage());
    }
}
'''}, 'Your first JUnit tests: arrange, act, assert'),
    'red': jt({'Price.java': PRICE_BUG, 'PriceTest.java': PRICE_TEST}, 'A failing test tells you what was expected and what came out'),
    'green': jt({'Price.java': PRICE_OK, 'PriceTest.java': PRICE_TEST}, 'After the fix, the same tests pass', keep=['Price.java']),
    'lifecycle': jt({'Cart.java': CART, 'LifecycleTest.java': '''import org.junit.jupiter.api.*;
import static org.junit.jupiter.api.Assertions.*;

@DisplayName("A shopping cart")
class LifecycleTest {
    static int made = 0;
    Cart cart;

    LifecycleTest() { made++; }       // JUnit calls this once per test

    @BeforeAll static void startOnce() { System.out.println("BeforeAll: open the test database once"); }
    @BeforeEach void freshCart() { cart = new Cart(); System.out.println("  BeforeEach on test object #" + made); }
    @AfterEach void cleanUp() { System.out.println("  AfterEach"); }
    @AfterAll static void endOnce() { System.out.println("AfterAll: close the database"); }

    @Test @DisplayName("starts empty")
    void empty() { assertEquals(0, cart.count()); }

    @Nested @DisplayName("after adding a pen and an ink pot")
    class WithItems {
        @BeforeEach void fill() { cart.add("pen", 1); cart.add("ink", 2); }

        @Test @DisplayName("counts 3 items")
        void count() { assertEquals(3, cart.count()); }

        @Test @DisplayName("keeps the order of adding")
        void order() {
            assertAll(
                () -> assertEquals("pen", cart.names().get(0)),
                () -> assertEquals("ink", cart.names().get(1)));
        }
    }

    @Test @Disabled("waiting for the coupons feature")
    void coupons() { fail("not written yet"); }
}
'''}, 'Lifecycle, display names, nested groups and a disabled test', keep=['LifecycleTest.java']),
    'param': jt({'Cart.java': CART, 'RulesTest.java': '''import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;
import java.time.Year;
import java.util.stream.Stream;
import static org.junit.jupiter.api.Assertions.*;

class RulesTest {
    @ParameterizedTest(name = "{0} is a leap year: {1}")
    @CsvSource({"2024, true", "2026, false", "1900, false", "2000, true"})
    void leapYears(int year, boolean leap) {
        assertEquals(leap, Year.isLeap(year));
    }

    @ParameterizedTest
    @ValueSource(ints = {0, -1, -50})
    void badQuantities(int qty) {
        assertThrows(IllegalArgumentException.class, () -> new Cart().add("pen", qty));
    }

    static Stream<String> blanks() { return Stream.of("", "   ", "\\t"); }

    @ParameterizedTest
    @MethodSource("blanks")
    void blankNames(String s) {
        assertTrue(s.isBlank());
    }
}
'''}, 'One test method, many inputs: parameterized tests', keep=['RulesTest.java']),
    'assertj': jt({'Cart.java': CART, 'FluentTest.java': '''import org.junit.jupiter.api.Test;
import static org.assertj.core.api.Assertions.*;

class FluentTest {
    @Test
    void readsLikeASentence() {
        Cart cart = new Cart();
        cart.add("pen", 1);
        cart.add("ink", 2);
        assertThat(cart.names()).hasSize(2).containsExactly("pen", "ink").doesNotContain("paper");
        assertThat(cart.count()).isBetween(1, 5);
        assertThatThrownBy(() -> cart.add("pen", -1))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("positive");
    }

    @Test
    void clearFailureMessages() {
        Cart cart = new Cart();
        cart.add("pen", 1);
        assertThat(cart.names()).containsExactly("pen", "paper");
    }
}
'''}, 'AssertJ: fluent assertions and clearer failure messages', keep=['FluentTest.java']),
    'mockito': jt({'PaymentGateway.java': SHOP, 'Mailer.java': MAIL, 'OrderService.java': ORDERS, 'OrderServiceTest.java': '''import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.*;
import org.mockito.junit.jupiter.MockitoExtension;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class OrderServiceTest {
    @Mock PaymentGateway gateway;          // a fake that records every call
    @Mock Mailer mailer;
    @InjectMocks OrderService orders;      // the real class, built with the two mocks

    @Test
    void paidOrderSendsOneEmail() {
        when(gateway.charge("4111", 250.0)).thenReturn(true);       // stub: decide the answer

        assertEquals("PAID", orders.checkout("asha@example.com", "4111", 250.0));

        verify(mailer).send("asha@example.com", "Paid 250.0. Thank you!");   // check the call happened
    }

    @Test
    void declinedCardSendsNoEmail() {
        when(gateway.charge(anyString(), anyDouble())).thenReturn(false);

        assertEquals("DECLINED", orders.checkout("ravi@example.com", "0000", 99.0));

        verify(mailer, never()).send(anyString(), anyString());
    }

    @Test
    void captureWhatWasSent() {
        when(gateway.charge(any(), anyDouble())).thenReturn(true);
        ArgumentCaptor<String> text = ArgumentCaptor.forClass(String.class);

        orders.checkout("meera@example.com", "4111", 10.0);

        verify(mailer).send(eq("meera@example.com"), text.capture());
        assertEquals("Paid 10.0. Thank you!", text.getValue());
    }

    @Test
    void gatewayDown() {
        when(gateway.charge(any(), anyDouble())).thenThrow(new IllegalStateException("gateway timeout"));
        var e = org.junit.jupiter.api.Assertions.assertThrows(IllegalStateException.class,
                () -> orders.checkout("x@example.com", "4111", 5.0));
        assertEquals("gateway timeout", e.getMessage());
        verifyNoInteractions(mailer);
    }
}
'''}, 'Mockito: stub the payment gateway, verify the email', keep=['OrderService.java', 'OrderServiceTest.java']),
    'mvn': show('''
<!-- pom.xml: tests run in "mvn test", coverage report in "mvn verify" -->
<dependency>
  <groupId>org.junit.jupiter</groupId>
  <artifactId>junit-jupiter</artifactId>
  <version>6.1.3</version>
  <scope>test</scope>
</dependency>
<dependency>
  <groupId>org.mockito</groupId>
  <artifactId>mockito-junit-jupiter</artifactId>
  <version>5.25.0</version>
  <scope>test</scope>
</dependency>

<plugin>
  <groupId>org.jacoco</groupId>
  <artifactId>jacoco-maven-plugin</artifactId>
  <executions>
    <execution><goals><goal>prepare-agent</goal></goals></execution>
    <execution><id>report</id><phase>verify</phase><goals><goal>report</goal></goals></execution>
  </executions>
</plugin>
''', 'Tests and coverage in a Maven build', lang='html', result='mvn test runs the tests through Surefire, and mvn verify writes a JaCoCo coverage report in target/site/jacoco.'),
}

DG = {
    'pyramid': {'t': 'The test pyramid', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['e2e', 345, 20, 210, 56, 'End to end', {'c': 3, 'sub': 'a few, slow, whole system'}],
              ['int', 260, 110, 380, 56, 'Integration tests', {'c': 2, 'sub': 'some: database, HTTP, Spring context'}],
              ['unit', 160, 200, 580, 60, 'Unit tests', {'c': 4, 'sub': 'many: one class, milliseconds each, mocks for the rest'}]],
        'e': [['unit', 'int', {'id': 'a'}], ['int', 'e2e', {'id': 'b'}]],
        'st': [[['unit'], 'The base is many small unit tests. Each checks one class in milliseconds, with mocks standing in for slow parts.'],
               [['int', 'a'], 'Fewer integration tests check that parts work together: a real database, an HTTP call, a Spring context.'],
               [['e2e', 'b'], 'At the top, a few end to end tests drive the whole system like a user. They are slow and break easily, so keep them few.']]},
}

PARTS = [
    part('why', '🛡️', 'Why we write tests', '''
<p>A test is a small program that checks another program. You write down what the code should do, and the computer checks it every time anyone changes anything. It is like a checklist a pilot runs before every flight, quick, boring and the reason planes rarely crash.</p>
<p>Skipping tests can be very costly. On 1 August 2012 the trading firm Knight Capital deployed new code to only seven of its eight servers. Old code that had been left switched off woke up on the eighth, sent millions of wrong orders, and the firm lost about 440 million US dollars in 45 minutes. Automated tests and checked deployments are how teams stop such mistakes before they reach customers.</p>
<div class="viz" data-viz="flow" data-k="pyramid"></div>
<p><b>JUnit</b> is the standard testing framework for Java. JUnit 6, released on 30 September 2025, needs Java 17 or newer and gives the Platform, Jupiter and Vintage parts one shared version number. The current release is 6.1.3. <b>Mockito</b> creates stand ins for slow or risky parts, and <b>AssertJ</b> makes checks read like sentences.</p>
''', kw=['why test', 'unit test', 'automated testing', 'test pyramid', 'integration test', 'end to end test', 'JUnit 6', 'JUnit Jupiter', 'Mockito', 'AssertJ', 'Knight Capital']),
    part('first', '✅', 'Your first JUnit test', '''
<p>A JUnit test is a method marked with <code>@Test</code>. Most tests follow three steps, often called <b>arrange, act, assert</b>: set things up, do the one action, then check the result with an assertion such as <code>assertEquals(expected, actual)</code>. <code>assertThrows</code> checks that bad input is refused with the right exception.</p>
[[first]]
<p>Each test runs on its own, in a fresh object of the test class, so one test can never spoil another. Name tests after the behaviour they check, so a failing name already tells you what broke.</p>
''', kw=['@Test', 'assertEquals', 'assertThrows', 'assertTrue', 'arrange act assert', 'test naming', 'console launcher', 'test class']),
    part('red', '🔴', 'Reading a failing test', '''
<p>A failing test is good news: it found a problem before a customer did. Here a discount function subtracts rupees instead of a percentage. One test catches it and prints exactly what it expected and what it got.</p>
[[red]]
<p>Notice the second test passed even with the bug, because a 0 percent discount hides it. One test is rarely enough. Good tests cover the normal case, the edges (0, 100, negative values) and the error cases. After the fix, both tests pass:</p>
[[green]]
''', kw=['failing test', 'expected but was', 'AssertionFailedError', 'red green', 'edge cases', 'regression']),
    part('lifecycle', '🔄', 'Lifecycle, nested tests and display names', '''
<p>JUnit calls special methods around your tests. <code>@BeforeEach</code> runs before every test, for example to make a fresh cart. <code>@BeforeAll</code> runs once for the whole class, for example to start a test database. <code>@AfterEach</code> and <code>@AfterAll</code> clean up. <code>@Nested</code> groups tests that share a situation, and <code>@DisplayName</code> gives them readable names.</p>
<div class="viz" data-viz="jjunit"></div>
[[lifecycle]]
<p>The counter shows that every test runs on its own new object. The numbers can jump, because a nested group also needs objects of the outer class. <code>assertAll</code> runs every check in the group and reports all failures together instead of stopping at the first. <code>@Disabled</code> skips a test but keeps it visible in the report, with a reason.</p>
''', kw=['@BeforeEach', '@AfterEach', '@BeforeAll', '@AfterAll', '@Nested', '@DisplayName', '@Disabled', 'assertAll', 'test lifecycle', 'test instance per method']),
    part('param', '🔢', 'Parameterized tests', '''
<p>Often the same check must work for many inputs. Instead of copying a test ten times, a <b>parameterized test</b> runs one method once per input row. <code>@CsvSource</code> gives rows of values, <code>@ValueSource</code> a simple list, and <code>@MethodSource</code> any values a method returns.</p>
[[param]]
<p>The leap year rows are the classic edge cases: 1900 is divisible by 4 but not a leap year, and 2000 is. Each row shows up as its own test in the report, so you see exactly which input failed.</p>
''', kw=['@ParameterizedTest', '@CsvSource', '@ValueSource', '@MethodSource', 'data driven tests', 'leap year test', 'test name pattern']),
    part('assertj', '🗣️', 'Fluent assertions with AssertJ', '''
<p>AssertJ lets you chain checks after <code>assertThat(...)</code>, and your IDE suggests only the checks that fit the type. A list gets <code>hasSize</code> and <code>containsExactly</code>, a number gets <code>isBetween</code>, an exception gets <code>hasMessageContaining</code>. The second test fails on purpose to show how clearly it reports a difference.</p>
[[assertj]]
''', kw=['AssertJ', 'assertThat', 'fluent assertions', 'containsExactly', 'hasSize', 'assertThatThrownBy', 'failure message']),
    part('mockito', '🎭', 'Mocks and stubs with Mockito', '''
<p>An order service charges a card and sends an email. A unit test must not charge a real card or email a real person. A <b>mock</b> is a stand in object that looks like the real one. You <b>stub</b> it to decide its answers (<code>when(...).thenReturn(...)</code>), and afterwards you <b>verify</b> how it was called (<code>verify(...)</code>).</p>
<div class="viz" data-viz="jmock"></div>
[[mockito]]
<div class="tw"><table class="jt"><tr><th>Stand in</th><th>What it does</th><th>Example</th></tr>
<tr><td>Stub</td><td>returns fixed answers</td><td>the gateway always says yes</td></tr>
<tr><td>Mock</td><td>also records calls so you can verify them</td><td>the mailer was called once</td></tr>
<tr><td>Spy</td><td>wraps a real object and records calls</td><td><code>spy(new ArrayList&lt;&gt;())</code></td></tr>
<tr><td>Fake</td><td>a small working version</td><td>an in memory repository</td></tr></table></div>
<p>Mock the things you do not own or cannot run fast, such as payment gateways, clocks and remote APIs. Do not mock simple values or the class you are testing.</p>
''', kw=['Mockito', 'mock', 'stub', 'verify', 'when thenReturn', 'thenThrow', '@Mock', '@InjectMocks', 'MockitoExtension', 'ArgumentCaptor', 'never()', 'verifyNoInteractions', 'spy', 'fake', 'test double']),
    part('scenario', '🎬', 'Real world scenario: TDD, coverage and CI', '''
<div class="scenario"><b>The situation</b>A customer reports a wrong total when a coupon is used. The team wants the bug fixed and never back again.</div>
<p>They follow <b>test driven development</b> in three steps. Red: write a test that reproduces the bug and watch it fail, like the discount test above. Green: change the code until it passes. Refactor: tidy the code while the tests stay green. The new test stays in the project as a <b>regression test</b>, so the same bug can never quietly return.</p>
[[mvn]]
<p>Coverage tools such as JaCoCo show which lines the tests ran. Many teams aim for about 70 to 80 percent on business logic. Coverage shows what was never tested, but high coverage alone does not prove the checks are good, so read the assertions too.</p>
''', kw=['test driven development', 'TDD', 'red green refactor', 'regression test', 'code coverage', 'JaCoCo', 'Surefire', 'mvn test', 'mockito-junit-jupiter', 'CI tests']),
]

INFO = {'title': 'Tests are your safety net', 'panels': [
    panel([['e', '✅'], ['t', '@Test void addsUp()', {'b': 1}]], 'A test', 'Arrange, act, assert.', 'One behaviour per test.'),
    panel([['e', '🔴'], ['t', 'expected: <900.0> but was: <990.0>', {'b': 1, 'size': 9}]], 'Red', 'A failure is a gift.', 'It names what went wrong.'),
    panel([['e', '🔢'], ['t', '@CsvSource', {'b': 1}]], 'Many inputs', 'One method, many rows.', 'Edge cases included.'),
    panel([['e', '🎭'], ['t', 'when(...).thenReturn(true)', {'b': 1, 'size': 10}]], 'Mocks', 'No real card is charged.', 'Verify the calls afterwards.')],
    'remember': 'Write small unit tests with @Test and assertions, cover edge cases with parameterized tests, use AssertJ for readable checks, and Mockito to replace slow or risky parts. Reproduce every bug with a failing test before fixing it.'}

REAL = [
    ['📈', 'A trading firm in 2012', 'Lost about 440 million US dollars in 45 minutes when old code woke up on one server during a deployment. Automated checks of every deployment became standard advice after it.'],
    ['🏦', 'A bank', 'Mocks the card network in thousands of unit tests that run in seconds, and keeps a small set of slower integration tests against a test card network.'],
    ['🛒', 'An online shop', 'Adds a regression test for every bug customers report, so the same mistake never ships twice.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to testing Java code with JUnit, AssertJ and Mockito. Every test on this page really ran.',
        'JUnit, AssertJ और Mockito से Java code test करने में स्वागत है। इस page का हर test सच में चला है।',
        'JUnit, AssertJ ಮತ್ತು Mockito ಮೂಲಕ Java test ಮಾಡಲು ಸ್ವಾಗತ.',
        'JUnit, AssertJ ଏବଂ Mockito ସହିତ Java test କରିବାକୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في اختبار شيفرة Java باستخدام JUnit وAssertJ وMockito، وكل اختبار في هذه الصفحة شُغّل فعلًا.',
        'Willkommen zum Testen von Java-Code mit JUnit, AssertJ und Mockito. Jeder Test auf dieser Seite lief wirklich.'),
    say('why', 'Why test', 'A test is a small program that checks another program every time code changes. Most tests are fast unit tests, with fewer integration and end to end tests.',
        'Test एक छोटा program है जो हर बदलाव पर दूसरे program की जाँच करता है। ज़्यादातर tests तेज़ unit tests होते हैं।',
        'Test ಇನ್ನೊಂದು program ಅನ್ನು ಪರಿಶೀಲಿಸುತ್ತದೆ.',
        'Test ଅନ୍ୟ program କୁ ଯାଞ୍ଚ କରେ।',
        'الاختبار برنامج صغير يفحص برنامجًا آخر عند كل تغيير، ومعظم الاختبارات اختبارات وحدة سريعة.',
        'Ein Test ist ein kleines Programm, das bei jeder Änderung ein anderes prüft. Die meisten Tests sind schnelle Unit-Tests.'),
    say('first', 'First test', 'Mark a method with at Test. Arrange the objects, act once, then assert the result.',
        'Method पर at Test लगाइए। Objects तैयार करें, एक काम करें, फिर result assert करें।',
        'At Test ಹಾಕಿ, arrange, act, assert.',
        'At Test ଲଗାନ୍ତୁ, arrange, act, assert।',
        'ضع التعليق Test على الدالة، جهّز الكائنات، نفّذ فعلًا واحدًا، ثم تحقق من النتيجة.',
        'Markiere eine Methode mit at Test. Vorbereiten, einmal handeln, dann das Ergebnis prüfen.'),
    say('red', 'Failing test', 'A failing test prints what it expected and what it got. Cover normal values, edges and errors.',
        'Fail होने वाला test बताता है कि क्या चाहिए था और क्या मिला। सामान्य values, किनारे और errors सब cover करें।',
        'ವಿಫಲ test ನಿರೀಕ್ಷೆ ಮತ್ತು ಫಲಿತಾಂಶ ತೋರಿಸುತ್ತದೆ.',
        'ବିଫଳ test ଆଶା ଏବଂ ଫଳ ଦେଖାଏ।',
        'يطبع الاختبار الفاشل ما توقعه وما حصل عليه، فغطِّ القيم العادية والحدود والأخطاء.',
        'Ein fehlschlagender Test zeigt Erwartung und Ergebnis. Teste normale Werte, Grenzen und Fehler.'),
    say('lifecycle', 'Lifecycle', 'Before each runs before every test, before all runs once. Nested groups share a situation and display names make reports readable.',
        'Before each हर test से पहले चलता है, before all एक बार। Nested groups एक स्थिति साझा करते हैं।',
        'Before each ಪ್ರತಿ test ಮೊದಲು, before all ಒಮ್ಮೆ.',
        'Before each ପ୍ରତି test ପୂର୍ବରୁ, before all ଥରେ।',
        'يعمل BeforeEach قبل كل اختبار وBeforeAll مرة واحدة، وتتشارك المجموعات المتداخلة حالة واحدة.',
        'Before each läuft vor jedem Test, before all einmal. Verschachtelte Gruppen teilen eine Situation.'),
    say('param', 'Parameterized', 'A parameterized test runs one method once for each input row, so every edge case gets its own line in the report.',
        'Parameterized test हर input row के लिए एक method चलाता है।',
        'ಒಂದು method ಪ್ರತಿ input ಗೆ ಓಡುತ್ತದೆ.',
        'ଗୋଟିଏ method ପ୍ରତି input ପାଇଁ ଚାଲେ।',
        'يشغّل الاختبار ذو المعاملات الدالة نفسها مرة لكل صف من المدخلات.',
        'Ein parametrisierter Test führt eine Methode für jede Eingabezeile aus.'),
    say('assertj', 'AssertJ', 'AssertJ chains checks after assert that, reads like a sentence and prints clear differences.',
        'AssertJ assert that के बाद checks जोड़ता है और साफ़ अंतर दिखाता है।',
        'AssertJ ವಾಕ್ಯದಂತೆ ಓದುತ್ತದೆ.',
        'AssertJ ବାକ୍ୟ ପରି ପଢ଼େ।',
        'تربط AssertJ الفحوص بعد assertThat فتقرأ كجملة وتطبع الفروق بوضوح.',
        'AssertJ verkettet Prüfungen nach assertThat und zeigt Unterschiede klar an.'),
    say('mockito', 'Mockito', 'A mock stands in for a slow or risky part. Stub its answers with when then return, and verify the calls afterwards.',
        'Mock धीमे या जोखिम वाले हिस्से की जगह लेता है। When then return से जवाब तय करें, फिर calls verify करें।',
        'Mock ನಿಜವಾದ ಭಾಗದ ಬದಲು ನಿಲ್ಲುತ್ತದೆ.',
        'Mock ପ୍ରକୃତ ଅଂଶର ସ୍ଥାନ ନିଏ।',
        'يقوم الكائن الوهمي مقام جزء بطيء أو خطر، فحدد إجاباته ثم تحقق من الاستدعاءات بعد ذلك.',
        'Ein Mock ersetzt einen langsamen oder riskanten Teil. Lege Antworten fest und prüfe danach die Aufrufe.'),
    say('scenario', 'Scenario', 'Reproduce a bug with a failing test, fix it until green, tidy the code, and keep the test forever as a regression test.',
        'Bug को fail होने वाले test से दोहराएँ, green होने तक ठीक करें, और test को हमेशा regression test की तरह रखें।',
        'Bug ಗೆ test ಬರೆಯಿರಿ, ಸರಿಪಡಿಸಿ.',
        'Bug ପାଇଁ test ଲେଖି ଠିକ୍ କରନ୍ତୁ।',
        'أعد إنتاج الخطأ باختبار فاشل، وأصلحه حتى ينجح، ثم احتفظ بالاختبار دائمًا اختبارَ انحدار.',
        'Bilde einen Fehler mit einem fehlschlagenden Test nach, behebe ihn und behalte den Test als Regressionstest.'),
]

QUIZ = [
    quiz('e', 'Which annotation marks a test method in JUnit?', ['@Test', '@Check', '@Run', '@Unit'], 0, 'JUnit Jupiter.', 'Import it from org.junit.jupiter.api.'),
    quiz('e', 'In <code>assertEquals(900.0, price)</code>, which value is the expected one?', ['900.0, the first argument', 'price, the second argument', 'Both are the same', 'Neither'], 0, 'Expected first.', 'Swapping them makes failure messages misleading.'),
    quiz('e', 'Which method checks that code throws an exception?', ['assertThrows', 'assertTrue', 'assertNull', 'fail'], 0, 'It also returns the exception.', 'You can then check its message.'),
    quiz('m', 'How often does a <code>@BeforeEach</code> method run in a class with 5 tests?', ['5 times', 'Once', '10 times', 'Never'], 0, 'Each.', '@BeforeAll would run once.'),
    quiz('m', 'What does <code>when(gateway.charge(...)).thenReturn(true)</code> do?', ['Stubs the mock to answer true', 'Charges a real card', 'Verifies a call happened', 'Creates a spy'], 0, 'Stubbing.', 'verify(...) checks calls afterwards.'),
    quiz('m', 'What should a unit test usually mock?', ['A payment gateway or remote API', 'The class being tested', 'A String', 'A simple record'], 0, 'Slow or risky parts.', 'Mocking the class under test tests nothing.'),
    quiz('m', 'What is the order in test driven development?', ['Red, green, refactor', 'Green, red, refactor', 'Refactor, red, green', 'Code, ship, test'], 0, 'Fail first.', 'Seeing the test fail proves it can catch the bug.'),
    quiz('h', 'Why might a test with a 0 percent discount pass even when the discount code is wrong?', ['0 percent hides the bug because nothing is subtracted either way', 'JUnit skips zero values', 'Doubles cannot be 0', 'assertEquals ignores zeros'], 0, 'Edge cases can hide bugs.', 'Use several values, including normal ones.'),
    quiz('h', 'What does <code>assertAll</code> change?', ['It runs every check in the group and reports all failures', 'It stops at the first failure', 'It runs checks in parallel threads', 'It hides failures'], 0, 'Grouped assertions.', 'Plain assertions stop at the first failure.'),
    quiz('h', 'What is an <code>ArgumentCaptor</code> for?', ['Grabbing the value a mock was called with so you can check it', 'Making a mock return a value', 'Running a test many times', 'Measuring coverage'], 0, 'Capture.', 'Use it with verify(...).'),
    quiz('h', 'What minimum Java version does JUnit 6 need?', ['Java 17', 'Java 8', 'Java 11', 'Java 25'], 0, 'Released September 2025.', 'JUnit 5 needed Java 8.'),
]

CALC = [
    calc('e', 'A test class has 4 tests. How many times does <code>@BeforeAll</code> run?', '1', 'All means once.', ['@BeforeAll runs once before all tests of the class.']),
    calc('e', 'A parameterized test has 6 rows in its @CsvSource. How many test runs appear in the report?', '6', 'One per row.', ['Each row becomes its own test run.']),
    calc('m', 'A test class has 3 tests, each with @BeforeEach and @AfterEach. How many before and after calls happen in total?', '6', 'Two per test.', ['<span class="eq">3 × 2 = 6</span>']),
    calc('m', 'A unit test takes 4 ms and an end to end test takes 8 seconds. How many unit tests run in the time of one end to end test?', '2000', 'Same units first.', ['<span class="eq">8 s = 8000 ms</span>', '<span class="eq">8000 ÷ 4 = 2000</span>']),
    calc('m', 'Tests ran 420 of the 600 lines of business logic. What is the line coverage in percent?', '70', 'Lines run divided by all lines.', ['<span class="eq">420 ÷ 600 × 100 = 70%</span>']),
    calc('h', 'What does this print?', '900.0', 'A 10 percent discount on 1000.', ['<span class="eq">1000 × 10 ÷ 100 = 100</span>', '<span class="eq">1000 − 100 = 900.0</span>'], code='double price = 1000, cut = price * 10 / 100.0;\nSystem.out.println(Math.max(0, price - cut));', run=True),
    calc('h', 'With the bug <code>price - percent</code>, what does a 10 percent discount on 1000 give?', '990', 'Subtracts 10 rupees.', ['<span class="eq">1000 − 10 = 990</span>', 'The test expected 900, so it fails.']),
    calc('x', 'A suite has 1200 unit tests at 5 ms, 60 integration tests at 500 ms and 5 end to end tests at 20 s. How many seconds does it take in total?', '136', 'Add the three groups.', ['<span class="eq">1200 × 5 ms = 6 s</span>', '<span class="eq">60 × 0.5 s = 30 s</span>', '<span class="eq">5 × 20 s = 100 s</span>', '<span class="eq">6 + 30 + 100 = 136 s</span>']),
]

T = {
    'slug': 'java-testing', 'title': 'Testing with JUnit 6, AssertJ and Mockito', 'short': 'JUnit and Mockito', 'emoji': '🧪', 'module': MODULE, 'minutes': 25, 'added': '2026-12-15',
    'lead': 'Tests are small programs that check your program every time anything changes. This chapter writes and runs real JUnit 6 tests: reading a failure, the test lifecycle, nested and parameterized tests, fluent AssertJ checks, Mockito mocks that stand in for a payment gateway, and the test driven way teams fix bugs for good.',
    'desc': 'Unit testing in Java with JUnit 6, AssertJ and Mockito, all run on the JUnit console launcher: the test pyramid, @Test and assertions, failure messages, lifecycle methods, @Nested and @DisplayName, parameterized tests with @CsvSource and @MethodSource, fluent assertions, mocks, stubs, verify and ArgumentCaptor, TDD, regression tests and coverage with JaCoCo.',
    'summary': 'Why tests matter and the test pyramid, first tests with arrange, act, assert, reading a failing test and fixing it, the lifecycle with nested groups, parameterized tests, AssertJ fluent checks, Mockito stubs, verify and captors, and TDD with coverage in a Maven build.',
    'keywords': ['JUnit', 'JUnit 6', 'unit test', '@Test', 'assertEquals', 'parameterized test', 'AssertJ', 'Mockito', 'mock', 'stub', 'verify', 'TDD', 'coverage', 'JaCoCo', 'test pyramid'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
