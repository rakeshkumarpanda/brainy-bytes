# Chapter 41: calling other services. RestClient and status codes, HTTP interfaces with groups, timeouts, @Retryable and
# idempotency keys, @ConcurrencyLimit, a circuit breaker with Spring Cloud 2026.0.1 (based on Boot 4.2.1), and tests for clients.
# Checked in December 2026: the Framework 7.1 page on resilience, the attributes in spring-context 7.1.1, the Boot 4.2.1 page on
# REST clients, the Spring Cloud release notes and the sources named in the text. The supplier on this page is a controller in the same program
# or a small JDK server, and the text says so. Every program runs while the page is built.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

S = 'src/main/java/com/example/shop/'
U = 'src/test/java/com/example/shop/'
Y = 'src/main/resources/application.yaml'
DEPS = ['spring-boot-starter-webmvc', 'spring-boot-starter-restclient']
POM = pom('shop', DEPS)
MAIN = app_main('com.example.shop', 'ShopApplication')
MAINR = app_main('com.example.shop', 'ShopApplication', '\nimport org.springframework.resilience.annotation.EnableResilientMethods;', '\n@EnableResilientMethods')
YAML = '''shop:
  supplier-url: http://localhost:${server.port}/supplier
'''
STOCK = '''package com.example.shop;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class Supplier {

    record Stock(String dish, int left, String shelf) {}

    @GetMapping("/supplier/stock/{dish}")
    Stock stock(@PathVariable String dish) {
        System.out.println("supplier: asked for [" + dish + "]");
        return switch (dish) {
            case "Idli" -> new Stock("Idli", 12, "B4");
            case "Vada" -> throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
            default -> throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        };
    }
}
'''
RAW = '''package com.example.shop;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
public class SupplierClient {

    public record Stock(String dish, int left) {}

    private final RestClient http;

    public SupplierClient(RestClient.Builder builder, @Value("${shop.supplier-url}") String url) {
        this.http = builder.baseUrl(url).build();
    }

    public Stock stock(String dish) {
        return http.get()
                .uri("/stock/{dish}", dish)
                .retrieve()
                .body(Stock.class);
    }
}
'''
SHOPC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final SupplierClient supplier;

    public ShopController(SupplierClient supplier) {
        this.supplier = supplier;
    }

    @GetMapping("/dishes/{dish}")
    public SupplierClient.Stock dish(@PathVariable String dish) {
        return supplier.stock(dish);
    }
}
'''
MAPPED = RAW.replace('''import org.springframework.beans''', '''import java.util.Optional;
import org.springframework.beans''', 1).replace('import org.springframework.web.client.RestClient;', 'import org.springframework.web.client.*;').replace('''    public Stock stock(String dish) {
        return http.get()
                .uri("/stock/{dish}", dish)
                .retrieve()
                .body(Stock.class);
    }
''', '''    public Optional<Stock> stock(String dish) {
        try {
            return Optional.ofNullable(http.get().uri("/stock/{dish}", dish).retrieve().body(Stock.class));
        } catch (HttpClientErrorException.NotFound e) {
            return Optional.empty();
        } catch (HttpServerErrorException | ResourceAccessException e) {
            throw new SupplierAway(e);
        }
    }

    public static class SupplierAway extends RuntimeException {
        SupplierAway(Throwable cause) {
            super("The supplier gave no usable answer", cause);
        }
    }
''')
MAPPEDC = '''package com.example.shop;

import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final SupplierClient supplier;

    public ShopController(SupplierClient supplier) {
        this.supplier = supplier;
    }

    @GetMapping("/dishes/{dish}")
    public ResponseEntity<SupplierClient.Stock> dish(@PathVariable String dish) {
        return ResponseEntity.of(supplier.stock(dish));
    }

    @ExceptionHandler
    ProblemDetail away(SupplierClient.SupplierAway e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.BAD_GATEWAY, "We cannot ask our supplier right now.");
    }
}
'''
ADDR = '''package com.example.shop;

import org.springframework.boot.http.client.InetAddressFilter;
import org.springframework.context.annotation.*;

@Configuration
public class OnlyOutside {

    @Bean
    InetAddressFilter onlyPublicAddresses() {
        return InetAddressFilter.externalAddresses();
    }
}
'''
FETCH = '''package com.example.shop;

import org.springframework.boot.http.client.FilteredHostException;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

@RestController
public class PictureController {

    private final RestClient http;

    public PictureController(RestClient.Builder builder) {
        this.http = builder.build();
    }

    @GetMapping("/preview")
    public String preview(@RequestParam String url) {
        try {
            return "fetched " + http.get().uri(url).retrieve().body(String.class).length() + " characters";
        } catch (FilteredHostException e) {
            return "refused: " + e.getMessage();
        }
    }
}
'''
IFACE = '''package com.example.shop;

import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.service.annotation.*;

@HttpExchange("/stock")
public interface SupplierApi {

    record Stock(String dish, int left) {}

    @GetExchange("/{dish}")
    Stock stock(@PathVariable String dish);
}
'''
IMAIN = app_main('com.example.shop', 'ShopApplication', '\nimport org.springframework.web.service.registry.ImportHttpServices;', '\n@ImportHttpServices(group = "supplier", types = SupplierApi.class)')
IYAML = '''spring:
  http:
    serviceclient:
      supplier:
        base-url: http://localhost:${server.port}/supplier
        connect-timeout: 1s
        read-timeout: 2s
'''
ICTRL = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final SupplierApi supplier;

    public ShopController(SupplierApi supplier) {
        this.supplier = supplier;
        System.out.println("the supplier is a " + supplier.getClass().getName());
    }

    @GetMapping("/dishes/{dish}")
    public SupplierApi.Stock dish(@PathVariable String dish) {
        return supplier.stock(dish);
    }
}
'''
SLOWS = '''package com.example.shop;

import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.util.concurrent.Executors;
import org.springframework.stereotype.Component;

@Component
public class SlowSupplier {

    private final HttpServer server;

    public SlowSupplier() throws IOException {
        server = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        server.createContext("/stock", exchange -> {
            try { Thread.sleep(3000); } catch (InterruptedException e) { return; }
            byte[] body = "12 left".getBytes();
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();
    }

    public String url() {
        return "http://localhost:" + server.getAddress().getPort();
    }
}
'''
SLOWC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.*;

@RestController
public class ShopController {

    private final RestClient http;

    public ShopController(RestClient.Builder builder, SlowSupplier supplier) {
        this.http = builder.baseUrl(supplier.url()).build();
    }

    @GetMapping("/stock")
    public String stock() {
        long begin = System.nanoTime();
        try {
            return http.get().uri("/stock").retrieve().body(String.class) + ms(begin);
        } catch (ResourceAccessException e) {
            return "no answer, " + e.getMostSpecificCause().getClass().getSimpleName() + ms(begin);
        }
    }

    @GetMapping("/menu")
    public String menu() {
        return "Idli, Masala dosa";
    }

    static String ms(long begin) {
        return " after " + (System.nanoTime() - begin) / 1_000_000 + " ms";
    }
}
'''
SHAKY = '''package com.example.shop;

import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class Supplier {

    private final AtomicInteger calls = new AtomicInteger();

    @GetMapping("/supplier/stock/{dish}")
    String stock(@PathVariable String dish) {
        int n = calls.incrementAndGet();
        if (dish.equals("Pizza")) {
            System.out.println("supplier: call " + n + ", unknown dish");
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
        if (dish.equals("Vada") || n % 3 != 0) {
            System.out.println("supplier: call " + n + ", busy");
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        }
        System.out.println("supplier: call " + n + ", answered");
        return "12 left";
    }
}
'''
RETRY = '''package com.example.shop;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.resilience.annotation.Retryable;
import org.springframework.stereotype.Component;
import org.springframework.web.client.*;

@Component
public class SupplierClient {

    private final RestClient http;

    public SupplierClient(RestClient.Builder builder, @Value("${shop.supplier-url}") String url) {
        this.http = builder.baseUrl(url).build();
    }

    @Retryable(includes = {HttpServerErrorException.class, ResourceAccessException.class},
            maxRetries = 3, delay = 100, multiplier = 2, jitter = 30, maxDelay = 1000)
    public String stock(String dish) {
        return http.get().uri("/stock/{dish}", dish).retrieve().body(String.class);
    }
}
'''
RETRYC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClientException;

@RestController
public class ShopController {

    private final SupplierClient supplier;

    public ShopController(SupplierClient supplier) {
        this.supplier = supplier;
    }

    @GetMapping("/dishes/{dish}")
    public String dish(@PathVariable String dish) {
        long begin = System.nanoTime();
        String answer;
        try {
            answer = supplier.stock(dish);
        } catch (RestClientException e) {
            answer = e.getClass().getSimpleName();
        }
        return answer + ", " + (System.nanoTime() - begin) / 1_000_000 + " ms";
    }
}
'''
BANK = '''package com.example.shop;

import java.util.*;
import java.util.concurrent.*;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/bank")
public class Bank {

    private final List<String> booked = new CopyOnWriteArrayList<>();
    private final Map<String, String> done = new ConcurrentHashMap<>();

    @PostMapping("/payments")
    String pay(@RequestParam int amount, @RequestHeader(name = "Idempotency-Key", required = false) String key) throws InterruptedException {
        if (key != null && done.containsKey(key)) {
            return done.get(key);
        }
        booked.add(amount + " rupees");
        String receipt = "receipt " + booked.size();
        if (key != null) {
            done.put(key, receipt);
        }
        if (booked.size() == 1) {
            Thread.sleep(1500);             // the first answer comes too late
        }
        return receipt;
    }

    @GetMapping("/payments")
    List<String> all() {
        return booked;
    }
}
'''
PAY = '''package com.example.shop;

import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.resilience.annotation.Retryable;
import org.springframework.stereotype.Component;
import org.springframework.web.client.*;

@Component
public class BankClient {

    private final RestClient http;

    public BankClient(RestClient.Builder builder, @Value("${shop.bank-url}") String url) {
        this.http = builder.baseUrl(url).build();
    }

    @Retryable(includes = ResourceAccessException.class, delay = 100)
    public String pay(int amount, UUID key) {
        return http.post().uri("/payments?amount={amount}", amount)
                .headers(h -> { if (key != null) h.set("Idempotency-Key", key.toString()); })
                .retrieve().body(String.class);
    }
}
'''
PAYC = '''package com.example.shop;

import java.util.UUID;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final BankClient bank;

    public ShopController(BankClient bank) {
        this.bank = bank;
    }

    @PostMapping("/checkout")
    public String checkout(@RequestParam boolean withKey) {
        return bank.pay(300, withKey ? UUID.randomUUID() : null);
    }
}
'''
PAYY = '''shop:
  bank-url: http://localhost:${server.port}/bank
spring:
  http:
    clients:
      connect-timeout: 1s
      read-timeout: 500ms
'''
LIMIT = '''package com.example.shop;

import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.resilience.annotation.ConcurrencyLimit;
import org.springframework.resilience.annotation.ConcurrencyLimit.ThrottlePolicy;
import org.springframework.stereotype.Component;

@Component
public class OldPrinter {

    private final AtomicInteger inside = new AtomicInteger();

    @ConcurrencyLimit(3)
    public int printAndWait() throws InterruptedException {
        return print();
    }

    @ConcurrencyLimit(limit = 3, policy = ThrottlePolicy.REJECT)
    public int printOrRefuse() throws InterruptedException {
        return print();
    }

    private int print() throws InterruptedException {
        int now = inside.incrementAndGet();
        try {
            Thread.sleep(200);
            return now;
        } finally {
            inside.decrementAndGet();
        }
    }
}
'''
CROWD = '''package com.example.shop;

import java.util.concurrent.*;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Crowd implements CommandLineRunner {

    private final OldPrinter printer;

    public Crowd(OldPrinter printer) {
        this.printer = printer;
    }

    @Override
    public void run(String... args) throws Exception {
        send("wait  ", printer::printAndWait);
        send("refuse", printer::printOrRefuse);
    }

    void send(String name, Callable<Integer> job) throws Exception {
        long begin = System.nanoTime();
        int most = 0, refused = 0;
        String why = "";
        try (var pool = Executors.newVirtualThreadPerTaskExecutor()) {
            var jobs = java.util.stream.IntStream.range(0, 12).mapToObj(i -> pool.submit(job)).toList();
            for (var j : jobs) {
                try { most = Math.max(most, j.get()); } catch (ExecutionException e) { refused++; why = e.getCause().getClass().getSimpleName(); }
            }
        }
        System.out.printf("%s  12 at once, most inside %d, refused %d %s, all done after %d ms%n", name, most, refused, why, (System.nanoTime() - begin) / 1_000_000);
    }
}
'''
CLOUD = '''
  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>org.springframework.cloud</groupId>
        <artifactId>spring-cloud-dependencies</artifactId>
        <version>2026.0.1</version>
        <type>pom</type>
        <scope>import</scope>
      </dependency>
    </dependencies>
  </dependencyManagement>
  <build>'''
CPOM = pom('shop', DEPS + ['org.springframework.cloud:spring-cloud-starter-circuitbreaker-resilience4j']).replace('\n  <build>', CLOUD)
SWITCH = '''package com.example.shop;

import java.util.concurrent.atomic.*;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
public class Supplier {

    private final AtomicBoolean broken = new AtomicBoolean();
    private final AtomicInteger calls = new AtomicInteger();

    @GetMapping("/supplier/stock")
    String stock() {
        calls.incrementAndGet();
        if (broken.get()) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        return "12 left";
    }

    @PostMapping("/supplier/broken/{on}")
    void broken(@PathVariable boolean on) { broken.set(on); }

    @GetMapping("/supplier/calls")
    int calls() { return calls.get(); }
}
'''
BREAK = '''package com.example.shop;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.cloud.client.circuitbreaker.*;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
public class SupplierClient {

    private final RestClient http;
    private final CircuitBreaker breaker;
    private volatile String lastAnswer = "unknown";

    public SupplierClient(RestClient.Builder builder, CircuitBreakerFactory<?, ?> breakers, @Value("${shop.supplier-url}") String url) {
        this.http = builder.baseUrl(url).build();
        this.breaker = breakers.create("supplier");
    }

    public String stock() {
        return breaker.run(this::ask, error -> "about " + lastAnswer + " (" + error.getClass().getSimpleName() + ")");
    }

    private String ask() {
        lastAnswer = http.get().uri("/stock").retrieve().body(String.class);
        return lastAnswer;
    }
}
'''
BREAKC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final SupplierClient supplier;

    public ShopController(SupplierClient supplier) {
        this.supplier = supplier;
    }

    @GetMapping("/stock")
    public String stock() {
        return supplier.stock();
    }
}
'''
BREAKY = YAML + '''resilience4j:
  circuitbreaker:
    instances:
      supplier:
        sliding-window-size: 4
        minimum-number-of-calls: 4
        failure-rate-threshold: 50
        wait-duration-in-open-state: 2s
        permitted-number-of-calls-in-half-open-state: 1
