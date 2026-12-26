# Chapter 39: tests for a Spring Boot service. A unit test without Spring, @WebMvcTest with MockMvcTester and what is in a
# slice, what a mock can hide, @DataJpaTest on a real PostgreSQL, @SpringBootTest on a real port with RestTestClient and why
# nothing is rolled back there, the context cache, and Testcontainers (shown, since the build machine has no Docker).
# Checked in December 2026: the Boot 4.2.1 and Framework 7.1.1 reference on testing, the Boot 4.0 migration guide, the
# CrowdStrike root cause analysis of 6 August 2024 and the NASA report on Mars Climate Orbiter. Every test run on the page is real.
from kit import part, show, say, quiz, calc, panel, boot, mvn, shell
from springkit import MODULE, pom, app_main, spread

S = 'src/main/java/com/example/shop/'
U = 'src/test/java/com/example/shop/'
B = 'org.springframework.boot:'
WEB = ['spring-boot-starter-webmvc', 'spring-boot-starter-validation', 'spring-boot-starter-data-jpa', 'spring-boot-starter-flyway',
       'org.flywaydb:flyway-database-postgresql', 'org.postgresql:postgresql']
TESTS = [B + 'spring-boot-starter-webmvc-test::test', B + 'spring-boot-starter-data-jpa-test::test', B + 'spring-boot-starter-flyway-test::test']
POM = pom('shop', WEB + TESTS)
YAML = '''spring:
  application:
    name: shop
  datasource:
    url: jdbc:postgresql://localhost:5432/shop
    username: app
    password: secret
  jpa:
    open-in-view: false
    hibernate:
      ddl-auto: validate
'''

V1 = '''create table dish (
  id    bigint generated always as identity primary key,
  name  text not null unique,
  price integer not null check (price > 0)
);
insert into dish (name, price) values ('Idli', 60), ('Masala dosa', 120), ('Butter chicken', 280);
'''

DISH = '''package com.example.shop;

import jakarta.persistence.*;

@Entity
public class Dish {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String name;
    private int price;

    protected Dish() {}

    public Dish(String name, int price) {
        this.name = name;
        this.price = price;
    }

    public Long getId() { return id; }
    public String getName() { return name; }
    public int getPrice() { return price; }
    public void setPrice(int price) { this.price = price; }
}
'''

REPO = '''package com.example.shop;

import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.NativeQuery;

public interface DishRepository extends JpaRepository<Dish, Long> {

    Optional<Dish> findByName(String name);

    List<Dish> findByPriceLessThanOrderByPrice(int price);

    @Modifying
    @NativeQuery("insert into dish (name, price) values (?1, ?2) on conflict (name) do nothing")
    int addIfMissing(String name, int price);
}
'''

PRICE = '''package com.example.shop;

import java.time.Clock;
import java.time.LocalTime;
import org.springframework.stereotype.Service;

@Service
public class PriceService {

    private final DishRepository dishes;
    private final Clock clock;

    public PriceService(DishRepository dishes, Clock clock) {
        this.dishes = dishes;
        this.clock = clock;
    }

    /** The price of an order in rupees. Between 15:00 and 18:00 it is 20 percent less. */
    public int priceOf(String dish, int quantity) {
        int price = dishes.findByName(dish).orElseThrow(() -> new UnknownDishException(dish)).getPrice();
        int sum = price * quantity;
        int hour = LocalTime.now(clock).getHour();
        return hour >= 15 && hour < 18 ? sum - sum * 20 / 100 : sum;
    }
}
'''

UNKNOWN = '''package com.example.shop;

public class UnknownDishException extends RuntimeException {
    public UnknownDishException(String dish) {
        super("There is no dish called " + dish);
    }
}
'''

CTRL = '''package com.example.shop;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.*;

@RestController
public class PriceController {

    public record Question(@NotBlank String dish, @Min(1) int quantity) {}
    public record Answer(String dish, int quantity, int total) {}

    private final PriceService prices;

    public PriceController(PriceService prices) {
        this.prices = prices;
    }

    @PostMapping("/price")
    public Answer price(@Valid @RequestBody Question q) {
        return new Answer(q.dish(), q.quantity(), prices.priceOf(q.dish(), q.quantity()));
    }

    @ExceptionHandler
    ProblemDetail unknown(UnknownDishException e) {
        return ProblemDetail.forStatusAndDetail(HttpStatus.NOT_FOUND, e.getMessage());
    }
}
'''

DISHES = '''package com.example.shop;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

@RestController
public class DishController {

    public record NewDish(String name, int price) {}

    private final DishRepository dishes;

    public DishController(DishRepository dishes) {
        this.dishes = dishes;
    }

    @PostMapping("/dishes")
    @ResponseStatus(HttpStatus.CREATED)
    public Dish add(@RequestBody NewDish d) {
        return dishes.save(new Dish(d.name(), d.price()));
    }

    @GetMapping("/dishes/count")
    public long count() {
        return dishes.count();
    }
}
'''

UNIT = '''package com.example.shop;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

import java.time.*;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class PriceServiceTest {

    DishRepository dishes = mock(DishRepository.class);

    PriceService at(String time) {
        var clock = Clock.fixed(Instant.parse("2026-12-25T" + time + ":00Z"), ZoneOffset.UTC);
        return new PriceService(dishes, clock);
    }

    @Test
    void full_price_before_three() {
        when(dishes.findByName("Idli")).thenReturn(Optional.of(new Dish("Idli", 60)));
        assertThat(at("14:59").priceOf("Idli", 3)).isEqualTo(180);
    }

    @Test
    void twenty_percent_less_from_three_to_six() {
        when(dishes.findByName("Idli")).thenReturn(Optional.of(new Dish("Idli", 60)));
        assertThat(at("15:00").priceOf("Idli", 3)).isEqualTo(144);
        assertThat(at("17:59").priceOf("Idli", 3)).isEqualTo(144);
        assertThat(at("18:00").priceOf("Idli", 3)).isEqualTo(180);
    }

    @Test
    void unknown_dish_is_an_error() {
        assertThatThrownBy(() -> at("12:00").priceOf("Pizza", 1))
                .isInstanceOf(UnknownDishException.class).hasMessageContaining("Pizza");
    }
}
'''

SLICE = '''package com.example.shop;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(PriceController.class)
class PriceControllerTest {

    @Autowired MockMvcTester mvc;
    @MockitoBean PriceService prices;

    @Test
    void answers_with_the_total() {
        when(prices.priceOf("Idli", 3)).thenReturn(180);
        assertThat(mvc.post().uri("/price").contentType(MediaType.APPLICATION_JSON).content("""
                {"dish": "Idli", "quantity": 3}"""))
                .hasStatusOk()
                .bodyJson().isLenientlyEqualTo("""
                {"total": 180}""");
    }

    @Test
    void refuses_quantity_zero_before_the_service_is_asked() {
        assertThat(mvc.post().uri("/price").contentType(MediaType.APPLICATION_JSON).content("""
                {"dish": "Idli", "quantity": 0}""")).hasStatus(400);
        verifyNoInteractions(prices);
    }

    @Test
    void unknown_dish_is_404_with_a_reason() {
        when(prices.priceOf("Pizza", 1)).thenThrow(new UnknownDishException("Pizza"));
        assertThat(mvc.post().uri("/price").contentType(MediaType.APPLICATION_JSON).content("""
                {"dish": "Pizza", "quantity": 1}"""))
                .hasStatus(404)
                .bodyJson().extractingPath("$.detail").isEqualTo("There is no dish called Pizza");
    }
}
'''

FORGET = '''package com.example.shop;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(PriceController.class)
class ForgetfulTest {

    @Autowired MockMvcTester mvc;
    @MockitoBean PriceService prices;

    String ask(String dish) throws Exception {
        return mvc.post().uri("/price").contentType(MediaType.APPLICATION_JSON)
                .content("{\\"dish\\": \\"" + dish + "\\", \\"quantity\\": 3}").exchange().getResponse().getContentAsString();
    }

    @Test
    void the_actor_knows_one_line() throws Exception {
        when(prices.priceOf("Idli", 3)).thenReturn(180);
        System.out.println("asked for Idli:  " + ask("Idli"));
        System.out.println("asked for idli:  " + ask("idli"));
        System.out.println("asked for Pizza: " + ask("Pizza"));
        verify(prices, times(3)).priceOf(anyString(), eq(3));
    }

    @Test
    void the_next_test_gets_a_fresh_actor() throws Exception {
        System.out.println("next test, Idli: " + ask("Idli"));
    }
}
'''

DATA = '''package com.example.shop;

import static org.assertj.core.api.Assertions.*;

import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase.Replace;

@DataJpaTest
@AutoConfigureTestDatabase(replace = Replace.NONE)
class DishRepositoryTest {

    @Autowired DishRepository dishes;
    @Autowired EntityManager em;

    @BeforeEach
    void every_test_begins_with_the_three_dishes_of_the_migration() {
        assertThat(dishes.count()).isEqualTo(3);
    }

    @Test
    void cheap_dishes_come_sorted_by_price() {
        assertThat(dishes.findByPriceLessThanOrderByPrice(200)).extracting(Dish::getName)
                .containsExactly("Idli", "Masala dosa");
    }

    @Test
    void add_if_missing_adds_only_once() {
        assertThat(dishes.addIfMissing("Vada", 40)).isEqualTo(1);
        assertThat(dishes.addIfMissing("Vada", 45)).isZero();
        assertThat(dishes.findByName("Vada").orElseThrow().getPrice()).isEqualTo(40);
    }

    @Test
    void a_price_of_zero_seems_fine_when_nothing_is_flushed() {
        assertThatCode(() -> dishes.findByName("Idli").orElseThrow().setPrice(0)).doesNotThrowAnyException();
    }

    @Test
    void a_price_of_zero_is_refused_by_the_table() {
        dishes.findByName("Idli").orElseThrow().setPrice(0);
        assertThatThrownBy(em::flush).hasMessageContaining("dish_price_check");
    }
}
'''

WHOLE = '''package com.example.shop;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.client.RestTestClient;

@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
class ShopTest {

    @Autowired RestTestClient client;

    @Test
    void price_through_every_layer() {
        client.post().uri("/price").contentType(MediaType.APPLICATION_JSON).body("""
                {"dish": "Masala dosa", "quantity": 1}""")
                .exchange()
                .expectStatus().isOk()
                .expectBody().jsonPath("$.dish").isEqualTo("Masala dosa");
    }

    @Test
    void unknown_dish() {
        client.post().uri("/price").contentType(MediaType.APPLICATION_JSON).body("""
                {"dish": "Pizza", "quantity": 1}""")
                .exchange()
                .expectStatus().isNotFound()
                .expectBody().jsonPath("$.detail").isEqualTo("There is no dish called Pizza");
    }
}
'''

LEAK = '''package com.example.shop;

import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.test.web.servlet.client.RestTestClient;
import org.springframework.transaction.annotation.Transactional;

@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
@Transactional
@TestMethodOrder(MethodOrderer.OrderAnnotation.class)
class LeakTest {

    @Autowired RestTestClient client;

    @Test @Order(1)
    void adds_vada() {
        client.post().uri("/dishes").body(new DishController.NewDish("Vada", 40)).exchange().expectStatus().isCreated();
    }

    @Test @Order(2)
    void still_three_dishes() {
        client.get().uri("/dishes/count").exchange().expectBody(Long.class).isEqualTo(3L);
    }
}
'''

MAIN = app_main('com.example.shop', 'ShopApplication', '\nimport java.time.Clock;\nimport org.springframework.context.annotation.Bean;', '', """

    @Bean
    Clock clock() {
        return Clock.systemDefaultZone();
    }""")
