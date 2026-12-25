# Chapter 32: the first Spring Boot 4.2 app. What Boot adds to plain Java, installing the tools, a project from
# start.spring.io, a real app built with Maven and started with java -jar, curl requests, starters and dependency
# management, auto configuration and the conditions report, the executable jar, settings from the command line and
# environment, and a hands on lab. Every app on the page is really built and started while the page is built.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main

REPORT = (r'\A\s*(?:CONDITIONS EVALUATION REPORT|=+\s*$|Positive matches|Negative matches|(?:DispatcherServletAutoConfiguration|TomcatServletWebServerAutoConfiguration|'
          r'JacksonAutoConfiguration#jacksonJsonMapper|ErrorMvcAutoConfiguration\.WhitelabelErrorViewConfiguration|DataSourceAutoConfiguration|AopAutoConfiguration\.AspectJAutoProxyingConfiguration)(?: matched)?:)')

HELLO_POM = pom('hello', ['spring-boot-starter-webmvc', 'org.springframework.boot:spring-boot-starter-webmvc-test::test'])

HELLO_MAIN = app_main('com.example.hello', 'HelloApplication')

HELLO_CTRL = '''package com.example.hello;

import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HelloController {

    record Dish(String name, int price, boolean veg) {}

    @GetMapping("/hello/{name}")
    public String hello(@PathVariable String name) {
        return "Hello, " + name + "! Your table is ready.";
    }

    @GetMapping("/menu")
    public List<Dish> menu() {
        return List.of(new Dish("Masala dosa", 120, true), new Dish("Butter chicken", 280, false));
    }
}
'''

HELLO_YAML = '''spring:
  application:
    name: hello
'''

HELLO_FILES = {'pom.xml': HELLO_POM, 'src/main/java/com/example/hello/HelloApplication.java': HELLO_MAIN,
               'src/main/java/com/example/hello/HelloController.java': HELLO_CTRL, 'src/main/resources/application.yaml': HELLO_YAML}

CONFIG_CTRL = '''package com.example.hello;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class GreetingController {

    private final String greeting;
    private final int tables;

    public GreetingController(@Value("${app.greeting}") String greeting,
                              @Value("${app.tables:10}") int tables) {
        this.greeting = greeting;
        this.tables = tables;
    }

    @GetMapping("/greeting")
    public String greeting() {
        return greeting + ". We have " + tables + " tables today.";
    }
}
'''
CONFIG_YAML = '''spring:
  application:
    name: hello
app:
  greeting: Hello from application.yaml
'''
CONFIG_FILES = {'pom.xml': HELLO_POM, 'src/main/java/com/example/hello/HelloApplication.java': HELLO_MAIN,
                'src/main/java/com/example/hello/GreetingController.java': CONFIG_CTRL, 'src/main/resources/application.yaml': CONFIG_YAML}

JSON_CONFIG = '''package com.example.hello;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import tools.jackson.databind.SerializationFeature;
import tools.jackson.databind.json.JsonMapper;

@Configuration
public class JsonConfig {

    @Bean
    public JsonMapper jsonMapper() {
        return JsonMapper.builder()
                .enable(SerializationFeature.INDENT_OUTPUT)
                .build();
    }
}
'''
BACKOFF_FILES = {**HELLO_FILES, 'src/main/java/com/example/hello/JsonConfig.java': JSON_CONFIG}

CODES = {
    'first': boot(HELLO_FILES, [
        mvn(),
        shell('du -h $JAR', shown='du -h target/hello-1.0.0.jar'),
        start(),
        curl('-i localhost:8080/hello/Asha'),
        curl('-s localhost:8080/menu'),
        curl('-i localhost:8080/nothing-here'),
        stop(),
    ], 'Your first Spring Boot app: build it, start it, call it'),
    'tree': boot(HELLO_FILES, [mvn('dependency:tree')], 'What one starter brings in', keep=[]),
    'debug': boot(HELLO_FILES, [mvn(), start('--debug', para=REPORT), stop(keep='^$'),
                                shell("grep -c ' matched:$' .app.log", shown="grep -c ' matched:$' app.log", note='The same run, saved with <code>java -jar target/hello-1.0.0.jar --debug &gt; app.log</code>: the number of positive matches in the full report.'),
                                shell("grep -c 'Did not match:' .app.log", shown="grep -c 'Did not match:' app.log", note='And the number of negative matches.')], 'The conditions report of the hello app, the parts that matter here', keep=[]),
    'backoff': boot(BACKOFF_FILES, [mvn(), start('--debug', para=r'\A\s*(?:Negative matches|JacksonAutoConfiguration#jacksonJsonMapper:)'), curl('-s localhost:8080/menu'), stop(keep='^$')],
                    'Your own bean wins: Boot backs off', keep=['src/main/java/com/example/hello/JsonConfig.java'],
                    notes={'src/main/java/com/example/hello/JsonConfig.java': [
                        ('@Configuration', 'A configuration class holds @Bean methods. Component scan finds it because it sits in the same package as the main class.'),
                        ('@Bean', 'What the method returns becomes a bean named jsonMapper, of type JsonMapper.'),
                        ('INDENT_OUTPUT', 'A Jackson 3 setting that prints JSON on several lines, so you can see that your mapper is the one in use.')]}),
    'jar': boot(HELLO_FILES, [mvn(), shell('jar tf $JAR | head -n 25', shown='jar tf target/hello-1.0.0.jar | head -n 25'),
                              shell('unzip -p $JAR META-INF/MANIFEST.MF', shown='unzip -p target/hello-1.0.0.jar META-INF/MANIFEST.MF'),
                              shell("jar tf $JAR | grep -c '^BOOT-INF/lib/.*jar$'", shown="jar tf target/hello-1.0.0.jar | grep -c '^BOOT-INF/lib/.*jar$'")],
                'Inside the executable jar', keep=[]),
    'config': boot(CONFIG_FILES, [
        mvn(),
        start(keep='Started'), curl('-s localhost:8080/greeting'), stop(keep='^$'),
        start('--app.greeting=Namaste --app.tables=24', keep='Started'), curl('-s localhost:8080/greeting'), stop(keep='^$'),
        start(env={'APP_GREETING': 'Vanakkam from an environment variable'}, keep='Started'), curl('-s localhost:8080/greeting'), stop(keep='^$'),
    ], 'One setting, three places to set it', keep=['src/main/java/com/example/hello/GreetingController.java', 'src/main/resources/application.yaml']),
}