'''
CTEST = '''package com.example.shop;

import static org.assertj.core.api.Assertions.*;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.*;
import static org.springframework.test.web.client.response.MockRestResponseCreators.*;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.restclient.test.autoconfigure.RestClientTest;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;

@RestClientTest(components = SupplierClient.class, properties = "shop.supplier-url=http://supplier.test")
class SupplierClientTest {

    @Autowired SupplierClient client;
    @Autowired MockRestServiceServer supplier;

    @Test
    void reads_the_answer_and_ignores_keys_we_do_not_need() {
        supplier.expect(requestTo("http://supplier.test/stock/Masala%20dosa"))
                .andRespond(withSuccess("""
                        {"dish": "Masala dosa", "left": 5, "shelf": "A1"}""", MediaType.APPLICATION_JSON));
        assertThat(client.stock("Masala dosa")).contains(new SupplierClient.Stock("Masala dosa", 5));
    }

    @Test
    void not_found_is_an_answer() {
        supplier.expect(anything()).andRespond(withResourceNotFound());
        assertThat(client.stock("Pizza")).isEmpty();
    }

    @Test
    void a_server_error_is_our_own_exception() {
        supplier.expect(anything()).andRespond(withServerError());
        assertThatThrownBy(() -> client.stock("Idli")).isInstanceOf(SupplierClient.SupplierAway.class);
    }
}
'''
LATE = '''package com.example.shop;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.junit.jupiter.api.Assertions.assertTimeout;

import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import java.time.Duration;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.*;

@SpringBootTest(properties = "spring.http.clients.read-timeout=300ms")
class SlowSupplierTest {

    static HttpServer supplier;

    @DynamicPropertySource
    static void startSupplier(DynamicPropertyRegistry settings) throws Exception {
        supplier = HttpServer.create(new InetSocketAddress("localhost", 0), 0);
        supplier.createContext("/stock", exchange -> {
            try { Thread.sleep(2000); } catch (InterruptedException e) { }
            exchange.close();
        });
        supplier.start();
        settings.add("shop.supplier-url", () -> "http://localhost:" + supplier.getAddress().getPort());
    }

    @AfterAll
    static void stopSupplier() {
        supplier.stop(0);
    }

    @Autowired SupplierClient client;

    @Test
    void a_silent_supplier_costs_us_less_than_a_second() {
        assertTimeout(Duration.ofSeconds(1), () ->
                assertThatThrownBy(() -> client.stock("Idli")).isInstanceOf(SupplierClient.SupplierAway.class));
    }
}
'''
HEADER = '''package com.example.shop;

import org.springframework.boot.restclient.RestClientCustomizer;
import org.springframework.context.annotation.*;

@Configuration
public class ClientConfig {

    @Bean
    RestClientCustomizer whoWeAre() {
        return builder -> builder.defaultHeader("X-Shop", "asha-kitchen");
    }
}
'''
FASTMAP = '''package com.example.shop;

import java.util.concurrent.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

@RestController
public class ShopController {

    private final RestClient http;

    public ShopController(RestClient.Builder builder, @org.springframework.beans.factory.annotation.Value("${shop.supplier-url}") String url) {
        this.http = builder.baseUrl(url).build();
    }

    String ask(String what) {
        return http.get().uri("/{what}", what).retrieve().body(String.class);
    }

    @GetMapping("/page")
    public String page(@RequestParam boolean together) throws Exception {
        long begin = System.nanoTime();
        String text;
        if (together) {
            try (var tasks = Executors.newVirtualThreadPerTaskExecutor()) {
                var stock = tasks.submit(() -> ask("stock"));
                var price = tasks.submit(() -> ask("price"));
                var picture = tasks.submit(() -> ask("picture"));
                text = stock.get() + ", " + price.get() + ", " + picture.get();
            }
        } else {
            text = ask("stock") + ", " + ask("price") + ", " + ask("picture");
        }
        return text + " in " + (System.nanoTime() - begin) / 1_000_000 + " ms";
    }