APP = {'pom.xml': POM, S + 'ShopApplication.java': MAIN, S + 'PriceService.java': PRICE, S + 'PriceController.java': CTRL, S + 'DishController.java': DISHES,
       S + 'Dish.java': DISH, S + 'DishRepository.java': REPO, S + 'UnknownDishException.java': UNKNOWN,
       'src/main/resources/application.yaml': YAML, 'src/main/resources/db/migration/V1__dishes.sql': V1}

SHORT_LOG = '''<configuration>
  <appender name="CONSOLE" class="ch.qos.logback.core.ConsoleAppender">
    <encoder><pattern>%-5level %logger{0} : %msg%n</pattern></encoder>
  </appender>
  <root level="INFO"><appender-ref ref="CONSOLE"/></root>
</configuration>
'''
LOGB = {'src/test/resources/logback-test.xml': SHORT_LOG}

LOOK = '''package com.example.shop;

import org.springframework.context.ApplicationContext;

class Look {

    static void around(String name, ApplicationContext spring) {
        System.out.printf("%-16s %3d beans   controller: %-3s  service: %-3s  repository: %-3s%n", name, spring.getBeanDefinitionCount(),
                has(spring, PriceController.class), has(spring, PriceService.class), has(spring, DishRepository.class));
    }

    static String has(ApplicationContext spring, Class<?> type) {
        return spring.getBeanNamesForType(type).length > 0 ? "yes" : "no";
    }
}
'''


def look(cls, imports, annotations, extra=''):
    return f'''package com.example.shop;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
{imports}
import org.springframework.context.ApplicationContext;{extra and chr(10) + 'import org.springframework.test.context.bean.override.mockito.MockitoBean;'}

{annotations}
class {cls} {{

    @Autowired ApplicationContext spring;{extra}

    @Test
    void look() {{
        Look.around("{annotations.split('(')[0].split(chr(10))[0]}", spring);
    }}
}}
'''


I_WEB = 'import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;'
I_DATA = 'import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;\nimport org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;\nimport org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase.Replace;'
I_ALL = 'import org.springframework.boot.test.context.SpringBootTest;'
A_LOOK = look('ASliceTest', I_WEB, '@WebMvcTest(PriceController.class)', '\n    @MockitoBean PriceService prices;')
B_LOOK = look('BDataTest', I_DATA, '@DataJpaTest\n@AutoConfigureTestDatabase(replace = Replace.NONE)')
C_LOOK = look('CWholeTest', I_ALL, '@SpringBootTest')

NOACTOR = SLICE.split('    @MockitoBean')[0].replace('import org.springframework.http.MediaType;\n', '').replace('import org.springframework.test.context.bean.override.mockito.MockitoBean;\n', '').replace('import static org.assertj.core.api.Assertions.assertThat;\nimport static org.mockito.Mockito.*;\n\n', '') + '''
    @Test
    void starts() {}
}
'''


def empty(cls, annotation, body='', imports=''):
    return f'''package com.example.shop;

import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;{imports}

{annotation}
class {cls} {{
{body}
    @Test
    void starts() {{}}
}}
'''


CACHE = {
    U + 'ATest.java': empty('ATest', '@SpringBootTest'),
    U + 'BTest.java': empty('BTest', '@SpringBootTest'),
    U + 'CTest.java': empty('CTest', '@SpringBootTest(properties = "shop.tables=12")'),
    U + 'DTest.java': empty('DTest', '@SpringBootTest', '    @MockitoBean PriceService prices;\n', '\nimport org.springframework.test.context.bean.override.mockito.MockitoBean;'),
    U + 'ETest.java': empty('ETest', '@SpringBootTest'),
}

# the solutions
ANYBUG = CTRL.replace('prices.priceOf(q.dish(), q.quantity())', 'prices.priceOf(q.dish(), 1)')
ANY = SLICE.split('    @Test')[0].replace('class PriceControllerTest', 'class QuantityTest') + '''    void ask() {
        assertThat(mvc.post().uri("/price").contentType(MediaType.APPLICATION_JSON).content("""
                {"dish": "Idli", "quantity": 3}""")).hasStatusOk().bodyJson().extractingPath("$.total").isEqualTo(180);
    }

    @Test
    void with_any_number() {
        when(prices.priceOf(anyString(), anyInt())).thenReturn(180);
        ask();
    }

    @Test
    void with_the_number_from_the_request() {
        when(prices.priceOf("Idli", 3)).thenReturn(180);
        ask();
    }
}
'''
JSON = '''package com.example.shop;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.json.JsonTest;
import org.springframework.boot.test.json.JacksonTester;

@JsonTest
class AnswerJsonTest {

    @Autowired JacksonTester<PriceController.Answer> answers;
    @Autowired JacksonTester<PriceController.Question> questions;

    @Test
    void the_names_in_the_answer_are_part_of_the_contract() throws Exception {
        assertThat(answers.write(new PriceController.Answer("Idli", 3, 180))).isStrictlyEqualToJson("""
                {"dish": "Idli", "quantity": 3, "total": 180}""");
    }

    @Test
    void an_unknown_key_in_the_question_is_ignored() throws Exception {
        assertThat(questions.parseObject("""
                {"dish": "Idli", "quantity": 3, "table": 7}""")).isEqualTo(new PriceController.Question("Idli", 3));
    }
}
'''
CLEAN = LEAK.replace('''@Transactional
''', '').replace('import org.springframework.transaction.annotation.Transactional;\n', '').replace('import org.springframework.test.web.servlet.client.RestTestClient;\n', 'import org.springframework.jdbc.core.simple.JdbcClient;\nimport org.springframework.test.web.servlet.client.RestTestClient;\n').replace('class LeakTest', 'class CleanTest').replace('''    @Autowired RestTestClient client;
''', '''    @Autowired RestTestClient client;
    @Autowired JdbcClient sql;

    @BeforeEach
    void only_the_three_dishes_of_the_migration() {
        sql.sql("delete from dish where name not in ('Idli', 'Masala dosa', 'Butter chicken')").update();
    }
''')
BASE = '''package com.example.shop;

import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;

@SpringBootTest(properties = "shop.tables=12")
abstract class WholeShop {

    @MockitoSpyBean PriceService prices;
}
'''


def child(cls):
    return f'''package com.example.shop;

import org.junit.jupiter.api.Test;

class {cls} extends WholeShop {{

    @Test
    void starts() {{}}
}}
'''


R = r'^\[(?:INFO|ERROR)\] Tests run:.* -- in '
RUN = 'test -Dsurefire.runOrder=alphabetical'
CODES = {
    'app': boot(APP, [mvn('-q compile')], 'The shop that gets its tests', keep=[S + 'PriceService.java', S + 'PriceController.java'],
        notes={S + 'PriceService.java': [('Clock clock', 'The service does not look at the clock of the machine by itself. Somebody hands it a clock, and in a test this is one that stands still.'),
                                         ('orElseThrow', 'A dish that is not in the table ends here with our own exception.'),
                                         ('hour < 18', 'Fifteen counts, eighteen does not. Borders like these are where mistakes live.')],
               S + 'PriceController.java': [('@Min(1) int quantity', 'The rule is checked before the method runs, as in chapter 4.'),
                                            ('prices.priceOf(q.dish(), q.quantity())', 'The controller only passes on. It does not calculate.'),
                                            ('@ExceptionHandler', 'The exception of the service becomes a 404 with a reason.')]}, pg='shop'),
    'unit': boot({**APP, U + 'PriceServiceTest.java': UNIT}, [mvn('test', keep=R)], 'Three tests without Spring', keep=[U + 'PriceServiceTest.java'],
        notes={U + 'PriceServiceTest.java': [('mock(DishRepository.class)', 'An actor who plays the repository. No database is needed.'),
                                            ('Clock.fixed', 'A clock that always shows the same moment.'),
                                            ('new PriceService(dishes, clock)', 'An ordinary constructor call. Spring takes no part in this test.'),
                                            ('at("15:00")', 'The first minute with the lower price.'),
                                            ('at("18:00")', 'The first minute without it.'),
                                            ('assertThatThrownBy', 'The error is a result too, so it gets a test.')]}, pg='shop'),
    'unitbad': boot({**APP, S + 'PriceService.java': PRICE.replace('hour < 18', 'hour <= 18'), U + 'PriceServiceTest.java': UNIT},
        [shell("grep -n 'hour <' src/main/java/com/example/shop/PriceService.java", shown="grep -n 'hour <' PriceService.java"),
         mvn('test', fail=True, keep=R + r'|^(expected|Expecting|\s*but was|\s*expected)|^\[ERROR\]\s+PriceServiceTest|^ *\d+$')], 'One sign wrong in the service', keep=[], pg='shop'),
    'slice': boot({**APP, U + 'PriceControllerTest.java': SLICE}, [mvn('test', keep=R)], 'The counter alone, with an actor in the kitchen', keep=[U + 'PriceControllerTest.java'],
        notes={U + 'PriceControllerTest.java': [('@WebMvcTest(PriceController.class)', 'Start Spring, but only what belongs to the web, and of our controllers only this one.'),
                                               ('MockMvcTester mvc', 'Sends requests through Spring MVC without a network. Boot puts it into the slice.'),
                                               ('@MockitoBean', 'Spring gets a Mockito mock as the bean for this type. In Boot 3 this was @MockBean, which is gone.'),
                                               ('thenReturn(180)', 'The line of the actor: for Idli and 3 he says 180.'),
                                               ('isLenientlyEqualTo', 'The answer may have more keys than these. A strict comparison is possible as well.'),
                                               ('verifyNoInteractions', 'The request was turned away before anybody asked the service.'),
                                               ('thenThrow', 'The actor can also have bad news.')]}, pg='shop'),
    'beans': boot({**APP, **LOGB, U + 'Look.java': LOOK, U + 'ASliceTest.java': A_LOOK, U + 'BDataTest.java': B_LOOK, U + 'CWholeTest.java': C_LOOK},
        [mvn(RUN, keep=r'beans   |Started \w+Test in')], 'What each kind of test puts into the container', keep=[U + 'Look.java', U + 'ASliceTest.java'], pg='shop'),
    'noactor': boot({**APP, **LOGB, U + 'PriceControllerTest.java': NOACTOR}, [mvn('test', fail=True, keep=r'^(Parameter 0|Description|Action|Consider)|' + R)],
        'The slice without the actor', keep=[], pg='shop'),
    'forget': boot({**APP, U + 'ForgetfulTest.java': FORGET}, [mvn('test', keep=r'^(asked|next)|' + R)], 'An actor who knows one line', keep=[U + 'ForgetfulTest.java'], pg='shop'),
    'nodb': boot({**APP, **LOGB, U + 'DishRepositoryTest.java': DATA.replace('@AutoConfigureTestDatabase(replace = Replace.NONE)\n', '')},
        [mvn('test', fail=True, keep=r'^Caused by: java.lang.IllegalStateException|' + R)], 'A data slice that wants its own database', keep=[], pg='shop'),
    'data': boot({**APP, **LOGB, U + 'DishRepositoryTest.java': DATA}, [mvn('test', keep=r'FlywayExecutor|DbMigrate : Succ|Started|' + R)], 'The archive alone, on a real PostgreSQL', keep=[U + 'DishRepositoryTest.java'],
        notes={U + 'DishRepositoryTest.java': [('@DataJpaTest', 'Repositories, Hibernate, Flyway and the data source. No controller and no service.'),
                                              ('Replace.NONE', 'Take the database from application.yaml and do not replace it.'),
                                              ('isEqualTo(3)', 'Checked before every test. If one test left something behind, the next one would stop here.'),
                                              ('isEqualTo(1)', 'One row was added.'),
                                              ('isZero()', 'The second time the database refused quietly, which is what on conflict asks for.'),
                                              ('doesNotThrowAnyException', 'Green, and wrong. Nothing was sent to the database yet.'),
                                              ('em::flush', 'Now Hibernate sends the update, and the check of the table answers.')]}, pg='shop'),
    'h2': boot({**APP, **LOGB, 'pom.xml': pom('shop', WEB + TESTS + ['com.h2database:h2::test']), U + 'DishRepositoryTest.java': DATA.replace('@AutoConfigureTestDatabase(replace = Replace.NONE)\n', '')},
        [mvn('test', fail=True, keep=r'FlywayExecutor|^\[ERROR\]   DishRepositoryTest|^  "could not execute|' + R)], 'The same tests on H2', keep=[], pg='shop'),
    'whole': boot({**APP, U + 'ShopTest.java': WHOLE}, [mvn('test', keep=R)], 'The whole house on a real port', keep=[U + 'ShopTest.java'],
        notes={U + 'ShopTest.java': [('WebEnvironment.RANDOM_PORT', 'Tomcat starts and takes any free port, so that two builds on one machine do not meet.'),
                                    ('@AutoConfigureRestTestClient', 'Boot builds a client that already knows this port. Since Boot 4 you have to ask for it.'),
                                    ('RestTestClient client', 'New in Spring Framework 7. The same client works against a mock and against a real server.'),
                                    ('.exchange()', 'The request goes over the network of your machine.'),
                                    ('jsonPath("$.dish")', 'We do not check the total here, because it depends on the time of day.')]}, pg='shop'),
    'leak': boot({**APP, U + 'LeakTest.java': LEAK}, [mvn('test', fail=True, keep=r'^\[ERROR\]   LeakTest|' + R)], 'A rollback that does not reach the server', keep=[U + 'LeakTest.java'], pg='shop'),
    'cache': boot({**APP, **LOGB, **CACHE}, [mvn(RUN, keep=r'Started \w+Test in|' + R)], 'Five test classes, how many starts', keep=[U + 'ATest.java', U + 'CTest.java', U + 'DTest.java'], pg='shop'),
    'sol-any': boot({**APP, S + 'PriceController.java': ANYBUG, U + 'QuantityTest.java': ANY},
        [shell("grep -n 'priceOf' src/main/java/com/example/shop/PriceController.java", shown="grep -n 'priceOf' PriceController.java"), mvn('test', fail=True, keep=r'^\[ERROR\]   QuantityTest|^\[ERROR\] com.*<<<|' + R)],
        'A controller that forgets the quantity', keep=[U + 'QuantityTest.java'], pg='shop'),
    'sol-json': boot({**APP, U + 'AnswerJsonTest.java': JSON}, [mvn('test', keep=R)], 'The JSON alone', keep=[U + 'AnswerJsonTest.java'], pg='shop'),
    'sol-clean': boot({**APP, U + 'CleanTest.java': CLEAN}, [mvn('test', keep=R)], 'Clean before, not after', keep=[U + 'CleanTest.java'], pg='shop'),
    'sol-base': boot({**APP, **LOGB, U + 'WholeShop.java': BASE, **{U + f'{c}Test.java': child(c + 'Test') for c in 'ABCDE'}}, [mvn(RUN, keep=r'Started \w+Test in|' + R)],
        'One wardrobe for all five', keep=[U + 'WholeShop.java', U + 'ATest.java'], pg='shop'),
}