FIRST_NOTES = {
    'pom.xml': [
        ('<parent>', 'The parent POM is spring-boot-starter-parent. It brings Boot\'s dependency management, so you never write a version for the libraries Boot knows.'),
        ('<version>4.2.1</version>', 'The one version you choose. Spring Framework 7.1.1, Tomcat 11.0.30 and Jackson 3.1.9 all follow from it.'),
        ('<java.version>25</java.version>', 'Compile for Java 25, the current LTS. Boot 4 needs Java 17 or newer.'),
        ('spring-boot-starter-webmvc', 'One starter for a web app: Spring MVC, an embedded Tomcat, Jackson for JSON and logging. In Boot 3 this starter was called spring-boot-starter-web.'),
        ('spring-boot-starter-webmvc-test', 'Test tools (JUnit, AssertJ, Mockito, MockMvc), only on the classpath while tests run. Chapter 8 of this module uses them.'),
        ('spring-boot-maven-plugin', 'Turns the normal jar into an executable jar that holds every library, so java -jar is all you need.')],
    'src/main/java/com/example/hello/HelloApplication.java': [
        ('@SpringBootApplication', 'Three switches in one: this class is configuration, scan this package and the ones below it for components, and turn on auto configuration.'),
        ('SpringApplication.run', 'Starts Spring: reads the settings, creates the container and its beans, starts Tomcat and waits for requests.')],
    'src/main/java/com/example/hello/HelloController.java': [
        ('@RestController', 'Marks a class that answers HTTP requests. What a method returns is written into the response body.'),
        ('record Dish', 'A record is a small data class. Jackson turns it into JSON with one key per component.'),
        ('@GetMapping("/hello/{name}")', 'This method answers GET requests to /hello/ and something. The part in braces is a path variable.'),
        ('@PathVariable', 'Spring copies the {name} part of the path into this parameter.'),
        ('return List.of', 'A list of records comes back. Jackson writes it as a JSON array, you write no JSON yourself.')],
    'src/main/resources/application.yaml': [
        ('name: hello', 'The application name. Boot prints it in every log line and uses it in metrics and traces.')],
}
CODES['first']['notes'] = FIRST_NOTES
CODES['config']['notes'] = {
    'src/main/java/com/example/hello/GreetingController.java': [
        ('@Value("${app.greeting}")', 'Asks Spring for the setting app.greeting. If no source has it, the app fails to start, which is what you want for a required setting.'),
        ('@Value("${app.tables:10}")', 'After the colon comes a default, used when nobody sets app.tables. Spring also converts the text to an int.')],
    'src/main/resources/application.yaml': [
        ('greeting: Hello from application.yaml', 'The value packed inside the jar. Anything outside the jar can override it.')]}

DG = {
    'startup': {'t': 'What SpringApplication.run does', 'w': 900, 'h': 330, 'mw': 640,
        'n': [['main', 20, 30, 170, 56, 'main()', {'c': 1, 'sub': 'SpringApplication.run'}],
              ['env', 230, 30, 190, 56, 'Environment', {'c': 2, 'sub': 'yaml, args, env vars'}],
              ['ctx', 460, 30, 190, 56, 'ApplicationContext', {'c': 2, 'sub': 'the bean container'}],
              ['scan', 690, 30, 190, 56, 'Component scan', {'c': 4, 'sub': 'your @Component classes'}],
              ['auto', 690, 150, 190, 56, 'Auto configuration', {'c': 3, 'sub': 'conditions decide'}],
              ['beans', 460, 150, 190, 56, 'Create beans', {'c': 4, 'sub': 'and wire them'}],
              ['tomcat', 230, 150, 190, 56, 'Tomcat starts', {'c': 3, 'sub': 'port 8080'}],
              ['ready', 20, 150, 170, 56, 'Started', {'c': 1, 'sub': 'in about 2.5 s'}],
              ['stop', 230, 260, 420, 56, 'Ctrl+C: graceful shutdown', {'c': 2, 'sub': 'finish requests, close beans'}]],
        'e': [['main', 'env', {'id': 'a'}], ['env', 'ctx', {'id': 'b'}], ['ctx', 'scan', {'id': 'c'}], ['scan', 'auto', {'id': 'd'}], ['auto', 'beans', {'id': 'e'}],
              ['beans', 'tomcat', {'id': 'f'}], ['tomcat', 'ready', {'id': 'g'}], ['ready', 'stop', {'id': 'h'}]],
        'st': [[['main'], 'Your main method calls SpringApplication.run. Everything after this line is Spring at work.'],
               [['env', 'a'], 'Spring reads every setting first. application.yaml, command line arguments and environment variables all go into one Environment.'],
               [['ctx', 'b'], 'It creates the ApplicationContext. This is the container that will hold every object Spring manages.'],
               [['scan', 'c'], 'Component scan looks through your package for classes marked @Component, @Service, @RestController and so on.'],
               [['auto', 'd'], 'Auto configuration adds beans for what is on the classpath. Each auto configuration has conditions, and Boot skips the ones that do not match.'],
               [['beans', 'e'], 'The container creates the singleton beans, each one after the beans it needs, and passes them in through constructors.'],
               [['tomcat', 'f'], 'The embedded Tomcat starts and listens on port 8080. Your app is now a web server.'],
               [['ready', 'g'], 'The log says Started HelloApplication. Requests can come in.'],
               [['stop', 'h'], 'Ctrl+C sends a stop signal. Boot shuts down gracefully: it lets running requests finish, then closes the beans.']]},
}