    @GetMapping("/supplier/{what}")
    String supplier(@PathVariable String what) throws InterruptedException {
        Thread.sleep(200);
        return what + " ok";
    }
}
'''
BASE = {'pom.xml': POM, S + 'ShopApplication.java': MAIN, S + 'Supplier.java': STOCK, Y: YAML}
R = r'^\[(?:INFO|ERROR)\] Tests run:.* -- in '
TESTPOM = pom('shop', DEPS + ['org.springframework.boot:spring-boot-starter-webmvc-test::test', 'org.springframework.boot:spring-boot-starter-restclient-test::test'])
MAPF = {**BASE, S + 'SupplierClient.java': MAPPED, S + 'ShopController.java': MAPPEDC}
RETF = {**BASE, S + 'ShopApplication.java': MAINR, S + 'Supplier.java': SHAKY, S + 'SupplierClient.java': RETRY, S + 'ShopController.java': RETRYC}
SLOWF = {'pom.xml': POM, S + 'ShopApplication.java': MAIN, S + 'SlowSupplier.java': SLOWS, S + 'ShopController.java': SLOWC, Y: 'spring:\n  application:\n    name: shop\n'}
JAM = "for i in 1 2 3 4; do curl -s -o /dev/null localhost:8080/stock & done; sleep 0.3; curl -s -w '  menu after %{time_total} s\\n' localhost:8080/menu; wait"
CODES = {
    'raw': boot({**BASE, S + 'SupplierClient.java': RAW, S + 'ShopController.java': SHOPC}, [mvn(), start(keep='Started'), curl('-i localhost:8080/dishes/Idli'), curl('-i localhost:8080/dishes/Pizza', keep=r'^HTTP|^\{'), log(keep='^org.*Exception|^supplier'), stop(keep='^$')],
        'The first call, and the first misunderstanding', keep=[S + 'SupplierClient.java', S + 'Supplier.java', Y],
        notes={S + 'SupplierClient.java': [('record Stock', 'Only the fields that we need. The supplier also sends a shelf.'), ('RestClient.Builder builder', 'The builder of Boot knows your JSON settings, timeouts, metrics and tracing.'),
                                          ('baseUrl(url)', 'The address comes from the settings, so a test can use another one.'), ('.uri("/stock/{dish}", dish)', 'The value is filled in and encoded. Never add it to the text with a plus sign.'),
                                          ('.retrieve()', 'Prepare the exchange. Statuses from 400 upwards will become exceptions.'), ('.body(Stock.class)', 'Now the request goes out, and the JSON becomes a record.')],
               S + 'Supplier.java': [('/supplier/stock/{dish}', 'The supplier lives in the same program here, under another address. The request still goes over HTTP.')]}),
    'mapped': boot(MAPF, [mvn(), start(keep='Started'), curl('-i localhost:8080/dishes/Pizza', keep='^HTTP'), curl('-i localhost:8080/dishes/Vada', keep=r'^HTTP|^\{'),
        curl("-s -o /dev/null -w '%{http_code}\\n' 'localhost:8080/dishes/Idli%3Fadmin=true'"), log(keep='^supplier'), stop(keep='^$')], 'Answers in our own words', keep=[S + 'SupplierClient.java', S + 'ShopController.java'],
        notes={S + 'SupplierClient.java': [('HttpClientErrorException.NotFound', 'The supplier does not know the dish. That is an answer and no failure.'), ('ResourceAccessException', 'No answer at all: connection refused, timeout, broken line.'), ('class SupplierAway', 'Our word for it. Nobody outside this class needs to know HTTP.')],
               S + 'ShopController.java': [('ResponseEntity.of', 'An empty Optional becomes 404.'), ('BAD_GATEWAY', '502 says that we are fine and somebody behind us is not.')]}),
    'filter': boot({'pom.xml': POM, S + 'ShopApplication.java': MAIN, S + 'PictureController.java': FETCH, S + 'OnlyOutside.java': ADDR, Y: 'spring:\n  application:\n    name: shop\n'},
        [mvn(), start(keep='Started'), curl("-s 'localhost:8080/preview?url=http://localhost:8080/actuator/env'"), curl("-s 'localhost:8080/preview?url=http://169.254.169.254/latest/'"), stop(keep='^$')], 'Addresses that the client may not visit', keep=[S + 'OnlyOutside.java']),
    'iface': boot({**BASE, S + 'ShopApplication.java': IMAIN, S + 'SupplierApi.java': IFACE, S + 'ShopController.java': ICTRL, Y: IYAML}, [mvn(), start(keep='Started|supplier is'), curl('-i localhost:8080/dishes/Idli', keep=r'^HTTP|^\{'), curl('-i localhost:8080/dishes/Pizza', keep=r'^HTTP'), stop(keep='^$')],
        'A client without a body', keep=[S + 'SupplierApi.java', S + 'ShopApplication.java', Y],
        notes={S + 'SupplierApi.java': [('@HttpExchange("/stock")', 'The common beginning of all addresses.'), ('@GetExchange("/{dish}")', 'The counterpart of @GetMapping, seen from the other side.'), ('Stock stock(', 'No body. Spring writes the class.')],
               S + 'ShopApplication.java': [('@ImportHttpServices', 'Make a bean for this interface and put it into the group supplier.')],
               Y: [('supplier:', 'The name of the group.'), ('base-url:', 'Address and timeouts for all interfaces of the group.')]}),
    'slow': boot(SLOWF, [mvn(), start(keep='Started'), curl('-s localhost:8080/stock'), stop(keep='^$'), start('--spring.http.clients.connect-timeout=1s --spring.http.clients.read-timeout=500ms', keep='Started'), curl('-s localhost:8080/stock'), stop(keep='^$')],
        'A supplier who needs three seconds', keep=[S + 'SlowSupplier.java', S + 'ShopController.java'],
        notes={S + 'SlowSupplier.java': [('new InetSocketAddress("localhost", 0)', 'A small server from the JDK on a free port, with threads of its own.'), ('Thread.sleep(3000)', 'Every answer takes three seconds.')],
               S + 'ShopController.java': [('ResourceAccessException', 'This is what a timeout looks like for the caller.'), ('/menu', 'Needs no supplier at all.')]}),
    'jam': boot(SLOWF, [mvn(), start('--server.tomcat.threads.max=4', keep='Started'), shell(JAM), stop(keep='^$'), start('--server.tomcat.threads.max=4 --spring.http.clients.read-timeout=500ms', keep='Started'), shell(JAM), stop(keep='^$')],
        'Four guests ask for the stock, the fifth only wants the menu', keep=[]),
    'retry': boot(RETF, [mvn(), start(keep='Started'), curl('-s localhost:8080/dishes/Idli'), log(keep='^supplier'), curl('-s localhost:8080/dishes/Pizza'), log(keep='^supplier'), curl('-s localhost:8080/dishes/Vada'), log(keep='^supplier'), stop(keep='^$')],
        'Try again, but not always', keep=[S + 'SupplierClient.java', S + 'Supplier.java', S + 'ShopApplication.java'],
        notes={S + 'SupplierClient.java': [('includes =', 'Only for these. A 404 is not in the list.'), ('maxRetries = 3', 'Three more after the first, so four calls at most. The pauses begin at 100 ms and double.')],
               S + 'ShopApplication.java': [('@EnableResilientMethods', 'Without this line the annotation is only decoration.')]}),
    'twice': boot({'pom.xml': POM, S + 'ShopApplication.java': MAINR, S + 'Bank.java': BANK, S + 'BankClient.java': PAY, S + 'ShopController.java': PAYC, Y: PAYY},
        [mvn(), start(keep='Started'), curl("-s -X POST 'localhost:8080/checkout?withKey=false'"), curl('-s localhost:8080/bank/payments'), stop(keep='^$'), start(keep='Started'), curl("-s -X POST 'localhost:8080/checkout?withKey=true'"), curl('-s localhost:8080/bank/payments'), stop(keep='^$')],
        'One order, two payments', keep=[S + 'BankClient.java', S + 'Bank.java'],
        notes={S + 'BankClient.java': [('ResourceAccessException.class', 'Repeat when no answer came.'), ('UUID key', 'Made once for the order, outside of this method. All attempts carry the same one.')],
               S + 'Bank.java': [('done.containsKey(key)', 'This payment is known. Give the old receipt again and book nothing.'), ('Thread.sleep(1500)', 'The money is booked, but the answer is late. The client gives up after 500 ms.')]}),
    'limit': boot({'pom.xml': pom('shop', ['spring-boot-starter']), S + 'ShopApplication.java': MAINR, S + 'OldPrinter.java': LIMIT, S + 'Crowd.java': CROWD}, [mvn(), start(wait_exit=True, keep='12 at once')], 'Twelve at once at a printer for three', keep=[S + 'OldPrinter.java', S + 'Crowd.java'],
        notes={S + 'OldPrinter.java': [('@ConcurrencyLimit(3)', 'At most three threads inside. The others wait in front of the door.'), ('ThrottlePolicy.REJECT', 'At most three, and everybody else is sent away at once.'), ('Thread.sleep(200)', 'One print takes 200 ms.')]}),
    'breaker': boot({'pom.xml': CPOM, S + 'ShopApplication.java': MAIN, S + 'Supplier.java': SWITCH, S + 'SupplierClient.java': BREAK, S + 'ShopController.java': BREAKC, Y: BREAKY},
        [mvn(), start(keep='Started'), curl('-s localhost:8080/stock'), curl('-s -X POST localhost:8080/supplier/broken/true'), shell("for i in 1 2 3 4 5 6; do curl -s localhost:8080/stock; echo; done"), curl('-s localhost:8080/supplier/calls'),
         curl('-s -X POST localhost:8080/supplier/broken/false'), curl('-s localhost:8080/stock'), shell('sleep 2.2'), curl('-s localhost:8080/stock'), curl('-s localhost:8080/stock'), curl('-s localhost:8080/supplier/calls'), stop(keep='^$')],
        'The fuse opens and closes again', keep=[S + 'SupplierClient.java', Y],
        notes={S + 'SupplierClient.java': [('breakers.create("supplier")', 'One fuse for each partner. The name connects it with the settings.'), ('breaker.run(', 'The first part is the call, the second is what happens if it fails or is not allowed.'), ('lastAnswer = http', 'Remember the last good answer.')],
               Y: [('sliding-window-size: 4', 'Look at the last four calls.'), ('failure-rate-threshold: 50', 'If half of them failed, open.'), ('wait-duration-in-open-state: 2s', 'After two seconds let one call through to see.')]}),
    'ctest': boot({**MAPF, 'pom.xml': TESTPOM, U + 'SupplierClientTest.java': CTEST}, [mvn('test', keep=R)], 'The client alone, with a supplier on paper', keep=[U + 'SupplierClientTest.java'],
        notes={U + 'SupplierClientTest.java': [('@RestClientTest', 'A slice with the client and JSON. No web server and no controller.'), ('MockRestServiceServer supplier', 'Catches the requests of the builder before they reach the network.'), ('Masala%20dosa', 'The blank has to be encoded. This is checked here too.'), ('"shelf": "A1"', 'A key that our record does not have.')]}),
    'late': boot({**MAPF, 'pom.xml': TESTPOM, U + 'SlowSupplierTest.java': LATE}, [mvn('test', keep=R)], 'A real server that keeps silent', keep=[U + 'SlowSupplierTest.java'],
        notes={U + 'SlowSupplierTest.java': [('read-timeout=300ms', 'Short, so that the test is short.'), ('@DynamicPropertySource', 'Runs before Spring starts and can set a value that is known only now, the port.'), ('Thread.sleep(2000)', 'The supplier says nothing for two seconds.'), ('assertTimeout', 'If the setting were ignored, this would take two seconds and fail.')]}),
    'limiter': boot({'pom.xml': CPOM, S + 'ShopApplication.java': MAIN, S + 'Supplier.java': SWITCH.replace('        return "12 left";', '        try { Thread.sleep(1500); } catch (InterruptedException e) { }\n        return "12 left";'), S + 'SupplierClient.java': BREAK.replace('        lastAnswer = http.get()', '        System.out.println("asking on the thread " + Thread.currentThread().getName());\n        lastAnswer = http.get()'), S + 'ShopController.java': BREAKC, Y: BREAKY},
        [mvn(), start(keep='Started'), curl("-s -w '  after %{time_total} s\\n' localhost:8080/stock"), log(keep='^asking'), stop(keep='^$'), start('--spring.cloud.circuitbreaker.resilience4j.disable-time-limiter=true', keep='Started'), curl("-s -w '  after %{time_total} s\\n' localhost:8080/stock"), stop(keep='^$')], 'A supplier who needs a second and a half', keep=[]),
    'sol-ignore': boot({'pom.xml': CPOM, S + 'ShopApplication.java': MAIN, S + 'Supplier.java': STOCK, S + 'SupplierClient.java': BREAK.replace('public String stock()', 'public String stock(String dish)').replace('this::ask', '() -> ask(dish)').replace('String ask()', 'String ask(String dish)').replace('.uri("/stock")', '.uri("/stock/{dish}", dish)'), S + 'ShopController.java': BREAKC.replace('@GetMapping("/stock")', '@GetMapping("/dishes/{dish}")').replace('String stock()', 'String stock(@PathVariable String dish)').replace('supplier.stock()', 'supplier.stock(dish)'),
        Y: BREAKY + '''        ignore-exceptions: org.springframework.web.client.HttpClientErrorException.NotFound
'''.replace('Exception.NotFound', 'Exception$NotFound')}, [mvn(), start(keep='Started'), shell("for i in 1 2 3 4 5; do curl -s localhost:8080/dishes/Pizza; echo; done"), curl('-s localhost:8080/dishes/Idli'), stop(keep='^$')], 'Guests who ask for pizza', keep=[Y]),
    'sol-head': boot({**BASE, S + 'Supplier.java': STOCK.replace('Stock stock(@PathVariable String dish) {\n        System.out.println("supplier: asked for [" + dish + "]");', 'Stock stock(@PathVariable String dish, @RequestHeader("X-Shop") String shop) {\n        System.out.println("supplier: asked for [" + dish + "] by " + shop);'),
        S + 'SupplierClient.java': RAW, S + 'ShopController.java': SHOPC, S + 'ClientConfig.java': HEADER}, [mvn(), start(keep='Started'), curl('-s localhost:8080/dishes/Idli'), log(keep='^supplier'), stop(keep='^$')], 'One header for all clients', keep=[S + 'ClientConfig.java']),
    'sol-total': boot({**RETF, S + 'SupplierClient.java': RETRY.replace('maxRetries = 3, delay = 100, multiplier = 2, jitter = 30, maxDelay = 1000)', 'maxRetries = 20, delay = 100, multiplier = 2, maxDelay = 1000, timeout = 1000)')}, [mvn(), start(keep='Started'), curl('-s localhost:8080/dishes/Vada'), log(keep='^supplier'), stop(keep='^$')], 'Not more than a second in all', keep=[S + 'SupplierClient.java']),
    'sol-page': boot({'pom.xml': POM, S + 'ShopApplication.java': MAIN, S + 'ShopController.java': FASTMAP, Y: YAML}, [mvn(), start(keep='Started'), curl("-s 'localhost:8080/page?together=false'"), curl("-s 'localhost:8080/page?together=false'"), curl("-s 'localhost:8080/page?together=true'"), stop(keep='^$')], 'Three questions at the same time', keep=[S + 'ShopController.java']),
}

DG = {
    'guards': {'t': 'One call through all the guards', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['ctrl', 20, 30, 180, 60, 'your service', {'c': 1, 'sub': 'wants the stock'}],
              ['fuse', 250, 30, 180, 60, 'fuse', {'c': 2, 'sub': 'may we ask at all'}],
              ['limit', 480, 30, 180, 60, 'limit', {'c': 2, 'sub': 'at most 10 inside'}],
              ['retry', 710, 30, 170, 60, 'retry', {'c': 3, 'sub': 'up to 3 calls'}],
              ['time', 710, 190, 170, 60, 'timeout', {'c': 3, 'sub': '500 ms each'}],
              ['call', 480, 190, 180, 60, 'the supplier', {'c': 4, 'sub': 'over the network'}],
              ['sub', 250, 190, 180, 60, 'substitute', {'c': 4, 'sub': 'the last known stock'}],
              ['guest', 20, 190, 180, 60, 'the guest', {'c': 1, 'sub': 'gets an answer'}]],
        'e': [['ctrl', 'fuse', {'id': 'a'}], ['fuse', 'limit', {'id': 'b'}], ['limit', 'retry', {'id': 'c'}], ['retry', 'time', {'id': 'd'}], ['time', 'call', {'id': 'e'}], ['fuse', 'sub', {'id': 'f', 'l': 'open, or failed'}], ['sub', 'guest', {'id': 'g'}]],
        'st': [[['ctrl'], 'Your service needs the stock from the supplier.'],
               [['fuse', 'a'], 'The fuse asks how the last calls went. If most of them failed, the way ends here, and nothing leaves the house.'],
               [['limit', 'b'], 'The limit counts how many calls are on their way right now. It protects the supplier from a crowd, and your threads too.'],
               [['retry', 'c'], 'The retry may send the call more than once. All its attempts together count as one for the two guards in front.'],
               [['time', 'd'], 'The timeout watches every single attempt.'],
               [['call', 'e'], 'Only now the call crosses the network.'],
               [['sub', 'f'], 'If the fuse is open, or if the attempts were used up, the substitute answers.'],
               [['guest', 'g'], 'The guest sees an older number instead of an error. The answer should say that it may be old.']]},
}

PARTS = [
    part('call', '📞', 'Asking another service: RestClient', '''