DOCKERTEST = '''package com.example.shop;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.testcontainers.service.connection.ServiceConnection;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.testcontainers.postgresql.PostgreSQLContainer;

@SpringBootTest
@Import(DockerShopTest.Database.class)
class DockerShopTest {

    @TestConfiguration(proxyBeanMethods = false)
    static class Database {

        @Bean
        @ServiceConnection
        PostgreSQLContainer postgres() {
            return new PostgreSQLContainer("postgres:16.16");
        }
    }

    @Autowired DishRepository dishes;

    @Test
    void the_migration_ran_in_a_fresh_database() {
        assertThat(dishes.count()).isEqualTo(3);
    }
}
'''
CODES['docker'] = boot({**APP, **LOGB, 'pom.xml': pom('shop', WEB + TESTS + [B + 'spring-boot-testcontainers::test', 'org.testcontainers:testcontainers-postgresql::test']), U + 'DockerShopTest.java': DOCKERTEST},
    [mvn('-q test-compile'), mvn('test', fail=True, keep=r'APPLICATION FAILED|^(Description|Action|Could not find|Make sure)|^    - (Ensure|If|Review)|' + R)],
    'A test that brings its own PostgreSQL', keep=[U + 'DockerShopTest.java'],
    notes={U + 'DockerShopTest.java': [('@Import(DockerShopTest.Database.class)', 'Other test classes can import the same configuration and share the database.'),
                                      ('@TestConfiguration', 'Extra beans for tests. The application itself never sees them.'),
                                      ('@ServiceConnection', 'Boot asks the container for its address, port, user and password and uses these instead of application.yaml.'),
                                      ('new PostgreSQLContainer("postgres:16.16")', 'Exactly the version of your production database, never the word latest.'),
                                      ('isEqualTo(3)', 'The migrations have run in the container, because the application started normally.')]}, pg='shop')

DG = {
    'two': {'t': 'Why the rollback does not reach the server', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['test', 20, 30, 220, 60, 'the test method', {'c': 1, 'sub': 'thread main'}],
              ['tx1', 20, 190, 220, 60, 'transaction of the test', {'c': 1, 'sub': 'is empty'}],
              ['net', 340, 30, 200, 60, 'HTTP request', {'c': 2, 'sub': 'port 53817, for example'}],
              ['srv', 640, 30, 240, 60, 'Tomcat', {'c': 3, 'sub': 'a thread of its own'}],
              ['tx2', 640, 190, 240, 60, 'transaction of the server', {'c': 3, 'sub': 'insert Vada, commit'}],
              ['db', 340, 190, 200, 60, 'table dish', {'c': 4, 'sub': 'four rows'}]],
        'e': [['test', 'tx1', {'id': 'a'}], ['test', 'net', {'id': 'b'}], ['net', 'srv', {'id': 'c'}], ['srv', 'tx2', {'id': 'd'}], ['tx2', 'db', {'id': 'e'}], ['tx1', 'db', {'id': 'f'}]],
        'st': [[['test'], 'The test method starts. It carries @Transactional, so somebody expects a clean table afterwards.'],
               [['tx1', 'a'], 'Spring begins a transaction for the thread of the test. A transaction belongs to one connection, and this connection belongs to this thread.'],
               [['net', 'b'], 'The test sends a request. Only bytes go over the network. The transaction stays behind.'],
               [['srv', 'c'], 'Tomcat takes the request with a thread of its own. This thread knows nothing about a test.'],
               [['tx2', 'd'], 'The service begins its own transaction on another connection, adds Vada and commits, as it would for a guest.'],
               [['db', 'e'], 'The table now has four rows, and everybody can see them.'],
               [['tx1', 'f'], 'At the end Spring rolls back the transaction of the test. Nothing was in it, so nothing changes. Vada stays.']]},
    'crate': {'t': 'The life of a database for one test run', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['mvn', 20, 30, 190, 60, 'mvn test', {'c': 1, 'sub': 'JUnit finds the class'}],
              ['ctx', 260, 30, 190, 60, 'Spring starts', {'c': 2, 'sub': 'container bean first'}],
              ['img', 500, 30, 180, 60, 'image', {'c': 3, 'sub': 'postgres:16.16'}],
              ['box', 730, 30, 150, 60, 'container', {'c': 3, 'sub': 'a free port'}],
              ['conn', 730, 190, 150, 60, 'connection', {'c': 4, 'sub': '@ServiceConnection'}],
              ['fly', 500, 190, 180, 60, 'Flyway', {'c': 4, 'sub': 'all migrations'}],
              ['run', 260, 190, 190, 60, 'your tests', {'c': 1, 'sub': 'as many as you like'}],
              ['end', 20, 190, 190, 60, 'end of the run', {'c': 2, 'sub': 'container is removed'}]],
        'e': [['mvn', 'ctx', {'id': 'a'}], ['ctx', 'img', {'id': 'b'}], ['img', 'box', {'id': 'c'}], ['box', 'conn', {'id': 'd'}], ['conn', 'fly', {'id': 'e'}], ['fly', 'run', {'id': 'f'}], ['run', 'end', {'id': 'g'}]],
        'st': [[['mvn'], 'You start the tests as always. No database has to run yet.'],
               [['ctx', 'a'], 'Spring starts for the test class. A bean that is a container is created before all other beans.'],
               [['img', 'b'], 'The image is the packed program with everything it needs. The first time it is downloaded, later it is already there.'],
               [['box', 'c'], 'Docker makes a running container from it. PostgreSQL listens on 5432 inside, and outside it gets any free port.'],
               [['conn', 'd'], 'Boot asks the container for address, port, user and password. Your application.yaml is not used for this.'],
               [['fly', 'e'], 'The application starts normally. The database is empty, so Flyway runs every migration from the first one.'],
               [['run', 'f'], 'All test classes with the same setup share this one start, and so this one container.'],
               [['end', 'g'], 'The process ends, the wardrobe is emptied, and the container is stopped and removed. The next run begins with an empty database.']]},
}