PARTS = [
    part('why', '🍽️', 'Spring Boot in one picture', '''
<p>Imagine you want to open a restaurant. You could build everything yourself: wire the kitchen, buy the stove, design the menu cards, hire a door keeper. Or you could take a <b>franchise kit</b>. The kitchen is already fitted, the ovens work, the menu cards have a standard layout, and you only bring your own recipes. If you want a different oven, you swap it, and the kit adapts.</p>
<p><b>Spring Boot</b> is that kit for Java services. Your recipes are your classes. Boot brings a web server (Tomcat), JSON handling (Jackson), logging, settings, health checks and sensible defaults for all of them. The <b>Spring Framework</b> underneath is the building itself: a container that creates your objects and connects them. Boot sits on top and fits out the kitchen for you.</p>
<div class="viz" data-viz="flow" data-k="startup"></div>
<p>Some dates help you place the version on this page. Spring Framework 7.0 became generally available on <a href="https://spring.io/blog/2025/11/13/spring-framework-7-0-general-availability">13 November 2025</a>, with a Java 17 baseline, Java 25 as the newest LTS, Jakarta EE 11 (Servlet 6.1, Bean Validation 3.1) and Jackson 3. <a href="https://spring.io/blog/2025/11/20/spring-boot-4-0-0-available-now">Spring Boot 4.0.0 followed on 20 November 2025</a>, with smaller modular jars, null safety through JSpecify and built in API versioning. This chapter uses <a href="https://spring.io/blog/2026/12/17/spring-boot-4-2-1-available-now/">Spring Boot 4.2.1, released on 17 December 2026</a> with 78 fixes. It brings Spring Framework 7.1.1, Tomcat 11.0.30 and Jackson 3.1.9.</p>
<div class="tw"><table class="jt"><tr><th>Plain Java (chapter 26)</th><th>With Spring Boot</th></tr>
<tr><td>You start an HttpServer and parse requests yourself</td><td>Tomcat starts by itself, Spring MVC routes requests to your methods</td></tr>
<tr><td>You write JSON by hand or call a library</td><td>Return a record, Jackson writes the JSON</td></tr>
<tr><td>You call <code>new</code> for every object and pass them around</td><td>The container creates objects and passes them in (chapter 2)</td></tr>
<tr><td>You read settings files yourself</td><td>application.yaml, arguments and environment variables are merged for you</td></tr>
<tr><td>You pick versions of many libraries</td><td>You pick one Boot version, the rest come tested together</td></tr></table></div>
<p>If you have not built a project with Maven yet, read <a href="./java-build-tools.html">Maven and Gradle</a> first. It explains the pom.xml, phases and the local repository that this chapter uses all the time.</p>
''', kw=['Spring Boot', 'Spring Framework', 'what is Spring Boot', 'Spring Boot 4', 'Spring Boot 4.2.1', 'Spring Framework 7', 'Jakarta EE 11', 'Jackson 3', 'JSpecify', 'embedded Tomcat', 'opinionated defaults']),
    part('setup', '🧰', 'Install the tools and make a project', '''
<p>You need three things: a JDK (Java 17 or newer, this page uses 25), Maven, and curl to send requests. An editor such as IntelliJ IDEA or VS Code with the Java extensions helps, but the terminal is enough.</p>
<div class="steps-os">
<div><h4>Windows</h4><pre>winget install EclipseAdoptium.Temurin.25.JDK
java -version
curl --version</pre><p>curl comes with Windows 10 and 11. For Maven, use the <code>mvnw.cmd</code> wrapper inside every project from start.spring.io, or unzip Maven from maven.apache.org and add its bin folder to PATH.</p></div>
<div><h4>macOS</h4><pre>brew install --cask temurin@25
brew install maven
java -version
mvn -v</pre><p>curl is already installed on macOS.</p></div>
<div><h4>Linux (Ubuntu, Debian)</h4><pre>sudo apt install openjdk-25-jdk-headless maven curl
java -version
mvn -v</pre><p>This page was built with exactly this: OpenJDK 25.0.5 from apt and Maven 3.9.11.</p></div>
</div>
<p>To start a project, open <a href="https://start.spring.io">start.spring.io</a> (the Spring Initializr). Choose Maven, Java, Spring Boot 4.2.1, group <code>com.example</code>, artifact <code>hello</code>, Java 25, and add the dependency <b>Spring Web</b>. Press Generate, unzip, and you have this layout:</p>
[[layout]]
<p>The project also holds <code>mvnw</code> and <code>mvnw.cmd</code>, the Maven Wrapper. They download the right Maven version on first use, so <code>./mvnw package</code> works even where Maven is not installed. They take the same arguments as <code>mvn</code>, which this page uses.</p>
''', kw=['install Spring Boot', 'JDK 25', 'Temurin', 'Maven', 'Maven Wrapper', 'mvnw', 'start.spring.io', 'Spring Initializr', 'project layout', 'src/main/java', 'application.yaml', 'Windows', 'macOS', 'Linux']),
    part('first', '👋', 'Your first app: build, start, call', '''
<p>Here is the whole app. Three Java and YAML files and one pom.xml. Read the line notes under each file, then look at what really happened when the build ran these commands: Maven made the jar, <code>java -jar</code> started it, and curl sent three requests to it.</p>
[[first]]
<p>Read the log from the top. Boot printed its banner and version, then "Tomcat initialized with port 8080", then "Started HelloApplication" after a few seconds. The first request made Spring set up the <b>DispatcherServlet</b>, the front desk of every Spring MVC app (chapter 3 follows a request through it). The menu came back as JSON without one line of JSON code. The path nobody mapped answered <b>404</b> with a small JSON error body that Boot writes for you. Ctrl+C started a <b>graceful shutdown</b>: Tomcat stopped taking new requests and let running ones finish.</p>
<div class="tip">Leave the app running in one terminal and send requests from a second terminal. On Windows, write <code>curl.exe</code> in PowerShell, because <code>curl</code> there can mean a different PowerShell command.</div>
''', kw=['first Spring Boot app', 'hello world', '@SpringBootApplication', 'SpringApplication.run', '@RestController', '@GetMapping', '@PathVariable', 'java -jar', 'curl', 'mvn package', 'Tomcat started on port 8080', 'graceful shutdown', '404 error body']),
    part('starters', '🧺', 'Starters and dependency management', '''
<p>A <b>starter</b> is a shopping basket that someone packed for one job. You ask for <code>spring-boot-starter-webmvc</code> and get Spring MVC, an embedded Tomcat, Jackson and logging, in versions that were tested together. The real tree below is what Maven resolved for the hello app:</p>
[[tree]]
<p>Notice the names. Jackson 3 moved to the group <code>tools.jackson</code> (the annotations stay in <code>com.fasterxml.jackson.annotation</code>, version 2.21). Boot 4 split itself into small modules such as <code>spring-boot-tomcat</code>, <code>spring-boot-jackson</code> and <code>spring-boot-http-converter</code>, so an app only carries the auto configuration for what it uses.</p>
<p>The parent POM holds a <b>bill of materials</b>: one list of hundreds of library versions that Boot manages. That is why the pom.xml has no version on the starters. When you must move one library early, you set one property instead of fighting the whole tree.</p>
<div class="scenario"><b>A real event</b>On 10 December 2021 the Log4Shell flaw (CVE-2021-44228) in log4j-core shook the Java world. The <a href="https://spring.io/blog/2021/12/10/log4j2-vulnerability-and-spring-boot">Spring Boot team wrote the same day</a> that Boot users were only affected if they had switched the default logging to Log4J2, because spring-boot-starter-logging uses Logback and the log4j-to-slf4j and log4j-api jars it includes cannot be exploited on their own. For teams that had switched, the fix was one line: set the <code>log4j2.version</code> property in the pom.xml, then check it with <code>mvn dependency:list</code>.</div>
[[override]]
<div class="tw"><table class="jt"><tr><th>Starter</th><th>What it brings</th><th>Chapter</th></tr>
<tr><td>spring-boot-starter-webmvc</td><td>Spring MVC, Tomcat, Jackson, logging</td><td>this one and 3</td></tr>
<tr><td>spring-boot-starter-validation</td><td>Hibernate Validator for Bean Validation</td><td>4</td></tr>
<tr><td>spring-boot-starter-data-jpa, -jdbc</td><td>JPA with Hibernate, JdbcClient, HikariCP pool</td><td>5</td></tr>
<tr><td>spring-boot-starter-security</td><td>Spring Security filter chain</td><td>7</td></tr>
<tr><td>spring-boot-starter-actuator</td><td>health, metrics and info endpoints</td><td>9</td></tr>
<tr><td>spring-boot-starter-webmvc-test</td><td>JUnit, AssertJ, Mockito, MockMvc for tests</td><td>8</td></tr></table></div>
''', kw=['starter', 'spring-boot-starter-webmvc', 'spring-boot-starter-web', 'dependency tree', 'mvn dependency:tree', 'bill of materials', 'BOM', 'spring-boot-starter-parent', 'dependency management', 'version property', 'Log4Shell', 'CVE-2021-44228', 'Logback', 'tools.jackson', 'Boot 4 modules']),
    part('autoconfig', '⚙️', 'Auto configuration and the conditions report', '''
<p>How does Boot know to start Tomcat? It does not guess. It carries a list of <b>auto configuration</b> classes, and each one has <b>conditions</b>. "Only if the class DispatcherServlet is on the classpath." "Only if you did not make your own JsonMapper." "Only if this setting is true." Boot checks every condition at start up and keeps the classes whose conditions match. It is like a kit that checks the room before fitting it: if you already brought your own oven, it does not install a second one.</p>
<div class="viz" data-viz="jboot"></div>
<p>You never have to wonder what Boot did. Start the app with <code>--debug</code> and it prints the <b>CONDITIONS EVALUATION REPORT</b>, every positive and negative match with its reason. The real report of the hello app is long, so here are the entries this chapter talks about:</p>
[[debug]]
<p>Now the most useful rule of all, <b>Boot backs off</b>. When you define a bean yourself, the auto configuration that would make the same kind of bean steps aside, because of <code>@ConditionalOnMissingBean</code>. Here the app makes its own JsonMapper with pretty printing switched on. The report moves Boot's mapper to the negative matches, and the menu really comes out indented:</p>
[[backoff]]
<div class="tw"><table class="jt"><tr><th>Condition</th><th>Matches when</th></tr>
<tr><td><code>@ConditionalOnClass</code></td><td>a class is on the classpath (a jar is present)</td></tr>
<tr><td><code>@ConditionalOnMissingBean</code></td><td>you have not defined a bean of that type yourself</td></tr>
<tr><td><code>@ConditionalOnBean</code></td><td>some other bean already exists</td></tr>
<tr><td><code>@ConditionalOnProperty</code>, <code>@ConditionalOnBooleanProperty</code></td><td>a setting has a given value</td></tr>
<tr><td><code>@ConditionalOnWebApplication</code></td><td>the app is a web app</td></tr></table></div>
<div class="tip">To switch off one auto configuration completely, name it: <code>@SpringBootApplication(exclude = ...class)</code>, or the setting <code>spring.autoconfigure.exclude</code>. Do this only after reading the report, so you know what you remove.</div>
''', kw=['auto configuration', 'autoconfiguration', 'conditions evaluation report', '--debug', '@ConditionalOnClass', '@ConditionalOnMissingBean', '@ConditionalOnProperty', '@ConditionalOnBooleanProperty', 'back off', 'exclude auto configuration', 'JsonMapper bean', 'positive matches', 'negative matches']),
    part('jar', '📦', 'The executable jar', '''
<p>A normal jar holds only your classes. A Spring Boot jar is a lunch box with everything inside: your classes in <code>BOOT-INF/classes</code>, every library as a jar inside the jar in <code>BOOT-INF/lib</code>, and a small launcher from Spring that knows how to read jars inside a jar. The real listing:</p>
[[jar]]
<p>The manifest tells the story. <code>Main-Class</code> is Spring's <code>JarLauncher</code>, not your class. The launcher builds a class loader over the nested jars and then calls your <code>Start-Class</code>. The file also lists the layers index, which chapter 14 uses to build small container images. The hello jar is about 20 MB and holds 34 library jars.</p>
<div class="scenario"><b>A real event</b>On 31 March 2022 the Spring team <a href="https://spring.io/blog/2022/03/31/spring-framework-rce-early-announcement">announced CVE-2022-22965</a>, later called Spring4Shell, a data binding flaw in Spring MVC and WebFlux on JDK 9 and newer. The known exploit needed the app to be packaged as a traditional WAR on a separate servlet container. An app deployed as a Spring Boot executable jar, the default, was not vulnerable to that exploit, though the team warned that other ways in might exist. The fix shipped the same day in Spring Framework 5.3.18 and 5.2.20, with Spring Boot 2.6.6 and 2.5.12. Keep your Boot version current, and bind requests to small records with only the fields you expect (chapter 4).</div>
''', kw=['executable jar', 'fat jar', 'uber jar', 'BOOT-INF', 'BOOT-INF/lib', 'JarLauncher', 'Start-Class', 'MANIFEST.MF', 'nested jars', 'layers.idx', 'WAR', 'Spring4Shell', 'CVE-2022-22965', 'spring-boot-maven-plugin']),
    part('config', '🎛️', 'Settings from the yaml, the command line and the environment', '''
<p>A restaurant has a printed menu, but the manager can put a sign on the door that says "today only". Spring settings work the same way. The value in <code>application.yaml</code> is the printed menu, packed inside the jar. A command line argument or an environment variable is the sign on the door, and it wins. The same jar can run on your laptop, in testing and in production with different settings, and you never rebuild it.</p>
[[config]]
<p>The second run passed <code>--app.greeting=Namaste</code> on the command line. The third set the environment variable <code>APP_GREETING</code>: Spring's <b>relaxed binding</b> turns <code>APP_GREETING</code> into <code>app.greeting</code> (upper case, underscores for dots). This is how containers and cloud platforms pass settings. The <code>app.tables</code> default of 10 came from the <code>:10</code> in the code.</p>
<div class="tw"><table class="jt"><tr><th>Source, strongest first</th><th>Example</th></tr>
<tr><td>Command line argument</td><td><code>--server.port=9090</code></td></tr>
<tr><td>Java system property</td><td><code>java -Dserver.port=9090 -jar app.jar</code></td></tr>
<tr><td>Environment variable</td><td><code>SERVER_PORT=9090</code></td></tr>
<tr><td>application.yaml outside the jar (in ./config or next to it)</td><td><code>./config/application.yaml</code></td></tr>
<tr><td>application.yaml inside the jar</td><td><code>src/main/resources/application.yaml</code></td></tr></table></div>
<div class="warn">Never put a password or an API key in application.yaml inside the jar. Anyone with the jar can read it. Pass secrets as environment variables or from a secret store. Chapter 9 covers profiles, typed <code>@ConfigurationProperties</code> and secrets in depth.</div>
''', kw=['application.yaml', 'application.properties', 'externalized configuration', '@Value', 'default value', 'command line arguments', 'environment variables', 'relaxed binding', 'SERVER_PORT', 'server.port', 'property order', 'secrets']),
    part('lab', '🧪', 'Hands on lab and assignments', '''
<div class="lab"><p><b>Lab: your own menu service.</b> About 30 minutes. You need the tools from the setup part.</p>
<ol>
<li>Generate a project at start.spring.io with Spring Web, artifact <code>menu</code>, Java 25. Unzip it and open a terminal in the folder.</li>
<li>Run <code>./mvnw -q package</code> (Windows: <code>mvnw.cmd -q package</code>) and check that <code>target/menu-0.0.1-SNAPSHOT.jar</code> exists.</li>
<li>Copy the HelloController from this page, change the dishes to your favourite ones, rebuild and start with <code>java -jar target/menu-0.0.1-SNAPSHOT.jar</code>.</li>
<li>In a second terminal: <code>curl -i localhost:8080/menu</code>. Check the status line is <code>HTTP/1.1 200</code> and the body is a JSON array.</li>
<li>Stop the app with Ctrl+C. Start it again with <code>--server.port=9090 --debug</code>. Find DispatcherServletAutoConfiguration in the report.</li>
<li>Add the JsonConfig class from the auto configuration part, rebuild, and confirm in the report that Boot backed off.</li>
<li>Run <code>jar tf target/menu-0.0.1-SNAPSHOT.jar | grep BOOT-INF/lib | wc -l</code> (PowerShell: <code>(jar tf target\\menu-0.0.1-SNAPSHOT.jar | Select-String BOOT-INF/lib).Count</code>) and count the libraries.</li>
</ol></div>
<div class="assign">
<div><b class="lv">Easy</b>Add <code>GET /hello</code> with a request parameter: <code>@RequestParam(defaultValue = "guest") String name</code>. Call it with and without <code>?name=Ravi</code>.</div>
<div><b class="lv">Medium</b>Add <code>app.currency</code> to application.yaml and show prices with it. Override it with an environment variable without rebuilding.</div>
<div><b class="lv">Medium</b>Add spring-boot-starter-actuator to the pom.xml, rebuild, and call <code>/actuator/health</code>. Find which new auto configurations matched in the report.</div>
<div><b class="lv">Hard</b>Make your own <code>ServletWebServerFactory</code> bean that sets the port to 7070 and prove with the report that the Tomcat factory from Boot backed off.</div>
<div><b class="lv">Hard</b>Measure start up: run the jar five times and read "Started ... in N seconds". Then add <code>spring.main.lazy-initialization=true</code> and compare. Write down why lazy start up can hide errors until the first request.</div>
</div>
''', kw=['Spring Boot lab', 'hands on', 'assignments', 'exercise', 'menu service', 'practice']),
]