<p>A restaurant runs out of rice at noon. The cook picks up the phone and calls the supplier. Several things can happen now. The supplier says that twelve bags are there. Or he says that he has never sold this kind of rice. Or he shouts that he has no time. Or nobody picks up. A good cook reacts differently to each of the four. A bad one runs into the dining room and tells the guests that the restaurant is broken.</p>
<p>Up to now your service answered requests. In this chapter it also makes them. It asks a supplier, a bank or another team in your company, over HTTP. The program that asks is called the <b>client</b>, and the same service can be a server for its guests and a client of its supplier. The important difference to a method call is that the answer can be missing. All of this chapter is about the case that it is.</p>
<h3>A client in one class</h3>
<p><b>RestClient</b> is the tool of Spring for such calls. You describe the request in a chain of methods, and the last one sends it. Boot adds it with <code>spring-boot-starter-restclient</code> and gives you a prepared builder. For this page the supplier lives in the same program under another address, so that you can run everything with one jar. The call still goes through the network code.</p>
[[raw]]
<p>The first request worked. The supplier sent three fields and our record has two. The field <i>shelf</i> was ignored, so the supplier may add fields later without breaking us. The second request asked for a pizza, which the supplier does not know. He answered 404. RestClient turns every status from 400 upwards into an exception, and since nobody caught it, the guest got a 500. This answer is wrong. It says that our program is broken, and somebody may be woken at night because of it. In truth a guest asked for something that does not exist.</p>
<h3>Three kinds of bad news</h3>
<p>The statuses are sorted into families, and each family needs its own reaction. A number from 400 to 499 says that the request is the problem. It throws a <code>HttpClientErrorException</code>, with subclasses such as <code>NotFound</code>. The same request will fail again tomorrow. A number from 500 upwards says that the supplier has a problem, and it throws a <code>HttpServerErrorException</code>. Later it may work. And if there is no status at all, because the line broke or nobody listened, you get a <code>ResourceAccessException</code>. In this third case you do not even know whether the supplier heard you.</p>
<p>In the animation the supplier answers 404 and nobody translates. Predict what the guest gets, then switch on the two translations one after the other.</p>
<div class="viz" data-viz="jkstat"></div>
<p>With both switches on, the guest gets 404 for an unknown dish and 502 for a supplier who is away. Only the status 400 still ends as a 500, and there it is right. We sent nonsense, so our program is indeed broken.</p>
<h3>Translate at the border</h3>
<p>The place for the translation is the client class. It returns an <code>Optional</code> for the case that a dish is unknown, and it throws an exception of our own for everything that means <i>away</i>. The rest of the program does not learn that HTTP is used.</p>
[[mapped]]
<p>Pizza is now a 404 and vada, for which the supplier has no time, a 502 with a sentence that a person can read. The third request tried a trick. The name of the dish contained a question mark and <code>admin=true</code>. The log shows that the supplier received it as one name, <code>[Idli?admin=true]</code>. This is the work of the template <code>/stock/{dish}</code>. It encodes the value, so that a question mark stays a character of the name. With <code>"/stock/" + dish</code> it would have started a list of parameters, and a guest could have added his own to your request.</p>
<h3>When the guest chooses the address</h3>
<p>Some programs go further and let the guest give a complete address, for example for the preview of a picture. Then your server becomes a messenger who walks wherever he is sent, also to machines that only your server can reach. This attack is called <b>server side request forgery</b>. A list of allowed hosts is the best protection. Boot 4 has a second one, a filter that all clients use as soon as it is a bean.</p>
[[filter]]
<p>Both requests were refused before a connection was opened. The first one aimed at the program itself, the second at an address where cloud machines keep data about themselves, including keys. The filter looks at the numeric address and not at the name, so a harmless looking name that points inside is caught as well. If your requests leave through a proxy, the filter does not help, because then the proxy looks up the name. The <a href="https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html">guide of OWASP</a> lists the other layers of protection.</p>
<h3>Which client, and which not</h3>
<p>Always take the builder from Boot and never <code>RestClient.create()</code>. The builder carries your JSON settings and your timeouts, and it passes on the number of the trace, as you saw in chapter 9. Make the client once in the constructor. It is safe for many threads. In older code you will meet <code>RestTemplate</code>, which does the same with other methods. Since Framework 7.1 it is marked as deprecated and will be removed one day. <code>WebClient</code> belongs to the reactive programs, which are not part of this course. A common belief is that a library from the supplier would be better than a client of your own. Sometimes it is. But it brings its own HTTP client, its own timeouts and its own versions of other libraries, and your eight lines bring nothing.</p>
''', kw=['RestClient', 'RestClient.Builder', 'spring-boot-starter-restclient', 'retrieve', 'HttpClientErrorException', 'HttpServerErrorException', 'ResourceAccessException', '404', '502 Bad Gateway', 'uri template', 'SSRF', 'InetAddressFilter', 'RestTemplate deprecated', 'WebClient', 'ProblemDetail']),

    part('iface', '🔌', 'A client without a body: HTTP interfaces', '''
<p>In a hotel room there is a card beside the phone. <i>Reception 9, kitchen 12, laundry 14.</i> The guest does not need to know how the exchange in the cellar connects the lines. The card says whom he can reach and what for, and the exchange does the rest. If the laundry gets a new number, one line on the card changes.</p>
<p>The client class from the last part had eight lines for a single question. A supplier with twenty addresses needs twenty such methods, and they look almost the same: get, address, retrieve, body. Repetition of this kind is boring to write and dangerous to read, since nobody notices the one that is a little different. You know the solution from chapter 5. There you wrote only the interface of a repository, and Spring Data wrote the class. The same is possible for HTTP.</p>
<h3>Write down what can be asked</h3>
<p>An <b>HTTP interface</b> is a Java interface whose methods carry the description of a request. <code>@GetExchange</code> stands for a GET, <code>@PostExchange</code> for a POST. The parameters use the annotations that you know from controllers: <code>@PathVariable</code>, <code>@RequestParam</code>, <code>@RequestBody</code>, <code>@RequestHeader</code>. They mean the same thing, seen from the other side of the line. On the main class <code>@ImportHttpServices</code> names the interfaces and puts them into a group.</p>
[[iface]]
<p>At the start the controller printed the class of what it had received. It is a <code>$Proxy</code> with a number, a class that was made while the program started and that no file contains. When you call <code>stock("Idli")</code>, the proxy reads the annotations, builds the request, sends it with a RestClient and turns the answer into the record. The result is the same JSON as before.</p>
<h3>One group for each partner</h3>
<p>The word <code>supplier</code> appears twice, in the annotation and in the settings. It is the name of the <b>group</b>. All interfaces of a group share a base address, timeouts and headers. This fits real life. The supplier is quick and gets two seconds. The bank is slow and gets ten. If each partner is a group, each has its own block in the file, and the block for production can name another address without a change in the code.</p>
<p>Follow one call by hand with the settings above.</p>
<ol>
<li>The controller calls <code>stock("Masala dosa")</code>.</li>
<li>The base address of the group is <code>http://localhost:8080/supplier</code>.</li>
<li><code>@HttpExchange("/stock")</code> adds <code>/stock</code>.</li>
<li><code>@GetExchange("/{dish}")</code> adds the name, encoded: <code>/Masala%20dosa</code>.</li>
<li>The request is <code>GET http://localhost:8080/supplier/stock/Masala%20dosa</code>, with one second to connect and two to answer.</li>
<li>The return type is a record, so the body is read as JSON.</li>
</ol>
<p>When a call fails and you do not understand why, build the address in this way on paper and send it with curl. In most cases a slash is missing or there are two.</p>
<h3>Errors are still yours</h3>
<p>Look at the last request of the run. Pizza gave a 500 again. The interface has only removed the typing. It knows nothing about the meaning of a 404 for you. So a class of your own is still useful. It asks the interface and translates, as in the last part. The controllers use this class and not the interface.</p>
<p>There is a second way. The return type <code>ResponseEntity&lt;Stock&gt;</code> gives you the status and the headers, but errors are thrown there as well. To change this for the whole group, you can register a handler for statuses with a bean of the type <code>RestClientHttpServiceGroupConfigurer</code>. It gets the builder of each group before the proxies are made. This is also the right place for a header that every request to this partner needs, such as a key. Keep the translation in one place, whichever you choose. If half of it sits in a handler and half in a class, the next person will look in the wrong one.</p>
<h3>Sharing the interface with the other team</h3>
<p>It looks clever to put the interface into a small library and to give it to both services. The server can even implement it in its controller, because the annotations work there too. Then both sides always agree, one would think. In truth the library ties them together. When the server changes a field, all clients have to be built again at the same moment, and that is exactly what separate services were meant to avoid. The agreement between two services is the JSON and not the Java type. Write your own interface with the fields that you need. Three methods and two fields are enough for most clients, even if the partner offers two hundred.</p>
<p>If the partner publishes a description of all addresses in the format <b>OpenAPI</b>, tools can write such interfaces for you. This is worth it for a large partner. For a small one you will spend more time with the generator than with the typing.</p>
<h3>When the chain is better</h3>
<p>The interface is best for calls that look alike. If a call needs a decision in the middle, for example a different address for each country or a file that is read piece by piece, the chain of RestClient shows it more clearly. Both can live side by side. And a frequent mistake has nothing to do with syntax. The interface looks like any other Java type, so a colleague calls <code>stock()</code> in a loop over 50 dishes. That is 50 journeys through the network. A name such as <code>SupplierApi</code> reminds people that somebody has to walk. Better still is an address that takes many names at once, if the partner has one.</p>
<p>In projects with Spring Cloud you may find <code>@FeignClient</code>. This was the common way before Spring had one of its own. The idea is identical, and the project recommends the interfaces of Spring for new code.</p>
''', kw=['HTTP interface', '@HttpExchange', '@GetExchange', '@PostExchange', '@ImportHttpServices', 'spring.http.serviceclient', 'HTTP service group', 'proxy', 'RestClientHttpServiceGroupConfigurer', 'OpenFeign', '@FeignClient', 'OpenAPI', 'declarative client', 'base-url']),

    part('time', '⏳', 'How long do you wait: timeouts', '''
