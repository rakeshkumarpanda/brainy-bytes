# Chapter 32: the first Spring Boot 4.2 app. What Boot adds to plain Java, installing the tools, a project from
# start.spring.io, a real app built with Maven and started with java -jar, curl requests, starters and dependency
# management, auto configuration and the conditions report, the executable jar, settings from the command line and
# environment, and a hands on lab with solutions. Property source order, conditions, graceful shutdown (30 s default,
# read from the configuration metadata of the 4.2.1 jars) and release dates were checked in December 2026. Every app on the page is really built and started while the page is built.
from kit import part, j, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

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
        start(env={'APP_GREETING': 'Vanakkam from an environment variable'}, keep='Started', shown='APP_GREETING="Vanakkam from an environment variable" java -jar target/hello-1.0.0.jar'), curl('-s localhost:8080/greeting'), stop(keep='^$'),
    ], 'One setting, three places to set it', keep=['src/main/java/com/example/hello/GreetingController.java', 'src/main/resources/application.yaml']),
}


LAZY_BILL = '''package com.example.hello;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class BillController {

    public BillController() {
        throw new IllegalStateException("the bill printer is not connected");
    }

    @GetMapping("/bill")
    public String bill() {
        return "120 rupees";
    }
}
'''

HELLO_PARAM = HELLO_CTRL.replace('annotation.PathVariable;', 'annotation.RequestParam;').replace("""@GetMapping("/hello/{name}")
    public String hello(@PathVariable String name) {""", """@GetMapping("/hello")
    public String hello(@RequestParam(defaultValue = "guest") String name) {""")
SRC = 'src/main/java/com/example/hello/'
FAILURE = r'^(?!\s*$)(?!\d{4}-)(?!Error starting)(?!\s*[/\\(\'|:=.])'   # the APPLICATION FAILED TO START frame, without log lines and banner
IMPORTS = 'META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports'
CODES.update({
    'plain': j('''import com.sun.net.httpserver.HttpServer;
import java.net.URI;
import java.net.http.*;

record Dish(String name, int price) {}

String toJson(Dish d) {                              // JSON by hand, for one class only
    return "{\\"name\\":\\"" + d.name() + "\\",\\"price\\":" + d.price() + "}";
}

void main() throws Exception {
    var server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
    server.createContext("/menu", exchange -> {      // one lambda per path, and you check the method yourself
        byte[] body = toJson(new Dish("Masala dosa", 120)).getBytes();
        exchange.getResponseHeaders().add("Content-Type", "application/json");
        exchange.sendResponseHeaders(200, body.length);
        exchange.getResponseBody().write(body);
        exchange.close();
    });
    server.start();

    var url = URI.create("http://127.0.0.1:" + server.getAddress().getPort() + "/menu");
    var client = HttpClient.newHttpClient();
    var get = client.send(HttpRequest.newBuilder(url).build(), HttpResponse.BodyHandlers.ofString());
    IO.println("GET    " + get.statusCode() + " " + get.body());
    var delete = client.send(HttpRequest.newBuilder(url).DELETE().build(), HttpResponse.BodyHandlers.ofString());
    IO.println("DELETE " + delete.statusCode() + " " + delete.body());
    IO.println("a tricky name: " + toJson(new Dish("Chef \\"Asha\\" special", 90)));
    server.stop(0);
}''','A menu server with only the JDK',trace=False),
    'busy': boot(HELLO_FILES, [mvn(), start(keep='Tomcat started'), shell('java -jar $JAR', shown='java -jar target/hello-1.0.0.jar     # in a second terminal', keep=FAILURE), stop(keep='^$')],
                 'Two copies on one port', keep=[]),
    'imports': boot(HELLO_FILES, [mvn(),
        shell(f'mkdir x && cd x && jar xf ../$JAR && for f in BOOT-INF/lib/*.jar; do n=$(unzip -p $f {IMPORTS} 2>/dev/null | grep -c "^org"); [ $n -gt 0 ] && echo "$n $(basename $f)"; done; true',
              shown='mkdir x && cd x && jar xf ../target/hello-1.0.0.jar\n$ for f in BOOT-INF/lib/*.jar; do\n    n=$(unzip -p $f META-INF/spring/*.AutoConfiguration.imports 2>/dev/null | grep -c "^org")\n    [ $n -gt 0 ] && echo "$n $(basename $f)"\n  done'),
        shell(f'cd x/BOOT-INF/lib && unzip -p spring-boot-jackson-4.2.1.jar {IMPORTS} && unzip -p spring-boot-webmvc-4.2.1.jar {IMPORTS}',
              shown='cd BOOT-INF/lib\n$ unzip -p spring-boot-jackson-4.2.1.jar META-INF/spring/*.AutoConfiguration.imports\n$ unzip -p spring-boot-webmvc-4.2.1.jar META-INF/spring/*.AutoConfiguration.imports')],
        'The checklists inside the hello jar', keep=[]),
    'plainjar': boot(HELLO_FILES, [mvn(), shell('ls -sh target/*.jar*'),
        shell('java -jar $JAR.original', shown='java -jar target/hello-1.0.0.jar.original'),
        shell('java -cp $JAR.original com.example.hello.HelloApplication', shown='java -cp target/hello-1.0.0.jar.original com.example.hello.HelloApplication', head=3),
        shell("unzip -v $JAR | grep 'BOOT-INF/lib/.*jar' | head -n 4", shown="unzip -v target/hello-1.0.0.jar | grep 'BOOT-INF/lib/.*jar' | head -n 4")],
        'The normal jar and the executable jar', keep=[]),
    'miss': boot({**CONFIG_FILES, 'src/main/resources/application.yaml': HELLO_YAML}, [mvn(), start(wait_exit=True, fail=True, keep=r'^(Caused by|ERROR)')],
                 'A required setting that nobody gave', keep=[]),
    'relax': boot(CONFIG_FILES, [mvn(),
        start('--app.greeting=args', env={'APP_GREETING': 'env'}, keep='Started'), curl('-s localhost:8080/greeting'), stop(keep='^$'),
        shell("mkdir config && printf 'app:\\n  greeting: Hello from the config folder\\n' > config/application.yaml && cat config/application.yaml", shown='cat config/application.yaml'),
        start(keep='Started'), curl('-s localhost:8080/greeting'), stop(keep='^$')], 'Two sources at once, then a file beside the jar', keep=[]),
    'sol-param': boot({**HELLO_FILES, SRC + 'HelloController.java': HELLO_PARAM}, [mvn(), start(keep='Started'), curl('-s localhost:8080/hello'), curl("-s 'localhost:8080/hello?name=Ravi'"), stop(keep='^$')],
                      'A query parameter with a default', keep=[SRC + 'HelloController.java']),
    'sol-act': boot({**HELLO_FILES, 'pom.xml': pom('hello', ['spring-boot-starter-webmvc', 'spring-boot-starter-actuator'])}, [mvn(), start('--debug', keep='Started'), curl('-s localhost:8080/actuator/health'),
        shell("grep -c ' matched:$' .app.log", shown="grep -c ' matched:$' app.log"), shell("grep 'Endpoint.*AutoConfiguration matched:$' .app.log", shown="grep 'Endpoint.*AutoConfiguration matched:$' app.log"), stop(keep='^$')],
        'The hello app with the actuator starter added', keep=[]),
    'sol-none': boot(HELLO_FILES, [mvn(), start('--spring.main.web-application-type=none --debug', wait_exit=True, para=r'\A\s*(?:DispatcherServletAutoConfiguration|TomcatServletWebServerAutoConfiguration|JacksonAutoConfiguration#jacksonJsonMapper)(?: matched)?:|\AINFO .*Started ', keep=r'^(?!DEBUG)')],
        'The same app without a web server', keep=[]),
    'sol-lazy': boot({**HELLO_FILES, SRC + 'BillController.java': LAZY_BILL}, [mvn(), start(wait_exit=True, fail=True, keep=r'^Caused by'), start('--spring.main.lazy-initialization=true', keep='Started'),
        curl('-s localhost:8080/menu'), curl('-i localhost:8080/bill', keep=r'^(HTTP|\{)'), stop(keep='^$')], 'A broken bean, created early and created late', keep=[SRC + 'BillController.java']),
})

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
    'resolve': {'t': 'From one line in the pom.xml to 34 libraries', 'w': 900, 'h': 300, 'mw': 640,
        'n': [['pom', 20, 30, 190, 60, 'your pom.xml', {'c': 1, 'sub': 'starter-webmvc, no version'}],
              ['bom', 330, 30, 230, 60, 'bill of materials', {'c': 2, 'sub': 'Boot 4.2.1, names and versions'}],
              ['starter', 330, 190, 230, 60, 'starter-webmvc 4.2.1', {'c': 3, 'sub': 'a list of libraries'}],
              ['deep', 660, 190, 220, 60, 'its libraries, and theirs', {'c': 4, 'sub': 'Tomcat, Jackson, Spring'}],
              ['cp', 20, 190, 190, 60, 'your program', {'c': 1, 'sub': '34 jars'}]],
        'e': [['pom', 'bom', {'id': 'a'}], ['bom', 'starter', {'id': 'b'}], ['starter', 'deep', {'id': 'c'}], ['bom', 'deep', {'id': 'd'}], ['starter', 'cp', {'id': 'e'}]],
        'st': [[['pom'], 'Your pom.xml names one starter. It gives no version, only the group and the artifact.'],
               [['bom', 'a'], 'Maven looks the name up in the bill of materials. The parent block with version 4.2.1 connects your project to this list.'],
               [['starter', 'b'], 'The list answers 4.2.1. Now Maven can fetch the starter, and it finds almost no code in it, only the names of other libraries.'],
               [['deep', 'c'], 'Each of those libraries names its own needs. Maven follows every name until nothing new turns up.'],
               [['bom', 'deep', 'd'], 'Every version on the way comes from the same list. Tomcat gets 11.0.30 and Jackson 3.1.9, because these were tested together.'],
               [['cp', 'e'], 'The result is 34 jars for the finished program. You wrote one name and chose one number.']]},
    'launch': {'t': 'How java -jar reaches your main method', 'w': 900, 'h': 290, 'mw': 640,
        'n': [['java', 20, 30, 170, 60, 'java -jar', {'c': 1, 'sub': 'hello-1.0.0.jar'}],
              ['mf', 250, 30, 180, 60, 'MANIFEST.MF', {'c': 2, 'sub': 'Main-Class'}],
              ['jl', 490, 30, 180, 60, 'JarLauncher', {'c': 3, 'sub': 'code from Boot'}],
              ['cl', 490, 180, 180, 60, 'class loader', {'c': 3, 'sub': 'reads jars in the jar'}],
              ['lib', 720, 180, 160, 60, 'BOOT-INF/lib', {'c': 4, 'sub': '34 whole jars'}],
              ['app', 250, 180, 180, 60, 'HelloApplication', {'c': 1, 'sub': 'Start-Class'}],
              ['run', 20, 180, 170, 60, 'Spring starts', {'c': 2, 'sub': 'main() runs'}]],
        'e': [['java', 'mf', {'id': 'a'}], ['mf', 'jl', {'id': 'b'}], ['jl', 'cl', {'id': 'c'}], ['cl', 'lib', {'id': 'd'}], ['cl', 'app', {'id': 'e'}], ['app', 'run', {'id': 'f'}]],
        'st': [[['java'], 'You run java -jar. Java opens the file like any other jar, it knows nothing about Boot.'],
               [['mf', 'a'], 'Java reads the manifest. It looks for the entry Main-Class, because that names the class to start.'],
               [['jl', 'b'], 'The entry names JarLauncher. This small class from Boot lies unpacked in the jar, so Java can load it in the normal way.'],
               [['cl', 'c'], 'The launcher builds a class loader. This is the part that finds a class when its name is needed.'],
               [['lib', 'd'], 'The class loader learns where to look: BOOT-INF/classes for your code and every jar in BOOT-INF/lib. Plain Java could not read these nested jars.'],
               [['app', 'e'], 'The launcher reads Start-Class from the manifest. It loads HelloApplication through the new class loader.'],
               [['run', 'f'], 'It calls your main method. From here on the program runs as if all jars had been on the classpath from the start.']]},
}