PARTS = [
    part('spoon', '🥄', 'The tasting spoon: a test that needs no Spring', '''
<p>A cook makes a pot of soup for two hundred people. He could carry the pot into the hall, serve everybody and wait for the faces. He takes a spoon instead. After the salt he tastes, after the lemon he tastes again. Each time it takes two seconds, and when something is wrong, he knows which step it was, because it was the last one. In the evening, before the doors open, he sits down once at a table in the hall and lets himself be served a whole meal. This takes half an hour. He finds other things that way: the soup is good, but it arrives cold.</p>
<p>A <b>test</b> is a small program that calls your program, compares the result with what you expected, and raises an alarm if the two differ. The spoon is a test of a single class. The meal at the table is a test of the whole running service. You need both, and you need many of the first and few of the second. The comparison has a limit. The cook must taste every pot again by himself. A test is written once, and from then on a machine repeats it at every build, for years, also at night and also after a change by somebody who has never met you.</p>
<h3>What happens without tests</h3>
<p>Suppose a service has 30 rules, and trying one of them by hand with curl takes a minute. After each change you would have to spend half an hour, so you do not. You try the rule that you have just changed. Three weeks later somebody notices that another rule has been broken since then. Now nobody remembers the change, and between it and today lie forty others. The mistake itself is not what is expensive. The time between the mistake and its discovery is.</p>
<p>In the chapter on testing with JUnit and Mockito you wrote tests for plain Java classes. A short reminder: a method with <code>@Test</code> is one test, <code>assertThat(x).isEqualTo(y)</code> is the comparison, which is called an <b>assertion</b>, and a <b>mock</b> is a stand in object from the library Mockito that answers what you tell it. All of this stays. What is new is a question that plain Java does not have. How much of Spring should start for a test? The answer decides whether your tests take three seconds or ten minutes.</p>
<h3>The shop of this chapter</h3>
<p>We use one small service all the way. Guests ask what an order costs. The price of a dish is in a PostgreSQL table, and between 15:00 and 18:00 everything is 20 percent cheaper. These are the two classes that matter most. The entity, the repository and the migration are built as in chapters 5 and 6, so they are not printed again.</p>
[[app]]
<p>Look at the constructor of <code>PriceService</code>. It asks for a repository and for a <code>Clock</code>. The clock is an old friend from the chapter on dates, and a bean method in the main class provides the real one. It looks like a detail. It is what makes this class testable at all. If the method called <code>LocalTime.now()</code> without a clock, a test could check the cheap hours only in the afternoon, and the same test would be green at two and red at three.</p>
<h3>Three tests with an ordinary constructor call</h3>
<p>Now the spoon. The test creates the service with <code>new</code>, gives it a mock in place of the repository and a clock that stands still. No annotation of Spring appears anywhere.</p>
[[unit]]
<p>One line of output for three tests. Failures counts comparisons that did not fit, Errors counts exceptions that nobody expected, and both are 0. The whole class took 0.900 seconds, and nearly all of this was Mockito waking up, which happens once. After that such a test costs a few milliseconds, so a thousand of them are nothing to worry about.</p>
<p>Calculate one case by hand to see what is compared. At 15:00 three Idli at 60 rupees make 180. Twenty percent of 180 is 180 × 20 / 100 = 36, and 180 − 36 = 144. That is the number in the test. At 18:00 the hour is 18, the condition asks for less than 18, so the price stays at 180. The test does not repeat the formula of the service. It contains results that a person worked out. A test that calculates with the same formula would repeat the same mistake.</p>
<h3>A test must be able to fail</h3>
<p>A green test tells you something only if it would be red in the other case. So let us break the service on purpose. One sign changes, <code>&lt;</code> becomes <code>&lt;=</code>, and the cheap hours last until 18:59.</p>
[[unitbad]]
<p>One of three tests is red, and it says everything you need: the name of the rule, the line, what was expected and what came. You do not have to search. Notice where it was found. The tests at 14:59 and at noon are still green with the wrong sign. Only the value exactly on the border noticed it. When you write a rule with a number in it, test the number itself and its neighbour. Changing the code for a moment to see the test fail is a good habit, and there are tools such as PIT that do it automatically.</p>
<h3>How many of which kind</h3>
<p>The next parts bring tests that start pieces of Spring, and at last the whole service. Before that, get a feeling for the price. In the animation you decide how many tests of each kind there are. The time for one test of each kind is an assumption that fits the runs of this chapter roughly. Watch which bar grows when you double a number.</p>
<div class="viz" data-viz="jtsuite"></div>
<p>With the numbers at the start, 400 small tests need about as long as one second of waiting, and the largest part goes to starting Spring. Put 500 into the field for whole tests and 0 into the other two and look at the last step. The time does not break anything by itself, but people run slow tests less often. A team that waits twelve minutes for an answer starts to collect changes, and then it is back at the forty changes between mistake and discovery.</p>
<p>A common belief is that a test without Spring is a poor substitute for a real one. It is the other way round for everything that is calculation or decision. There it is the most exact test you can have, because it reaches every border and nothing else can disturb it. What it cannot see is everything between the classes: an address that is spelled wrong, a rule for validation that nobody switched on, a query that the database refuses. That is the job of the next parts.</p>
<p>So write the small test wherever a class decides something. Give the class its helpers through the constructor, the clock as well, and check the borders. If you need Spring to test a calculation, the calculation is in the wrong class.</p>
''', kw=['unit test', 'JUnit 6', 'AssertJ', 'Mockito', 'mock', 'Clock.fixed', 'boundary value', 'mutation testing', 'PIT', 'test pyramid', 'fast tests', 'surefire', 'assertion', 'testable code']),

    part('slice', '🍰', 'A slice of the application: the web layer alone', '''
<p>A driving school has a car with a second pair of pedals and a quiet yard. For learning to park nobody drives onto the motorway. The car is real, the steering wheel is real, the gears are real. Only the traffic is missing, because parking can be learned better without it. A plastic steering wheel in the living room would be cheaper, but it would not teach you how this car turns.</p>
<p>The controller of our shop is such a case. You could call its method like any other Java method, <code>new PriceController(service).price(question)</code>. But that is the plastic wheel. What you want to know about a controller is not in its body, which has one line. You want to know whether <code>POST /price</code> leads to it, whether the JSON becomes a <code>Question</code>, whether quantity 0 is refused, and whether the exception turns into a 404. All of this is done by Spring around your method. So the test needs Spring, but only the part that belongs to the web. The database is the motorway.</p>
<h3>What a slice is</h3>
<p>A <b>test slice</b> is a start of Spring with a filter. The annotation <code>@WebMvcTest</code> says: take the auto configurations for the web, take the controllers, the advice classes and the filters, and leave out every other class of mine, even if it carries <code>@Service</code> or <code>@Component</code>. In the brackets you name the one controller that you mean. Without a name all controllers come in, and then all of them want their helpers.</p>
<p>This leaves a gap. The controller wants a <code>PriceService</code> in its constructor, and services stay outside. Somebody must stand there. <code>@MockitoBean</code> puts a mock into the container, under the type of the field. The controller gets it like a real bean and does not notice. Older texts show <code>@MockBean</code> for this. It was <a href="https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide">removed in Boot 4.0</a>, and the successor lives in the Spring Framework itself.</p>
<p>The last piece is something that sends requests. <code>MockMvcTester</code> hands a request to the <code>DispatcherServlet</code> directly, with a method, an address, headers and a body, and gives you the response. No port is opened, and Tomcat does not run. From the point where the servlet takes over, everything is the real thing.</p>
[[slice]]
<p>Three tests are green. The first says to the actor: if you are asked for Idli and 3, say 180. Then it sends JSON and looks at the JSON that comes back. This proves four things at once, the address, the reading of the body, the call and the writing of the answer. The second sends quantity 0 and expects 400. More interesting is its last line. <code>verifyNoInteractions</code> asks the actor whether anybody spoke to him, and nobody did. The rule was applied before our method, as it should be. The third lets the actor throw our exception and checks the reason in the answer.</p>
<p>The class took 2.717 seconds, about three times as long as the small tests. Most of it is the start. If you add thirty more tests to this class, the time hardly grows, because Spring starts only once for all of them.</p>
<h3>Look into the container</h3>
<p>How do we know that the service was really left out? A test can ask the container. This helper prints how many beans there are and whether our three classes are among them. It is called from three test classes with three different annotations.</p>
[[beans]]
<p>The web slice has 131 beans, the data slice 91 and the whole application 240. The web slice says yes for the service, and this yes is the mock. It has no repository at all. The data slice is the mirror image, only the repository is there. You will meet it in the part after the next one. Do not learn the numbers. They change with every library you add. Remember that a slice is a different application, one that never runs anywhere but in your tests.</p>
<p>The three times deserve a second look. The whole application started in 0.629 seconds, faster than the slices before it. That is no secret advantage of the large test. Java had already loaded thousands of classes for the first two, and the third found them ready. Whoever compares start times must compare first starts. The part about the wardrobe comes back to this.</p>
<p>Now choose the kind of test yourself. At the beginning no actor plays the service. Watch what happens when the controller asks for him.</p>
<div class="viz" data-viz="jtslice"></div>
<p>The start failed, because the controller was in and its service was not. Switch the actor on and play again. Then try the data slice. This is what the failure looks like in a real build, when the line with <code>@MockitoBean</code> is missing.</p>
[[noactor]]
<p>The message is the same as for a forgotten <code>@Service</code> in chapter 2, and it even gives the same advice, to define a bean. Here the advice is misleading. The bean exists in your application, and the slice left it out on purpose. When a slice complains about a missing bean, ask first whether this bean belongs into the slice. If it does not, use a mock. If it does, for example a mapper of your own that the controller needs, bring it in with <code>@Import(MyMapper.class)</code>.</p>
<h3>Traps and limits</h3>
<p>The filter works on component scanning. A <code>@Bean</code> method in your main class is not scanned, it belongs to the main class, and the main class is always there. Our <code>Clock</code> is therefore part of every slice. With one clock that is harmless. If the main class also switches on other things, such as scheduling, every slice drags them along. Put such switches into configuration classes of their own.</p>
<p>If Spring Security is among your dependencies, your filter chain belongs to the web slice as well. Then a request without a login gets its 401 here too, and that is good, because chapter 7 showed how to test rules in this way. And because no real server runs, you do not see what only a server does: limits for the size of a header, compression, or what a browser makes of the answer.</p>
<p>Many teams test their controllers only through the whole application, because then nothing has to be mocked. That works, but each wrong case then needs a real cause. To see the answer for a broken database you would have to break a database. The actor simply says his line. Use the slice for the behaviour at the border: addresses, formats, refusals and the shape of errors.</p>
''', kw=['test slice', '@WebMvcTest', 'MockMvcTester', 'MockMvc', '@MockitoBean', '@MockBean removed', 'verifyNoInteractions', 'bodyJson', 'component scan filter', '@Import', 'spring-boot-starter-webmvc-test', 'UnsatisfiedDependencyException', 'getBeanDefinitionCount']),

    part('actor', '🎭', 'The actor who says what you told him', '''
<p>Before a wedding two families rehearse. The registrar is not there, so an uncle plays him. He asks the questions, the couple says yes, and everybody is content. On the day itself the real registrar asks for a document from the town of birth. Nobody has it. The rehearsal went well, but it had tested whether the couple gets along with the uncle.</p>
<p>A mock is this uncle. He does what he was told before the play, and he was told what we believe about the real one. If our belief is wrong, the test is green and the service is broken. This part shows how that looks, since it is the most frequent reason for tests that find nothing.</p>
<h3>What a mock does when nobody told it anything</h3>
<p>The next test gives the actor one line. For Idli and 3 he says 180. Then it asks for three dishes: Idli, idli in small letters, and a pizza, which is not on the menu. A second method asks for Idli again without giving the actor any line. It prints the answers and compares nothing.</p>
[[forget]]
<p>Read the lines with <i>asked for</i> first. For Idli comes 180. For idli and for Pizza comes a total of <b>0</b>, with status 200. The real service would have thrown an exception, and the guest would have seen a 404. The actor does not know what a dish is. For a method that returns <code>int</code> Mockito gives back 0 when no line fits, for a <code>boolean</code> it gives false, for an <code>Optional</code> an empty one, for a list an empty list and for most other types <code>null</code>. It does this quietly, since most tests do not care about most calls.</p>
<p>Now the line <i>next test, Idli</i>. It stands at the top, because JUnit chose to run the second method first. JUnit has a fixed order for the methods, but it is deliberately not the order in the file, and you should never rely on it. The answer is 0 as well. Spring resets each <code>@MockitoBean</code> after every test, so no line survives into the next one. This is good. Otherwise the result of a test would depend on who was on the stage before.</p>
<h3>Green over a broken controller</h3>
<p>There is a second way for a mock to hide a mistake, and it has caused real damage. When you write the line, you may say exactly what the actor listens for, or you may say anything. Mockito has <code>anyString()</code> and <code>anyInt()</code> for this. It is convenient, and the test stays green when details change. That is the trouble with it. In the animation the controller has a mistake. It always passes 1 as the quantity. Watch whether the test notices.</p>
<div class="viz" data-viz="jtactor"></div>
<p>The test was green, and a guest who orders three portions would pay for one. The actor accepted any number, so he accepted the wrong one too. Choose the line with <code>"Idli", 3</code> and play again. Now the call does not fit, the actor says 0, and the test turns red. Then switch the mistake off and see that it is green again. An exact line checks two things at once, that the controller uses the answer and that it asked the right question.</p>
<p>On 19 July 2024 a faulty file for a security program from CrowdStrike stopped Windows computers in airports, hospitals and banks all over the world. According to the <a href="https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf">root cause analysis of the company</a>, one part of the program expected 21 values and another part delivered only 20. The tests had not shown it, because for the 21st value they used a wildcard, a pattern that fits everything. After the incident the company wrote tests with a real value for each field. It is the same idea as our exact line. A test that accepts everything in one place is blind in this place.</p>
<h3>Trace it by hand</h3>
<p>Take the case with the mistake and go through it slowly.</p>
<ol>
<li>The test tells the actor: for any dish and any number say 180.</li>
<li>It sends <code>{"dish": "Idli", "quantity": 3}</code>.</li>
<li>The controller reads quantity 3 and calls <code>priceOf("Idli", 1)</code>.</li>
<li>The actor compares. Is Idli any dish, yes. Is 1 any number, yes. He says 180.</li>
<li>The controller builds the answer from the quantity of the request, which is 3, and the total, which is 180.</li>
<li>The test compares the total with 180. Green.</li>
</ol>
<p>With the exact line step 4 changes. 1 is not 3, so the actor returns 0, step 6 compares 0 with 180, and the test is red. You will build exactly this in an assignment.</p>
<h3>When to use an actor, and when not</h3>
<p>A mock is right for something that you cannot or do not want to have in the test: a payment company, a mail server, a database in a test about JSON. It is also right for bad news that you cannot order in reality, such as a timeout. It is wrong for things that are cheap to have. Nobody needs to mock a record, a list or a <code>PriceService</code> in a test about prices. A good sign of too many mocks is a test in which most lines describe what the mocks should say. Such a test repeats the code line by line, and it breaks at each change although nothing is wrong.</p>
<p>Three habits help. Write exact lines and use <code>any</code> only for values that truly do not matter. Do not mock types that belong to others, because you do not know them well enough. For HTTP services chapter 10 shows a better way, a small server that gives real answers. And have at least one test for each path in which no actor plays at all. Several correct parts do not make a correct whole. In September 1999 the space probe Mars Climate Orbiter was lost, because one program wrote a value in pound seconds and another read it as newton seconds. The <a href="https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf">report of NASA</a> also says that a test from end to end for this software did not appear to have been completed.</p>
<p>So a mock answers the question whether your class does the right thing if the others behave as you think. It never answers whether they do. The next two parts bring the others back.</p>
''', kw=['mock pitfalls', 'anyString', 'anyInt', 'argument matcher', 'stubbing', 'default answer', 'Mockito returns 0', 'false green test', 'CrowdStrike', 'Mars Climate Orbiter', 'over-mocking', 'reset after test', 'test method order', 'contract']),

    part('data', '🗄️', 'The archive with real shelves: testing against PostgreSQL', '''
<p>Somebody plans a new archive and tries out the system with shoe boxes on the kitchen table. The labels are right, the order is right, each letter is found. Then the real shelves come. They are 32 centimetres deep, and the folders are 33. No shoe box could have told him this.</p>
<p>In our shop the shoe boxes are a mock of the repository, and the shelves are PostgreSQL. A repository has no code of yours in it. It has method names from which Spring Data makes queries, it has SQL as text, and it depends on tables from your migrations. All mistakes that are possible here are mistakes in the understanding between these parts. A mock removes exactly this. So the only test worth writing for a repository is one with a database.</p>
<h3>The data slice wants to be helpful</h3>
<p>The slice for this is <code>@DataJpaTest</code>. It creates repositories, Hibernate, Flyway and the data source, and leaves out the web and the services. If you use it without anything else in our project, this happens.</p>
[[nodb]]
<p>The message says that an <b>embedded database</b> could not be found. This is a database that runs inside your Java process and lives in memory, such as H2. By default the slice does not trust the address in your application.yaml, since it could point to something that matters. It replaces the data source with an embedded one, and there is none among our libraries. The word <i>replace</i> in the last sentence is the switch for it. With <code>Replace.NONE</code> the slice takes what is configured.</p>
[[data]]
<p>The first line of the log names the real server, PostgreSQL 16.16. The second shows that Flyway ran our migration, so the test also checks the migration. Then four tests are green in 4.436 seconds.</p>
<p>What do they prove? The first one proves that Spring Data understood the name <code>findByPriceLessThanOrderByPrice</code> as we did, smaller than and sorted upwards. The second runs SQL that only makes sense on PostgreSQL, <code>on conflict do nothing</code>. The first call changes one row and the second none, and the price is still that of the first. No mock could have said whether this statement is correct.</p>
<h3>Why each test begins with three dishes</h3>
<p>Before each test the method with <code>@BeforeEach</code> counts, and it always finds three rows, although another test adds Vada. The reason is a transaction. <code>@DataJpaTest</code> carries <code>@Transactional</code>, and in a test this word has a special meaning: begin a transaction before the method and <b>roll it back</b> afterwards, also when the test was successful. The rows are written, the test sees them, and then it is as if they had never existed. This is fast, and the order of the tests does not matter.</p>
<p>It has a price that you find in the last two tests of the class. Both set a price to 0. Our table forbids this with a check. The first of the two is green although it says that nothing goes wrong. The second calls <code>flush</code> and gets the error. In chapter 5 you saw that Hibernate collects changes and sends them at the commit. But a test that rolls back has no commit. So the change is never sent, and the database never gets the chance to object. Try it, first with the settings that are there and then with <code>em.flush()</code>.</p>
<div class="viz" data-viz="jtflush"></div>
<p>Without the flush the zero lived only in the memory of Java. The test was green because nothing was asked. With the flush the statement went out and the table refused. So a rule for repository tests: whenever the test changes an object and then expects something about the database, flush first. When it wants to read what was really stored, call <code>em.clear()</code> after the flush, otherwise Hibernate gives you the same object from its memory. In the last choice, over HTTP, the change stayed in the table for everybody. The next part explains why.</p>
<h3>Why not H2</h3>
<p>H2 is comfortable. No server has to run, and the tests start quickly. For years it was the usual advice. Here is the same test class with H2 among the libraries and without <code>Replace.NONE</code>, so that the slice may replace as it likes.</p>
[[h2]]
<p>The address in the first line is now one in memory, and two of the four tests are red. For one of them H2 does not know the words <code>on conflict</code>, and that is a syntax error. The other fails for a more subtle reason. H2 did refuse the price of 0, but it gave the check another name than PostgreSQL does, so our search for <code>dish_price_check</code> found nothing. A service that turns this name into a friendly message would do it on one database and not on the other.</p>
<p>H2 has a mode in which it imitates PostgreSQL. It knows more words then, but it stays another program with another planner, other locks and other types. You would pay with worse SQL as well, since people begin to avoid the good features of their database so that the tests stay green. The dangerous case is the reverse one, a test that is green on H2 for a statement that fails in production.</p>
<h3>The practical side</h3>
<p>Our examples use a PostgreSQL that is already running on the machine, with an empty database. Everybody in the team needs that too, and so does the build server. The part on containers shows how a test can bring its own. In both cases never point tests at a database that somebody else uses. A setting for tests belongs in the test, for example <code>@SpringBootTest(properties = ...)</code> or a file <code>application-test.yaml</code> with a profile. Do not create a second <code>application.yaml</code> under <code>src/test/resources</code> unless you mean it, because it hides the one of the application completely.</p>
<p>Not every repository method needs a test. <code>findById</code> was tested by others. Test what you wrote: queries as text, long method names, constraints that your service relies on, and everything with a lock. For performance a test with three rows says nothing, and chapter 5 showed how to count statements for that.</p>
''', kw=['@DataJpaTest', '@AutoConfigureTestDatabase', 'Replace.NONE', 'embedded database', 'H2 vs PostgreSQL', 'transaction rollback in tests', 'flush', 'EntityManager clear', 'on conflict', 'check constraint', 'repository test', 'application-test.yaml', '@JdbcTest', 'TestEntityManager']),

    part('whole', '🏠', 'The whole house: a real port and a real request', '''
<p>A house is finished. The electrician has tested each cable, the plumber each pipe. Then the family moves in, somebody turns on the tap in the kitchen, and the light in the hall goes out. Each craftsman had done his work well. What nobody had done was to live in the house for one evening.</p>
<p>So far no test in this chapter went the whole way of a guest. The small tests knew no Spring, the slices knew only one side each. The full way goes through the network, Tomcat, the filters, the JSON, the controller, the service with its transaction, Hibernate, the database and back again. <code>@SpringBootTest</code> is the evening in the house. It starts the application as <code>main</code> would, with all beans and no filter.</p>
<h3>With or without a server</h3>
<p>By default <code>@SpringBootTest</code> does not open a port. It creates a web application with a pretended server. With <code>webEnvironment = RANDOM_PORT</code> Tomcat really starts and takes any free port. The free choice matters. With a fixed port two builds on one machine would get in each other's way, and so would a test and the copy of the service that you have running.</p>
<p>Now the test needs a client that knows the port. Spring Framework 7 brought the <code>RestTestClient</code>. It sends requests like the <code>RestClient</code>, which chapter 10 explains, and it has methods for expectations. Boot does not provide it by itself. Since version 4 you say that you want it, with <code>@AutoConfigureRestTestClient</code>.</p>
[[whole]]
<p>Two tests went through everything. The dish came from the table that Flyway had filled, and the unknown dish made the real service throw the real exception, which the real advice turned into a 404. No actor was on the stage. The class took 6.357 seconds, the longest so far, and most of it was the start.</p>
<p>There is a comment on what this test does not check. It says nothing about the total. The price depends on the time of day, and the service runs with the real clock here. A test with <code>120</code> in it would be green in the morning and red in the afternoon. A test that is sometimes green and sometimes red without any change is called <b>flaky</b>. It is worse than no test, since people learn to press the button again, and one day they press it again over a real mistake. You could give this test a fixed clock with a <code>@TestConfiguration</code>. But the price at each hour is already tested where it belongs, in the small test. The big one only has to show that the parts are connected.</p>
<h3>Nobody cleans up here</h3>
<p>The data slice left the table clean. It would be nice to have this here as well, so a colleague writes <code>@Transactional</code> on the class. The first test adds a dish over HTTP. The second counts and expects the three from the migration. The order is fixed here, so that you see the effect each time.</p>
[[leak]]
<p>The second test found four dishes. Vada is still there, in spite of the annotation. Go through the picture to see why. Look at which thread owns which transaction.</p>
<div class="viz" data-viz="flow" data-k="two"></div>
<p>The rollback took place, and it was useless. It threw away the transaction of the test, and nothing was in it. The work was done by a thread of Tomcat in a transaction of its own, and that one was committed before the answer went out. The reference documentation of Boot warns about this as well. With <code>RANDOM_PORT</code> leave <code>@Transactional</code> away, because it promises something that it does not do.</p>
<p>What helps instead is to clean up <b>before</b> each test and not after it. A test that crashes never reaches its cleaning at the end, and then the next one suffers. If each test makes the table the way it needs it, the past does not matter. An assignment at the end does this. A second way is to make the tests independent of the rest: each one creates its own dish with a name that nobody else uses and looks only at this dish. This also works when many tests run at the same time.</p>
<h3>How the client reports a mistake</h3>
<p>Each <code>expect</code> method compares one thing and throws an <code>AssertionError</code> if it does not fit. The error contains the request and the response with headers and bodies, as far as they were read. So you see at once whether a 404 came from your advice or from an address with a typing mistake. The same client can be bound to <code>MockMvc</code> or to a single controller. Then there is no network, but the test reads the same. That is handy when a test should move from one kind to the other.</p>
<h3>What it costs</h3>
<p>Each of these tests touches everything, so each of them can fail for a hundred reasons. When 200 whole tests are red in the morning, the cause is usually one, and you have to dig for it. When one small test is red, you have found it already. Keep a handful: for each important path one that works and one that fails. The answer to an unknown field, to the seventh wrong value and to each border belongs in the smaller tests.</p>
<p>A widespread belief is that only such tests are honest and that everything else is a toy. They are honest about the connections. But try to bring the service to a second before 18:00, or make the database fail between two statements, over HTTP. The small tests reach these places without effort. You need both spoons and one evening in the house.</p>
''', kw=['@SpringBootTest', 'RANDOM_PORT', 'RestTestClient', '@AutoConfigureRestTestClient', 'integration test', 'end to end', 'flaky test', '@Transactional in tests', 'cleanup before test', 'TestRestTemplate', '@TestConfiguration', 'webEnvironment', 'expectStatus']),

    part('wardrobe', '👘', 'The wardrobe: why the second test class starts at once', '''
<p>A theatre has forty costumes and one tailor. For the first evening he sews for days. After that the costumes hang in the wardrobe, and whoever plays the same role takes the same one. Only when a director wants the coat in blue does the tailor sit down again. If every director wants his own shade of blue, the tailor sews all year and the theatre never opens.</p>
<p>A started Spring with all its beans is such a costume. It is called an <b>application context</b>, or context for short, and you know it from chapter 2 as the container. Making one takes seconds. So the test framework of Spring keeps each context after the test class has ended, together with a note about its setup. When the next class needs a context, it compares the setups. If they are the same, the class gets the finished one.</p>
<h3>Five classes, how many starts</h3>
<p>Here are five nearly empty test classes. A, B and E carry the plain <code>@SpringBootTest</code>. C adds a property, and D has a <code>@MockitoBean</code>. We let them run in alphabetical order and keep the lines that tell of a start.</p>
[[cache]]
<p>There are three lines with the word Started, for ATest, CTest and DTest. BTest and ETest have none. They took 0.013 and 0.017 seconds, against 5.062 for ATest. ETest came last, two other contexts had been made in between, and still the first one was hanging in the wardrobe.</p>
<p>Now compare the three starts. The first took 4.169 seconds, the other two 0.485 and 0.863. Java had loaded and partly compiled the classes by then. So in this tiny application a further start is cheap. In a service with 200 tables and three connections to other systems a further start may take ten seconds, and then thirty of them are five minutes. Do not guess. Count the lines with Started in the log of your own build and add up the times.</p>
<h3>What belongs to the setup</h3>
<p>The note at the costume is called the <b>key</b>. According to the <a href="https://docs.spring.io/spring-framework/reference/testing/testcontext-framework/ctx-management/caching.html">reference</a> it holds the configuration classes, the active profiles, the properties given in the test, and the customizers, which include every <code>@MockitoBean</code> and settings such as the port. If one of them differs, the key differs. That explains why a harmless line can be expensive. A mock is an object in the container. A context in which <code>PriceService</code> is an actor cannot be used by a class that wants the real one.</p>
<p>Choose the setups of five classes in the animation. Leave them as they are for the first round, they are those of our run.</p>
<div class="viz" data-viz="jtcache"></div>
<p>Three starts, as in the real build. Now give each class another setup and count five. Then set all to the same and count one. Try <code>@DirtiesContext</code> for ATest as well. It throws the context away after the class, so BTest has to start again. People add this annotation when a test leaves something behind in a bean and the next test is disturbed. It works, and it makes each following class pay for it. Repair the trace that is left behind instead.</p>
<h3>Calculate the difference</h3>
<p>A project has 60 test classes that need Spring, and a further start takes 6 seconds. Over the years each class got its own handful of mocks, so there are 40 different setups.</p>
<ol>
<li>Now: 40 starts × 6 s = 240 s, four minutes of waiting without a single test.</li>
<li>The team agrees on two setups. One is for the web slice of each controller, and one base class for all whole tests. Let 12 slices and 1 whole setup remain, so 13 starts.</li>
<li>Afterwards: 13 × 6 s = 78 s. The build is 162 seconds faster, and no test was deleted.</li>
</ol>
<p>The tool for this is a common parent class, or an annotation of your own that bundles the setup. All mocks and properties that whole tests need stand in one place. An assignment does it with our five classes.</p>
<h3>What hangs in the wardrobe is alive</h3>
<p>A kept context is not a photograph. Its beans exist, its scheduled jobs could run, and its connection pool holds open connections, up to 10 each by default. The wardrobe has room for 32 contexts. PostgreSQL allows 100 connections if nobody changed it. With 15 contexts of 10 connections, a build can suddenly fail with <i>too many clients</i>, in a test that has nothing to do with it. Then the cause is the number of setups. As a quick help you can set the pool for tests to 2 or lower <code>spring.test.context.cache.maxSize</code>. The one that was not used for the longest time is then closed first.</p>
<p>Since Spring Framework 7 contexts that are not in use are <a href="https://docs.spring.io/spring-framework/reference/testing/testcontext-framework/ctx-management/context-pausing.html">paused</a> when another one takes over. Beans with a lifecycle, such as listeners for messages and scheduled tasks, are stopped and started again later. Before that, a job from a sleeping context could take away a message that a test in another one was waiting for. If you find an odd story of this kind in an older project, now you know the reason.</p>
<h3>When sharing hurts</h3>
<p>Sharing means that all tests use the same objects. If a bean has a list in a field and one test adds something, the next one finds it. This is not a weakness of the wardrobe. The same thing happens in production with two guests, and chapter 2 warned of it. A second trap is a build tool that starts a new process for each test class. The wardrobe lives in the memory of one process, so nothing can be shared then. Surefire, which runs the tests in Maven, uses one process for all classes unless you say otherwise.</p>
<p>It is often said that tests with Spring are slow. A test with Spring is quick, only the start is slow. Therefore the number of different setups decides, and hardly the number of tests.</p>
''', kw=['context cache', 'ApplicationContext caching', '@DirtiesContext', 'spring.test.context.cache.maxSize', 'context key', 'MergedContextConfiguration', 'base test class', 'too many clients', 'context pausing', 'slow tests', 'surefire fork', '@ActiveProfiles', '@MockitoSpyBean', 'parallel tests']),

    part('crate', '📦', 'A database that the test brings along: Testcontainers', '''
<p>A photographer travels to a wedding in a village. She could rely on the lamps there. Sometimes they are good, sometimes yellow, sometimes somebody has borrowed them. So she brings two cases with her own lamps, sets them up, takes the pictures, packs up and leaves the room as it was. Every wedding has the same light.</p>
<p>So far our tests relied on the lamps in the village. A PostgreSQL had to run on the machine, in the right version, with a database, a user and a password. A new colleague needs a morning for this. The build server has version 15, the laptop 17 and production 16. And if two builds use the same database at the same time, they see each other's rows.</p>
<h3>Containers in five sentences</h3>
<p>An <b>image</b> is a packed file with a program and everything it needs to run. A <b>container</b> is a running copy of an image, shut off from the other programs of the machine. Docker is the best known program that makes containers from images. You need nothing installed for PostgreSQL itself, only the name of the image. When the container is removed, everything in it is gone. System Design has a whole chapter on containers if you want to know how the separation works.</p>
<p><b>Testcontainers</b> is a Java library that talks to Docker from your test. It fetches the image, starts the container, waits until PostgreSQL really answers, and removes everything at the end, also when the test crashes. Boot adds the last link, so that your application finds the new database without a setting.</p>
<div class="viz" data-viz="flow" data-k="crate"></div>
<p>Look at the step with the port once more. Inside the container PostgreSQL always uses 5432. Outside it gets a port that was free at that moment, another one in each run. So you cannot write it into a file. <code>@ServiceConnection</code> solves this. Boot recognises the type of the container, asks it for address, port, user and password, and uses these values in place of <code>spring.datasource.url</code> and its neighbours. The same annotation works for Redis, Kafka, MongoDB and others.</p>
<h3>The code, and an honest failure</h3>
<p>The project needs two more test dependencies, <code>spring-boot-testcontainers</code> and <code>testcontainers-postgresql</code>. Boot manages the versions of both. The container is a bean in a small configuration, so that several test classes can share it. The machine that builds this page has no Docker, and we use that. The first command compiles the test, which shows that the code is right for these versions. The second tries to run it.</p>
[[docker]]
<p>The compiler was content. The start failed, and Boot explains why and what to do. You will see this message on the day when Docker Desktop is not running. With Docker the same test is green, and at the first run you wait for the download of the image.</p>
<p>Go through what would happen. Spring creates the container bean before all others. The data source asks for the connection details and gets those of the container. Flyway finds an empty database and runs all migrations. The test counts three dishes. No line of <code>application.yaml</code> about the database was used, so nobody can hit a wrong database by mistake.</p>
<h3>Set up Docker</h3>
<ul>
<li><b>Windows 10 or 11:</b> install Docker Desktop from docker.com. It uses the Windows Subsystem for Linux and tells you if this has to be switched on. Restart, open Docker Desktop and wait until it says that the engine is running.</li>
<li><b>macOS:</b> install Docker Desktop for your processor, Apple or Intel, or run <code>brew install --cask docker</code>. Open it once.</li>
<li><b>Linux:</b> install Docker Engine by the instructions for your distribution at docs.docker.com. Then allow your user to use it with <code>sudo usermod -aG docker $USER</code> and log in again. Members of this group have as much power as root, so do this only on your own machine.</li>
</ul>
<p>On all three check it with <code>docker run --rm hello-world</code>. If this greets you, Testcontainers will work. Docker Desktop needs a paid licence in larger companies, so ask before you install it at work.</p>
<h3>Bean or static field</h3>
<p>Many examples use <code>@Testcontainers</code> and a static field with <code>@Container</code>. Then JUnit looks after the container and stops it at the end of the class. But you know the wardrobe now. The context lives on after the class, and the next class with the same setup gets a context whose database has been switched off. The errors that follow are hard to read. The <a href="https://docs.spring.io/spring-boot/reference/testing/testcontainers.html">reference documentation</a> recommends the container as a bean for this reason. Then it lives exactly as long as the context that needs it.</p>
<h3>The price</h3>
<p>The first start of a PostgreSQL container takes a few seconds, for each different setup once. The image has to be downloaded once for each machine, and a build server that begins from nothing each time downloads it each time unless it keeps a store. And Docker must be allowed on the build server, which is not so everywhere. If your build server offers a PostgreSQL next to the build, that is a good solution as well. What counts is the same version as in production, a fresh database for each run, and nobody else in it.</p>
<p>Put numbers on it. Suppose a container needs 4 seconds, and your whole tests have two different setups. That is 8 seconds in each build. On the other side stands the morning that each new colleague needs for a local database, and the afternoon in which somebody searches for a mistake that exists only in version 15. With one new colleague a year and ten builds a day the seconds may even add up to more. What you buy is trust, since a red test then really means a mistake in the code and not a forgotten user on somebody's laptop.</p>
<p>A tempting wrong conclusion is that everything should now run in containers, five services and a message broker for each test. Then the tests need ten minutes and fail because the third service did not wake up in time. Bring along what your code talks to directly and what has a language of its own, above all the database. For other services of your company use a small pretended server, which chapter 10 shows.</p>
''', kw=['Testcontainers', '@ServiceConnection', 'PostgreSQLContainer', 'Docker', 'container', 'image', 'spring-boot-testcontainers', '@Testcontainers', '@Container', 'Docker Desktop', 'install Docker', 'integration tests with Docker', 'Could not find a valid Docker environment', 'random port', 'CI']),

    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab a service of your own gets a net under it. It takes about an hour. If you have a project from chapter 5 or 6, use it. Otherwise take the shop of this chapter.</p>
<div class="lab"><p><b>Lab: from the spoon to the evening in the house.</b></p>
<ol>
<li>Check that <code>spring-boot-starter-webmvc-test</code> and <code>spring-boot-starter-data-jpa-test</code> stand in your pom.xml with <code>&lt;scope&gt;test&lt;/scope&gt;</code>. Projects from start.spring.io bring them along.</li>
<li>Find a class that decides something. If it calls <code>LocalTime.now()</code> or <code>new Random()</code>, hand these in through the constructor.</li>
<li>Write a test with <code>new</code> and no Spring. Test the border and its neighbour. Run it with <code>./mvnw test -Dtest=PriceServiceTest</code> (Windows: <code>mvnw.cmd test -Dtest=PriceServiceTest</code>).</li>
<li>Change one sign in the service and see the test turn red. Change it back.</li>
<li>Write a <code>@WebMvcTest</code> for one controller. Test one good answer, one refusal by validation and one error of the service. Use exact lines for the mock.</li>
<li>Write a <code>@DataJpaTest</code> with <code>Replace.NONE</code> for a query that you wrote yourself. Use an empty local database or a container.</li>
<li>Write one <code>@SpringBootTest</code> with <code>RANDOM_PORT</code> for the most important path.</li>
<li>Run everything with <code>./mvnw test</code>. Count the lines with <code>Started</code> and compare them with the number of your test classes.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. Every solution was built and run for this page, and one of them is red on purpose.</p>
<div class="assign">
<div><b class="lv">Easy</b>An app on the phones of your guests reads the keys <code>dish</code>, <code>quantity</code> and <code>total</code>. A colleague wants to rename <code>total</code> to <code>sum</code>. Write a test that starts neither the web nor the database and turns red when a key changes.
<details class="sol"><summary>Solution</summary>[[sol-json]]<p><code>@JsonTest</code> is the smallest slice. It has only the JSON mapper with your settings. The strict comparison fails for a renamed key and also for an extra one. The tempting way is to compare the text, but then a blank or another order of the keys makes the test red although nothing is wrong. The second test writes down a decision, that unknown keys in a question are ignored. If somebody changes this setting, he finds out here and not from the phones.</p></details></div>
<div><b class="lv">Medium</b>The controller below always passes 1 to the service. Write two tests with the same request. One should overlook the mistake, and one should find it. Explain the difference in one sentence.
<details class="sol"><summary>Solution</summary>[[sol-any]]<p>One test is red, and it is the one with the exact number. With <code>anyInt()</code> the actor answers whatever he is asked, so the test only checks that some answer is passed on. Another way to find the mistake is <code>verify(prices).priceOf("Idli", 3)</code> at the end. It works too, but the exact line needs no extra statement and cannot be forgotten.</p></details></div>
<div><b class="lv">Medium</b>Repair the test that found four dishes. It has to be green in any order and also when it is run twice.
<details class="sol"><summary>Solution</summary>[[sol-clean]]<p>The useless <code>@Transactional</code> is gone. Before each test a statement removes everything that did not come from the migration. The tempting way is to delete Vada at the end of the first test. That fails as soon as the test stops before its last line, and then the next run begins with a dirty table. With an empty table as the starting point, <code>truncate table dish restart identity cascade</code> would be quicker, but it would take the three dishes of the migration as well.</p></details></div>
<div><b class="lv">Hard</b>Five test classes had three different setups. Bring them down to a single start. CTest still needs its property, and DTest still wants to control the PriceService.
<details class="sol"><summary>Solution</summary>[[sol-base]]<p>One line with Started for five classes. The property does not disturb the others, so everybody gets it. For the service the parent class uses <code>@MockitoSpyBean</code>. A <b>spy</b> is the real object with a layer around it. As long as nobody gives it a line, it does the real work, and DTest can still say <code>doReturn(180).when(prices).priceOf("Idli", 3)</code>. With <code>@MockitoBean</code> in the parent class, the other four would have an actor who answers 0, and their tests would no longer be whole tests.</p></details></div>
</div>
''', kw=['testing lab', 'assignments', 'solutions', '@JsonTest', 'JacksonTester', '@MockitoSpyBean', 'shared base class', 'truncate', '-Dtest', 'exercise', 'spy']),
]

INFO = {'title': 'A spoon, a slice and one evening in the house', 'panels': [
    panel([['e', '🥄'], ['t', 'new PriceService(mock, clock)', {'b': 1, 'size': 10}]], 'The spoon', 'One class, no Spring.', 'Milliseconds, every border.'),
    panel([['e', '🍰'], ['t', '@WebMvcTest  @DataJpaTest', {'b': 1, 'size': 10}]], 'The slice', 'Only the web, or only the table.', 'The real parts of one layer.'),
    panel([['e', '🏠'], ['t', '@SpringBootTest RANDOM_PORT', {'b': 1, 'size': 10}]], 'The house', 'A real request through everything.', 'A handful is enough.'),
    panel([['e', '👘'], ['t', 'same setup, same context', {'b': 1, 'size': 10}]], 'The wardrobe', 'A started Spring is kept.', 'Few setups, fast build.')],
    'remember': 'Test decisions with an ordinary constructor call, addresses and JSON with @WebMvcTest, queries with @DataJpaTest on the real kind of database, and the connections with a few whole tests on a random port. A mock answers what you told it, a rollback does not reach a server, and each different setup is one more start of Spring.'}

REAL = [
    ['🛡️', 'CrowdStrike, 19 July 2024', 'A program expected 21 values and got 20. The tests used a pattern that fits everything for the last one, so nobody saw it before millions of computers stopped. <a href="https://www.crowdstrike.com/wp-content/uploads/2024/08/Channel-File-291-Incident-Root-Cause-Analysis-08.06.2024.pdf">Root cause analysis, 6 August 2024</a>'],
    ['🪐', 'Mars Climate Orbiter, 23 September 1999', 'Two programs, two units, one lost space probe. The report says that a test from end to end for the ground software did not appear to have been completed. <a href="https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf">Mishap investigation report</a>'],
    ['🍃', 'Spring Boot 4.0, November 2025', '@MockBean is gone, MockMvc and the test clients have to be switched on, and each technology has its own starter for tests. Many old examples no longer compile. <a href="https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide">Migration guide</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to testing with Spring Boot. You will test one shop with a spoon, with slices, and as a whole.',
        'Spring Boot की testing में स्वागत है। एक दुकान को चम्मच से, टुकड़ों में और पूरी तरह जाँचेंगे।', 'Spring Boot testing ಗೆ ಸ್ವಾಗತ. ಒಂದು ಅಂಗಡಿಯನ್ನು ಚಮಚದಿಂದ, ತುಂಡುಗಳಲ್ಲಿ ಮತ್ತು ಪೂರ್ಣವಾಗಿ ಪರೀಕ್ಷಿಸೋಣ.', 'Spring Boot testing କୁ ସ୍ୱାଗତ। ଗୋଟିଏ ଦୋକାନକୁ ଚାମଚରେ, ଖଣ୍ଡରେ ଓ ପୂରା ପରୀକ୍ଷା କରିବା।',
        'مرحبًا بك في اختبار Spring Boot. سنختبر متجرًا واحدًا بالملعقة ثم بالشرائح ثم كاملًا.', 'Willkommen beim Testen mit Spring Boot. Du testest einen Laden mit dem Löffel, in Scheiben und als Ganzes.'),
    say('spoon', 'The spoon', 'A test without Spring calls one class with new. It takes milliseconds and can check every border.',
        'बिना Spring का test एक class को new से बुलाता है। यह milliseconds लेता है और हर सीमा जाँचता है।', 'Spring ಇಲ್ಲದ test ಒಂದು class ಅನ್ನು new ಮೂಲಕ ಕರೆಯುತ್ತದೆ. ಅದು ಬಹಳ ವೇಗ.', 'Spring ବିନା test ଗୋଟିଏ class କୁ new ଦ୍ୱାରା ଡାକେ। ଏହା ବହୁତ ଶୀଘ୍ର।',
        'الاختبار بدون Spring ينشئ صنفًا واحدًا بكلمة new، ويستغرق أجزاء من الثانية ويفحص كل حد.', 'Ein Test ohne Spring ruft eine Klasse mit new auf. Er dauert Millisekunden und prüft jede Grenze.'),
    say('slice', 'The slice', 'WebMvcTest starts only the web part. A mock stands in for the service.',
        'WebMvcTest केवल web हिस्सा चलाता है। Service की जगह mock खड़ा रहता है।', 'WebMvcTest web ಭಾಗವನ್ನು ಮಾತ್ರ ಆರಂಭಿಸುತ್ತದೆ. Service ಬದಲು mock ಇರುತ್ತದೆ.', 'WebMvcTest କେବଳ web ଅଂଶ ଚଳାଏ। Service ବଦଳରେ mock ଥାଏ।',
        'يشغّل WebMvcTest جزء الويب فقط، ويقف كائن وهمي مكان الخدمة.', 'WebMvcTest startet nur den Webteil. Ein Mock vertritt den Service.'),
    say('actor', 'The actor', 'A mock says what you told it. Give it exact lines, or a green test may hide a broken controller.',
        'Mock वही कहता है जो आपने बताया। उसे सटीक पंक्ति दें, नहीं तो हरा test गलती छिपा सकता है।', 'Mock ನೀವು ಹೇಳಿದ್ದನ್ನೇ ಹೇಳುತ್ತದೆ. ನಿಖರವಾದ ಸಾಲು ಕೊಡಿ.', 'Mock ଆପଣ ଯାହା କହିଲେ ସେହି କହେ। ଠିକ୍ ଧାଡ଼ି ଦିଅନ୍ତୁ।',
        'الكائن الوهمي يقول ما أخبرته به. أعطه جملًا دقيقة وإلا أخفى الاختبار الأخضر خطأ.', 'Ein Mock sagt, was du ihm gesagt hast. Gib ihm genaue Zeilen, sonst verdeckt ein grüner Test einen Fehler.'),
    say('data', 'The archive', 'Test repositories against the real kind of database, and flush before you expect the database to object.',
        'Repository को असली तरह के database पर जाँचें, और उससे जवाब चाहने से पहले flush करें।', 'Repository ಅನ್ನು ನಿಜವಾದ database ಮೇಲೆ ಪರೀಕ್ಷಿಸಿ, ಮೊದಲು flush ಮಾಡಿ.', 'Repository କୁ ପ୍ରକୃତ database ଉପରେ ପରୀକ୍ଷା କରନ୍ତୁ, ଆଗରୁ flush କରନ୍ତୁ।',
        'اختبر المستودعات على نوع قاعدة البيانات الحقيقي، واستدع flush قبل أن تنتظر اعتراضها.', 'Teste Repositories gegen die echte Art von Datenbank, und rufe flush auf, bevor du einen Einspruch erwartest.'),
    say('whole', 'The whole house', 'A whole test sends a real request to a real port. The server commits by itself, so nothing is rolled back.',
        'पूरा test असली port पर असली request भेजता है। Server खुद commit करता है, इसलिए rollback नहीं होता।', 'ಪೂರ್ಣ test ನಿಜವಾದ port ಗೆ request ಕಳುಹಿಸುತ್ತದೆ. ಇಲ್ಲಿ rollback ಇಲ್ಲ.', 'ପୂରା test ପ୍ରକୃତ port କୁ request ପଠାଏ। ଏଠାରେ rollback ନାହିଁ।',
        'الاختبار الكامل يرسل طلبًا حقيقيًا إلى منفذ حقيقي، والخادم يثبت عمله بنفسه فلا تراجع.', 'Ein ganzer Test schickt eine echte Anfrage an einen echten Port. Der Server schreibt selbst fest, darum wird nichts zurückgerollt.'),
    say('wardrobe', 'The wardrobe', 'Spring keeps each started context. Test classes with the same setup share it, so few setups make a fast build.',
        'Spring हर शुरू हुआ context रखता है। समान setup वाली classes उसे साझा करती हैं।', 'Spring ಪ್ರತಿ context ಅನ್ನು ಇಟ್ಟುಕೊಳ್ಳುತ್ತದೆ. ಒಂದೇ setup ಇದ್ದರೆ ಹಂಚಿಕೊಳ್ಳುತ್ತವೆ.', 'Spring ପ୍ରତି context ରଖେ। ସମାନ setup ଥିଲେ ବାଣ୍ଟନ୍ତି।',
        'يحتفظ Spring بكل سياق بدأه، وتتشاركه الأصناف ذات الإعداد نفسه، فقلة الإعدادات تعني بناءً سريعًا.', 'Spring behält jeden gestarteten Kontext. Testklassen mit gleicher Ausstattung teilen ihn.'),
    say('crate', 'The crate', 'Testcontainers starts a fresh database for the test and removes it afterwards. ServiceConnection connects the application to it.',
        'Testcontainers test के लिए नया database चलाता है और बाद में हटा देता है।', 'Testcontainers ಪರೀಕ್ಷೆಗಾಗಿ ಹೊಸ database ಆರಂಭಿಸಿ ನಂತರ ತೆಗೆದುಹಾಕುತ್ತದೆ.', 'Testcontainers test ପାଇଁ ନୂଆ database ଚଳାଏ ଓ ପରେ ହଟାଏ।',
        'يشغّل Testcontainers قاعدة بيانات جديدة للاختبار ثم يزيلها، ويربط ServiceConnection التطبيق بها.', 'Testcontainers startet eine frische Datenbank für den Test und entfernt sie danach.'),
    say('lab', 'Lab', 'Put a net under your own service, and then try the four assignments.',
        'अपनी service के नीचे जाल लगाइए, फिर चार assignments आज़माइए।', 'ನಿಮ್ಮ service ಗೆ ಪರೀಕ್ಷೆಗಳನ್ನು ಬರೆಯಿರಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'ନିଜ service ପାଇଁ test ଲେଖନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'ضع شبكة أمان تحت خدمتك، ثم جرّب التمارين الأربعة.', 'Spanne ein Netz unter deinen eigenen Dienst und probiere dann die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'A class calculates a discount. What is the best first test for it?', ['Create the class with new, give it its helpers, and compare results', '@SpringBootTest with a real port', '@WebMvcTest for its controller', 'Try it with curl after each change'], 0, 'Which part of Spring takes part in a discount?', 'None does, so none has to start. The whole test and the slice would work too, but each border would cost a request. Trying by hand is forgotten after the third time.'),
    quiz('e', 'The rule says hour >= 15 && hour < 18. Which value finds the mistake <= 18?', ['18:00', '16:30', '12:00', '20:00'], 0, 'Where do the two rules differ?', 'Both versions agree on noon, on half past four and on eight in the evening. Only at an hour of 18 do they give different prices, so only there can a test see it.'),
    quiz('e', 'What is in the container of a @WebMvcTest for PriceController?', ['The controller and the web parts around it', 'All beans of the application', 'Only a mock of the controller', 'The repository and the data source'], 0, 'One layer.', 'Services and repositories stay outside. The controller is the real one, since it is what you want to test. All beans would be @SpringBootTest, and the repository belongs to @DataJpaTest.'),
    quiz('e', 'What does @MockitoBean do with the field?', ['It puts a mock into the container, and other beans get it', 'It creates a mock that only the test class sees', 'It switches the real bean off after the test', 'It starts the real bean twice'], 0, 'How does the controller get it?', 'A mock made with mock() stays in the test. This one replaces the bean of its type in the container, so the constructor of the controller receives it.'),
    quiz('m', 'A mock of PriceService has no line for the call priceOf("Pizza", 1), and the method returns int. What happens?', ['It returns 0, and the test goes on', 'It throws UnknownDishException', 'It returns null', 'It calls the real service'], 0, 'What does Mockito do when nobody told it anything?', 'It gives a harmless value of the right type, and for int this is 0. The exception exists only in the real service. null is impossible for an int. A spy would call the real method, a mock never does.'),
    quiz('m', 'A @DataJpaTest sets a price to 0, the table forbids it, and the test is green. Why?', ['No flush happened, so the update was never sent', 'PostgreSQL checks only when it has time', '@DataJpaTest switches all constraints off', 'The price was corrected to 1'], 0, 'When does Hibernate send its changes?', 'At the commit or at a flush. The test ends with a rollback, so neither came. The database always checks, but only what it receives.'),
    quiz('m', 'The class has @SpringBootTest(webEnvironment = RANDOM_PORT) and @Transactional. The test adds a row over HTTP. Is it still there after the test?', ['Yes, the server committed it in its own transaction', 'No, the test rolls it back', 'Only until the next request', 'Only if the test fails'], 0, 'Whose thread did the insert?', 'The rollback belongs to the thread of the test, and that one did nothing in the database. It works in @DataJpaTest, since there the test itself calls the repository.'),
    quiz('m', 'Ten classes have the plain @SpringBootTest, and two more have one @MockitoBean each, both for the same service. How many times does Spring start?', ['2', '12', '10', '1'], 0, 'Count setups and not classes.', 'The ten share one context. The two with the same mock have the same setup and share the second. If they mocked different services, there would be three starts.'),
    quiz('m', 'The project has H2 among its libraries. A colleague writes @DataJpaTest and nothing else. Which database is used?', ['H2 in memory', 'The one from application.yaml', 'Both, one after the other', 'None'], 0, 'What does Replace decide?', 'By default the slice replaces the data source with an embedded one. The address in application.yaml is used with Replace.NONE. Without H2 the start would have failed.'),
    quiz('h', 'The build suddenly fails with "too many clients" from PostgreSQL. Nobody changed the pool. What do you look at first?', ['How many different contexts the tests keep open', 'Whether a query has no index', 'Whether PostgreSQL has enough memory', 'Whether a test forgot to flush'], 0, 'What hangs in the wardrobe?', 'Each kept context has its own pool with up to 10 connections. A new test class with a new mock may have been the one too many. A slow query holds one connection and not a hundred.'),
    quiz('h', 'A container is a static field with @Container, and the second test class fails with "connection refused". What happened?', ['JUnit stopped the container after the first class, and the kept context still points to it', 'The port was taken by another program', 'Docker is not installed', '@ServiceConnection works only once'], 0, 'Who lives longer, the container or the context?', 'The context goes into the wardrobe and is used again, but its database is gone. As a bean the container lives as long as the context. Without Docker the first class would have failed as well.'),
    quiz('h', 'A test uses when(prices.priceOf(anyString(), anyInt())).thenReturn(180). Which mistake in the controller can it not see?', ['The controller passes a wrong quantity', 'The controller returns status 500', 'The address is spelled wrong', 'The JSON key total has another name'], 0, 'What did the actor accept?', 'He accepts every dish and every number, so wrong arguments pass. Status, address and JSON are checked by the request and the answer, and the actor has nothing to do with them.'),
])

CALC = [
    calc('e', 'Three Idli cost 60 rupees each. At 16:00 everything is 20 percent cheaper. Which number belongs in the test?', '144', 'First the full price.', ['<span class="eq">3 × 60 = 180</span>', '<span class="eq">180 × 20 / 100 = 36</span>', '<span class="eq">180 − 36 = 144</span>']),
    calc('e', '600 tests without Spring take 3 ms each. How many seconds is that?', '1.8', 'Multiply, then divide by 1,000.', ['<span class="eq">600 × 3 = 1,800 ms</span>', '<span class="eq">1,800 / 1,000 = 1.8 s</span>']),
    calc('m', 'A build has 24 different setups. The first start takes 9 s, each further one 5 s. How many seconds are spent on starting?', '124', 'One first start and 23 others.', ['<span class="eq">23 × 5 = 115</span>', '<span class="eq">115 + 9 = 124 s</span>']),
    calc('m', 'The team brings the 24 setups down to 6. How many seconds of starting are saved?', '90', 'Only the further starts change.', ['Now 5 further starts: <span class="eq">5 × 5 + 9 = 34 s</span>', '<span class="eq">124 − 34 = 90 s</span>']),
    calc('m', 'PostgreSQL allows 100 connections and keeps 3 of them for administrators. Each kept context holds 10. How many contexts can be open at the same time?', '9', 'Divide and round down.', ['<span class="eq">100 − 3 = 97</span>', '<span class="eq">97 / 10 = 9.7</span>, so 9', 'The tenth would fail somewhere in the middle.']),
    calc('h', 'A test is flaky and fails in 2 of 100 runs without a reason. A build has 30 such tests. In how many percent of the builds is at least one red? Round to a whole number.', '45', 'First the chance that all 30 are green.', ['One is green with 0.98.', 'All 30: <span class="eq">0.98<sup>30</sup> ≈ 0.545</span>', '<span class="eq">1 − 0.545 = 0.455</span>, about 45 percent', 'Nearly every second build is red without a reason, and nobody believes the colour any more.']),
    calc('h', '900 tests run on one core in 12 minutes, of which 2 minutes are starts of Spring that cannot be shared out. The tests are spread over 4 processes, and each process has to do all the starts again. How many minutes does it take?', '4.5', 'Each process has all the starts and a quarter of the rest.', ['Tests alone: <span class="eq">12 − 2 = 10 minutes</span>', '<span class="eq">10 / 4 = 2.5</span>', '<span class="eq">2.5 + 2 = 4.5 minutes</span>', 'Four times the machines made it less than three times as fast.']),
]

T = {
    'slug': 'java-spring-test', 'title': 'Testing a Spring Boot service', 'short': 'Testing with Spring', 'emoji': '🥄', 'module': MODULE, 'minutes': 100, 'added': '2026-12-25', 'spring': True,
    'lead': 'A cook tastes with a spoon after each step and eats one whole meal at the table before the doors open. You will do the same with a service. Most tests need no Spring at all, some need one layer of it, and a few go through the whole house. On the way you will see a green test over a broken controller, a rollback that does nothing, and why the second test class starts at once.',
    'desc': 'Testing with Spring Boot 4.2 and Spring Framework 7.1: unit tests with a fixed clock, @WebMvcTest with MockMvcTester and @MockitoBean, the limits of mocks, @DataJpaTest on a real PostgreSQL with flush and rollback, @SpringBootTest on a random port with RestTestClient, the context cache, and Testcontainers with @ServiceConnection. Every test run comes from a real build.',
    'summary': 'Tests without Spring, web and data slices, what mocks hide, H2 against PostgreSQL, whole tests on a real port, the cache of started contexts and containers for tests, with a lab, assignments and solutions.',
    'keywords': ['Spring Boot testing', '@SpringBootTest', '@WebMvcTest', '@DataJpaTest', '@MockitoBean', 'MockMvcTester', 'RestTestClient', 'Testcontainers', '@ServiceConnection', 'context cache', 'flaky test', 'integration test', 'JUnit 6'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