<p>You call a friend and the phone rings. After ten rings you hang up. Nobody taught you this number, but everybody has one. Now imagine a person without it. He holds the phone to his ear until somebody answers, for an hour, for a day. He cannot cook in the meantime, he cannot open the door. One friend who is on holiday is enough to stop his life. A program is such a person, unless you give it a number.</p>
<p>A <b>timeout</b> is the longest time that you are willing to wait. The general reasons are in the System Design chapter with the title <i>Resilience: when the neighbours are in trouble</i>. Read it if you like. Here we look at what Spring does when you say nothing, and where you write the number.</p>
<h3>What happens by default</h3>
<p>Our supplier has become slow. For each answer he needs three seconds. The controller measures how long it waited. The first start has no setting, and the second one has two.</p>
[[slow]]
<p>In the first run the call took a little over three seconds, and we got the stock. It would have waited three minutes too, or three hours. By default neither Boot nor the HTTP client of Java, which is used here, sets a limit for the answer. In the second run the client gave up after about half a second with a <code>HttpTimeoutException</code>, wrapped in the <code>ResourceAccessException</code> that you know. The supplier did not notice. He still finished his work after three seconds and sent the answer into nowhere. Keep this in mind for the next part.</p>
<h3>Two different waits</h3>
<p>There are two settings because there are two things to wait for. The <b>connect timeout</b> limits how long it takes until the other machine picks up. Within one data centre this takes about a millisecond, and between continents a few hundred. If nothing has happened after a second, nothing will. The <b>read timeout</b> limits the wait for the answer after that. It depends on the work that the partner does, so it is different for each one. With <code>spring.http.clients</code> you set both for all clients, and with <code>spring.http.serviceclient.supplier</code> for one group. Set the general one in every project on the first day. Then no client can exist without a limit.</p>
<h3>One slow partner, and the menu is gone</h3>
<p>Three seconds sound harmless. The danger is not the guest who waits. It is everything else. Tomcat has 200 threads by default, and each request keeps one until it is answered. For a small demonstration we allow only four. Four guests ask for the stock. A moment later a fifth guest opens the menu, a page that needs no supplier.</p>
[[jam]]
<p>Without a timeout the fifth guest waited almost three seconds for two words that were ready in the memory. All four threads were standing at the phone. With the timeout of half a second he waited only about a third of a second, until the first four had given up. In the real world the supplier does not need three seconds but a minute, and there are 200 threads and many more guests. Press Play and see how long the house stays open.</p>
<div class="viz" data-viz="jktime"></div>
<p>With 40 requests a second and no timeout all 200 threads were taken after 5 seconds. Now write 2 for the timeout. The number stays at 80, and 120 threads remain for the others. The rule in the last step is worth learning by heart: <i>threads in use = requests a second × seconds each one waits</i>. It tells you what your service can survive before you try it.</p>
<p>Virtual threads, which chapter 3 switched on with one setting, move this limit away. A waiting virtual thread costs little, so thousands may wait. They do not remove the problem. Each waiting request still holds memory, perhaps a connection to the database, and always a guest. Which leads to a rule that has saved many services. Never call another service inside a <code>@Transactional</code> method. The connection from the pool of ten would wait together with you, as chapter 6 showed.</p>
<h3>Which number is right</h3>
<p>Do not guess it. Look at the times of the partner from the last weeks. The engineers of Amazon describe their way in the <a href="https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter">Builders' Library</a>. They decide how many good answers they are willing to lose, for example 0.1 percent, and take the time that 99.9 percent of all answers stay below. Say the p99.9 of your supplier is 420 ms. Then 500 ms is a sensible timeout. With 100 ms you would throw away good answers, and with 30 seconds you would have no protection.</p>
<p>Then look from the other side. A guest waits perhaps two seconds before he leaves. If your page asks three partners one after the other, each with a timeout of a second, the worst case is three seconds, and the guest has gone. This sum is your <b>time budget</b>. Either the timeouts become shorter, or the questions are asked at the same time, which is one of the assignments.</p>
<p>A common belief is that a longer timeout is the careful choice, because fewer calls fail. It moves the failure to a worse place. A call that is given up after half a second hurts one guest a little. A call that is held for a minute hurts all guests who come after him. Another belief is that the timeout covers the whole call in every client. What exactly is measured differs between the HTTP libraries. For some it is the wait for the next piece of data, so an answer that drips can take longer. If this matters to you, try it with a slow server such as the one above.</p>
''', kw=['timeout', 'connect-timeout', 'read-timeout', 'spring.http.clients', 'HttpTimeoutException', 'thread pool exhaustion', 'Tomcat threads', "Little's law", 'time budget', 'p99.9', 'virtual threads', 'slow partner', 'no default timeout', 'cascading failure']),

    part('retry', '🔁', 'Trying again without doing harm', '''
<p>You knock at a door and nobody opens. You knock again after a few seconds, then after a minute. Then you leave. This is polite and often works, because the person was only in the bath. Now think of a door with 500 people in front of it. If all of them knock every second, the person inside will never get out of the bath. And if the thing you ask for is <i>please send another pizza</i>, each knock may bring one more.</p>
<p>These are the three questions of a <b>retry</b>, a repeated attempt. Is it worth it at all? How long is the pause? And is it harmless if the first attempt has worked after all? Since version 7 Spring has an answer to the first two in its core, without a further library.</p>
<h3>One annotation</h3>
<p><code>@Retryable</code> on a method means that Spring calls it again if it fails. Like <code>@Transactional</code> it works through a proxy, so the method must be called from another bean. Our supplier has become unreliable. He is busy for two calls and answers the third. Pizza is unknown to him, and for vada he is always busy.</p>
[[retry]]
<p>For idli the supplier was called three times, and the guest got his answer after about 0.4 seconds without noticing anything. Pizza was called only once. The list in <code>includes</code> names errors of the server and missing answers, and a 404 is neither. Asking again would not have invented a pizza. For vada there were four calls, the first one and three retries. Then the last exception went on to the caller. Note the counting. <code>maxRetries</code> counts the repetitions and not the calls. If you leave everything out, you get three retries with a pause of a second for every exception, which is rarely what you want.</p>
<h3>The pause grows, and it is never exact</h3>
<p>With <code>delay = 100</code> and <code>multiplier = 2</code> the pauses are 100, 200 and 400 ms. This is called <b>exponential backoff</b>. A short trouble is over after the first pause. A longer one is not helped by more knocking. The value <code>jitter = 30</code> moves each pause at random by up to 30 ms. It looks like a detail, but imagine a supplier who falls over at twelve o'clock with 500 clients on the line. All of them would come back after exactly 100 ms, and then again after exactly 200. With <b>jitter</b> they are spread out.</p>
<div class="viz" data-viz="jkretry"></div>
<p>Set the failing calls to 9 and the time of one call to 500, as if every attempt ran into a timeout. The guest now waits 2.7 seconds for an error. Attempts and timeouts belong in one calculation. An attribute <code>timeout</code> limits the time for all attempts together, and one of the assignments uses it.</p>
<h3>Retries multiply</h3>
<p>Your service asks a second one, this one asks a third, and the third asks a database. Each team has read that retries are good and has added three calls. Then the database goes down.</p>
<div class="viz" data-viz="jkstorm"></div>
<p>One click made 81 calls. With five layers it would be 243, the number that Amazon gives as a warning in the <a href="https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter">article mentioned above</a>. The advice there is to repeat at one single point. The article calls retries selfish, because the client takes more of the time of the server to improve its own chances. In September 2015 this was seen at a large scale. In a part of the database service DynamoDB, storage servers did not receive a piece of information in time, asked again and kept the load so high that the operators had to <a href="https://aws.amazon.com/message/5467D2/">pause the requests</a> before they could add machines.</p>
<h3>The order that was paid twice</h3>
<p>Reading the stock twice hurts nobody. A payment is different. Our bank books the money at once, but its first answer takes 1.5 seconds, and our timeout is 0.5. The client repeats when no answer came. The first start sends the plain request, and the second sends a key along.</p>
[[twice]]
<p>Without the key the guest paid twice. The log of the shop would show one timeout and one success, and both the shop and the bank did what they were told. The mistake lies in the silence. A missing answer can mean that the request was lost, or that only the answer was lost, and from outside they look the same. Play both cases.</p>
<div class="viz" data-viz="jkidem"></div>
<p>An operation that has the same effect when it is done twice is called <b>idempotent</b>. GET, PUT and DELETE are meant to be so. POST is not. An <b>idempotency key</b> makes it so. The client invents a random number for the order and sends it with every attempt. The server writes down which numbers it has seen and returns the old answer for a known one. The payment company <a href="https://docs.stripe.com/api/idempotent_requests">Stripe</a> works like this, suggests random UUIDs and keeps the keys for at least 24 hours.</p>
<p>Two details decide whether it works. The key must be made outside of the method with <code>@Retryable</code>. If you call <code>UUID.randomUUID()</code> inside, each attempt gets a new key, and the guest pays twice again. And the server must store the key and the booking in one transaction, with a unique column, so that two attempts at the same moment cannot both pass. The bank on this page keeps its keys in a map, which is enough to show the idea and not for real money.</p>
<h3>When not to repeat</h3>
<p>Do not repeat an error from 400 to 499, except 429, which means <i>too many requests</i> and often names a time to wait in the header <code>Retry-After</code>. Do not repeat inside a transaction. Do not repeat when a guest is waiting and the budget is used up. And if the work may be done later, do not repeat at all. Write the task into a table and let a job do it in peace. The common belief that retries make a system more reliable is only half true. They hide small troubles and make large ones larger.</p>
''', kw=['@Retryable', '@EnableResilientMethods', 'maxRetries', 'exponential backoff', 'jitter', 'retry storm', 'idempotent', 'Idempotency-Key', 'double payment', 'multiplier', 'maxDelay', 'Retry-After', '429', 'Stripe', 'DynamoDB 2015', 'Spring Retry', 'UUID']),

    part('limit', '🚪', 'A door for three: limits on calls at the same time', '''
<p>A small bakery has room for three people. On Saturday thirty want to come in. Without a rule they push inside, nobody reaches the counter, and the baker cannot lift an arm. So a sign hangs at the door: <i>three customers at a time, please</i>. Everybody is served sooner, although each one waits outside. A second bakery has another rule. If three are inside, a friendly person at the door says that there is no room now, and that the shop around the corner is open.</p>
<p>In the last parts your service was the one who suffered. Here it could be the one who does harm. A partner, a printer or an old program may be able to do only a few things at once. Before Java had virtual threads, the 200 threads of Tomcat were a natural limit. With virtual threads ten thousand requests can arrive at the old printer in the same second. The limit has to be written down now.</p>
<h3>Waiting or refusing</h3>
<p><code>@ConcurrencyLimit</code> is the sign at the door. The number says how many threads may be inside the method at the same time. It belongs to the same package as <code>@Retryable</code> and needs <code>@EnableResilientMethods</code> as well. The old printer has two methods with the two house rules. A crowd of twelve arrives at each of them at the same moment.</p>
[[limit]]
<p>The program measured how many were inside. It was never more than three, in both cases. With the first rule all twelve were served, in four groups of three. Each group took 200 ms, so everything was done after about 800 ms. With the second rule three were served, and nine got an <code>InvocationRejectedException</code> at once. After about 200 ms it was over. Neither is better in general. It depends on who waits outside.</p>
<h3>Calculate the queue</h3>
<p>Twelve calls, a limit of 3 and 200 ms for each one. The number of groups is 12 / 3 = 4. The last group waits for three groups before it, so 600 ms, and is done after 800. In general the last one is done after <i>calls / limit × time</i>, with the division rounded up. Try it with 300 calls and see what waiting means.</p>
<div class="viz" data-viz="jklimit"></div>
<p>With 300 calls the last one is done after 20 seconds. No guest waits that long, but his request does. It stands at the door, gets its turn at last and prints something for a person who has left. While this goes on, new ones arrive behind it. A queue that grows without a limit does not protect anybody. For work that a guest is waiting for, refusing is usually kinder, together with a clear answer such as 503 and a time to come back. For work in the background waiting is right, since a letter does not care about ten seconds.</p>
<p>Between the two there is a third way. The attribute <code>accessTimeout</code> gives the waiting an end. Whoever has not got a place after this time is refused. If you leave it out, people wait without an end. With 300 ms for our printer six of the twelve are served and six are refused.</p>
<h3>A room of its own for each partner</h3>
<p>A ship is divided into chambers by walls. If one gets a hole, it fills with water, and the ship swims on the others. A limit for each partner does the same to your threads. Say you have 200 threads and four partners. If each partner may use at most 40 of them, a slow supplier can take 40 and never more, and 160 stay free. The name for this is <b>bulkhead</b>, the word for such a wall. A timeout limits how long a call waits, and a bulkhead limits how many do it. You need both. In the animation of the last part but one, a timeout of 2 seconds still let 80 threads wait.</p>
<p>How high should the limit be? Take the rule from the part on timeouts. In a busy minute 25 requests a second need the supplier, and an answer takes 0.2 seconds. So 25 × 0.2 = 5 calls are usually on their way. A limit of 10 leaves room for a rush. With 100 the wall would be so far away that the water has filled the ship before it reaches it.</p>
<h3>What this limit does not see</h3>
<p>The limit counts within one process. If you run six copies of your service, each lets three in, so eighteen people stand in the bakery. If the partner allows ten in all, give each copy one. When the number of copies changes by itself, a fixed share no longer fits. Then the counting must happen in one shared place, for example in Redis. The System Design chapter <i>Rate limiting and load shedding</i> shows how.</p>
<p>It is also a limit for <i>how many at once</i> and not for <i>how many in a minute</i>. Many partners sell a number of calls in a minute, and that is a <b>rate limit</b>. With quick answers three threads can make a thousand calls in a minute. The annotation does not help there, and a library such as Resilience4j or Bucket4j does.</p>
<p>And it is a guard at one door only. The proxy counts the calls that come through the bean. A call from another method of the same class walks around it, the trap that you know from chapter 2 and chapter 6. If the annotation stands on the class, all its methods share the limit. A frequent mistake is to put it on a controller. There it would limit your own guests and not the calls to the partner. The place is the client class, as close to the partner as possible.</p>
<h3>The database has its door already</h3>
<p>For one partner you got a limit without asking. The connection pool from chapter 5 lets ten statements run at the same time, and an eleventh waits for up to 30 seconds and is then refused. This is a bulkhead with an access timeout. You can read its state in the metrics of chapter 9. If you put a limit in front of a method that uses the database, choose a number that is not larger than the pool. And if you are tempted to raise the pool to 200 because people wait, remember the bakery. The baker does not become faster when more people are inside.</p>
''', kw=['@ConcurrencyLimit', 'ThrottlePolicy.REJECT', 'InvocationRejectedException', 'bulkhead', 'virtual threads limit', 'accessTimeout', 'backpressure', 'queue', 'rate limit', 'semaphore', '@EnableResilientMethods', 'connection pool', 'overload', '503']),

    part('breaker', '⚡', 'The fuse: circuit breakers and Spring Cloud', '''