PARTS = [
    part('why', '🍽️', 'What Spring Boot is, and the work it takes away', '''
<p>Imagine that you want to open a small restaurant. Your talent is cooking. Before you can cook for one guest, though, you need gas pipes, an extractor fan, a till, a fire alarm, menu cards and somebody at the door. If you arrange all of that yourself, months pass before the first plate leaves the kitchen, and nothing in those months was cooking.</p>
<p>Now imagine a company that sells fitted kitchens for restaurants. You get a room where the pipes are laid, the oven works, the fan and the fire alarm are connected, and every part was tested together with the others. You walk in with your recipes and open the same week. If you want a different oven, you bring your own, and the fitters leave that place empty for it.</p>
<p><b>Spring Boot</b> is that fitted kitchen for Java programs that answer requests over a network. Such a program is called a <b>service</b>, or a <b>backend</b>, because it works behind the app or the web page that people see. The recipes are your own classes, the code that only you can write. The oven, the pipes and the alarm are the parts every service needs: a web server that receives requests, a library that turns Java objects into text, a place for settings, a log of what happened. Boot brings these parts and connects them. The oven that you bring yourself is your own version of any part, and later in this chapter you will see Boot step aside for it.</p>
<p>The comparison stops being true in one place. A real fitted kitchen looks the same whatever you cook. Boot looks at what you brought and fits a different kitchen each time. If there is no web library in your project, it does not install a web server at all. How it decides that is the most important idea on this page, and it has its own part further down.</p>
<h3>The work that every service repeats</h3>
<p>To see what is taken away, it helps to do the work once by hand. Java itself contains a small web server, so we can build a menu service without any library. The program below is complete. It answers requests for <code>/menu</code> with one dish. The dish is sent as <b>JSON</b>, a simple text format with names and values in curly brackets, which almost every programming language can read. The program then sends two requests to itself, one to read the menu and one that asks to delete it, and at the end it formats a dish whose name contains quotation marks.</p>
[[plain]]
<p>The first line is what we wanted. Status 200 means that all went well, and the dish arrived as JSON. The second line is a surprise. We sent DELETE, a request that means please remove this, and our server happily answered with the menu. Nobody wrote the check that only reading is allowed, so everything is allowed. The third line is worse. The name holds quotation marks, and our little <code>toJson</code> method copied them straight into the text. The result is broken JSON, because the reader thinks the name ends after the word Chef.</p>
<p>Each problem has a fix of a few lines. But count what a real service still needs after those fixes: reading JSON that comes in, a clear answer for unknown paths, a limit on how many requests run at once, a log, settings that differ between your laptop and the real server, a clean stop that does not cut off a customer in the middle of a payment. None of it is about menus. Every team would write the same thousand lines, and each team would write its own bugs into them.</p>
<h3>From libraries to Spring, and from Spring to Boot</h3>
<p>The first answer to repeated work is a library, which is code that somebody else wrote and tested and that you call from yours. There are excellent Java libraries for web serving, for JSON and for logging. So we need several of them, and now a new kind of work appears. Somebody must create the objects of each library, hand them to one another in the right order, and pass them to the classes that use them.</p>
<p>That is the job of the <b>Spring Framework</b>. A framework is also code that others wrote, but the direction of the calls is turned around. You call a library. A framework calls you. You write a class that knows how to build the menu, you mark it with a small label, and Spring creates the object, connects it to its helpers and calls it when a request arrives. The part of Spring that creates and connects objects is called the <b>container</b>, and the objects it looks after are called <b>beans</b>. The next chapter is all about them. For now it is enough to know that a bean is an ordinary Java object that Spring made for you.</p>
<p>Spring alone solved the wiring, but it left a new burden. Someone still had to choose twenty libraries whose versions fit together, describe in configuration how each one should be created, install a separate web server program on a machine and copy the application into it. Teams copied those setups from old projects and were afraid to touch them. <b>Spring Boot</b> was built to remove this last burden. Its version 1.0 was announced on <a href="https://spring.io/blog/2014/04/01/spring-boot-1-0-ga-released">1 April 2014</a>. It chooses library versions that were tested together, it creates the usual beans by itself, and it packs the web server inside your program, so that starting the service is one ordinary Java command.</p>
<p>So there are three layers, and it pays to keep them apart when you read documentation. At the bottom are plain libraries such as Tomcat, the web server, and Jackson, the JSON library. In the middle is the Spring Framework, which creates and connects objects. On top is Spring Boot, which decides what should be created when you have not said anything yourself.</p>
<h3>What the page uses</h3>
<p>Spring Framework 7.0 came out on <a href="https://spring.io/blog/2025/11/13/spring-framework-7-0-general-availability">13 November 2025</a>. It needs Java 17 or newer and supports Java 25, the current release with long term support. <a href="https://spring.io/blog/2025/11/20/spring-boot-4-0-0-available-now">Spring Boot 4.0.0</a> followed on 20 November 2025, and it split Boot into many smaller jars, which you will see in the third part. This page uses <a href="https://spring.io/blog/2026/12/17/spring-boot-4-2-1-available-now/">Spring Boot 4.2.1 of 17 December 2026</a>, a maintenance release with 78 fixes and improvements. It brings Spring Framework 7.1.1, Tomcat 11.0.30 and Jackson 3.1.9. You can read these numbers yourself in the outputs below.</p>
<p>The table puts the hand made way beside the Boot way. Every row is something you have just read about.</p>
<div class="tw"><table class="jt"><tr><th>By hand, with only the JDK</th><th>With Spring Boot</th></tr>
<tr><td>Create an HttpServer and check paths and methods yourself</td><td>Tomcat starts by itself, and a label on your method says which requests it answers</td></tr>
<tr><td>Build JSON text piece by piece</td><td>Return an object, and Jackson writes correct JSON</td></tr>
<tr><td>Call <code>new</code> for every object and pass it on</td><td>The container creates objects and hands them over</td></tr>
<tr><td>Read settings files yourself</td><td>Files, arguments and environment variables are merged for you</td></tr>
<tr><td>Choose and test the version of every library</td><td>Choose one Boot version, and the rest follow</td></tr></table></div>
<h3>What it costs, and when plain Java is enough</h3>
<p>Nothing here is free. The hand made server above is a few kilobytes of code and starts in a blink. The Boot application in this chapter is a file of about 20 MB, it brings 34 libraries, and it needs a second or more to start. You also accept that much happens which you did not write, and on a bad day you have to know where to look. This chapter therefore spends as much time on how to look inside as on how to begin.</p>
<p>For a script that runs once and ends, or a tiny tool with no network side, plain Java is the better choice. For a service that will live for years, be changed by several people and need security, a database and monitoring, the fitted kitchen pays for itself in the first week.</p>
<p>A common wrong belief is that Boot generates code or changes your classes. It does neither. There are no generated Java files, and your classes stay yours. Boot is itself a set of ordinary Java classes that run at the start of your program, look around, and create objects that you could have created by hand. If you keep that in mind, nothing on this page is magic.</p>
<p>If you have never built a project with Maven, read <a href="./java-build-tools.html">Maven and Gradle</a> first. Maven is the tool that fetches libraries and packs a Java project, and this chapter uses it all the time.</p>
''', kw=['Spring Boot', 'Spring Framework', 'what is Spring Boot', 'library or framework', 'service', 'backend', 'JSON', 'Spring Boot 4', 'Spring Boot 4.2.1', 'Spring Framework 7', 'Jackson 3', 'embedded Tomcat', 'when not to use Spring Boot']),
    part('setup', '🧰', 'Install the tools and make a project', '''
<p>Three tools are needed. The <b>JDK</b>, the Java Development Kit, holds the compiler that turns your source code into class files and the program that runs them. <b>Maven</b> reads a file named <code>pom.xml</code>, downloads the libraries it lists and packs the result. <b>curl</b> sends web requests from the terminal and prints the raw answer, which shows more than a browser does. Boot 4 needs Java 17 or newer. This page uses Java 25.</p>
<div class="steps-os">
<div><h4>Windows</h4><pre>winget install EclipseAdoptium.Temurin.25.JDK
java -version
curl.exe --version</pre><p>curl comes with Windows 10 and 11. For Maven, use the <code>mvnw.cmd</code> file inside every project from start.spring.io, or unzip Maven from maven.apache.org and add its bin folder to PATH.</p></div>
<div><h4>macOS</h4><pre>brew install --cask temurin@25
brew install maven
java -version
mvn -v</pre><p>curl is already installed on macOS.</p></div>
<div><h4>Linux (Ubuntu, Debian)</h4><pre>sudo apt install openjdk-25-jdk-headless maven curl
java -version
mvn -v</pre><p>This page was built on Linux with OpenJDK 25.0.5 and Maven 3.9.11.</p></div>
</div>
<p>After installing, <code>java -version</code> must print 25. If it prints an older number, two JDKs are installed and the older one is found first. Set the environment variable <code>JAVA_HOME</code> to the folder of the new JDK and open a fresh terminal, because a terminal that is already open keeps the old values.</p>
<h3>Let start.spring.io write the first files</h3>
<p>You could type the project files by hand, and in the next part you will read every one of them. In daily work people let a website do it. Open <a href="https://start.spring.io">start.spring.io</a>, which is called the Spring Initializr. Choose Maven as the project type and Java as the language, Spring Boot 4.2.1, the group <code>com.example</code>, the artifact <code>hello</code> and Java 25. The group is the name of the organisation that owns the code, written like a web address backwards. The artifact is the name of this one project. Then add the dependency <b>Spring Web</b>, press Generate and unzip the file. You get this layout:</p>
[[layout]]
<p>The place of each file has a meaning. Maven looks for your code in <code>src/main/java</code> and for files that are not code, such as settings, in <code>src/main/resources</code>. Tests live apart under <code>src/test</code>, so they are never packed into the finished program. The folders below <code>java</code> repeat the package name, and the main class sits at the top of your packages. That last detail matters. Boot searches for your classes from the package of the main class downwards, so a class placed beside that package, and not inside it, is never found.</p>
<p>Two more files deserve a word. <code>mvnw</code> and <code>mvnw.cmd</code> are the Maven Wrapper. They download the Maven version that the project asks for on first use, so a colleague can build the project without installing Maven, and everybody builds with the same version. Write <code>./mvnw package</code> on Linux and macOS or <code>mvnw.cmd package</code> on Windows. They take the same arguments as <code>mvn</code>, which this page uses. The very first build is slow, because Maven downloads the libraries into a folder named <code>.m2</code> in your home directory. Later builds find them there.</p>
''', kw=['install Spring Boot', 'JDK 25', 'Temurin', 'JAVA_HOME', 'Maven', 'Maven Wrapper', 'mvnw', 'start.spring.io', 'Spring Initializr', 'group and artifact', 'project layout', 'src/main/java', 'application.yaml', 'Windows', 'macOS', 'Linux']),
    part('first', '👋', 'Your first app, from the build to the last log line', '''
<p>Think of the first morning in the new kitchen. You unlock the door, the lights and the oven come on, the staff take their places, and only then does somebody turn the sign to open. A guest who comes in is led to a table, and the order goes to the right cook. In the evening the sign is turned back, the guests who are still eating may finish, and then the lights go out. A Boot application has the same day, and in this part you will watch all of it.</p>
<h3>Four small files</h3>
<p>The whole application is four files. Read them in the order in which they are used. The <b>pom.xml</b> tells Maven what to fetch and how to pack. The class with the <code>main</code> method starts Spring. The <b>controller</b> is the class that answers requests, the cook in our story. The yaml file holds settings. Words that begin with the @ sign are <b>annotations</b>. An annotation is a label on a class or a method. On its own it does nothing. Something has to read it, and here Spring reads it when the application starts.</p>
<p>Below the files you see a real session. Maven built the project, <code>java -jar</code> started it, and curl sent three requests: one for a greeting, one for the menu and one for a page that does not exist. Before you read the outputs, guess what the third answer will look like, given that no code in the project mentions errors.</p>
[[first]]
<h3>Reading the log like a story</h3>
<p>Each log line has the same shape: a level such as INFO, the name of the thread in square brackets, the class that wrote the line, and the message. A <b>thread</b> is one line of work inside a program, and a program can have many at the same time. On your screen every line also begins with the date and time and the number of the process. The page leaves those out because they change with every run.</p>
<p>The first line says which class is starting and on which Java. The second mentions a profile. A profile is a named set of settings, for example one for tests, and none is active here. Then Tomcat appears. It is the web server, and it runs inside your own program, not as a separate installation. First it is only initialized. That means it knows its port, but it accepts nobody yet. The line about the WebApplicationContext tells how long the container has worked so far. Only near the end does Tomcat start on port 8080, and the last line, Started HelloApplication, gives the total time. The order is deliberate. The sign on the door turns to open after the staff are in place, so no guest meets an empty kitchen. Your times will differ from these, and the second start is often faster than the first, because the operating system still has the files in memory.</p>
<p>Notice the name <code>main</code> in the brackets of all these lines. One thread did the whole start. The lines printed after the first request carry another name, <code>nio-8080-exec-1</code>. That is one of the workers of Tomcat. Each request is carried by such a worker from beginning to end, and chapter 3 follows one on its way.</p>
<h3>Reading the three answers</h3>
<p>The first answer begins with the status, 200. Then come headers, which are lines of information about the answer. The method returned a String, so Spring chose the content type text/plain and encoded it as UTF-8. The content length is 33, and you can count the 33 characters of the greeting. The name Asha travelled from the path of the request into the parameter of the Java method, because the braces in <code>/hello/{name}</code> mark a gap and <code>@PathVariable</code> asks for what stood in the gap.</p>
<p>The second answer is a list of two dishes in JSON. The method returned plain Java records and nothing else. Spring saw an object that is not text, looked for a part that can write such an object, and found Jackson. This time we do not have to fear quotation marks in a name, because Jackson knows the rules of JSON and we no longer build the text ourselves.</p>
<p>The third answer has status 404, which means not found. There was no method for the path, so the request fell through to a small error handler that Boot provides. It answers a program such as curl with JSON, and it answers a browser with a simple web page. It gives the time, the status, a short title and the path. It does not say more on purpose. Details about the inside of a program help an attacker more than a visitor.</p>
<h3>What run() did, one stage at a time</h3>
<p>The animation shows the stages between the main method and the open door. Press Step and watch two things: that settings are read before anything is created, and that Tomcat opens its port at the very end.</p>
<div class="viz" data-viz="flow" data-k="startup"></div>
<p>Settings come first because everything after them may depend on a setting. The port is one, and later the address of a database will be another. The container comes next, because it is the place where the finished objects will be kept. Then Spring collects descriptions of what must be created: your classes from the search, and the standard parts from auto configuration. Only when the list is complete are the objects created, each after the ones it needs. Because all of this happens before the port opens, a mistake in the wiring stops the program at the start. You find it on your own screen and not through the complaint of a customer.</p>
<h3>One failure you will meet this week</h3>
<p>Start the application twice and the second one fails. This is a real recording of it. The first copy was still running when the second was started.</p>
[[busy]]
<p>A port is a number that the operating system gives to one program at a time, like one counter in a hall with one clerk behind it. The first copy holds 8080, so the second is refused. Read how Boot presents it. Under Description it says what is wrong and under Action what you can do. Boot prints this frame for many common mistakes, and it is always the first thing to look for when a start fails. The usual cause is an older copy in a forgotten terminal. Stop it with Ctrl+C, or give the new one another number with <code>--server.port=8081</code>.</p>
<h3>Closing time</h3>
<p>Ctrl+C does not kill the program at once. It asks the program to stop, and the log answered with two lines about graceful shutdown. Tomcat refuses new connections, lets running requests finish, and then the container closes its beans. By default Boot waits at most 30 seconds for this. The setting <code>spring.lifecycle.timeout-per-shutdown-phase</code> changes the limit. In production this is what lets you replace a running copy with a new version without cutting off a customer. It only works when the platform sends a polite stop signal first and waits long enough before it uses force.</p>
<p>Many beginners believe that <code>@SpringBootApplication</code> starts the server. It is only a label. The line that does the work is <code>SpringApplication.run</code>, an ordinary method call. The label tells that method three things: this class may define beans, search this package for more, and use auto configuration.</p>
<div class="tip">Leave the app running in one terminal and send requests from a second one. On Windows, write <code>curl.exe</code> in PowerShell, because <code>curl</code> there can mean a different PowerShell command.</div>
''', kw=['first Spring Boot app', 'hello world', 'annotation', '@SpringBootApplication', 'SpringApplication.run', '@RestController', '@GetMapping', '@PathVariable', 'java -jar', 'curl', 'mvn package', 'reading the log', 'Tomcat started on port 8080', 'Port 8080 was already in use', 'graceful shutdown', '404 error body']),
    part('starters', '🧺', 'Starters, and why the pom.xml has no versions', '''
<p>You want to bake bread for the first time. You could write a list with flour, yeast, salt and a tin, and find out at home that the yeast is the wrong kind for this flour. Or you could buy a box labelled everything for bread, packed by somebody who has baked with exactly these things. You ask for one box, and four things arrive that fit together.</p>
<p>A <b>starter</b> is such a box for a Java project. You ask for <code>spring-boot-starter-webmvc</code>, and Spring MVC, the web part of Spring, arrives with Tomcat, Jackson and logging. The box itself is almost empty. A starter holds no code worth mentioning. It is a list of other libraries. One difference to the bread box is important. The box is not copied into your project. Maven reads the list and fetches each library from a public store named Maven Central, and it keeps one copy on your machine for all your projects.</p>
<h3>The trouble with versions</h3>
<p>A library that your project needs is called a <b>dependency</b>. Libraries have dependencies too. Spring MVC needs the Spring core, the core needs a logging library, and so on. The ones you did not ask for but get anyway are called <b>transitive</b> dependencies.</p>
<p>Now think about versions. Suppose you use two libraries, and both need a third one. The first was written for version 2.21 of it, the second for version 2.15. A Java program can normally load only one copy of a class, so one of them gets a version it was not tested with. Often it works. Sometimes the program compiles, starts, and fails days later with a message such as NoSuchMethodError, because a method exists in one version and not in the other. With two libraries you can check by hand. The small hello application has 34 of them, which gives 34 × 33 ÷ 2 = 561 pairs that have to get along. Nobody checks 561 pairs by hand for every update.</p>
<p>So we need somebody who chooses one version for everything, tests the whole set and publishes the list. The Spring Boot team does exactly that for each release. Such a list of names and versions is called a <b>bill of materials</b>, or BOM, a term from factories, where it lists every screw of a machine. The <code>&lt;parent&gt;</code> block at the top of the pom.xml connects your project to it. That is why the starter in the pom.xml has no version. Maven finds the name in the list and takes the version from there. You choose one number, 4.2.1, and hundreds of others follow from it.</p>
<p>The next animation shows Maven working its way from your one line to the full set. Watch where each version number comes from.</p>
<div class="viz" data-viz="flow" data-k="resolve"></div>
<p>Two lists were at work, and they do different jobs. The starter says which libraries are needed. The bill of materials says which version of each. A library that stands only in the bill of materials is not downloaded. It is only a promise that if you ever need it, the right version is known.</p>
<h3>The real tree</h3>
<p>Maven can print what it decided. The command <code>dependency:tree</code> draws every library under the one that asked for it. The last word on each line is the <b>scope</b>. Compile means that the library is part of your program. Test means that it is there only while tests run and is not packed into the finished jar.</p>
[[tree]]
<p>Start with the line of the webmvc starter and follow one branch down. It asks for the jackson starter, that one asks for spring-boot-jackson, that one for jackson-databind 3.1.9, and that one for the core of Jackson and its annotations. You wrote one line, and Maven walked four levels. Then look at the branch with tomcat-embed-core. This is the whole web server, an ordinary library like the others.</p>
<p>Two details save confusion later. Jackson 3 moved to the group <code>tools.jackson</code>, but its annotations stayed in the old group <code>com.fasterxml.jackson.core</code> with version 2.21. Seeing both in one tree is correct and not a mistake. And the many small names such as spring-boot-tomcat and spring-boot-servlet are the modules of Boot 4. In Boot 3 most of this sat in one large jar that knew about every technology. Now the part that knows Tomcat arrives together with Tomcat. If you read older tutorials, you will find <code>spring-boot-starter-web</code>. It is the former name of the same box. The <a href="https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide">migration guide</a> says that the old name still works but is deprecated, which means that it will be removed one day.</p>
<h3>Moving one library on its own</h3>
<p>Trusting one list has a price. When a security hole is found in a single library, you may want its new version today, before the next Boot release. Boot is prepared for this. Each version in the list is stored under a name, a property, and you can set that property in your own pom.xml.</p>
<div class="scenario"><b>A real event</b><p>On 10 December 2021 the world learned of Log4Shell, CVE-2021-44228, a hole in the logging library log4j-core that let an attacker run code by getting a certain text written to a log. The <a href="https://spring.io/blog/2021/12/10/log4j2-vulnerability-and-spring-boot">Spring Boot team wrote the same day</a> that Boot users were affected only if they had switched the logging system to Log4J2. The default logging uses another library, Logback. The two jars with log4j in their names that you can see in the tree above, log4j-to-slf4j and log4j-api, cannot be exploited on their own. Teams that had switched needed one line in the pom.xml.</p></div>
[[override]]
<p>The important word in that story is check. After changing a version, run <code>mvn dependency:tree</code> or <code>mvn dependency:list</code> and read which version is really used. A tree also answers the question that every team asked in that week, which is whether the affected library is in the program at all.</p>
<p>Use this power rarely. Each version you set by hand is a pair that nobody tested for you. Write a comment with the reason beside it, and delete the line when a Boot release has caught up. A forgotten override from two years ago holds a library back in silence while everything around it moves on.</p>
<h3>Choosing a starter</h3>
<p>These are the boxes used in this module. You do not have to learn the names. start.spring.io shows them with a description, and each chapter introduces its own.</p>
<div class="tw"><table class="jt"><tr><th>Starter</th><th>What arrives</th><th>Chapter of this module</th></tr>
<tr><td>spring-boot-starter-webmvc</td><td>Spring MVC, Tomcat, Jackson, logging</td><td>this one and 3</td></tr>
<tr><td>spring-boot-starter-validation</td><td>Hibernate Validator, which checks incoming data</td><td>4</td></tr>
<tr><td>spring-boot-starter-data-jpa, -jdbc</td><td>database access and a pool of connections</td><td>5</td></tr>
<tr><td>spring-boot-starter-security</td><td>login and access rules</td><td>7</td></tr>
<tr><td>spring-boot-starter-webmvc-test</td><td>JUnit, AssertJ, Mockito and tools to test web code</td><td>8</td></tr>
<tr><td>spring-boot-starter-actuator</td><td>health, metrics and information about the running app</td><td>9</td></tr></table></div>
<p>Add a starter when you use it, not in case you might. In Boot a jar on the classpath is more than dead weight. Its presence switches things on, as the next part explains, and every library is also something that must be kept free of security holes.</p>
<p>That also corrects a common belief, that a starter is a feature you enable. A starter only puts jars in place. What then gets created is decided by auto configuration, at the moment the program starts.</p>
''', kw=['starter', 'spring-boot-starter-webmvc', 'spring-boot-starter-web', 'dependency', 'transitive dependency', 'dependency tree', 'mvn dependency:tree', 'bill of materials', 'BOM', 'spring-boot-starter-parent', 'dependency management', 'NoSuchMethodError', 'version property', 'Log4Shell', 'CVE-2021-44228', 'Logback', 'tools.jackson', 'Boot 4 modules']),
    part('autoconfig', '⚙️', 'Auto configuration: how Boot decides what to create', '''
<p>A fitter arrives at your new restaurant with a van full of equipment and a checklist. The first line on the list says: if there is a gas pipe, and no oven yet, install the standard oven. The second says: if there is a water pipe near the counter, install a sink. The fitter does not guess and does not ask you anything. He walks through the room, checks each line, and does what the line says. If your own oven is already standing there, the first line does not apply, and he moves on.</p>
<p>In Boot the van is a set of ordinary classes called <b>auto configurations</b>. The gas pipe is a jar on the classpath. The <b>classpath</b> is the list of places where a running Java program looks for classes, so a class that is on it can be used. Your own oven is a bean that you defined. The lines of the checklist are annotations called <b>conditions</b>, written on top of each auto configuration. The picture has one limit. The fitter comes once, when the house is built. Boot walks through its checklist at every start, from the beginning, and remembers nothing from last time.</p>
<h3>Before there were conditions</h3>
<p>Without this idea there are two poor choices. Either you describe every standard object yourself, which is the old Spring setup with pages of configuration that looked the same in every project. Or the framework always creates everything, and an application that never talks to a database fails at the start because no database address was given. What we want lies between the two: create the usual thing when it makes sense, and stay out of the way when it does not. So each standard object needs a rule that says when it makes sense. That rule must be something a program can check in a moment, such as whether a class exists, whether a bean exists, or what a setting says. This is how conditions came about.</p>
<h3>Where the checklist is written down</h3>
<p>Each Boot module carries a small text file inside its jar. Its name is <code>META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports</code>, and it holds one class name per line. At the start Boot opens this file in every jar on the classpath and joins the lists. We can do the same with our own hello application. The first command below unpacks the jar and counts the lines in each such file. The second prints two of the files.</p>
[[imports]]
<p>Six jars bring a list, and the numbers add up to 12 + 1 + 1 + 5 + 5 + 6 = 30 classes. That is the complete checklist of this application. Nothing outside these files is ever considered, so there is no hidden search. It also shows why the smaller modules of Boot 4 matter. No database entry appears here at all, because the module that knows databases is not on the classpath. If you add the JDBC starter, its module brings its own file, and the list grows.</p>
<h3>Walk through the checklist yourself</h3>
<p>In the animation you decide what is on the classpath and what you defined yourself. First run it as it stands, with only the web starter. Then switch on your own <code>@Bean JsonMapper</code> and look at what happens to the Jackson line. At last switch the web starter off.</p>
<div class="viz" data-viz="jboot"></div>
<p>With the web starter present, the lines for the web server matched because their classes were there. When you added your own JsonMapper, only one line changed. Boot looked for a bean of that type, found yours and did not create a second. Without the web starter nearly every line failed at its first question, and the application would have started without a server and ended at once. The same Boot, the same checklist and three different kitchens.</p>
<h3>Read the real report</h3>
<p>You never have to guess what was decided. Start any Boot application with <code>--debug</code>, and it prints the <b>conditions evaluation report</b>. It has a section of positive matches, where every condition was true, and a section of negative matches. Under each name stands the reason. The full report is several pages long, so here are the entries for the parts we have met. After the report, two small commands count all entries in the saved log.</p>
[[debug]]
<p>Take the first entry. DispatcherServletAutoConfiguration matched for two reasons: the class DispatcherServlet was found, and this is a web application. The words found 'session' scope look odd. It is the way this condition recognises a web application, because only a web container knows what a session is. The Jackson entry says did not find any beans. That is good news for the rule. Nobody had made a JsonMapper yet, so Boot made one. The Tomcat entry found the Tomcat classes. The last entry is negative. It wanted a class of the AspectJ library, did not find it, and skipped the setup for it, which is right, because we do not use it. Nothing is broken when an entry is negative. Most of them simply say that you do not use something.</p>
<p>The counts are 53 positive and 39 negative. That is more than 30, because many classes hold several objects, and each may carry conditions of its own.</p>
<h3>Your own bean wins</h3>
<p>Now the rule that makes Boot pleasant to live with. The condition on Boot's JsonMapper is <code>@ConditionalOnMissingBean</code>, which means only if there is no bean of this type. So to replace a standard part, you do not switch anything off. You create your own, and Boot steps back. The next application defines a JsonMapper that prints JSON on several lines. If the rule holds, two things must change: the report must move Boot's mapper to the negative side, and the menu must come out indented.</p>
[[backoff]]
<p>Both happened. The report now says that it found a bean of this type and even gives its name, jsonMapper, which is the name of our method. The menu is spread over several lines, so ours is the one in use. If you delete the class and build again, the entry returns to the positive side and the menu is one line again.</p>
<p>This works only because of the order. Your own classes are always read first and auto configurations last. If it were the other way round, Boot would look for your bean before you had a chance to define it. For the same reason the <a href="https://docs.spring.io/spring-boot/reference/features/developing-auto-configuration.html">documentation</a> advises to use this condition only on auto configurations. On your own classes the result would depend on which class happens to be read first.</p>
<p>Stepping back has a sharp edge. Boot's own mapper honours the settings under <code>spring.jackson</code>. Yours does not, because you built it yourself. When a setting suddenly has no effect, look for a bean of your own that pushed Boot's version aside.</p>
<p>These are the conditions you will read most often in reports.</p>
<div class="tw"><table class="jt"><tr><th>Condition</th><th>True when</th></tr>
<tr><td><code>@ConditionalOnClass</code></td><td>a class is on the classpath, so the jar is there</td></tr>
<tr><td><code>@ConditionalOnMissingBean</code></td><td>you have not defined such a bean yourself</td></tr>
<tr><td><code>@ConditionalOnBean</code></td><td>some other bean already exists</td></tr>
<tr><td><code>@ConditionalOnProperty</code>, <code>@ConditionalOnBooleanProperty</code></td><td>a setting has a certain value</td></tr>
<tr><td><code>@ConditionalOnWebApplication</code></td><td>the application is a web application</td></tr></table></div>
<h3>When it goes wrong, and what it costs</h3>
<p>The typical trouble is not a missing part but an unexpected one. Someone adds a library for a small helper class, that library brings a database module along, and the next start fails because no database address was set. The report shows the unexpected entry under positive matches. The best cure is to remove the jar. If it must stay, name the auto configuration in <code>@SpringBootApplication(exclude = ...)</code> or in the setting <code>spring.autoconfigure.exclude</code>. Do this only after you have read the report, so that you know what you remove.</p>
<p>The checks cost some time at each start. A long running service never notices. For programs that start for every single task and end again, chapter 14 shows how much of this work can be done ahead of time.</p>
<p>People often say that auto configuration is magic. It is thirty class names in text files and a handful of yes or no questions, and the answers are printed whenever you ask for them.</p>
''', kw=['auto configuration', 'autoconfiguration', 'AutoConfiguration.imports', 'classpath', 'conditions evaluation report', '--debug', '@ConditionalOnClass', '@ConditionalOnMissingBean', '@ConditionalOnProperty', '@ConditionalOnBooleanProperty', 'back off', 'exclude auto configuration', 'JsonMapper bean', 'positive matches', 'negative matches']),
    part('jar', '📦', 'The executable jar, a program with everything inside', '''
<p>A guest house gives its hikers a packed lunch. One kind of box holds only a sandwich, and the note on it says that a knife, a plate and a drink can be found in the kitchen of the next hut. That is fine as long as the next hut has them. The other kind holds the sandwich, a knife, a plate and a bottle. It is heavier, but it works on any mountain.</p>
<p>A <b>jar</b> file is Java's box. It is a zip file with compiled classes in it. A normal jar is the first kind. It holds only your classes and expects the libraries to be waiting on the machine where it runs. The jar that Boot builds is the second kind. It holds your classes, all 34 libraries and the web server. The machine needs a Java runtime and nothing else. That is the one point where the comparison is weaker than it sounds: the box does not contain Java itself, just as the packed lunch does not contain a mountain.</p>
<h3>What happens without the second kind</h3>
<p>Before Boot, a Java web application was usually packed as a WAR, a web archive, and copied into a web server that somebody had installed on the machine. Two things could then differ between the laptop and the real machine: the version of that server and the libraries that lay around it. Many hours have been lost to programs that worked on one and not on the other. With everything in one file, what you tested is what runs.</p>
<p>We can see the difference with our own project, because Maven leaves the normal jar beside the big one. Its name ends in <code>.original</code>. The commands below compare the sizes and then try to start the small one in two ways.</p>
[[plainjar]]
<p>The normal jar has 8 KB and the executable one 20 MB, about 2,500 times as much, and the whole difference is libraries. The first attempt fails because the small jar does not say which class to start. A jar may contain a small text file called the <b>manifest</b>, and Java looks there for the main class. The second attempt names the class on the command line and gets further. Java loads HelloApplication, reaches line 10, needs the class SpringApplication and cannot find it anywhere. <code>NoClassDefFoundError</code> is the sentence you will see whenever a library is missing at run time. It means that the code was compiled with a class that is not there now.</p>
<p>The last lines show how the libraries are stored in the big jar. The word Stored and the 0% tell that they were put in without compression. We need that fact in a moment.</p>
<h3>Look inside the box</h3>
<p>Now the executable jar. We list its first entries, print its manifest and count the libraries.</p>
[[jar]]
<p>The listing begins with classes from <code>org/springframework/boot/loader</code>. You did not write them. They are a small helper program from Boot. Your own classes are further down under <code>BOOT-INF/classes</code>, and the libraries are in <code>BOOT-INF/lib</code>, each one still a complete jar. The count says 34.</p>
<p>The manifest explains how it all begins. <code>Main-Class</code> is the class that Java starts, and it is not yours. It is <code>JarLauncher</code>. Your class appears one line lower as <code>Start-Class</code>.</p>
<h3>Why a launcher is needed at all</h3>
<p>Java has always been able to read classes from a jar. But it was never taught to read classes from a jar that lies inside another jar. An older trick was to unpack all libraries and mix their files into one big jar. That goes wrong when two libraries contain a file with the same name, because one overwrites the other, and it becomes hard to tell which class came from which library.</p>
<p>Boot keeps every library whole and brings its own reader. Follow it in the animation, and watch which program is in charge at each step.</p>
<div class="viz" data-viz="flow" data-k="launch"></div>
<p>Java only did what it always does. It opened the jar and started the class named in the manifest. The launcher then built a <b>class loader</b>, which is the part of Java that finds a class by its name, and taught it to look into the nested jars. After that it called your main method, and your program never notices the difference. This is also why the libraries are stored without compression. The loader can jump straight to a class inside a nested jar and does not have to unpack the whole library first.</p>
<h3>What it costs, and what to do about it</h3>
<p>Your own code is 8 KB of the 20 MB. If you copy the jar to 30 servers for each release, you move 600 MB, and almost all of it is libraries that did not change since yesterday. The file <code>BOOT-INF/layers.idx</code>, whose name you see in the manifest, is the preparation for a better way. It divides the content into layers, libraries in one and your classes in another, so that container images can send only the layer that changed. Chapter 14 uses it.</p>
<p>A second cost is that a fix in one library means a new jar for every service that contains it. There is no shared copy on the machine to replace. In practice this is accepted gladly, because replacing a shared copy under running programs was the very thing that caused surprises.</p>
<div class="scenario"><b>A real event</b><p>On 31 March 2022 the Spring team <a href="https://spring.io/blog/2022/03/31/spring-framework-rce-early-announcement">announced CVE-2022-22965</a>, later called Spring4Shell. An attacker could misuse the way Spring fills Java objects from request parameters. The known attack worked when the application was packed as a WAR and ran in a separate server on Java 9 or newer. Applications started as an executable jar, the default of Boot, were not open to that attack, though the team warned that other ways might exist. The fixes came out the same day in Spring Framework 5.3.18 and 5.2.20, and in Spring Boot 2.6.6 and 2.5.12. The lesson is not that jars are safe. The lesson is to be able to release a new version within a day.</p></div>
<p>Do not expect the executable jar to be faster or to be compiled to machine code. It is the same bytecode, run by the same Java. Only the packing changed. A program that needs no Java on the machine is something else, a native image, and chapter 14 shows it.</p>
''', kw=['executable jar', 'fat jar', 'uber jar', 'NoClassDefFoundError', 'no main manifest attribute', 'BOOT-INF', 'BOOT-INF/lib', 'JarLauncher', 'Start-Class', 'MANIFEST.MF', 'class loader', 'nested jars', 'layers.idx', 'WAR', 'Spring4Shell', 'CVE-2022-22965', 'spring-boot-maven-plugin']),
    part('config', '🎛️', 'Settings that change without a new build', '''
<p>A restaurant prints its menu once for the whole season. This morning, though, the fish did not arrive. Nobody prints the menu again. Somebody writes a line on the board at the entrance, no fish today, and everybody understands that the board counts more than the printed card. If the owner then stands at the door and tells you in person that there is fish after all, you believe the owner. The more recent and the closer to you a message is, the more it counts.</p>
<p>A Boot application reads its settings in the same way. The printed card is the file <code>application.yaml</code>, packed inside the jar when it was built. The board is an <b>environment variable</b>, a named value that the operating system hands to a program when it starts. The owner at the door is an argument on the command line. If the same setting appears in several places, the one closest to the start command wins. One thing is different from the restaurant. Boot reads the settings when it starts. If you change the board while the program is running, nothing happens until the next start.</p>
<h3>Why settings must live outside the code</h3>
<p>Think of one service in three places. On your laptop it talks to a small test database. On the test machine it talks to another. In production it talks to the real one. If the address stood in the code, you would need three builds of the same program, and the one that reaches your customers would be a file that nobody ever tested. So we want one jar, built once and tested once, that is told on arrival where it is. That means that values which differ from place to place must come from outside the jar.</p>
<p>But a program should also run without a long list of arguments. That is why there are several sources, ordered by strength. The jar carries sensible defaults, and each place overrides only the few values that are different there.</p>
<h3>Which source wins</h3>
<p>Fill in the boxes below with your own values and leave some empty. Then press Play. The search begins at the strongest source and goes down. Watch that it stops at the first source that knows the setting and never looks further.</p>
<div class="viz" data-viz="jprops"></div>
<p>The weaker sources were not wrong, they were simply never asked. This is worth remembering when a value surprises you. The file you are staring at can be perfectly correct and still be ignored, because something stronger is set. Notice also what happens when every box is empty. If the code gives a default after a colon, the default is used. If it does not, the application refuses to start.</p>
<h3>One jar, three starts</h3>
<p>Now the real thing. The controller asks for two settings with <code>@Value</code>. The first, <code>app.greeting</code>, stands in the yaml file. The second, <code>app.tables</code>, stands nowhere, but the code gives it a default of 10. The jar is built once and then started three times: without any extra, with two arguments, and with an environment variable.</p>
[[config]]
<p>The first start used the value from the yaml file and the default of 10. In the second start both arguments won, and the text 24 was turned into the number 24, because the constructor asks for an <code>int</code>. If you passed a word there, the start would fail with a message about the conversion. The third start had only the environment variable. The greeting changed, and the tables went back to 10, because nobody set them this time. Nothing is remembered from the start before.</p>
<p>The name in the third start needs a word. Most systems do not allow dots in the names of environment variables, so Boot accepts another spelling. Replace dots with underscores, drop dashes and write capital letters. So <code>app.greeting</code> becomes <code>APP_GREETING</code>, and <code>server.port</code> becomes <code>SERVER_PORT</code>. This is called <b>relaxed binding</b>. Cloud platforms and containers pass settings like this, so you will use it every day.</p>
<h3>Two sources at once, and a file beside the jar</h3>
<p>One more run settles two questions. In the first start both the environment variable and the argument are given. In the second neither is given, but a folder named <code>config</code> with its own application.yaml stands beside the place where the program is started.</p>
[[relax]]
<p>The argument beat the environment variable, as the owner beats the board. The file in the config folder beat the file inside the jar, even though both have the same name. Look at what did not get lost. The outside file only mentions the greeting, and the application name from the inner file is still in force. Boot does not replace one file with the other. It asks setting by setting, and each one may come from a different place.</p>
<p>Here is the order for the sources you will use, taken from the <a href="https://docs.spring.io/spring-boot/reference/features/external-config.html">reference documentation</a>, which lists a few more.</p>
<div class="tw"><table class="jt"><tr><th>Source, strongest first</th><th>Example</th></tr>
<tr><td>Command line argument</td><td><code>--server.port=9090</code></td></tr>
<tr><td>Java system property</td><td><code>java -Dserver.port=9090 -jar app.jar</code></td></tr>
<tr><td>Environment variable</td><td><code>SERVER_PORT=9090</code></td></tr>
<tr><td>application.yaml outside the jar</td><td><code>./config/application.yaml</code></td></tr>
<tr><td>application.yaml inside the jar</td><td><code>src/main/resources/application.yaml</code></td></tr></table></div>
<p>To choose among them, ask how often the value changes and who changes it. A value that is the same everywhere belongs in the yaml file inside the jar. A value that belongs to one place, such as a database address, belongs in an environment variable there. An argument is best for a single run, for example to try another port.</p>
<h3>What goes wrong in practice</h3>
<p>The first danger is a setting that nobody gave. This is the same application with the greeting removed from the yaml file.</p>
[[miss]]
<p>The application does not start, and the last line names the missing setting. This is a kindness. A required setting should have no default in the code, so that a forgotten value stops the start and not the first customer. The opposite, a friendly default such as a test database address, is how services end up talking to the wrong database in production without a word.</p>
<p>The second danger is a spelling mistake. If you write <code>--app.greting=Namaste</code>, there is no error. Boot cannot know that you meant something else, because any name is allowed. When a setting has no effect, compare the spelling letter by letter before you suspect anything deeper.</p>
<p>The third is secrets. A jar is a zip file, and anyone who has it can read the yaml inside with one command. Never put a password or a key there, and do not commit it to version control. Hand it over from outside when the program starts, through an environment variable or, better, from a store made for secrets. Chapter 9 covers this, along with profiles and settings gathered in typed classes.</p>
<p>A common belief is that the yaml file is the configuration of the application. It is only the weakest layer of it. The configuration is what remains after every layer has been laid on top.</p>
''', kw=['application.yaml', 'application.properties', 'externalized configuration', '@Value', 'default value', 'command line arguments', 'environment variables', 'relaxed binding', 'SERVER_PORT', 'server.port', 'property order', 'config folder', 'Could not resolve placeholder', 'secrets']),
    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>Reading about a kitchen does not teach cooking. In this lab you build your own small service, change it from outside and look inside it. Plan about 40 minutes. The steps repeat every idea of the chapter once.</p>
<div class="lab"><p><b>Lab: your own menu service.</b></p>
<ol>
<li>Generate a project at start.spring.io with Spring Web, artifact <code>menu</code>, Java 25. Unzip it and open a terminal in the folder.</li>
<li>Run <code>./mvnw -q package</code> (Windows: <code>mvnw.cmd -q package</code>) and check that <code>target/menu-0.0.1-SNAPSHOT.jar</code> exists.</li>
<li>Copy the HelloController from this page into the package of your main class, fix its package line, and change the dishes to your favourite ones. Build again and start with <code>java -jar target/menu-0.0.1-SNAPSHOT.jar</code>.</li>
<li>In a second terminal run <code>curl -i localhost:8080/menu</code>. Check that the status line begins with <code>HTTP/1.1 200</code> and the body is a JSON list.</li>
<li>Start a second copy while the first one runs, and read the message about the port. Then stop both with Ctrl+C.</li>
<li>Start it again with <code>--server.port=9090 --debug</code>. Find DispatcherServletAutoConfiguration in the report and read its reasons aloud.</li>
<li>Add the JsonConfig class from the part on auto configuration, build again, and confirm in the report that Boot stepped back.</li>
<li>Run <code>jar tf target/menu-0.0.1-SNAPSHOT.jar | grep -c "BOOT-INF/lib/.*jar"</code> (PowerShell: <code>(jar tf target\\menu-0.0.1-SNAPSHOT.jar | Select-String "BOOT-INF/lib/.*jar").Count</code>) and compare your count with the 34 on this page.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. Every solution was built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Change the greeting so that the name comes from a query parameter, the part after the question mark, as in <code>/hello?name=Ravi</code>. When the parameter is missing, greet a guest.
<details class="sol"><summary>Solution</summary>[[sol-param]]<p><code>@RequestParam</code> reads the part after the question mark, while <code>@PathVariable</code> reads a piece of the path. The default value also makes the parameter optional. Without it, a request that leaves the name out would be refused with status 400. A path variable is the better choice for something that identifies a thing, such as dish 7. A query parameter suits options, such as a filter or a name that may be missing.</p></details></div>
<div><b class="lv">Medium</b>Add the actuator starter, build again and call <code>/actuator/health</code>. Then find out from the report which new entries matched, and explain why adding one line to the pom.xml changed a running program.
<details class="sol"><summary>Solution</summary>[[sol-act]]<p>The count of positive matches rose from 53 to 128, although not one line of Java changed. The starter brought new Boot modules onto the classpath. Each module brought its own list of auto configurations, and their conditions found what they needed. Only the health address is open to the web at first. The others can reveal details of your system, so they stay closed until you open them on purpose.</p></details></div>
<div><b class="lv">Hard</b>Start the unchanged hello app with <code>--spring.main.web-application-type=none --debug</code>. Before you run it, write down which entries of the report will change sides and what the program will do after it has started.
<details class="sol"><summary>Solution</summary>[[sol-none]]<p>Both web entries moved to the negative side, and the report shows why in detail. Their class condition still matched, because the jars are there. The condition that asks for a web application did not, and one failed condition is enough. The JsonMapper does not care about the web, so it stayed. The program printed its Started line and ended by itself. A Java program ends when no ordinary thread is left to do anything. In a web application the server keeps waiting for requests and so keeps the program alive, and here there was no server. This mode is right for a job that does its work and stops.</p></details></div>
<div><b class="lv">Hard</b>Add a controller whose constructor always throws an exception. Start the app normally and then with <code>--spring.main.lazy-initialization=true</code>. Compare what happens and decide which behaviour you want in production.
<details class="sol"><summary>Solution</summary>[[sol-lazy]]<p>Normally all shared beans are created at the start, so the broken controller stopped the program at once. With lazy initialization a bean is created when it is first needed. The program started, the menu worked, and only the person who asked for the bill got status 500. The faster start was paid for with a hidden fault. That is why lazy initialization is useful while you develop, and why it is switched off by default. In production a loud failure before the first customer is worth more than a second of start time.</p></details></div>
</div>
''', kw=['Spring Boot lab', 'hands on', 'assignments', 'solutions', 'exercise', 'menu service', 'practice', 'lazy initialization', 'web-application-type none', 'actuator health']),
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

QUIZ = spread([
    quiz('e', 'What does a Spring Boot starter give you?', ['A tested set of libraries for one job, in versions that fit together', 'A running database', 'A copy of the JDK', 'A finished web page'], 0, 'A packed box.', 'A starter is a list of libraries, and Maven fetches each one. It sounds like something that starts things, which makes the database tempting, but nothing is started by a starter. The JDK must be installed by you, and pages are your own work.'),
    quiz('e', 'Which command starts the app that Maven has built?', ['java -jar target/hello-1.0.0.jar', 'mvn package', 'java HelloController', 'curl localhost:8080'], 0, 'One file holds everything.', 'The executable jar has your classes, Tomcat and all libraries inside. mvn package only builds it. HelloController has no main method. curl talks to an app that is already running.'),
    quiz('e', 'What does an annotation such as @RestController do on its own?', ['Nothing. It is a label that Spring reads when the app starts', 'It starts a new thread', 'It creates the object at once', 'It sends an HTTP request'], 0, 'A label on a box.', 'A label needs a reader. SpringApplication.run searches your package, reads the labels and creates the objects. It feels as if the annotation did the work, because you never see that reader.'),
    quiz('e', 'Which port does a Boot web app use when you set nothing?', ['8080', '80', '443', '5432'], 0, 'Tomcat initialized with port ...', 'The setting server.port has the default 8080. Ports 80 and 443 are what a browser assumes for http and https, so they are tempting. 5432 is the usual port of a PostgreSQL database.'),
    quiz('m', 'The app defines its own JsonMapper bean. What does JacksonAutoConfiguration do about its own mapper?', ['It creates none, because @ConditionalOnMissingBean found yours', 'It creates a second one and uses both', 'It stops the app with an error', 'It overwrites yours'], 0, 'Your own oven is already there.', 'Your classes are read before the auto configurations, so the condition finds your bean and fails. A second mapper would exist only without that condition. There is no error, because stepping back is the normal case.'),
    quiz('m', 'An entry stands under Negative matches in the conditions report. What does that mean?', ['At least one of its conditions was not true, so Boot skipped it', 'The app has a bug that you must fix', 'The class is broken', 'The bean was created and then deleted'], 0, 'Most entries there are harmless.', 'Negative only means not needed or not possible here. In the hello app 39 entries are negative and the app works perfectly. The word negative makes it look like an error, but nothing went wrong.'),
    quiz('m', 'application.yaml says app.greeting is Hello, the environment has APP_GREETING=Hi, and the app starts with --app.greeting=Namaste. Which value does the code get?', ['Namaste', 'Hello', 'Hi', 'All three, joined'], 0, 'The owner at the door.', 'A command line argument is stronger than an environment variable, and that is stronger than the yaml in the jar. Hi would win if the argument were missing. Values are never joined, the search stops at the first source that has one.'),
    quiz('m', 'Which environment variable sets server.port?', ['SERVER_PORT', 'server-port', 'ServerPort', 'PORT_SERVER'], 0, 'Capital letters, and dots become underscores.', 'Relaxed binding turns SERVER_PORT into server.port. A dash is not the sign for a dot in this scheme, ServerPort has lost the border between the two words, and the order of the words must stay.'),
    quiz('m', 'The second copy of your app ends with "Port 8080 was already in use". What is the best first step?', ['Find the program that already listens on 8080 and stop it, or start this copy on another port', 'Reinstall the JDK', 'Delete the target folder', 'Add a second Tomcat starter'], 0, 'One counter, one clerk.', 'The system gives a port to one program at a time, and the usual holder is your own first copy. The JDK and the build are fine, because the app got as far as opening the port.'),
    quiz('h', 'What is Main-Class in the manifest of a Boot jar?', ['org.springframework.boot.loader.launch.JarLauncher', 'com.example.hello.HelloApplication', 'org.apache.catalina.startup.Tomcat', 'It is empty'], 0, 'Your class is on the next line, as Start-Class.', 'Java cannot read classes from a jar inside a jar, so a launcher must run first and prepare a class loader. Your class is the natural guess, and it is started, but one step later. An empty entry would give "no main manifest attribute".'),
    quiz('h', 'Why does the pom.xml have no version on spring-boot-starter-webmvc?', ['The parent brings a bill of materials that holds the version', 'Maven always takes the newest version', 'Starters have no versions', 'The version is hidden in the class name'], 0, 'One number chooses hundreds.', 'Maven looks the name up in the managed list of Boot 4.2.1. If Maven took the newest one, the same project could build differently tomorrow, and that is what the list prevents. The tree shows that the starter does have a version.'),
    quiz('h', 'Why is there no entry for DataSourceAutoConfiguration in the report of the hello app?', ['It lives in the spring-boot-jdbc module, and that jar is not on the classpath', 'Boot 4 dropped support for databases', 'It matched, and matches are not printed', 'It is a negative match and those are hidden'], 0, 'Think of the list in each jar.', 'A checklist can only name classes that some jar brings. In Boot 4 each technology has its own module, so without the module there is not even a negative entry. Both kinds of match are printed, so the last two cannot be the reason.'),
    quiz('h', 'A NoClassDefFoundError appears when you run hello-1.0.0.jar.original. Why?', ['The normal jar holds only your classes, and the Spring library is not there at run time', 'The code was never compiled', 'The JDK is too old', 'The port is in use'], 0, 'The box with only the sandwich.', 'The class was present when the code was compiled and missing when it ran. Code that is not compiled would give no class of yours at all. A JDK that is too old gives UnsupportedClassVersionError.'),
])

CALC = [
    calc('e', 'The hello jar is about 20 MB and holds 34 library jars. On average, how many MB is one library? Round to one decimal.', '0.6', 'Divide.', ['<span class="eq">20 ÷ 34 ≈ 0.59</span>', 'About 0.6 MB each. It is a rough average, because Tomcat is much bigger than most.']),
    calc('e', 'The six lists of auto configurations hold 12, 1, 1, 5, 5 and 6 class names. How many classes does Boot check in the hello app?', '30', 'Add them.', ['<span class="eq">12 + 1 + 1 + 5 + 5 + 6 = 30</span>', 'Many of them hold several objects with conditions of their own, so the report has more entries.']),
    calc('m', 'You run 4 copies of a service and restart them one at a time. Each needs 2.5 s to start and 10 s to warm up before it takes requests. How many seconds does the whole round take?', '50', 'One after another.', ['<span class="eq">2.5 + 10 = 12.5 s</span> for one copy', '<span class="eq">4 × 12.5 = 50 s</span>']),
    calc('m', 'A 20 MB jar is copied to 30 servers for every release. How many MB move?', '600', 'Multiply.', ['<span class="eq">20 × 30 = 600 MB</span>', 'Chapter 14 uses layers so that only the changed part moves.']),
    calc('m', 'The full debug report has 53 positive matches, and the page shows 4 of them. How many were left out?', '49', 'Subtract the 4 shown.', ['<span class="eq">53 − 4 = 49</span>']),
    calc('h', 'An app has 40 libraries. How many different pairs of libraries must work together?', '780', 'Each of the 40 meets 39 others, and each pair is counted twice.', ['<span class="eq">40 × 39 ÷ 2 = 780</span>', 'This is why one tested list of versions is worth so much.']),
    calc('h', 'Requests take 200 ms on average and 120 arrive per second. About how many are being worked on when Ctrl+C arrives, and so must be finished by the graceful shutdown?', '24', 'In flight = rate × time.', ['200 ms = 0.2 s', '<span class="eq">120 × 0.2 = 24</span>', 'At 200 ms each they are done long before the limit of 30 s.']),
    calc('h', 'The actuator starter raised the positive matches from 53 to 128. By how many percent did they grow? Round to a whole number.', '142', 'New ones divided by old ones.', ['<span class="eq">128 − 53 = 75</span>', '<span class="eq">75 ÷ 53 ≈ 1.415</span>', 'About 142 percent.']),
]

T = {
    'slug': 'java-spring-start', 'title': 'Your first Spring Boot 4.2 app', 'short': 'First Spring Boot app', 'emoji': '🍃', 'module': MODULE, 'minutes': 75, 'added': '2026-12-25', 'spring': True,
    'lead': 'Spring Boot is a fitted kitchen for Java services: you bring your classes, it brings a web server, JSON, logging and settings. This chapter builds a real Spring Boot 4.2.1 app with Maven, starts it, calls it with curl, opens its starters and its executable jar, and reads the conditions report that explains every choice Boot made.',
    'desc': 'Spring Boot 4.2.1 from zero: install JDK 25 and Maven on Windows, macOS and Linux, start.spring.io, a real app built with mvn package and started with java -jar, curl requests, starters and the dependency tree, dependency management and version properties, auto configuration with @ConditionalOnClass and @ConditionalOnMissingBean, the conditions evaluation report, the executable jar with JarLauncher, and settings from application.yaml, the command line and environment variables.',
    'summary': 'What Spring Boot adds to Java, installing the tools, a real Boot 4.2.1 app built with Maven and called with curl, starters and dependency management, auto configuration and the conditions report, Boot backing off for your own bean, the executable jar, and settings from yaml, arguments and environment variables, with a lab and assignments.',
    'keywords': ['Spring Boot', 'Spring Boot 4', 'Spring Boot 4.2', 'first Spring Boot app', 'starter', 'auto configuration', 'conditions report', 'executable jar', 'java -jar', 'application.yaml', 'start.spring.io', 'Maven', 'curl', 'Tomcat', 'Jackson 3'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