CODES['layout'] = show('''hello/
├── pom.xml                         the build: parent, starters, plugin
├── mvnw, mvnw.cmd                  the Maven Wrapper
├── src/main/java/com/example/hello/
│   └── HelloApplication.java       the main class with @SpringBootApplication
├── src/main/resources/
│   └── application.yaml            settings (start.spring.io gives application.properties, both work)
└── src/test/java/com/example/hello/
    └── HelloApplicationTests.java  a test that starts the whole app once''', 'The project from start.spring.io', lang='bash', note='A folder listing')
CODES['override'] = show('''<properties>
  <java.version>25</java.version>
  <!-- move one managed library to a newer version, everything else stays as Boot chose -->
  <log4j2.version>2.17.1</log4j2.version>
</properties>''', 'Overriding one version Boot manages (the fix teams used in December 2021)', lang='html', result='Run mvn dependency:list | grep log4j to check that the new version is the one on the classpath.')

INFO = {'title': 'Spring Boot is a fitted kitchen', 'panels': [
    panel([['e', '🧺'], ['t', 'spring-boot-starter-webmvc', {'b': 1, 'size': 10}]], 'Starters', 'One basket per job.', 'Versions tested together.'),
    panel([['e', '⚙️'], ['t', '@ConditionalOnClass', {'b': 1, 'size': 10}]], 'Auto configuration', 'Conditions decide.', 'Your own bean wins.'),
    panel([['e', '📦'], ['t', 'java -jar hello.jar', {'b': 1, 'size': 10}]], 'One jar', 'Every library inside.', 'Tomcat starts with it.'),
    panel([['e', '🎛️'], ['t', '--app.greeting=Namaste', {'b': 1, 'size': 10}]], 'Settings', 'yaml inside, arguments outside.', 'Outside wins.')],
    'remember': 'A starter brings a tested set of libraries, auto configuration adds beans only when its conditions match and backs off when you define your own, --debug prints the conditions report, the executable jar holds everything, and settings from arguments and environment variables beat application.yaml.'}