<p>In the kitchen the kettle has a fault. Each time you switch it on, the lamps flicker. In the box at the wall there is a fuse. After the fault it opens, and the kettle gets no more current. The house does not burn. You can press the switch of the kettle as often as you like, nothing happens. After a while you close the fuse and see whether it holds. If it opens again at once, the kettle is still broken.</p>
<p>A timeout of half a second is good for one call. But if the supplier has been away for ten minutes, the 6,000th guest still waits half a second for something that everybody could have told him. And the supplier, who is just trying to get up, receives the full load of all of them. A <b>circuit breaker</b> remembers how the last calls went. If too many failed, it opens and answers without asking.</p>
<h3>Three states</h3>
<p>In the state <b>closed</b> the current flows, all calls go through and are counted. In the state <b>open</b> no call goes out. After a pause it becomes <b>half open</b> and lets a few calls through as a test. If they work, it closes. If not, it opens again. Note the names. With electricity closed is the good state, and many people read it the wrong way round at first. Write your own series of answers and errors.</p>
<div class="viz" data-viz="jkbreak"></div>
<p>With the series that was there, the fuse opened after the fourth call, because two of the last four had failed. It tried again three seconds later, met another error and opened once more. The next test succeeded. Look at the eighth and the ninth call. The supplier was well again, and nobody asked him. This is the price. A fuse notices the recovery only after its pause.</p>
<h3>A real one</h3>
<p>Spring itself has no circuit breaker. It comes with <b>Spring Cloud</b>, a family of additions for systems of many services. It has versions of its own, and each fits certain versions of Boot. For Boot 4.2 it is 2026.0, and the block <code>dependencyManagement</code> in the pom takes it in. The work behind the scenes is done by the library Resilience4j. The supplier in this program has a switch with which we can break him.</p>
[[breaker]]
<p>Go through the output. The first call worked. Then the supplier broke. Three calls failed with <code>ServiceUnavailable</code>, and each time the guest got the substitute with the word <i>about</i>. After them the last four calls held three errors, more than half, and the fuse opened. The next three show <code>CallNotPermittedException</code>, which means that nobody was asked. The counter of the supplier proves it. It stands at 4, although we called seven times. Then the supplier was repaired, and the next guest still got the old number. After two seconds the fuse let one call through, it worked, and everything was as before.</p>
<p>Our numbers are small so that you can follow them. By default the library looks at the last 100 calls, decides only after it has seen 100, opens from 50 percent and waits 60 seconds. With few requests this means that the fuse never decides anything. Choose the size so that a decision comes within some seconds.</p>
<h3>A second clock that you did not order</h3>
<p>The supplier now answers correctly, but he needs 1.5 seconds. We have set no timeout anywhere.</p>
[[limiter]]
<p>The guest got the substitute after about one second. Spring Cloud puts a time limit of one second around each call, whether you know it or not. To be able to leave, it runs the call on another thread, as the log shows. Things that are tied to the thread are missing there, for example a transaction or the values that you put into the log context. If you have set proper timeouts at the client, switch this limit off, as in the second start. Then one clock counts and not two.</p>
<h3>The order of the guards</h3>
<p>You now know four guards. When all of them stand in front of one call, their order matters.</p>
<div class="viz" data-viz="flow" data-k="guards"></div>
<p>In this order all attempts of a retry count as one call for the fuse. Because the substitute turns every failure into an answer, a retry outside of it would never see an error. The annotations of Resilience4j use the other order by default, with the retry outside. There each attempt is counted, and the fuse opens sooner. Both are possible. What matters is that you know which one you have.</p>
<h3>What is a good substitute</h3>
<p>A substitute must be honest. The last known stock with the word <i>about</i> is honest. An empty list for <i>no orders found</i> is a lie, and somebody will act on it. For a payment there is no substitute at all. There the right answer is a clear no. If you do not find a sensible substitute, you may still want the fuse, because it saves time and spares the partner. Then throw your own exception and answer 503.</p>
<p>There is also a good argument against fuses. The article of Amazon that was mentioned before warns that they bring a second way of behaving into the system, one that is hard to test, and that they can make the recovery take longer. For many services timeouts, few retries and a limit are enough. Add a fuse when a partner is really away for minutes now and then, and when you have something else to show.</p>
<h3>The rest of Spring Cloud</h3>
<p>You will read these names, so here is what they are for. <b>Gateway</b> is a front door for many services that checks and forwards requests. <b>Config Server</b> hands out settings from one place. <b>Eureka</b> is a register in which services write down their addresses, and <b>LoadBalancer</b> chooses one of them. Many of these jobs are done today by the platform. Kubernetes finds addresses, spreads the load and hands out settings, and it does so for services in any language. If you have it, you probably need only the gateway or nothing at all. For three services it is almost always nothing. It is a common belief that a system of several services needs Spring Cloud. It needs timeouts first.</p>
''', kw=['circuit breaker', 'Resilience4j', 'Spring Cloud', 'spring-cloud-dependencies', 'CircuitBreakerFactory', 'closed open half open', 'CallNotPermittedException', 'fallback', 'TimeLimiter', 'disable-time-limiter', 'sliding window', 'Spring Cloud Gateway', 'Eureka', 'Config Server', 'LoadBalancer', 'order of retry and circuit breaker']),

    part('test', '🎯', 'Testing a client without the partner', '''