REAL = [
    ['🪵', 'Log4Shell, 10 December 2021', 'The Spring Boot team said the same day that Boot apps on the default Logback logging were not affected, and showed the one property that moved Log4J2 for apps that had switched.'],
    ['🛡️', 'Spring4Shell, 31 March 2022', 'The known exploit needed a WAR on a separate servlet container. Executable jars, the Boot default, were not vulnerable to it, and fixed releases came out the same day.'],
    ['🚀', 'Spring Boot 4.2.1, 17 December 2026', 'A patch release with 78 fixes and CVE fixes. With the parent POM, moving to it is a change of one version number in the pom.xml.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to your first Spring Boot app. Every app on this page was really built, started and called with curl.',
        'आपके पहले Spring Boot app में स्वागत है। इस page का हर app सच में build हुआ, चला और curl से बुलाया गया।',
        'ನಿಮ್ಮ ಮೊದಲ Spring Boot app ಗೆ ಸ್ವಾಗತ. ಈ page ನ ಪ್ರತಿ app ನಿಜವಾಗಿ ಓಡಿದೆ.',
        'ଆପଣଙ୍କ ପ୍ରଥମ Spring Boot app କୁ ସ୍ୱାଗତ। ଏହି page ର ପ୍ରତି app ସତରେ ଚାଲିଛି।',
        'مرحبًا بك في أول تطبيق Spring Boot لك. كل تطبيق في هذه الصفحة بُني وشُغّل واستُدعي فعلًا.',
        'Willkommen zu deiner ersten Spring Boot App. Jede App auf dieser Seite wurde wirklich gebaut, gestartet und mit curl aufgerufen.'),
    say('why', 'Why Boot', 'Spring Boot is a fitted kitchen for Java services. It brings Tomcat, JSON, logging and settings, and you bring your own classes.',
        'Spring Boot Java services के लिए तैयार रसोई है। यह Tomcat, JSON, logging और settings लाता है, आप अपनी classes लाते हैं।',
        'Spring Boot ಸಿದ್ಧ ಅಡುಗೆಮನೆ ಇದ್ದಂತೆ.',
        'Spring Boot ପ୍ରସ୍ତୁତ ରୋଷେଇ ଘର ପରି।',
        'Spring Boot مطبخ مجهز لخدمات Java، يجلب Tomcat وJSON والسجلات والإعدادات وأنت تجلب أصنافك.',
        'Spring Boot ist eine eingerichtete Küche für Java-Dienste. Es bringt Tomcat, JSON, Logging und Einstellungen mit.'),
    say('setup', 'Setup', 'Install a JDK, Maven and curl, then make a project at start dot spring dot io with Spring Web.',
        'JDK, Maven और curl install करें, फिर start dot spring dot io पर Spring Web के साथ project बनाएँ।',
        'JDK, Maven, curl install ಮಾಡಿ.',
        'JDK, Maven, curl install କରନ୍ତୁ।',
        'ثبّت JDK وMaven وcurl، ثم أنشئ مشروعًا من start.spring.io مع Spring Web.',
        'Installiere ein JDK, Maven und curl und erstelle ein Projekt auf start.spring.io mit Spring Web.'),
    say('first', 'First app', 'Maven builds the jar, java dash jar starts it, and curl calls it. A record comes back as JSON, an unknown path gives 404.',
        'Maven jar बनाता है, java dash jar उसे चलाता है और curl उसे बुलाता है। Record JSON बनकर लौटता है।',
        'Maven jar ಮಾಡುತ್ತದೆ, curl ಕರೆಯುತ್ತದೆ.',
        'Maven jar ବନାଏ, curl ଡାକେ।',
        'يبني Maven ملف jar ويشغّله java -jar ويستدعيه curl، ويعود السجل بصيغة JSON.',
        'Maven baut das Jar, java -jar startet es und curl ruft es auf. Ein Record kommt als JSON zurück.'),
    say('starters', 'Starters', 'A starter is a packed basket of libraries in tested versions. The parent POM manages the versions, and one property can move one library.',
        'Starter libraries की तैयार टोकरी है। Parent POM versions संभालता है।',
        'Starter ಗ್ರಂಥಾಲಯಗಳ ಬುಟ್ಟಿ.',
        'Starter library ର ଟୋକେଇ।',
        'المُشغِّل سلة مكتبات جاهزة بإصدارات مختبرة، ويدير الـ POM الأب الإصدارات.',
        'Ein Starter ist ein gepackter Korb von Bibliotheken in getesteten Versionen.'),
    say('autoconfig', 'Auto configuration', 'Each auto configuration has conditions. Boot keeps the ones that match, backs off when you define your own bean, and dash dash debug prints the report.',
        'हर auto configuration की शर्तें होती हैं। आपका अपना bean हो तो Boot पीछे हट जाता है।',
        'Auto configuration ಗೆ ಷರತ್ತುಗಳಿವೆ.',
        'Auto configuration ର ସର୍ତ୍ତ ଅଛି।',
        'لكل إعداد تلقائي شروط، ويتراجع Boot إذا عرّفت كائنك الخاص، ويطبع الخيار debug التقرير.',
        'Jede Autokonfiguration hat Bedingungen. Boot weicht zurück, wenn du eine eigene Bean definierst.'),
    say('jar', 'Executable jar', 'The executable jar holds your classes and every library. The JarLauncher reads the nested jars and starts your main class.',
        'Executable jar में आपकी classes और हर library है। JarLauncher आपकी main class चलाता है।',
        'Jar ನಲ್ಲಿ ಎಲ್ಲವೂ ಇದೆ.',
        'Jar ରେ ସବୁ ଅଛି।',
        'يحوي ملف jar التنفيذي أصنافك وكل مكتبة، ويقرأ JarLauncher الملفات المتداخلة ثم يشغّل صنفك.',
        'Das ausführbare Jar enthält deine Klassen und jede Bibliothek. Der JarLauncher startet deine Hauptklasse.'),
    say('config', 'Settings', 'application yaml is the printed menu. Command line arguments and environment variables are the sign on the door, and they win.',
        'application yaml छपा हुआ menu है। Command line और environment variables दरवाज़े की तख्ती हैं, और वे जीतते हैं।',
        'Command line ಮತ್ತು environment ಗೆಲ್ಲುತ್ತವೆ.',
        'Command line ଏବଂ environment ଜିତେ।',
        'ملف application.yaml هو القائمة المطبوعة، ومعاملات سطر الأوامر ومتغيرات البيئة هي اللافتة على الباب وهي الأقوى.',
        'application.yaml ist die gedruckte Karte. Kommandozeile und Umgebungsvariablen gewinnen.'),
    say('lab', 'Lab', 'Build your own menu service, read its conditions report, and try the assignments from easy to hard.',
        'अपनी menu service बनाइए, उसकी conditions report पढ़िए और assignments आज़माइए।',
        'ನಿಮ್ಮ menu service ಮಾಡಿ.',
        'ନିଜ menu service ବନାନ୍ତୁ।',
        'ابنِ خدمة القائمة الخاصة بك، واقرأ تقرير الشروط، وجرّب التمارين.',
        'Baue deinen eigenen Menü-Dienst, lies den Bedingungsbericht und probiere die Aufgaben.'),
]