<p>A new employee learns to make phone calls. On the first day the boss sits in the next room and plays the supplier. He says <i>we have twelve</i>, then <i>never heard of it</i>, then he shouts. On the second day he simply does not pick up. The real supplier could not have helped with this. He would not shout on request, and he would be annoyed by the tenth call.</p>
<p>In your tests you play the supplier as well. A test must not call the real one. He may be away, his numbers change every hour, and a test payment could cost money. In chapter 8 the actors came from Mockito. For HTTP this is a poor choice. If you replace the class <code>SupplierClient</code>, everything that can go wrong in it stays untested: the address, the encoding, the names in the JSON, the translation of the status. So we put the actor one step further out, behind HTTP.</p>
<h3>An answer on paper</h3>
<p><code>@RestClientTest</code> is a slice as you know it from chapter 8. It creates the client that you name, the JSON tools and nothing else. It connects the builder of Boot with a <code>MockRestServiceServer</code>. This is no server. It catches the request before it reaches the network, compares it with what you expect and hands back an answer. You need the dependency <code>spring-boot-starter-restclient-test</code>.</p>
[[ctest]]
<p>Three tests, all green. The first one says more than it seems. It checks that the address is put together correctly and that the blank in <i>Masala dosa</i> becomes <code>%20</code>. The answer is a real piece of JSON with a field that we do not use, so it also proves that an additional field does no harm. The second and the third check the translation. An unknown dish gives an empty Optional, and an error of the server gives our own exception.</p>
<p>Copy the JSON from a real answer of the partner and not from his documentation, and keep it as a file in <code>src/test/resources</code>. Documentation is written by people who hope. If the partner changes something, you replace the file and see at once which tests turn red.</p>
<h3>What paper cannot show</h3>
<p>The paper answers immediately. It has no line that breaks and no clock. Think of the settings in the part on timeouts. If somebody deletes the line with the read timeout, all three tests stay green, because no real HTTP client took part in them. For the clock you need a real server that does not answer. The JDK has a small one on board, <code>HttpServer</code>, and a few lines are enough.</p>
[[late]]
<p>The supplier in this test says nothing for two seconds. Our client has a limit of 0.3 seconds, and the test demands that the call ends within one second and that our exception comes out. If you delete the setting, the test fails. This is worth trying, since a test that cannot turn red is not a test. The port 0 means that the system picks a free one. The address is only known when the server runs, so it is passed on with <code>@DynamicPropertySource</code>, which you know from the PostgreSQL in chapter 8.</p>
<h3>Follow the clock by hand</h3>
<ol>
<li>At 0 ms the client connects. The server accepts, so the connect timeout plays no role.</li>
<li>The request goes out, and the server falls asleep for 2,000 ms.</li>
<li>At about 300 ms the client gives up with a <code>ResourceAccessException</code>.</li>
<li>Our class makes a <code>SupplierAway</code> from it, and <code>assertThatThrownBy</code> is content.</li>
<li><code>assertTimeout</code> looks at the clock. 300 is less than 1,000, so the test is green.</li>
</ol>
<p>Leave a wide gap between the numbers. If the test demanded less than 310 ms, it would turn red now and then on a busy build machine. People would start to ignore it, and that is worse than having no test. The gap from 300 to 1,000 is wide enough for a slow machine and still far from the 2,000 of the server.</p>
<h3>Which test for what</h3>
<p>For most of the work use the paper. It is quick, and one test for each kind of answer is enough: success, not found, error of the server, and an answer with a strange body. Use a real server for everything that has to do with time or with the line: timeout, retry, limit, fuse. One such test for each partner is usually sufficient. For larger stories there is <b>WireMock</b>, a program that plays a server from files. It can delay answers, break off in the middle and record what a real server said.</p>
<h3>Does the partner still talk like this</h3>
<p>All these tests have one weakness. They prove that your client fits your idea of the partner. If the partner renames <code>left</code> to <code>available</code>, everything stays green until the release. There are two remedies. One is a single test that calls the test system of the partner once in the night. It is not part of the build, and when it fails, somebody looks in the morning. The other is a <b>contract test</b>. The client writes down what it needs, for example <i>the field left is a number</i>, and the partner runs this list in his own build. Then he notices that he would break you before he does it. The tools <b>Pact</b> and Spring Cloud Contract are made for this. It works well between teams of one company and hardly at all with a stranger.</p>
<p>A frequent misunderstanding is that a high number of tests for a client means a reliable connection. The tests make sure that your half of the conversation is right. The other half is watched in operation, with the metric <code>http.client.requests</code> from chapter 9, divided by partner and status, and with an alarm when the share of errors rises.</p>
''', kw=['@RestClientTest', 'MockRestServiceServer', 'spring-boot-starter-restclient-test', 'HttpServer JDK', '@DynamicPropertySource', 'assertTimeout', 'WireMock', 'contract test', 'Pact', 'Spring Cloud Contract', 'withServerError', 'testing timeouts', 'http.client.requests', 'stub server']),

    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab your service learns to ask another one, and to live with a bad day of its partner. Plan about an hour. You need nothing new, only the JDK, curl and your project. curl is part of Windows 10 and later, of macOS and of most Linux systems. In PowerShell write <code>curl.exe</code>, because the short name means something else there in older versions. On Debian and Ubuntu it comes with <code>sudo apt install curl</code>.</p>
<div class="lab"><p><b>Lab: a client that keeps calm.</b></p>
<ol>
<li>Add <code>spring-boot-starter-restclient</code>. Write a controller below <code>/supplier</code> that plays the partner, with one known and one unknown dish.</li>
<li>Write a client class with the builder from Boot, and call it from your own controller. Ask for the unknown dish and look at the 500.</li>
<li>Translate the 404 into an empty Optional and the other errors into an exception of your own. The guest should get 404 and 502.</li>
<li>Let the partner sleep for three seconds. Measure with <code>curl -w '%{time_total}'</code>. Then set <code>spring.http.clients.connect-timeout</code> and <code>read-timeout</code> and measure again.</li>
<li>Add <code>@EnableResilientMethods</code> and <code>@Retryable</code> with a list of exceptions. Let the partner fail twice out of three times and print each call. Count them.</li>
<li>Calculate the longest time that a guest can wait with your numbers. If it is more than two seconds, change them.</li>
<li>Put <code>@ConcurrencyLimit(2)</code> on the client, start ten calls at once and watch how they come in pairs. In bash: <code>for i in $(seq 10); do curl -s localhost:8080/dishes/Idli & done; wait</code>.</li>
<li>Write one test on paper with <code>@RestClientTest</code> and one with a server that keeps silent. Delete the timeout and make sure that the second one turns red.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. All four were built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>The supplier wants to know who is asking. Every request of your program should carry the header <code>X-Shop: asha-kitchen</code>, also those of clients that somebody writes next year. Do not touch the existing client.
<details class="sol"><summary>Solution</summary>[[sol-head]]<p>A <code>RestClientCustomizer</code> gets every builder before it is handed out. The supplier now requires the header, and the log shows the name. The client class was not changed. A client made with <code>RestClient.create()</code> would not have it, which is one more reason for the builder. For a secret key this is the wrong tool, because all partners would receive it. Give a key only to the group or the client that needs it.</p></details></div>
<div><b class="lv">Medium</b>A page needs three answers from the supplier, and each one takes 200 ms. The page takes more than 600. Bring it below 300 without making the supplier faster.
<details class="sol"><summary>Solution</summary>[[sol-page]]<p>The three questions do not need each other, so they can be asked at the same time. Each one gets a virtual thread, and <code>get()</code> waits for its answer. The first line is slower than the second, since the first call of a program prepares many things. Compare the second with the third. The time fell from the sum to the longest one. The price is that the supplier now gets three calls at once, so think of a limit. If a question needs the answer of another one, this does not work, and a look at the trace from chapter 9 shows which ones those are.</p></details></div>
<div><b class="lv">Medium</b>The supplier is often away for a moment, so you want to try up to twenty times. But no guest should wait much longer than one second in all.
<details class="sol"><summary>Solution</summary>[[sol-total]]<p>The attribute <code>timeout</code> limits all attempts and pauses together. There were four calls with pauses of 100, 200 and 400 ms. The next pause would have been 800 ms, and 700 + 800 is more than 1,000. So Spring did not begin it and passed on the last error. It does not interrupt a call that is running. The read timeout is still needed for that. If each call can take 500 ms, a guest may wait for up to one and a half seconds here.</p></details></div>
<div><b class="lv">Hard</b>Your fuse opens although the supplier is healthy. In the log you see that some guests ask for dishes that do not exist. Find the reason and repair it with settings only.
<details class="sol"><summary>Solution</summary>[[sol-ignore]]<p>A 404 is thrown as an exception, and the fuse counts exceptions. After four guests with a wish for pizza it would have opened, the fifth line would show <code>CallNotPermittedException</code>, and the guest who asks for idli would have got the substitute. Somebody could have switched off your shop on purpose in this way. With <code>ignore-exceptions</code> a 404 counts neither as a success nor as a failure. The dollar sign is the name that Java gives to a class inside another class. The better place for the repair would be the client itself. If it turns the 404 into an empty Optional inside of <code>run</code>, the fuse sees a normal answer, and that is what it is.</p></details></div>
</div>
''', kw=['lab', 'assignments', 'solutions', 'RestClientCustomizer', 'defaultHeader', 'parallel requests', 'virtual threads', 'retry timeout', 'ignore-exceptions', 'curl', 'time_total', 'exercise', 'PowerShell curl.exe']),
]

INFO = {'title': 'Four guards and a border', 'panels': [
    panel([['e', '📞'], ['t', '404, 502 or 500', {'b': 1, 'size': 11}]], 'The border', 'Translate in the client class.', 'A 500 only if you are broken.'),
    panel([['e', '⏳'], ['t', 'read-timeout: 500ms', {'b': 1, 'size': 10}]], 'The clock', 'There is none by default.', 'Set it on the first day.'),
    panel([['e', '🔁'], ['t', '@Retryable + key', {'b': 1, 'size': 10}]], 'The second try', 'With growing pauses.', 'A key for everything that costs money.'),
    panel([['e', '⚡'], ['t', 'limit and fuse', {'b': 1, 'size': 11}]], 'The door and the fuse', 'Few at once, none if it is hopeless.', 'An honest substitute.')],
    'remember': 'Take the builder from Boot, translate errors at the border, set a connect and a read timeout for every partner, repeat only what is harmless and only in one layer, make one key for one order, limit how many calls run at once, and use a fuse only if you have something honest to show instead.'}