QUIZ = [
    quiz('e', 'What does a Spring Boot starter give you?', ['A tested set of libraries for one job, in matching versions', 'A running database', 'A copy of the JDK', 'A web page builder'], 0, 'A packed basket.', 'spring-boot-starter-webmvc brings Spring MVC, Tomcat, Jackson and logging.'),
    quiz('e', 'Which command starts a built Spring Boot app?', ['java -jar target/hello-1.0.0.jar', 'mvn start', 'spring run hello', 'javac HelloApplication.java'], 0, 'One jar holds everything.', 'The executable jar has Tomcat and all libraries inside.'),
    quiz('e', 'Which annotation goes on the main class?', ['@SpringBootApplication', '@RestController', '@Bean', '@Main'], 0, 'Three switches in one.', 'It means configuration, component scan and auto configuration.'),
    quiz('e', 'Which port does a Boot web app use when you set nothing?', ['8080', '80', '443', '3000'], 0, 'Tomcat initialized with port ...', 'Change it with server.port.'),
    quiz('m', 'The app defines its own JsonMapper bean. What does JacksonAutoConfiguration do?', ['Backs off, because @ConditionalOnMissingBean finds your bean', 'Makes a second JsonMapper', 'Stops the app with an error', 'Deletes your bean'], 0, 'Your own bean wins.', 'The report lists it under negative matches with "found beans of type".'),
    quiz('m', 'How do you see which auto configurations matched and why?', ['Start the app with --debug and read the CONDITIONS EVALUATION REPORT', 'Read the pom.xml', 'Run javap on the jar', 'It cannot be seen'], 0, 'A report.', 'Actuator also offers it at /actuator/conditions when exposed.'),
    quiz('m', 'application.yaml says app.greeting is Hello, and the app starts with --app.greeting=Namaste. Which value does the code get?', ['Namaste', 'Hello', 'Both joined', 'The app fails'], 0, 'Outside the jar wins.', 'Command line arguments are among the strongest property sources.'),
    quiz('m', 'Which environment variable sets app.greeting through relaxed binding?', ['APP_GREETING', 'app-greeting', 'AppGreeting', 'GREETING_APP'], 0, 'Upper case, dots become underscores.', 'SERVER_PORT sets server.port the same way.'),
    quiz('h', 'In the manifest of a Boot jar, what is Main-Class?', ['org.springframework.boot.loader.launch.JarLauncher', 'com.example.hello.HelloApplication', 'org.apache.catalina.startup.Tomcat', 'java.lang.Main'], 0, 'Your class is Start-Class.', 'The launcher sets up a class loader over the nested jars, then calls Start-Class.'),
    quiz('h', 'Why does the pom.xml have no version on spring-boot-starter-webmvc?', ['The parent POM manages the version through its bill of materials', 'Maven picks the newest one', 'Starters have no versions', 'It is a mistake'], 0, 'Dependency management.', 'You set one Boot version, the rest follow.'),
    quiz('h', 'In Boot 4, why does DataSourceAutoConfiguration not appear in the report of an app without the JDBC starter?', ['It lives in the spring-boot-jdbc module, which is not on the classpath', 'Boot 4 has no JDBC support', 'It always matches silently', 'The report hides database entries'], 0, 'Boot 4 is modular.', 'Each technology brings its own auto configuration module.'),
    quiz('h', 'On 31 March 2022, why was a Boot executable jar not vulnerable to the known Spring4Shell exploit?', ['The exploit needed a WAR deployed on a separate servlet container', 'Boot jars have no Spring MVC', 'Jars are encrypted', 'Boot used JDK 8 only'], 0, 'Read the announcement.', 'The team still said other ways in might exist, so everyone upgraded.'),
]

CALC = [
    calc('e', 'The hello jar holds 34 library jars and is about 20 MB. On average, how many MB is one library? Round to one decimal.', '0.6', 'Divide.', ['<span class="eq">20 ÷ 34 ≈ 0.59</span>', 'About 0.6 MB each, a rough average because Tomcat is much bigger than most.']),
    calc('e', 'Suppose the log says Started HelloApplication in 2.491 seconds. How many milliseconds is that?', '2491', 'Times 1000.', ['<span class="eq">2.491 × 1000 = 2491 ms</span>']),
    calc('m', 'You run 4 copies of the service and restart them one at a time. Each takes 2.5 s to start and 10 s to warm up before it takes traffic. How many seconds does the whole rolling restart take?', '50', 'One after another.', ['<span class="eq">2.5 + 10 = 12.5 s</span> per copy', '<span class="eq">4 × 12.5 = 50 s</span>']),
    calc('m', 'A 20 MB jar is copied to 30 servers for every release. How many MB move per release?', '600', 'Multiply.', ['<span class="eq">20 × 30 = 600 MB</span>', 'Chapter 14 uses layered jars so only the changed layer moves.']),
    calc('m', 'The page shows 4 positive entries of the hello report. Use the real count printed by grep under the report. How many positive entries were left out?', '49', 'Subtract the 4 shown.', ['grep counted 53 positive matches.', '<span class="eq">53 − 4 = 49</span>']),
    calc('h', 'A graceful shutdown waits up to 30 s for running requests. Requests take 200 ms on average and 120 arrive per second. About how many requests are in flight when Ctrl+C arrives?', '24', 'Little\'s law: in flight = rate × time.', ['<span class="eq">120 × 0.2 = 24</span>', 'Little\'s law is explained in the FDE system design chapter.']),
    calc('h', 'Suppose your laptop starts the app in 2.5 s and a container with half the CPU takes 1.8 times as long. How many seconds is that?', '4.5', 'Multiply.', ['<span class="eq">2.5 × 1.8 = 4.5 s</span>', 'Set start up probes with this in mind (chapter 14).']),
    calc('x', 'Suppose a report has 150 entries and checking one takes 0.2 ms. How many milliseconds does checking take?', '30', 'Multiply.', ['<span class="eq">150 × 0.2 = 30 ms</span>', 'Checking is cheap. Creating the beans that match is where start up time goes.']),
]