REAL = [
    ['🔁', 'DynamoDB, 20 September 2015', 'Storage servers did not get their membership data in time and asked again and again. The load stayed so high that the requests had to be paused before machines could be added. <a href="https://aws.amazon.com/message/5467D2/">Summary by AWS</a>'],
    ['✖️', '243 calls for one', 'Five services in a row with three calls each multiply the load on the database by 243. The advice is to repeat at one point only. <a href="https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter">Amazon Builders\' Library</a>'],
    ['💳', 'Keys at Stripe', 'All POST requests of the first version of the API accept an idempotency key. The first answer is kept for at least 24 hours and returned for each repetition, also if it was an error 500. <a href="https://docs.stripe.com/api/idempotent_requests">Stripe documentation</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome. Your service begins to ask other services, and it learns to stay calm when they do not answer.',
        'स्वागत है। आपकी service दूसरी services से पूछना सीखेगी, और जवाब न मिलने पर शांत रहना भी।', 'ಸ್ವಾಗತ. ನಿಮ್ಮ service ಬೇರೆ services ಅನ್ನು ಕೇಳಲು ಮತ್ತು ಉತ್ತರ ಬರದಾಗ ಶಾಂತವಾಗಿರಲು ಕಲಿಯುತ್ತದೆ.', 'ସ୍ୱାଗତ। ଆପଣଙ୍କ service ଅନ୍ୟ service କୁ ପଚାରିବ ଏବଂ ଉତ୍ତର ନ ମିଳିଲେ ଶାନ୍ତ ରହିବ।',
        'مرحبًا. ستبدأ خدمتك بسؤال خدمات أخرى، وستتعلم الهدوء عندما لا تجيب.', 'Willkommen. Dein Dienst fragt jetzt andere Dienste und bleibt ruhig, wenn sie nicht antworten.'),
    say('call', 'RestClient', 'RestClient sends the request. Four hundreds are about the question, five hundreds about the partner. Translate both in the client class.',
        'RestClient request भेजता है। 4xx सवाल की गलती है, 5xx साथी की। दोनों को client class में बदलिए।', 'RestClient request ಕಳುಹಿಸುತ್ತದೆ. 4xx ಪ್ರಶ್ನೆಯ ತಪ್ಪು, 5xx ಪಾಲುದಾರನ ತಪ್ಪು.', 'RestClient request ପଠାଏ। 4xx ପ୍ରଶ୍ନର ଭୁଲ, 5xx ସାଥୀର ଭୁଲ।',
        'يرسل RestClient الطلب. أخطاء 4xx تخص السؤال وأخطاء 5xx تخص الشريك، فترجمهما في صنف العميل.', 'RestClient schickt die Anfrage. 4xx betrifft die Frage, 5xx den Partner. Übersetze beides in der Client-Klasse.'),
    say('iface', 'HTTP interfaces', 'Write an interface with the questions, and Spring writes the class. A group holds the address and the timeouts of one partner.',
        'सवालों वाला interface लिखिए, class Spring बनाएगा। Group में एक साथी का address और timeout रहता है।', 'ಪ್ರಶ್ನೆಗಳ interface ಬರೆಯಿರಿ, class ಅನ್ನು Spring ಬರೆಯುತ್ತದೆ. Group ನಲ್ಲಿ address ಮತ್ತು timeout ಇರುತ್ತವೆ.', 'ପ୍ରଶ୍ନର interface ଲେଖନ୍ତୁ, class Spring ଲେଖିବ। Group ରେ address ଓ timeout ଥାଏ।',
        'اكتب واجهة فيها الأسئلة ويكتب Spring الصنف. تحمل المجموعة عنوان الشريك ومهله.', 'Schreibe ein Interface mit den Fragen, die Klasse schreibt Spring. Eine Gruppe hält Adresse und Timeouts.'),
    say('time', 'Timeouts', 'By default the client waits without an end. Set a connect timeout and a read timeout, or one slow partner takes all your threads.',
        'Default में client हमेशा इंतज़ार करता है। Connect और read timeout रखिए, वरना सारे threads फँस जाएँगे।', 'Default ನಲ್ಲಿ client ಕೊನೆಯಿಲ್ಲದೆ ಕಾಯುತ್ತದೆ. Connect ಮತ್ತು read timeout ಇಡಿ.', 'Default ରେ client ଶେଷ ନଥାଇ ଅପେକ୍ଷା କରେ। Connect ଓ read timeout ରଖନ୍ତୁ।',
        'ينتظر العميل افتراضيًا بلا نهاية. ضع مهلة للاتصال ومهلة للقراءة وإلا أخذ شريك بطيء كل خيوطك.', 'Ohne Einstellung wartet der Client endlos. Setze einen Connect- und einen Read-Timeout.'),
    say('retry', 'Retries', 'Repeat only what is harmless, with growing pauses and in one layer. For a payment send the same key with each attempt.',
        'वही दोहराइए जो सुरक्षित है, बढ़ते अंतर के साथ और एक ही layer में। Payment में हर बार वही key भेजिए।', 'ಹಾನಿ ಇಲ್ಲದ್ದನ್ನು ಮಾತ್ರ ಮರು ಪ್ರಯತ್ನಿಸಿ. Payment ಗೆ ಪ್ರತಿ ಬಾರಿ ಅದೇ key ಕಳುಹಿಸಿ.', 'କ୍ଷତି ନଥିବା କାମ ହିଁ ପୁଣି କରନ୍ତୁ। Payment ପାଇଁ ପ୍ରତିଥର ସେହି key ପଠାନ୍ତୁ।',
        'كرر فقط ما لا يضر، بفترات متزايدة وفي طبقة واحدة. وللدفع أرسل المفتاح نفسه مع كل محاولة.', 'Wiederhole nur Harmloses, mit wachsenden Pausen und in einer Schicht. Bei Zahlungen immer mit demselben Schlüssel.'),
    say('limit', 'Limits', 'A concurrency limit is a sign at the door. The rest either waits for a place or is refused at once.',
        'Concurrency limit दरवाज़े पर लगा board है। बाकी या तो इंतज़ार करते हैं या तुरंत मना हो जाते हैं।', 'Concurrency limit ಬಾಗಿಲ ಮೇಲಿನ ಫಲಕ. ಉಳಿದವರು ಕಾಯುತ್ತಾರೆ ಅಥವಾ ತಕ್ಷಣ ನಿರಾಕರಿಸಲ್ಪಡುತ್ತಾರೆ.', 'Concurrency limit ହେଉଛି ଦୁଆରର ଫଳକ। ବାକି ଲୋକ ଅପେକ୍ଷା କରନ୍ତି କିମ୍ବା ମନା ହୁଅନ୍ତି।',
        'حد التزامن لافتة على الباب، والباقون إما ينتظرون مكانًا أو يُرفضون فورًا.', 'Ein Limit ist ein Schild an der Tür. Der Rest wartet oder wird sofort abgewiesen.'),
    say('breaker', 'Circuit breaker', 'A circuit breaker opens when too many calls fail, answers with a substitute, and tests later whether the partner is back.',
        'बहुत calls fail हों तो circuit breaker खुलता है, विकल्प देता है और बाद में जाँचता है।', 'ಹೆಚ್ಚು calls ವಿಫಲವಾದರೆ circuit breaker ತೆರೆಯುತ್ತದೆ, ಬದಲಿ ಉತ್ತರ ಕೊಡುತ್ತದೆ.', 'ଅଧିକ call ବିଫଳ ହେଲେ circuit breaker ଖୋଲେ ଓ ବିକଳ୍ପ ଉତ୍ତର ଦିଏ।',
        'يفتح القاطع عندما تفشل نداءات كثيرة، ويجيب ببديل، ثم يختبر لاحقًا هل عاد الشريك.', 'Die Sicherung öffnet bei zu vielen Fehlern, gibt einen Ersatz und prüft später, ob der Partner zurück ist.'),
    say('test', 'Tests', 'Test most answers on paper with RestClientTest, and test the clock with a small real server that keeps silent.',
        'ज़्यादातर जवाब RestClientTest से जाँचिए, और timeout एक चुप रहने वाले असली server से।', 'ಹೆಚ್ಚಿನ ಉತ್ತರಗಳನ್ನು RestClientTest ನಿಂದ, timeout ಅನ್ನು ಮೌನವಾಗಿರುವ server ನಿಂದ ಪರೀಕ್ಷಿಸಿ.', 'ଅଧିକାଂଶ ଉତ୍ତର RestClientTest ରେ, timeout ଏକ ଚୁପ୍ ରହୁଥିବା server ରେ ପରଖନ୍ତୁ।',
        'اختبر معظم الإجابات على الورق مع RestClientTest، واختبر المهلة بخادم حقيقي صغير صامت.', 'Teste die meisten Antworten mit RestClientTest auf dem Papier und die Uhr mit einem kleinen Server, der schweigt.'),
    say('lab', 'Lab', 'Build a client that keeps calm, and then try the four assignments.',
        'एक शांत client बनाइए, फिर चार assignments आज़माइए।', 'ಶಾಂತವಾದ client ನಿರ್ಮಿಸಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'ଏକ ଶାନ୍ତ client ତିଆରି କରନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'ابنِ عميلًا هادئًا ثم جرّب التمارين الأربعة.', 'Baue einen Client, der ruhig bleibt, und probiere dann die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'The supplier answers 404 and your client does not catch anything. What does your guest get?', ['500', '404', '200 with an empty body', '502'], 0, 'What does Spring MVC do with an unknown exception?', 'retrieve() throws HttpClientErrorException.NotFound, and nobody handles it, so it becomes 500. The 404 of the supplier is not passed on by itself, and neither is it turned into 502.'),
    quiz('e', 'You set no timeouts at all. How long does the RestClient of this page wait for an answer?', ['Without an end', '1 second', '30 seconds', '2 minutes'], 0, 'The three seconds in the first run.', 'Boot sets nothing by default, and the HTTP client of the JDK has no limit of its own. The 30 seconds belong to the connection pool of the database.'),
    quiz('e', '@Retryable(maxRetries = 3). How often is the method called at most?', ['4 times', '3 times', '2 times', '9 times'], 0, 'The first call is not a repetition.', 'One first call and three repetitions. Three would be right if the number counted calls. Nine would be two layers with three calls each.'),
    quiz('e', 'What is the state "open" of a circuit breaker?', ['No call goes out, the substitute answers', 'All calls go through', 'One call goes through as a test', 'The breaker is switched off'], 0, 'Think of electricity.', 'An open circuit carries no current. All calls go through when it is closed. The single test belongs to half open.'),
    quiz('m', 'Why does the text use uri("/stock/{dish}", dish) and not uri("/stock/" + dish)?', ['The value is encoded, so a question mark cannot start parameters', 'It is faster', 'Only this form can return JSON', 'The plus sign is not allowed in a method call'], 0, 'What did the supplier see for Idli?admin=true?', 'With the template it stays one name. With the plus sign a guest could add parameters or change the path. Speed and JSON have nothing to do with it.'),
    quiz('m', 'A payment ran into a timeout. What do you know?', ['Nothing, it may have been booked or not', 'It was not booked', 'It was booked, only the answer is missing', 'The bank is broken'], 0, 'Two different things can get lost.', 'The request or the answer may have been lost, and both look the same. Only a question to the bank or a repetition with the same key tells you.'),
    quiz('m', 'Where must the idempotency key be created?', ['Once for the order, before the method that is repeated', 'Inside the method with @Retryable', 'At the bank', 'In the browser, new for each click'], 0, 'All attempts must carry the same one.', 'Inside the method each attempt would get a new key. The bank cannot know which attempts belong together. A new key for each click would turn a double click into two orders.'),
    quiz('m', 'A partner sells 100 calls a minute. Does @ConcurrencyLimit(3) keep you within this?', ['No, three threads can make many more calls in a minute', 'Yes, because 3 is less than 100', 'Yes, but only with REJECT', 'No, because it works only for databases'], 0, 'How long does one call take?', 'At 50 ms for a call three threads make 3,600 in a minute. The annotation limits how many run at the same time. For a number in a minute you need a rate limiter.'),
    quiz('m', 'All tests with @RestClientTest are green, and in production calls hang for minutes. Why did no test notice?', ['No real HTTP client took part, so there was no clock', 'The tests used the wrong port', 'MockRestServiceServer sets a timeout by itself', 'The tests ran without JSON'], 0, 'Paper answers immediately.', 'The request is caught before the network. A server that keeps silent, as in the last program, shows it. JSON is part of this slice, and no port is used.'),
    quiz('h', 'Each of five services in a row makes up to 3 calls. The database at the end is down. How should you change it?', ['Only one service repeats, the others pass the error on', 'All services repeat with longer pauses', 'The database service repeats 10 times and the others too', 'All services get longer timeouts'], 0, 'What do the numbers do from layer to layer?', '3 × 3 × 3 × 3 × 3 = 243 calls for one click. Longer pauses spread the calls but do not make them fewer, and longer timeouts keep more threads waiting.'),
    quiz('h', 'The breaker from this page wraps the call with run(call, substitute). You put @Retryable on the method that calls run. How often is the call repeated when it fails?', ['Never, the substitute turns the error into an answer', '3 times', 'Until the breaker opens', 'Once'], 0, 'What does the retry see?', 'It sees a normal return value and has no reason to repeat. The retry has to be inside, around the call itself.'),
    quiz('h', '50 requests a second need a partner who takes 0.1 s. One day he takes 10 s. There are 200 threads and no timeout. What happens?', ['After 4 seconds all threads wait, also for other pages', 'Nothing, because 50 is less than 200', 'Only the pages with this partner become slow', 'After 10 seconds all threads wait'], 0, 'Threads in use = requests a second × seconds each one waits.', '50 × 10 = 500 threads would be needed. Every second 50 are taken, so 200 are gone after 4. Other pages need a thread as well.'),
])

CALC = [
    calc('e', 'maxRetries = 5. Each call fails after 200 ms. How many ms do the calls alone take, without the pauses?', '1200', 'Count the first call too.', ['<span class="eq">1 + 5 = 6 calls</span>', '<span class="eq">6 × 200 = 1,200 ms</span>']),
    calc('e', 'Four services in a row each make up to 2 calls. How many calls can one click make at the end?', '16', 'Multiply through the layers.', ['<span class="eq">2 × 2 × 2 × 2 = 16</span>']),
    calc('m', 'delay = 200, multiplier = 3, maxDelay = 1000, maxRetries = 4, no jitter. How many ms do the pauses take together if all calls fail?', '2800', 'Write down the pauses and cut each at maxDelay.', ['Pauses: 200, 600, then 1,800 is cut to 1,000, and once more 1,000', '<span class="eq">200 + 600 + 1,000 + 1,000 = 2,800</span>']),
    calc('m', '30 requests a second need a partner. The timeout is 1.5 s, and the partner no longer answers. How many threads wait at the same time?', '45', 'Requests a second × seconds each one waits.', ['<span class="eq">30 × 1.5 = 45</span>']),
    calc('m', '25 calls arrive at once at a method with @ConcurrencyLimit(4), and each takes 300 ms. After how many ms is the last one done?', '2100', 'How many groups are there?', ['<span class="eq">25 / 4 = 6.25, so 7 groups</span>', '<span class="eq">7 × 300 = 2,100 ms</span>']),
    calc('h', 'A page calls two partners one after the other. The first has a read timeout of 400 ms and one retry after a pause of 100 ms. The second has a timeout of 300 ms and no retry. What is the longest time in ms, if connecting takes no time and the page goes on after a failure?', '1200', 'Add up the worst case of both.', ['First partner: <span class="eq">400 + 100 + 400 = 900</span>', 'Second partner: <span class="eq">300</span>', '<span class="eq">900 + 300 = 1,200 ms</span>']),
    calc('h', 'A partner allows 24 calls at the same time. You run 6 copies of your service, and during a release there are 2 more for a short time. What is the highest limit for each copy that is always safe?', '3', 'Take the largest number of copies.', ['<span class="eq">6 + 2 = 8 copies</span>', '<span class="eq">24 / 8 = 3</span>']),
]

T = {
    'slug': 'java-spring-clients', 'title': 'Calling other services and surviving their bad days', 'short': 'Clients and resilience', 'emoji': '📞', 'module': MODULE, 'minutes': 110, 'added': '2026-12-25', 'spring': True,
    'lead': 'Until now your service only answered. In this chapter it picks up the phone itself. It asks a supplier and a bank, and it learns what to do when they say no, when they are slow and when nobody answers at all. The calls take a few lines. The rest of the chapter is about keeping your own house open while the neighbour has trouble.',
    'desc': 'HTTP clients and resilience in Spring Boot 4.2: RestClient and the translation of status codes, HTTP interfaces with groups, connect and read timeouts, @Retryable with backoff and jitter, idempotency keys, @ConcurrencyLimit, circuit breakers with Spring Cloud 2026.0 and Resilience4j, protection against SSRF, and tests with @RestClientTest and a silent server. Every output comes from a real run.',
    'summary': 'RestClient, HTTP interfaces, timeouts, retries with idempotency keys, concurrency limits, circuit breakers with Spring Cloud and tests for clients, with a lab, assignments and solutions.',
    'keywords': ['RestClient', 'HTTP interface', 'timeout', '@Retryable', 'exponential backoff', 'idempotency key', '@ConcurrencyLimit', 'circuit breaker', 'Resilience4j', 'Spring Cloud', 'bulkhead', 'SSRF', 'MockRestServiceServer'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