T = {
    'slug': 'java-spring-start', 'title': 'Your first Spring Boot 4.2 app', 'short': 'First Spring Boot app', 'emoji': '🍃', 'module': MODULE, 'minutes': 35, 'added': '2026-12-25', 'spring': True,
    'lead': 'Spring Boot is a fitted kitchen for Java services: you bring your classes, it brings a web server, JSON, logging and settings. This chapter builds a real Spring Boot 4.2.1 app with Maven, starts it, calls it with curl, opens its starters and its executable jar, and reads the conditions report that explains every choice Boot made.',
    'desc': 'Spring Boot 4.2.1 from zero: install JDK 25 and Maven on Windows, macOS and Linux, start.spring.io, a real app built with mvn package and started with java -jar, curl requests, starters and the dependency tree, dependency management and version properties, auto configuration with @ConditionalOnClass and @ConditionalOnMissingBean, the conditions evaluation report, the executable jar with JarLauncher, and settings from application.yaml, the command line and environment variables.',
    'summary': 'What Spring Boot adds to Java, installing the tools, a real Boot 4.2.1 app built with Maven and called with curl, starters and dependency management, auto configuration and the conditions report, Boot backing off for your own bean, the executable jar, and settings from yaml, arguments and environment variables, with a lab and assignments.',
    'keywords': ['Spring Boot', 'Spring Boot 4', 'Spring Boot 4.2', 'first Spring Boot app', 'starter', 'auto configuration', 'conditions report', 'executable jar', 'java -jar', 'application.yaml', 'start.spring.io', 'Maven', 'curl', 'Tomcat', 'Jackson 3'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
