# Chapter 44: one program with walls inside. Spring Modulith 2.2.0: modules from packages, verify() that fails, cycles and doors,
# listeners with a publication registry on PostgreSQL, tests for one module, tables that belong to one module, and the way out.
# Checked in December 2026 with Boot 4.2.1. Every program runs while the page is built.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

P = 'src/main/java/com/example/house/'
U = 'src/test/java/com/example/house/'
Y = 'src/main/resources/application.yaml'
SQL = 'src/main/resources/schema.sql'
BOM = """
  <dependencyManagement>
    <dependencies>
      <dependency>
        <groupId>org.springframework.modulith</groupId>
        <artifactId>spring-modulith-bom</artifactId>
        <version>2.2.0</version>
        <type>pom</type>
        <scope>import</scope>
      </dependency>
    </dependencies>
  </dependencyManagement>
  <build>"""
MO = 'org.springframework.modulith:'
mpom = lambda *d: pom('house', list(d)).replace('\n  <build>', BOM)
BASE = ['spring-boot-starter-webmvc', MO + 'spring-modulith-starter-core']
TEST = ['org.springframework.boot:spring-boot-starter-webmvc-test::test', MO + 'spring-modulith-starter-test::test']
DB = ['spring-boot-starter-jdbc', 'org.postgresql:postgresql::runtime']
MAIN = app_main('com.example.house', 'HouseApplication')
NAME = 'spring:\n  application:\n    name: house\n'
STOVE = """package com.example.house.kitchen.internal;

import org.springframework.stereotype.Component;

@Component
public class Stove {

    public int minutesFor(String dish) {
        return 5 + dish.length();
    }
}
"""
KITCHEN = """package com.example.house.kitchen;

import com.example.house.kitchen.internal.Stove;
import org.springframework.stereotype.Service;

@Service
public class Kitchen {

    private final Stove stove;

    public Kitchen(Stove stove) {
        this.stove = stove;
    }

    public String cook(String dish) {
        return dish + ", ready in " + stove.minutesFor(dish) + " minutes";
    }
}
"""
ORDERS_BAD = """package com.example.house.orders;

import com.example.house.kitchen.internal.Stove;
import org.springframework.web.bind.annotation.*;

@RestController
public class Orders {

    private final Stove stove;

    public Orders(Stove stove) {
        this.stove = stove;
    }

    @PostMapping("/orders/{dish}")
    public String place(@PathVariable String dish) {
        return dish + ", ready in " + stove.minutesFor(dish) + " minutes";
    }
}
"""
ORDERS_OK = """package com.example.house.orders;

import com.example.house.kitchen.Kitchen;
import org.springframework.web.bind.annotation.*;

@RestController
public class Orders {

    private final Kitchen kitchen;

    public Orders(Kitchen kitchen) {
        this.kitchen = kitchen;
    }

    @PostMapping("/orders/{dish}")
    public String place(@PathVariable String dish) {
        return kitchen.cook(dish);
    }
}
"""
WALLS = """package com.example.house;

import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;

class WallsTest {

    @Test
    void nobody_goes_through_the_wall() {
        ApplicationModules.of(HouseApplication.class).verify();
    }
}
"""
SHOWM = """package com.example.house;

import org.springframework.boot.CommandLineRunner;
import org.springframework.modulith.core.ApplicationModules;
import org.springframework.stereotype.Component;

@Component
class Plan implements CommandLineRunner {

    @Override
    public void run(String... args) {
        ApplicationModules.of(HouseApplication.class).forEach(System.out::println);
    }
}
"""
FAR = """package com.example.house;

import com.example.house.kitchen.Kitchen;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.boot.web.server.servlet.context.ServletWebServerApplicationContext;
import org.springframework.context.event.EventListener;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

@RestController
class Distance {

    private final Kitchen kitchen;
    private final ServletWebServerApplicationContext web;

    Distance(Kitchen kitchen, ServletWebServerApplicationContext web) {
        this.kitchen = kitchen;
        this.web = web;
    }

    @GetMapping("/cook/{dish}")
    String cook(@PathVariable String dish) {
        return kitchen.cook(dish);
    }

    @EventListener(ApplicationReadyEvent.class)
    void measure() {
        var http = RestClient.create("http://localhost:" + web.getWebServer().getPort());
        for (int round = 0; round < 3; round++) {
            long a = time(500, () -> kitchen.cook("Idli"));
            long b = time(500, () -> http.get().uri("/cook/Idli").retrieve().body(String.class));
            if (round == 2) System.out.printf("one call in the same program: %d ns%none call over HTTP on the same machine: %d ns%n", a, b);
        }
    }

    long time(int n, Runnable work) {
        long begin = System.nanoTime();
        for (int i = 0; i < n; i++) work.run();
        return (System.nanoTime() - begin) / n;
    }
}
"""
B = {P + 'HouseApplication.java': MAIN, Y: NAME, P + 'kitchen/internal/Stove.java': STOVE, P + 'kitchen/Kitchen.java': KITCHEN}
# ---- cycle
ORD2 = """package com.example.house.orders;

import com.example.house.kitchen.Kitchen;
import org.springframework.stereotype.Service;

@Service
public class Orders {

    private final Kitchen kitchen;
    private String state = "open";

    public Orders(Kitchen kitchen) {
        this.kitchen = kitchen;
    }

    public void place(String dish) {
        kitchen.cook(dish);
    }

    public void ready() {
        state = "ready";
    }
}
"""
KIT2 = """package com.example.house.kitchen;

import com.example.house.orders.Orders;
import org.springframework.context.annotation.Lazy;
import org.springframework.stereotype.Service;

@Service
public class Kitchen {

    private final Orders orders;

    public Kitchen(@Lazy Orders orders) {
        this.orders = orders;
    }

    public void cook(String dish) {
        orders.ready();
    }
}
"""
KIT3 = """package com.example.house.kitchen;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;

@Service
public class Kitchen {

    public record DishReady(String dish) {}

    private final ApplicationEventPublisher events;

    public Kitchen(ApplicationEventPublisher events) {
        this.events = events;
    }

    public void cook(String dish) {
        events.publishEvent(new DishReady(dish));
    }
}
"""
ORD3 = ORD2.replace("""    public void ready() {
        state = "ready";
    }""", """    @EventListener
    void on(Kitchen.DishReady ready) {
        state = "ready";
    }""").replace('import org.springframework.stereotype.Service;', 'import org.springframework.context.event.EventListener;\nimport org.springframework.stereotype.Service;')
TILLI = """@org.springframework.modulith.ApplicationModule(displayName = "The till", allowedDependencies = "kitchen :: events")
package com.example.house.till;
"""
NI = """@org.springframework.modulith.NamedInterface("events")
package com.example.house.kitchen.events;
"""
DREADY = """package com.example.house.kitchen.events;

public record DishReady(String dish) {}
"""
TILL_BAD = """package com.example.house.till;

import com.example.house.kitchen.Kitchen;
import com.example.house.kitchen.events.DishReady;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Service;

@Service
public class Till {

    private final Kitchen kitchen;

    public Till(Kitchen kitchen) {
        this.kitchen = kitchen;
    }

    @EventListener
    void on(DishReady ready) {}
}
"""
WALLP = WALLS.replace('.verify();', '.verify().forEach(System.out::println);')
PGY = NAME + """  datasource:
    url: jdbc:postgresql://localhost:5432/house
    username: app
    password: secret
  sql:
    init:
      mode: always
"""
OP = """package com.example.house.orders;

public record OrderPlaced(long id, String dish) {}
"""
ORDL = """package com.example.house.orders;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

@RestController
public class Orders {

    private final JdbcClient db;
    private final ApplicationEventPublisher events;

    public Orders(JdbcClient db, ApplicationEventPublisher events) {
        this.db = db;
        this.events = events;
    }

    @PostMapping("/orders/{dish}")
    @Transactional
    public String place(@PathVariable String dish) {
        long id = db.sql("insert into orders (dish) values (?) returning id").param(dish).query(Long.class).single();
        events.publishEvent(new OrderPlaced(id, dish));
        return "order " + id + " taken";
    }
}
"""
KITL = """package com.example.house.kitchen;

import com.example.house.orders.OrderPlaced;
import org.slf4j.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.stereotype.Service;

@Service
public class Kitchen {

    private static final Logger log = LoggerFactory.getLogger(Kitchen.class);
    private final boolean gas;

    public Kitchen(@Value("${house.gas:true}") boolean gas) {
        this.gas = gas;
    }

    @ApplicationModuleListener
    void on(OrderPlaced order) {
        if (order.dish().equals("Dosa") && !gas) throw new IllegalStateException("no gas for the big pan");
        if (order.dish().equals("Vada") && !gas) Runtime.getRuntime().halt(1);
        log.info("cooked {} for order {}", order.dish(), order.id());
    }
}
"""
AGAIN = """package com.example.house;

import java.time.Duration;
import org.springframework.modulith.events.*;
import org.springframework.web.bind.annotation.*;

@RestController
class Again {

    private final FailedEventPublications failed;

    Again(FailedEventPublications failed) {
        this.failed = failed;
    }

    @PostMapping("/again")
    void again() {
        failed.resubmit(ResubmissionOptions.defaults());
    }
}
""".replace('import java.time.Duration;\n','')
OSQL = "create table if not exists orders (id bigint generated always as identity primary key, dish text not null);\n"
JB = ['spring-boot-starter-jdbc', 'spring-boot-starter-webmvc', MO + 'spring-modulith-starter-jdbc', MO + 'spring-modulith-events-api', 'org.postgresql:postgresql::runtime']
Q = lambda s, **k: shell(f'psql -c "{s}"', **k)
PO = lambda d: curl(f'-s -X POST localhost:8080/orders/{d}')
REG = Q("select serialized_event as event, status, completion_attempts as attempts, completion_date is not null as done from event_publication order by publication_date")
KT = """package com.example.house.kitchen;

import static org.assertj.core.api.Assertions.assertThat;

import com.example.house.orders.OrderPlaced;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.ApplicationContext;
import org.springframework.modulith.test.*;

@ApplicationModuleTest
class KitchenTest {

    @Autowired ApplicationContext house;

    @Test
    void an_order_becomes_a_dish(Scenario scenario) {
        scenario.publish(new OrderPlaced(7, "Idli"))
                .andWaitForEventOfType(DishReady.class)
                .matching(ready -> ready.order() == 7)
                .toArrive();
    }

    @Test
    void only_the_kitchen_is_open() {
        assertThat(house.containsBean("kitchen")).isTrue();
        assertThat(house.containsBean("orders")).isFalse();
    }
}
"""
OT = """package com.example.house.orders;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.modulith.test.*;

@ApplicationModuleTest
class OrdersTest {

    @Autowired Orders orders;

    @Test
    void an_order_is_announced(AssertablePublishedEvents events) {
        orders.place("Idli");
        assertThat(events).contains(OrderPlaced.class).matching(order -> order.dish().equals("Idli"));
    }
}
"""
KITT = """package com.example.house.kitchen;

import com.example.house.orders.OrderPlaced;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.stereotype.Service;

@Service
public class Kitchen {

    private final ApplicationEventPublisher events;

    public Kitchen(ApplicationEventPublisher events) {
        this.events = events;
    }

    @ApplicationModuleListener
    void on(OrderPlaced order) {
        events.publishEvent(new DishReady(order.id(), order.dish()));
    }
}
"""
DR = """package com.example.house.kitchen;

public record DishReady(long order, String dish) {}
"""
L = {'pom.xml': mpom(*JB), P + 'HouseApplication.java': MAIN, Y: PGY, SQL: OSQL, P + 'orders/OrderPlaced.java': OP, P + 'orders/Orders.java': ORDL}
KAF = __import__('os').environ.get('SPRING_KAFKA', 'localhost:8649')

TILLJ = """package com.example.house.till;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

@Service
public class Till {

    private final JdbcClient db;

    public Till(JdbcClient db) {
        this.db = db;
    }

    public int sold(String dish) {
        return db.sql("select count(*) from orders where dish = ?").param(dish).query(Integer.class).single();
    }
}
"""
TABT = """package com.example.house;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.*;
import java.util.*;
import java.util.regex.Pattern;
import org.junit.jupiter.api.Test;

class TablesTest {

    static final Map<String, String> OWNER = Map.of("orders", "orders", "sold_dish", "till");
    static final Pattern TABLE = Pattern.compile("\\\\\\\\b(?:from|join|into|update)\\\\\\\\s+(\\\\\\\\w+)");

    @Test
    void every_module_reads_only_its_own_tables() throws Exception {
        var root = Path.of("src/main/java/com/example/house");
        var wrong = new ArrayList<String>();
        try (var files = Files.walk(root)) {
            for (var file : files.filter(f -> f.toString().endsWith(".java")).toList()) {
                var module = root.relativize(file).getName(0).toString();
                var table = TABLE.matcher(Files.readString(file));
                while (table.find()) {
                    var owner = OWNER.get(table.group(1));
                    if (owner != null && !owner.equals(module)) wrong.add(module + " uses the table " + table.group(1) + " of " + owner);
                }
            }
        }
        assertThat(wrong).isEmpty();
    }
}
""".replace('\\\\\\\\','\\\\')
TILLE = """package com.example.house.till;

import com.example.house.orders.OrderPlaced;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.web.bind.annotation.*;

@RestController
public class Till {

    private final JdbcClient db;

    public Till(JdbcClient db) {
        this.db = db;
    }

    @ApplicationModuleListener
    void on(OrderPlaced order) {
        db.sql("insert into sold_dish (order_id, dish) values (?, ?) on conflict do nothing").params(order.id(), order.dish()).update();
    }

    @GetMapping("/sold/{dish}")
    public int sold(@PathVariable String dish) {
        return db.sql("select count(*) from sold_dish where dish = ?").param(dish).query(Integer.class).single();
    }
}
"""
DOC = """package com.example.house;

import org.junit.jupiter.api.Test;
import org.springframework.modulith.core.ApplicationModules;
import org.springframework.modulith.docs.Documenter;

class PlanTest {

    @Test
    void draw_the_house() {
        new Documenter(ApplicationModules.of(HouseApplication.class)).writeDocumentation();
    }
}
"""
OPX = """package com.example.house.orders;

import org.springframework.modulith.events.Externalized;

@Externalized("orders::#{dish()}")
public record OrderPlaced(long id, String dish) {}
"""
KY = PGY + """  kafka:
    bootstrap-servers: localhost:9092
"""
KC = __import__('os').environ.get('KAFKA_BIN', '/tmp/sd-kafka/bin') + '/kafka-console-consumer.sh'

TILL_OK = """package com.example.house.till;

import com.example.house.kitchen.events.DishReady;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Service;

@Service
public class Till {

    private int plates;

    @EventListener
    void on(DishReady ready) {
        plates++;
    }
}
"""
STOCK = """package com.example.house.stock;

import com.example.house.orders.OrderPlaced;
import org.springframework.context.event.EventListener;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

@Service
public class Stock {

    private final JdbcClient db;

    public Stock(JdbcClient db) {
        this.db = db;
    }

    @EventListener
    void on(OrderPlaced order) {
        int taken = db.sql("update stock set portions = portions - 1 where dish = ? and portions > 0").param(order.dish()).update();
        if (taken == 0) throw new IllegalStateException(order.dish() + " is sold out");
    }
}
"""
SOLDOUT = """package com.example.house;

import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

@RestControllerAdvice
class Answers {

    @ExceptionHandler
    ResponseEntity<String> soldOut(IllegalStateException e) {
        return ResponseEntity.status(HttpStatus.CONFLICT).body(e.getMessage());
    }
}
"""
KITG = """package com.example.house.kitchen;

import com.example.house.orders.OrderPlaced;
import org.slf4j.*;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.modulith.events.ApplicationModuleListener;
import org.springframework.stereotype.Service;

@Service
public class Kitchen {

    private static final Logger log = LoggerFactory.getLogger(Kitchen.class);
    private final JdbcClient db;

    public Kitchen(JdbcClient db) {
        this.db = db;
    }

    @ApplicationModuleListener
    void on(OrderPlaced order) {
        int fresh = db.sql("insert into dish (order_id, name) values (?, ?) on conflict do nothing").params(order.id(), order.dish()).update();
        log.info(fresh == 1 ? "cooked {} for order {}" : "{} for order {} is on the table already", order.dish(), order.id());
    }
}
"""
AGAINS = AGAIN.replace("    @PostMapping", "    @org.springframework.scheduling.annotation.Scheduled(fixedDelay = 300)\n    @PostMapping")
RUNS = mvn('test', keep=r'^\[(?:INFO|ERROR)\] Tests run:.* -- in ')
F = P + 'kitchen/'
OR = P + 'orders/Orders.java'
WT = U + 'WallsTest.java'
CODES = {
    'far': boot({'pom.xml': mpom(*BASE, 'spring-boot-starter-restclient'), **B, OR: ORDERS_OK, P + 'Distance.java': FAR}, [mvn(), start(keep='Started'), shell('sleep 5'), log(keep='one call'), stop(keep='^$')], 'How far is the kitchen', keep=[P + 'Distance.java'],
        notes={P + 'Distance.java': [('kitchen.cook("Idli")', 'The call in the same program, 500 times.'), ('http.get()', 'The same method, asked over HTTP on the same machine.'), ('if (round == 2)', 'The first two rounds only warm up the JVM.')]}),
    'plan': boot({'pom.xml': mpom(*BASE, *TEST), **B, OR: ORDERS_OK, WT: WALLP}, [mvn('test', keep=r'^(#|>|\s+[+o-] )|Tests run.*in ')], 'The plan of the house', keep=['pom.xml', WT],
        notes={'pom.xml': [('spring-modulith-starter-core', 'The annotations and the model of the modules.'), ('spring-modulith-starter-test', 'The support for tests.'), ('spring-modulith-bom', 'One version for all parts of Modulith.')], WT: [('ApplicationModules.of', 'Reads the compiled classes. No Spring is started.')]}),
    'wall': boot({'pom.xml': mpom(*BASE, *TEST), **B, OR: ORDERS_BAD, WT: WALLS}, [mvn('-q package -DskipTests'), start(keep='Started'), curl('-s -X POST localhost:8080/orders/Idli'), stop(keep='^$'), mvn('test', fail=True, keep=r'^\[ERROR\] Tests run:.* -- in |^- Module|^Orders declares|^Method|^Field|^Constructor', max=9)], 'Through the wall', keep=[OR, F + 'internal/Stove.java', WT],
        notes={OR: [('kitchen.internal.Stove', 'Java has no objection. The class is public.')], WT: [('verify()', 'Throws, with a list of everything that is not allowed.')]}),
    'wall2': boot({'pom.xml': mpom(*BASE, *TEST), **B, OR: ORDERS_OK, WT: WALLS}, [RUNS], 'Through the door', keep=[F + 'Kitchen.java', OR]),
    'cycle': boot({'pom.xml': mpom(*BASE, *TEST), P + 'HouseApplication.java': MAIN, OR: ORD2, F + 'Kitchen.java': KIT2, WT: WALLS}, [mvn('test', fail=True, keep=r'^\[ERROR\] Tests run:.* -- in |Slice|  - ', max=12)], 'Each one needs the other', keep=[OR, F + 'Kitchen.java'],
        notes={OR: [('kitchen.cook(dish)', 'Orders call the kitchen.')], F + 'Kitchen.java': [('@Lazy', 'A trick that lets Spring start in spite of the circle.'), ('orders.ready()', 'And the kitchen calls the orders.')]}),
    'cycle2': boot({'pom.xml': mpom(*BASE, *TEST), P + 'HouseApplication.java': MAIN, OR: ORD3, F + 'Kitchen.java': KIT3, WT: WALLS}, [RUNS], 'The kitchen rings a bell', keep=[F + 'Kitchen.java', OR],
        notes={F + 'Kitchen.java': [('record DishReady', 'The event belongs to the one who says it.'), ('events.publishEvent', 'The kitchen does not know who listens.')], OR: [('@EventListener', 'Orders know the kitchen anyway, so they may listen to it.')]}),
    'doors': boot({'pom.xml': mpom(*BASE, *TEST), P + 'HouseApplication.java': MAIN, F + 'Kitchen.java': KITCHEN, F + 'internal/Stove.java': STOVE, F + 'events/package-info.java': NI, F + 'events/DishReady.java': DREADY, P + 'till/package-info.java': TILLI, P + 'till/Till.java': TILL_BAD, WT: WALLS}, [mvn('test', fail=True, keep=r'^\[ERROR\] Tests run:.* -- in |Violations: - ')], 'A door with a name', keep=[F + 'events/package-info.java', P + 'till/package-info.java', P + 'till/Till.java'],
        notes={F + 'events/package-info.java': [('NamedInterface', 'This package is open for others, under the name events.')], P + 'till/package-info.java': [('allowedDependencies', 'The till may use this one door and nothing else.')], P + 'till/Till.java': [('private final Kitchen kitchen', 'The main door of the kitchen, which is not on the list.')]}),
    'letters': boot({**L, F + 'Kitchen.java': KITL, P + 'Again.java': AGAIN}, [mvn(), start('--house.gas=false', keep='Started'), PO('Idli'), PO('Dosa'), shell('sleep 1'), log(keep='Kitchen :|^java|ERROR'), REG, PO('Vada'), stop(keep='^$'),
         start(keep='Started|Kitchen :'), REG, curl('-s -X POST localhost:8080/again'), shell('sleep 1'), log(keep='Kitchen :'), REG, stop(keep='^$'), start('--spring.modulith.events.republish-outstanding-events-on-restart=true', keep='Started|Kitchen :'), stop(keep='^$'), REG], 'Three orders, no gas', pg='house', keep=[OR, F + 'Kitchen.java', P + 'Again.java'],
        notes={OR: [('@Transactional', 'Order and event belong together.'), ('events.publishEvent', 'The registry notes the event in the same transaction.')], F + 'Kitchen.java': [('@ApplicationModuleListener', 'After the commit, on another thread, in a transaction of its own.'), ('throw new', 'Dosa needs the big pan, so this one fails.'), ('halt(1)', 'With Vada the plug is pulled.')], P + 'Again.java': [('FailedEventPublications', 'A bean of Modulith that knows all events with the state FAILED.'), ('failed.resubmit', 'Try all of them again.')]}),
    'tests': boot({**L, 'pom.xml': mpom(*JB, *TEST), F + 'Kitchen.java': KITT, F + 'DishReady.java': DR, U + 'kitchen/KitchenTest.java': KT, U + 'orders/OrdersTest.java': OT}, [RUNS], 'One room at a time', pg='house', keep=[F + 'Kitchen.java', U + 'kitchen/KitchenTest.java', U + 'orders/OrdersTest.java'],
        notes={U + 'kitchen/KitchenTest.java': [('@ApplicationModuleTest', 'Start only the module of this package.'), ('scenario.publish', 'Say the event in a transaction and commit it.'), ('andWaitForEventOfType', 'Wait until this event comes back.'), ('containsBean("orders")).isFalse()', 'The other module was not started.')], U + 'orders/OrdersTest.java': [('AssertablePublishedEvents', 'All events of this test are written down here.')]}),
    'blind': boot({**L, 'pom.xml': mpom(*JB, *TEST), P + 'till/Till.java': TILLJ, WT: WALLS, U + 'TablesTest.java': TABT}, [mvn('test', fail=True, keep=r'Tests run:.*in |^Expecting|^\s+\["', max=4)], 'A hole that verify() does not see', pg='house', keep=[P + 'till/Till.java', U + 'TablesTest.java'],
        notes={P + 'till/Till.java': [('from orders', 'A table of the module orders. For Java this is only a text.')], U + 'TablesTest.java': [('OWNER', 'Which module owns which table.'), ('Pattern.compile', 'The word after from, join, into or update.')]}),
    'copy': boot({**L, 'pom.xml': mpom(*JB, *TEST), SQL: OSQL + 'create table if not exists sold_dish (order_id bigint primary key, dish text not null);\n', P + 'till/Till.java': TILLE, WT: WALLS, U + 'TablesTest.java': TABT}, [RUNS, mvn('-q package -DskipTests'), start(keep='Started'), PO('Idli'), PO('Idli'), PO('Dosa'), shell('sleep 1'), curl('-s localhost:8080/sold/Idli'), stop(keep='^$')], 'The till keeps its own book', pg='house', keep=[SQL, P + 'till/Till.java']),
    'doc': boot({**L, 'pom.xml': mpom(*JB, *TEST, MO + 'spring-modulith-docs::test'), F + 'Kitchen.java': KITT, F + 'DishReady.java': DR, U + 'PlanTest.java': DOC}, [mvn('-q test', keep='^$'), shell('ls target/spring-modulith-docs'), shell('grep "^Rel" target/spring-modulith-docs/components.puml'), shell('cat target/spring-modulith-docs/module-kitchen.adoc')], 'The house draws itself', pg='house', keep=[U + 'PlanTest.java']),
    'kafka': boot({**L, 'pom.xml': mpom(*JB, 'spring-boot-starter-kafka', MO + 'spring-modulith-events-kafka'), Y: KY, P + 'orders/OrderPlaced.java': OPX}, [mvn(), start(keep='Started', env={'SPRING_KAFKA_BOOTSTRAP_SERVERS': KAF}, shown='java -jar target/house-1.0.0.jar'), PO('Idli'), PO('Dosa'), shell('sleep 1'), shell(f'{KC} --bootstrap-server {KAF} --topic orders --from-beginning --timeout-ms 5000 --formatter-property print.key=true 2>/dev/null', shown='bin/kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic orders --from-beginning --timeout-ms 5000 --formatter-property print.key=true'), REG, stop(keep='^$')], 'The same event, for another house', pg='house', keep=[P + 'orders/OrderPlaced.java'],
        notes={P + 'orders/OrderPlaced.java': [('@Externalized', 'Topic orders, and the dish as key.')]}),
    'sol-door': boot({'pom.xml': mpom(*BASE, *TEST), P + 'HouseApplication.java': MAIN, F + 'Kitchen.java': KITCHEN, F + 'internal/Stove.java': STOVE, F + 'events/package-info.java': NI, F + 'events/DishReady.java': DREADY, P + 'till/package-info.java': TILLI, P + 'till/Till.java': TILL_OK, WT: WALLS}, [RUNS], 'Only the door on the list', keep=[P + 'till/Till.java']),
    'sol-stock': boot({**L, 'pom.xml': mpom(*JB, *TEST), SQL: OSQL + "create table if not exists stock (dish text primary key, portions int not null);\ninsert into stock values ('Idli', 1) on conflict do nothing;\n", P + 'stock/Stock.java': STOCK, P + 'Answers.java': SOLDOUT, WT: WALLS}, [mvn('-q package -Dtest=WallsTest', keep='^$'), start(keep='Started'), PO('Idli'), PO('Idli'), Q('select * from orders'), Q('select * from stock'), stop(keep='^$')], 'The last portion', pg='house', keep=[P + 'stock/Stock.java']),
    'sol-abandon': boot({**L, P + 'HouseApplication.java': MAIN.replace('@SpringBootApplication', '@SpringBootApplication\n@org.springframework.scheduling.annotation.EnableScheduling'), F + 'Kitchen.java': KITL, P + 'Again.java': AGAINS}, [mvn(), start('--house.gas=false --spring.modulith.events.resubmission.abandon-after-attempts=3', keep='Started'), PO('Dosa'), shell('sleep 3'), REG, stop(keep='^$')], 'Three attempts are enough', pg='house', keep=[P + 'Again.java']),
    'sol-twice': boot({**L, SQL: OSQL + 'create table if not exists dish (order_id bigint primary key, name text not null);\n', F + 'Kitchen.java': KITG, P + 'Again.java': AGAIN}, [mvn(), start(keep='Started'), PO('Idli'), shell('sleep 1'), Q("update event_publication set status = 'FAILED', completion_date = null"), curl('-s -X POST localhost:8080/again'), shell('sleep 1'), log(keep='Kitchen :'), Q('select * from dish'), stop(keep='^$')], 'The same letter twice', pg='house', keep=[F + 'Kitchen.java']),
}

DG = {
    'grow': {'t': 'How a program grows without falling apart', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['a', 20, 30, 190, 70, 'packages', {'c': 1, 'sub': 'orders, kitchen, till'}],
              ['b', 250, 30, 190, 70, 'verify()', {'c': 2, 'sub': 'walls that are checked'}],
              ['c', 480, 30, 190, 70, 'events', {'c': 3, 'sub': 'no circles, a registry'}],
              ['d', 690, 30, 190, 70, 'own tables', {'c': 3, 'sub': 'nobody reads yours'}],
              ['e', 690, 210, 190, 70, 'a reason', {'c': 4, 'sub': 'load, team, data'}],
              ['f', 440, 210, 200, 70, 'one service', {'c': 4, 'sub': 'the module moves out'}],
              ['g', 150, 210, 230, 70, 'stay as you are', {'c': 1, 'sub': 'one program, one release'}]],
        'e': [['a', 'b', {'id': 'x1'}], ['b', 'c', {'id': 'x2'}], ['c', 'd', {'id': 'x3'}], ['d', 'e', {'id': 'x4'}], ['e', 'f', {'id': 'x5', 'l': 'yes'}], ['e', 'g', {'id': 'x6', 'l': 'no'}]],
        'st': [[['a'], 'Give each subject of the business a package of its own.'],
               [['b', 'x1'], 'Let a test check that nobody goes through the walls.'],
               [['c', 'x2'], 'Break the circles with events, and let the registry remember them.'],
               [['d', 'x3'], 'Give each module its own tables.'],
               [['e', 'x4'], 'Now a module could move out at any time. The question is whether there is a reason.'],
               [['f', 'x5'], 'If there is one, this module becomes a service, and the others stay together.'],
               [['g'], 'If there is none, you stay as you are. Most programs may stop here.']]},
}

PARTS = [
    part('far', '🏘️', 'One house or many: what a wall of network costs', '''
<p>A family runs an inn. The kitchen, the bar and the office are in one house. When the cook needs the number of guests, he calls through the door. One day somebody says that big hotels have a separate building for each of these, and that this is how it is done. So they build three houses on the hill. Now the cook writes a note, a boy runs over with it, and sometimes he falls. In winter the path is closed. Each house needs its own stove, its own key and somebody who sweeps the snow. The quarrel about who may take what from the fridge is still the same as before.</p>
<p>A program that is built and started as one piece is called a <b>monolith</b>, from the Greek word for a single stone. A system of many small programs that talk to each other over the network consists of <b>microservices</b>. The word monolith is often used as an insult. What people mean by it is something else, a program in which everything uses everything. Its nickname is the <b>big ball of mud</b>. You can have this in one program, and you can have it in twenty of them, with a network in between.</p>
<h3>The distance, measured</h3>
<p>Our house has a kitchen with a method <code>cook</code>. We call it 500 times directly, and 500 times over HTTP, on the same machine and in the same process.</p>
[[far]]
<p>The direct call took 188 nanoseconds, less than a fifth of a thousandth of a millisecond. Over HTTP it took 1,402,252 nanoseconds, so 1.4 milliseconds. That is about 7,500 times as long, although the note never left the machine. Between two machines a real network comes on top. The time goes into turning objects into text and back, into connections, and into the many layers of a web server on both sides.</p>
<p>The time is not even the worst part. A call of a method either comes back or throws an exception. A call over the network can also stay away, arrive twice, or be answered by a version of the other program from last week. All of chapter 10 was about this. And in a single program you can put two changes into one transaction. Between two programs you cannot, and you need the outbox from the last chapter.</p>
<h3>Calculate the snow</h3>
<p>A request needs five other parts, one after the other. Each of them works 99.9 percent of the time.</p>
<ol>
<li>All five must be up at the same time: 0.999<sup>5</sup> = 0.995. So 99.5 percent of the requests work.</li>
<li>A month has 43,200 minutes. One part alone is away for 43 minutes.</li>
<li>With five in a row 0.5 percent of 43,200 is about 216 minutes a month.</li>
</ol>
<p>Nobody has become less careful. The chain has become longer. Try other numbers, and switch the parts back into one program at the end.</p>
<div class="viz" data-viz="jzfar"></div>
<h3>What people really want when they split</h3>
<p>Ask a team why it wants services, and the answer is usually about order. Nobody understands the code any more. A change in the bill breaks the kitchen. Twenty people get in each other's way. These are problems of walls. They can be solved with walls inside of the house, and such walls cost nothing at run time. A program like this is called a <b>modular monolith</b>. It is one program, one release and one database, with parts that know little about each other.</p>
<p>Two companies have written about it openly. Shopify <a href="https://shopify.engineering/shopify-monolith">reported</a> in September 2020 that its main program had more than 2.8 million lines of Ruby and had been divided into 37 components. The company did not cut it into services. It wrote a tool that checks in each change whether one component reaches into another. Only a few things were taken out, for example the storage of credit card data, and there was a good reason for each.</p>
<p>Segment went the other way round. In July 2018 it <a href="https://www.twilio.com/en-us/blog/developers/best-practices/goodbye-microservices">told</a> how more than 140 services had been put back into one. Three people had been busy most of the time with just keeping these services alive. The article also names the price of the way back. If one part fails badly, it can now pull all others down with it.</p>
<h3>What you give up in one house</h3>
<p>It would be dishonest to stop here. In one program all modules share one memory. If the module that makes pictures fills the heap, the orders die with it. They share one pool of connections and one set of threads. A slow report can starve the checkout. And when the pictures need more machines, the whole program is copied, with everything in it.</p>
<p>Much of this can be softened. A <code>@ConcurrencyLimit</code> on the report from chapter 10 keeps it from taking all threads. A pool of its own with three connections keeps it from emptying the common one. And copying a whole program costs little if it needs 400 MB of memory. Ten copies are 4 GB, which is one small machine. You can even start the same program in two roles, some copies for the web and some for the jobs at night, and switch modules on and off with settings. That is often the first step, long before a second program.</p>
<h3>When several houses are right</h3>
<p>There are real reasons for a service of its own. One part needs forty machines and the rest needs two. One part must be up when everything else is down. One part handles data that only few people may see. Two teams want to release on different days without asking each other, and both are big enough to run something at night. If none of this is true for you, a network between your packages gives you all of the costs and none of the gain. A common belief is that one should start with services, because later it is too late. It is the opposite. In one program you can move a wall in an afternoon. Between two services with separate data it takes months. So first find out where the walls belong. The rest of the chapter shows how to build them so that they hold.</p>
''', kw=['modular monolith', 'monolith', 'microservices', 'big ball of mud', 'network latency', 'availability', 'Shopify monolith', 'Segment microservices', 'Packwerk', 'distributed monolith', 'method call vs HTTP', 'service boundaries', 'when to use microservices', 'coupling']),

    part('wall', '🧱', 'Walls that hold: modules and verify()', '''
<p>In an open plan office the desks of the accountants are marked with a yellow line on the floor. Everybody knows that one does not step over it. Then somebody is in a hurry and just needs a stamp. The next week two people do it. After a year nobody sees the line any more, and in a drawer of the accountants lies the lunch of the sales team. A line on the floor is a wish. A wall is a wall.</p>
<p>Java has such lines, the packages. But most classes in a Spring program are <code>public</code>, since other packages of the same part need them, and public means for everybody. There is no word in Java for <i>public within my part of the house</i>. The word <code>internal</code> in a package name is only a yellow line. <b>Spring Modulith</b> makes a wall out of it. It is a project of the Spring team, and we use version 2.2.0, which belongs to Boot 4.2.</p>
<h3>Each package below the main class is a module</h3>
<p>The rule is short. A <b>module</b> is a package that lies directly below the package of your main class. What lies directly in it is the <b>API</b>, the door for others. What lies in packages further below is internal. You need no annotation for this. The test below prints how Modulith sees our house.</p>
[[plan]]
<p>There are two modules. In the kitchen <code>Kitchen</code> has a plus sign, which means that others may use it. <code>internal.Stove</code> has a small circle and is hidden. Nothing was started for this test. The tool reads the compiled classes and looks at which one mentions which other.</p>
<p>Look also at how the program is cut. The packages are called orders, kitchen and till. They are named after what the business does. Many projects have packages called controller, service and repository instead. There each change, for example a note on an order, touches all three, and no wall can be built, because each part needs each other one. Cut along the subjects and not along the kinds of classes.</p>
<h3>Somebody goes through the wall</h3>
<p>A colleague needs the minutes for an order. She finds the class <code>Stove</code>, sees that it is public, and uses it.</p>
[[wall]]
<p>The program compiles, starts and gives the right answer. <i>Idli, ready in 9 minutes</i>. A review could easily miss it. The test does not. It says that the module orders depends on a non-exposed type, and lists each place, the field, the constructor, and the call in line 17. Nothing has gone wrong yet. It would have gone wrong three months later, when the kitchen gets a second stove and changes a class which it believed to be its own private matter.</p>
<p>The repair is to use the door. <code>Kitchen</code> has a method that gives the answer, without saying that there is a stove at all.</p>
[[wall2]]
<p>The test is green. If the kitchen had no such method, that would be a reason for a talk between two people, and this talk is what the wall is for. Either the kitchen offers something more, or the wish belongs somewhere else.</p>
<h3>How to find the rooms</h3>
<p>Nobody can tell you the right cut from outside, but there are questions that help. Write down ten sentences about what your business does: a guest orders a dish, the kitchen cooks it, the till writes a bill, the stock is counted. The subjects of the sentences are good candidates. Then look at the last twenty changes and note for each which candidates it would have touched. If most of them stay in one room, the cut is good. If two rooms are always touched together, they are one.</p>
<p>Listen to the words, too. For the kitchen a dish has a recipe and a time. For the till it has a price and a tax. If you make one class <code>Dish</code> for both, it grows with each wish of either side. Let each module have a <code>Dish</code> of its own with three fields. They share the number of the dish and nothing else. Two small classes with the same name look like repetition. In truth they are two different thoughts.</p>
<h3>Three rules, one after the other</h3>
<p>The test checks whether the used class is exposed, whether you have allowed this door, if you have made a list, and whether there is a circle. The next part explains the last two. In the animation you can already try them out. Choose also the last entry, the SQL statement.</p>
<div class="viz" data-viz="jzwall"></div>
<p>With the statement all three rules are silent. A table is no class. Keep this in mind, we come back to it in the part about tables.</p>
<h3>What the wall does not do</h3>
<p>It exists only in the test. If nobody runs the test, or if somebody switches it off for a week, there is no wall. So it must be part of the build that decides whether a change may go in. It takes one or two seconds. You can also set <code>spring.modulith.runtime.verification-enabled=true</code> and let the program refuse to start, but that is late.</p>
<p>It does not see reflection, texts in SQL, or addresses in HTTP calls. And it cannot tell you whether your modules are cut in a good way. If a module has twenty classes in its door and two behind it, the wall is there and protects nothing. A good module is like a good shop counter, narrow in front and deep behind.</p>
<h3>Beginning in an old program</h3>
<p>In a program that has grown for years <code>verify()</code> will list hundreds of places. Nobody repairs these in one go. Begin with one module whose subject you know well. With <code>detectViolations().filter(...)</code> you can let the known places pass and stop only new ones. Write the number of known places on the wall of the office. It should become smaller each week, and it must never become larger. Shopify works in a similar way with lists of known violations. The wrong belief here is that one must tidy up first and can check afterwards. Without a check the mess comes back faster than you tidy.</p>
''', kw=['Spring Modulith', 'ApplicationModules', 'verify', 'application module', 'internal package', 'non-exposed type', 'package by feature', 'package by layer', 'ArchUnit', 'encapsulation', 'spring-modulith-starter-core', 'spring-modulith-bom', 'detectViolations', 'runtime verification', 'architecture test']),

    part('circle', '🔄', 'Going round in circles: cycles, bells and named doors', '''
<p>Two neighbours have lent each other their keys. When Asha has locked herself out, she rings at Ravi's. When Ravi has locked himself out, he rings at Asha's. It works for years. Then both leave their flats on the same evening, each with the key of the other lying on the kitchen table. Neither has done anything wrong. The arrangement has a circle in it, and a circle has no beginning.</p>
<p>In a program a circle arises just as harmlessly. An order goes to the kitchen, so the orders use the kitchen. When the dish is ready, the kitchen tells the order, so the kitchen uses the orders. Both calls make sense. Together they mean that neither can be understood, tested or released without the other. In truth there are no two modules any more but one, with a line painted through the middle.</p>
<h3>The circle in code</h3>
[[cycle]]
<p>Without a trick Spring would refuse to start this. Two beans need each other in the constructor, and since Boot 2.6 this is an error, as you read in chapter 2. Somebody wrote <code>@Lazy</code>, which hands in a placeholder at first, and the start succeeds. The error message had been right, and it was silenced. The test finds the circle and prints it: kitchen, orders, kitchen. Below it stand the lines on both sides that form it. You can break it at either side, and this list tells you which one has fewer places.</p>
<h3>A bell instead of a key</h3>
<p>Which of the two arrows is the wrong one can be found out with a question about the business. Can there be orders without a kitchen, and a kitchen without orders. A kitchen could also cook for a wedding. It need not know what an order is. So the arrow from the kitchen to the orders has to go. The kitchen rings a bell instead. It publishes an event, <code>DishReady</code>, and the orders listen.</p>
[[cycle2]]
<p>The test is green. The information still flows from the kitchen to the orders. What has turned round is who knows whom. The class of the event belongs to the kitchen, since it is the one that speaks. The orders import it, and they knew the kitchen before. This is the point to remember. An event does not only make things loose, it turns the arrow round. If you put the event into the wrong module, the circle is still there.</p>
<p>In the animation you see how such a check works. The modules are put into a row, each one after those that it uses. If at some point nobody can be next, the rest is a circle.</p>
<div class="viz" data-viz="jzcycle"></div>
<p>At the start the circle goes through three modules: orders, kitchen, till, and back. Such circles are the usual ones in real programs. No single person sees them, because each of the three only knows his own arrow. Turn one off, and the row can be built.</p>
<h3>Follow the check by hand</h3>
<p>Take the arrows of the animation. Orders use kitchen and guests, kitchen uses till, till uses orders.</p>
<ol>
<li>Who uses nobody. Only guests. It gets place 1.</li>
<li>Who uses only guests. Nobody. The orders also use the kitchen, the kitchen uses the till, and the till uses the orders.</li>
<li>So three are left and none can be next. Follow the arrows from any of them, and you come back to where you started.</li>
<li>Switch off the arrow from the till to the orders. Now the till uses nobody and gets place 2, the kitchen place 3, the orders place 4.</li>
</ol>
<p>This row is worth something in itself. It is the order in which a new colleague should read the program. It is also the order in which modules could be taken out later.</p>
<h3>Doors with a name, and a list of allowed ones</h3>
<p>By default a module may use the door of every other one. In a small house this is fine. In a larger one you want to say more exactly who may use what. The till should hear when a dish is ready, and it should not be able to give orders to the kitchen. For this a module can have more than one door. A package with <code>@NamedInterface</code> becomes a door with a name. And with <code>@ApplicationModule(allowedDependencies = ...)</code> a module writes down which doors it uses. Both annotations stand in the file <code>package-info.java</code>, a file that only describes its package.</p>
[[doors]]
<p>The till used the main door of the kitchen, and it had written down only the door <code>events</code>. The message names the class, the target and what would have been allowed. The class <code>Kitchen</code> is exposed, so without the list nobody would have complained.</p>
<p>The list works like a budget. Of course anybody can add an entry. But then a line appears in the change that says <i>the till now also depends on the kitchen</i>, and somebody will ask why. Without the list this sentence is hidden in an import among thirty others.</p>
<h3>The circle through the attic</h3>
<p>Many programs have a package <code>common</code> or <code>shared</code>. It begins with a class for dates. Then somebody puts <code>Guest</code> into it, because three modules need it, and after a year half of the business lives there. For the check everything is fine. All arrows point to <code>common</code>, and none comes back. But each change in it touches all modules. It is the ball of mud, moved to the attic.</p>
<p>Keep there only what has no opinion about your business: a money type, a format for dates. Everything else has an owner. If three modules need the guest, there is a module <code>guests</code>, and the others ask it or keep the number of the guest. Look into the package once a quarter and count its classes. A growing number is a sign that somebody did not want to decide where a thing belongs.</p>
<h3>How much is enough</h3>
<p>Do not begin with lists for all modules. Begin with the check for circles and internal classes, which costs nothing. Add a list where a module is meant to stay small and independent, usually those at the beginning of the row. A frequent belief is that one should replace all calls between modules by events. A call through the door is easy to follow, and it gives an answer. Use an event if the speaker should not know the listener. If the orders need the price now in order to go on, they should simply ask for it.</p>
''', kw=['cyclic dependency', 'circular dependency', 'cycle detected', '@Lazy', 'dependency inversion', '@NamedInterface', '@ApplicationModule', 'allowedDependencies', 'package-info.java', 'topological order', 'event ownership', 'slice', 'module dependencies', 'ArchUnit slices']),

    part('registry', '📒', 'The book of announcements: events that are not forgotten', '''
<p>In the last chapter the cook called through the kitchen, and whoever was in the cellar at that moment did not hear it. Then we built a tray for letters. In this inn there is something in between. Beside the door hangs a book. Whoever announces something also writes it into the book, one line for each person who should know. Each of them makes a tick when he has done his part. In the evening the landlady goes through the book and looks for lines without a tick.</p>
<p>This book is the <b>event publication registry</b> of Spring Modulith. It is an outbox like the one that you built by hand, for events within one program. You add the starter <code>spring-modulith-starter-jdbc</code>, and a table named <code>event_publication</code> is created. The listener gets another annotation, <code>@ApplicationModuleListener</code>. It is short for three that you know: <code>@Async</code>, <code>@TransactionalEventListener</code> and <code>@Transactional</code> with <code>REQUIRES_NEW</code>. So the listener runs after the commit, on another thread, and in a transaction of its own.</p>
<h3>Three orders and no gas</h3>
<p>The gas in the kitchen is off. Idli can be made without it. Dosa needs the big pan, so the listener throws an exception. With Vada we pull the plug in the middle of cooking.</p>
[[letters]]
<p>All three guests read that their order was taken. Go through the tables one after the other. After the first two orders Idli is <code>COMPLETED</code>, and Dosa is <code>FAILED</code> with one attempt. The log shows the exception. Up to here it is the same as with a plain <code>@TransactionalEventListener</code>, with the difference that the book knows about it.</p>
<p>Then Vada came, and the program died. After the restart the row of Vada says <code>PROCESSING</code>. Nobody is processing anything. The row was written before the listener began, and nobody was left to change it. In the other part of the program there would be no trace at all of this event without the book.</p>
<p>Now comes the point that most people miss. The program was started normally, and <i>nothing happened</i>. The book remembers, but it does not act. We called <code>/again</code>, which asks the bean <code>FailedEventPublications</code> to send out all failed events once more. Dosa was cooked and has two attempts now. Vada was not touched, because its row does not say <code>FAILED</code>.</p>
<p>For the last start we set <code>republish-outstanding-events-on-restart</code>. This sends out everything that has no tick, whatever its state, and Vada was cooked too. The <a href="https://github.com/spring-projects/spring-modulith/blob/2.2.0/src/docs/antora/modules/ROOT/pages/appendix.adoc">documentation</a> advises against this setting if several copies of the program run. The reason is easy to see now. If copy two starts while copy one is really cooking Vada, copy two would cook it once more.</p>
<div class="viz" data-viz="jzreg"></div>
<h3>A plan that works with several copies</h3>
<p>Try the combinations of power cut and afterwards in the animation. One of them does the right thing without a restart. It has two parts. First a limit after which work counts as stuck: <code>spring.modulith.events.staleness.processing=5m</code>. A monitor then turns such rows into <code>FAILED</code>. The limit must be longer than the longest normal run. Second a job with <code>@Scheduled</code> which calls <code>resubmit</code> every minute or so. One of the assignments does this and also gives up after some attempts.</p>
<p>Work out what a guest experiences in the worst case. The plug is pulled just after the listener began. Restarting takes 30 seconds. The row counts as stuck after 5 minutes, the monitor looks once a minute, and the job runs once a minute. So it can take 5 + 1 + 1 = 7 minutes until the dish is cooked. For a mail this is fine. For a kitchen you would choose smaller numbers.</p>
<h3>How it works inside</h3>
<p>When you publish an event, Modulith looks up which listeners wait for the commit, and writes one row for each of them, in your transaction. In the row stand the name of the listener and the event as JSON. After the commit a small piece of code around the listener sets the state to <code>PROCESSING</code>, calls the listener, and sets the result. Three consequences follow.</p>
<p>An event is stored text. If you rename a field of the record while rows are open, the new version may not be able to read them. Treat events like a message to a stranger, and only add fields.</p>
<p>The name of the listener is stored as well. If you rename the method or the class, the open rows point to a listener that no longer exists. Empty the book before such a change.</p>
<p>And it delivers at least once. The dish is cooked and committed, and then the row is ticked off. Between these two the plug can be pulled as well. So the listener must bear being called twice, here as everywhere. An assignment shows it.</p>
<h3>Which announcement goes where</h3>
<p>You now have four ways to pass on an event, and it helps to decide in a fixed order. If the listener may say no, use <code>@EventListener</code>. If it only wants to know and may miss one now and then, for example a counter, use <code>@TransactionalEventListener</code> with <code>@Async</code>. If it must not miss any, use <code>@ApplicationModuleListener</code> with the registry and a job that tries again. If it lives in another program, use <code>@Externalized</code>, which comes at the end of this chapter, or the outbox that you built yourself. The first two need no table. Do not pay for a book when nobody would ever look something up in it.</p>
<h3>The table grows</h3>
<p>Done rows stay. With 50,000 orders a day and three listeners there are 150,000 rows a day. Set <code>spring.modulith.events.completion-mode=DELETE</code> if you do not need them, or delete old ones at night through <code>CompletedEventPublications</code>. Create the table with Flyway in production, as you do with your own ones, and set <code>spring.modulith.events.jdbc.schema-initialization.enabled=false</code>. The statements are in the documentation. The belief to correct is that a registry guarantees delivery. It guarantees that you <i>can</i> deliver. Somebody still has to look into the book.</p>
''', kw=['event publication registry', '@ApplicationModuleListener', 'event_publication', 'spring-modulith-starter-jdbc', 'FailedEventPublications', 'IncompleteEventPublications', 'ResubmissionOptions', 'republish-outstanding-events-on-restart', 'staleness', 'completion-mode', 'COMPLETED', 'FAILED', 'PROCESSING', 'at least once', 'lost events', 'schema initialization']),

    part('rooms', '🚪', 'One room at a time: tests for a module', '''
<p>The fire brigade checks the kitchen of the inn. It does not ask all guests to leave, and it does not switch off the light in the office. It closes the doors of the kitchen, makes smoke, and sees whether the bell rings. If it had to empty the whole house for each check, it would come once in ten years.</p>
<p>In chapter 8 you got to know two kinds of tests for Spring. A slice cuts horizontally, for example all controllers without the services. <code>@SpringBootTest</code> takes the whole house. With modules there is a third cut, a vertical one: one subject from the web down to the table, and nothing of the others. The annotation is <code>@ApplicationModuleTest</code>. The test class must lie in the package of the module.</p>
<h3>Smoke in, bell out</h3>
<p>The kitchen hears <code>OrderPlaced</code> and says <code>DishReady</code>. The orders say <code>OrderPlaced</code>. We test each of them alone.</p>
[[tests]]
<p>Three tests, all green. In the first one the class <code>Orders</code> did not exist. The test itself said that an order had been placed, and then waited for the answer. The second one proves this. <code>containsBean("orders")</code> is false. In the test for the orders nobody listened, and still we could check that the announcement was made, with the right dish.</p>
<p>The first test class took about five seconds, the other one about half a second. Most of the first number is the start of the JVM and of the first Spring. You know this from the wardrobe in chapter 8. Each module is another setup, so each one starts its own Spring. With ten modules these are ten starts, though each of them is smaller than the whole.</p>
<h3>Why the test needs a scenario</h3>
<p>Think about what a test without help would look like. The listener runs only after a commit. A test with <code>@Transactional</code> rolls back at its end, so nothing would ever be heard. You would have to open a transaction by hand and commit it. Then the listener runs on another thread, so you would have to wait. Somebody would write <code>Thread.sleep(500)</code>, which is too long on a good day and too short on a bad one.</p>
<p><code>Scenario</code> does these three things. <code>publish</code> or <code>stimulate</code> runs in a transaction that is committed. <code>andWaitForEventOfType</code> or <code>andWaitForStateChange</code> looks again and again until the result is there, or until the time is over. And <code>toArrive</code> or <code>toArriveAndVerify</code> says that this is all, or adds further checks. Because it really commits, the rows stay in the database. Clean up at the beginning of the next test, as in chapter 8.</p>
<h3>When the test does not start</h3>
<p>Suppose the orders asked the kitchen directly, <code>kitchen.minutesFor(dish)</code>. In a test for the orders alone there is no kitchen, and the start fails with a missing bean. You have three choices.</p>
<ol>
<li>Put an actor in its place with <code>@MockitoBean Kitchen kitchen</code>. This is usually right.</li>
<li>Start the neighbours too: <code>@ApplicationModuleTest(BootstrapMode.DIRECT_DEPENDENCIES)</code>. This tests the real cooperation, and it is slower.</li>
<li>Ask whether the orders need the answer at all, or whether an event would do.</li>
</ol>
<p>So the test tells you something about the design. If you need five actors to test one module, this module depends on five others. The number of <code>@MockitoBean</code> lines is a measure that nobody can talk away.</p>
<h3>Calculate the gain</h3>
<p>Suppose a program has 10 modules with 20 tests each that need Spring. The start of the whole house takes 12 seconds, that of one module 4 seconds. Each test then takes a tenth of a second.</p>
<ol>
<li>All 200 tests with <code>@SpringBootTest</code> and one shared start need 12 + 200 × 0.1 = 32 seconds.</li>
<li>As module tests they need 10 × 4 + 200 × 0.1 = 60 seconds. This is slower.</li>
<li>Somebody works on the kitchen and runs only its tests. With the whole house that takes 12 + 2 = 14 seconds, and with the module 4 + 2 = 6.</li>
</ol>
<p>So module tests do not pay off through the total time. They pay off for the person who sits in front of the screen and runs the same twenty tests fifty times a day. And they pay off when a test fails. If the kitchen test is red, the mistake is in the kitchen. If one of 200 tests of the whole house is red, it can be anywhere.</p>
<h3>Only what has changed</h3>
<p>A program with 30 modules has many tests, and a change usually touches one or two modules. The test starter of Modulith can find out through Git which files have changed, and then run only the tests of these modules and of those that depend on them. This works because the walls are checked. If the kitchen cannot use the till, a change in the till cannot break the kitchen. Here the wall gives something back each day. On the main branch run all tests anyway, at least once a day, since a wall may have a hole that nobody knows.</p>
<h3>What still needs the whole house</h3>
<p>Module tests do not show whether the modules fit together. The kitchen test says <code>OrderPlaced</code> with values that the author of the test has thought of. If the orders really send a dish in small letters, both tests are green and no dish is cooked. Keep a few tests with <code>@SpringBootTest</code> that go through all modules, one for each important way of a guest. A widespread belief is that good modules make such tests unnecessary. They make most of them unnecessary.</p>
''', kw=['@ApplicationModuleTest', 'Scenario', 'AssertablePublishedEvents', 'andWaitForEventOfType', 'BootstrapMode', 'STANDALONE', 'DIRECT_DEPENDENCIES', 'module integration test', 'vertical slice', 'awaitility', 'async test', 'changed modules', 'reference-commit', '@MockitoBean', 'test selection']),

    part('tables', '🗃️', 'Whose drawer is it: tables that belong to a module', '''
<p>The walls of the inn are thick by now, and each room has its door. Only in the cellar there are no walls. There stand the cupboards of the kitchen, the bar and the office side by side, and whoever goes down can open each of them. The accountant has got used to counting the plates in the kitchen cupboard, to see how many dinners were sold. One day the cook gets a second cupboard and puts half of the plates into it. In the evening the accounts are wrong, and nobody upstairs has changed anything.</p>
<p>The cellar is the database. One program with one database is a good thing, since it gives you transactions and backups in one piece. But a statement such as <code>select ... from orders</code> works from everywhere, and no compiler and no <code>verify()</code> objects.</p>
<h3>A hole in the wall</h3>
<p>The till counts how many portions of a dish were sold. It reads the table of the orders.</p>
[[blind]]
<p>The test for the walls is green. The till uses no class of the orders. The second test is one that we wrote ourselves. It has a small list of which table belongs to whom, searches all classes for words after <i>from</i>, <i>join</i>, <i>into</i> and <i>update</i>, and finds <i>till uses the table orders of orders</i>. It is 15 lines of simple code, and it can be fooled by a strange line break. For a team that wants to keep the rule it is enough. Against a team that does not want to, nothing helps.</p>
<p>What is so bad about reading. The orders are no longer free to change their own table. If they split it, rename a column, or keep cancelled orders in it from now on, the till calculates wrongly. The rule from chapter 6, that old and new code must live with one table, now applies between two parts of your own program, and nobody knows it.</p>
<h3>Three ways to the number</h3>
<p>The till can <b>ask</b>. <code>orders.countSold("Idli")</code> goes through the door, and the orders are free to change what lies behind. This is the right way if the number is asked for now and then. It becomes slow when the till wants to show a list of 500 dishes and asks 500 times. Then the door should offer a method for the whole list.</p>
<p>The orders can offer a <b>view</b>, a named query in the database that belongs to them and that they promise to keep. This is good for reports with large joins.</p>
<p>Or the till keeps a <b>copy</b>. It listens to <code>OrderPlaced</code> and writes what it needs into a table of its own.</p>
[[copy]]
<p>Both tests are green, and after two orders of idli the till says 2. Its table has two columns, the order and the dish. It does not contain the guest or the note, because the till does not need them. The number of the order is the key, and <code>on conflict do nothing</code> makes sure that an event that comes twice is counted once.</p>
<h3>What the copy costs</h3>
<p>The copy is a little late. The event arrives some milliseconds after the commit, or some minutes later if the listener failed. This is called <b>eventual consistency</b>. In the end it is right, and in between it may not be. For a list of the best selling dishes nobody will notice. For the question whether the last portion is still there it is not good enough. Such a rule belongs into the module that owns the number, or into the same transaction, which one of the assignments shows.</p>
<p>The copy also has no past. If you add the till today, it knows nothing about the orders of last year. You have to fill it once, with a method that the orders offer for this purpose. And it takes space. Do not make copies of everything just in case. Each copy is one more thing that can be wrong.</p>
<p>Work it out with numbers. The page of the till is opened 200 times a day and shows 40 dishes. Asking through the door costs one call with one statement, so 200 statements a day. The copy costs one insert for each order, so 50,000 a day, and a new table. Here asking is much cheaper. If the page were opened 200 times a second and the orders had to add up a million rows each time, the copy would win. Count before you copy.</p>
<h3>Foreign keys and migrations</h3>
<p>Within a module use foreign keys as always. Between modules they are a question of taste with a clear trade. A foreign key from the bill to the order protects you from bills without an order. It also ties the two together, since orders can no longer be deleted or moved to another place without the till. If you believe that a module may move out one day, store the number of the order without a foreign key. If you do not believe it, take the protection.</p>
<p>Put the tables of a module into a schema of their own, for example <code>kitchen.dish</code>. Then you see in each statement whose drawer it is, and our test for tables becomes simpler. Modulith can also run the Flyway files of each module from a folder of its own, in the order of the modules. The setting is <code>spring.modulith.runtime.flyway-enabled=true</code>. The common belief that one database means one big model for all is what turns a clean program into a ball of mud from below. One cellar is fine. Label the cupboards.</p>
''', kw=['database per module', 'table ownership', 'shared database', 'read model', 'eventual consistency', 'data duplication', 'event-carried state transfer', 'foreign key between modules', 'schema per module', 'spring.modulith.runtime.flyway-enabled', 'cross module join', 'database view', 'denormalization', 'architecture test for SQL']),

    part('leave', '🚚', 'Moving out: when a module becomes a service', '''
<p>The bakery of the inn has become famous. People come from other towns only for the bread. It needs ten ovens, it works at night, and it has its own staff. Now it makes sense to give it a house of its own. The rest of the inn stays where it is. And since the bakery always had its own door, its own cupboard and its own order book, moving is a matter of a few days.</p>
<p>That is the reward for all the walls. You do not have to decide at the beginning which parts will be services one day. You keep the possibility open, and most of the time you will never use it.</p>
<div class="viz" data-viz="flow" data-k="grow"></div>
<h3>The house draws itself</h3>
<p>Before one moves anything, one wants to see how things hang together. Drawings of a program are usually old on the day on which they are finished. Modulith can make them from the code.</p>
[[doc]]
<p>One test wrote a set of files. The line that begins with <code>Rel</code> comes from the picture of all modules. It says that the kitchen listens to the orders. The other file is a table about the kitchen: its package, its services, and which events it hears. The pictures are in the format of PlantUML, which many editors and wikis can show. Let the build make them and put them where your team reads. Then a new arrow in the picture means that somebody has really added one.</p>
<p>For a running program there is the starter <code>spring-modulith-starter-insight</code>. It adds an address below <code>/actuator</code> with the same information, and it makes a span for each call between modules, so that you see them in the traces of chapter 9.</p>
<h3>The same event, for another house</h3>
<p>If the kitchen moves out, it no longer hears what is called inside. The event has to go to a broker. For this the starter for Kafka and <code>spring-modulith-events-kafka</code> are added, and the event gets one annotation.</p>
[[kafka]]
<p>The orders did not change. They still call <code>publishEvent</code>. Both events arrived in the topic <code>orders</code>, with the dish as the key and the record as JSON. In the book there is a row for each. The sending to Kafka is treated like a listener, so if the broker is away, the row says <code>FAILED</code>, and the event is not lost. This is the outbox from the last chapter, and you got it with one line.</p>
<p>The kitchen is now a program of its own. It gets the topic, a database for its tables, and a record <code>OrderPlaced</code> of its own with the fields that it needs. Do not share the class between the two as a library. Then both would have to be released together, and you would have two houses with one key.</p>
<h3>The way out, step by step</h3>
<ol>
<li>Let the module speak and hear only through events, or through a small interface that could also be answered over HTTP.</li>
<li>Give it its own tables. No other module reads them, and it reads no others.</li>
<li>Send the events to the broker, and let the module read from there, while it is still inside the program. Now you can test the new way at your leisure.</li>
<li>Start the module as a second program with the same code and copy its tables.</li>
<li>Let the new one work, and switch the old one off with a setting. Keep the way back open for some days.</li>
<li>Delete the old module.</li>
</ol>
<p>Steps 1 and 2 are most of the work, and they are useful even if you stop there. If you begin with step 4, you get what is called a <b>distributed monolith</b>: several programs which must be released together, read each other's tables and fail together. It has the costs of both worlds.</p>
<h3>Is there a reason</h3>
<p>Go through these questions, with numbers.</p>
<ol>
<li>Does the module need a very different amount of machines? If the whole program runs on four small ones, no.</li>
<li>Must it stay up when the rest is down, or the other way round?</li>
<li>Do different teams wait for each other at each release? How many hours a week?</li>
<li>Does the law or a customer demand that its data are kept apart?</li>
<li>Does it need another language or another kind of database?</li>
</ol>
<p>And then the other side: who runs it at night, who watches it, and what do users see when it is away. A new service needs a pipeline, alarms, dashboards, secrets, certificates and somebody who updates its libraries each month. Take half a day a month for each as a low estimate. With 20 services these are ten days a month, half of a person, before anybody has built anything new.</p>
<h3>The contract after the move</h3>
<p>While the kitchen was inside, the compiler watched over the event. If somebody renamed the field <code>dish</code>, the program no longer compiled. After the move nobody watches. The orders send JSON, and the kitchen reads what it knows. So a few rules replace the compiler.</p>
<p>Only add fields, and never change the meaning of an old one. The reader ignores what it does not know. If a real change is needed, send the old and the new form side by side for a while, as with expand and contract in chapter 6. Give the event a version in its name or in a field. And keep a test on both sides with the same example file, so that a change on one side turns a test red.</p>
<p>Look at a small example. The orders want to send several dishes instead of one. They add a field <code>dishes</code> with a list and keep <code>dish</code> with the first entry. The kitchen is released with code that reads the list if it is there. When no message without a list has come for a week, the orders drop the old field. Three releases for a change that took ten minutes before the move. This is not an argument against moving. It is a price, and it should appear on the bill before you decide.</p>
<h3>How to tell that a split was wrong</h3>
<p>You notice it when nearly each change touches both services, when they are always released on the same day, and when the test of one needs the other. Then put them back together. Segment has shown that this is not a disgrace. The belief that a growing company needs microservices as a kind of certificate has done much harm. Users see fast pages and few errors. They do not see how many programs there are.</p>
''', kw=['extract a service', 'strangler', '@Externalized', 'spring-modulith-events-kafka', 'Documenter', 'PlantUML', 'C4 diagram', 'spring-modulith-starter-insight', 'distributed monolith', 'monolith to microservices', 'team autonomy', 'cost of microservices', 'event externalization', 'module canvas']),

    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab you put walls into a program that you already have. Take the shop from the earlier chapters, or any other project with at least three subjects in it. Plan two hours. You need nothing new to install, only the PostgreSQL from chapter 5 for the second half.</p>
<div class="lab"><p><b>Lab: walls, a bell and a book.</b></p>
<ol>
<li>Draw the subjects of your program on paper, with an arrow for each <i>uses</i>. Look for circles with your finger.</li>
<li>Sort the classes into packages by subject. Put what others need directly into the package, and all the rest into <code>internal</code>.</li>
<li>Add the BOM and the two starters. Write the test with <code>verify()</code>. Read the list, and compare it with your drawing.</li>
<li>Repair one violation by using the door. If there is no fitting method in the door, write one.</li>
<li>Find a circle, or make one on purpose. Decide which arrow is wrong, and turn it round with an event.</li>
<li>Add <code>spring-modulith-starter-jdbc</code> and change a listener to <code>@ApplicationModuleListener</code>. Let it throw, and look into <code>event_publication</code>.</li>
<li>Kill the program with <code>Runtime.getRuntime().halt(1)</code> inside the listener. Start again and look at the row. Then resubmit it.</li>
<li>Write a test with <code>@ApplicationModuleTest</code> and <code>Scenario</code> for one module. Count how many actors you need.</li>
<li>Search your SQL for tables that belong to another module.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. All four were built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>The till has written down only the door <code>kitchen :: events</code>, and the test complains about the class <code>Kitchen</code>. The till wants to count the plates. Repair it without touching the list.
<details class="sol"><summary>Solution</summary>[[sol-door]]<p>The till does not need the kitchen in order to count. It only has to hear the bell. The field and the constructor are gone, and the test is green. The tempting way is to add <code>"kitchen"</code> to <code>allowedDependencies</code>. The test would be green as well, and the till could now give orders to the cook. If a list grows each time it is in the way, one might as well delete it.</p></details></div>
<div><b class="lv">Medium</b>There is one portion of idli left. The stock is a module of its own. Two guests order it. The second one must be refused, and no order may remain. The orders should not know the stock.
<details class="sol"><summary>Solution</summary>[[sol-stock]]<p>Here a plain <code>@EventListener</code> is right. It runs in the same transaction, and its exception takes the order back. The second guest got a 409, and only order 1 is in the table. The condition <code>portions &gt; 0</code> in the update makes it safe even if both come at once. With <code>@ApplicationModuleListener</code> both orders would have been stored, and the kitchen would find out afterwards. That is the choice between the two: use the plain one if the listener may say no, and the other one if it only wants to know.</p></details></div>
<div><b class="lv">Medium</b>The kitchen should bear hearing the same order twice.
<details class="sol"><summary>Solution</summary>[[sol-twice]]<p>We set the row back by hand, as if the plug had been pulled between the cooking and the tick. The listener ran again, and the insert found the key of order 1 already there. The dish and the key are written in one statement, so there is no gap between them. A check with <code>select</code> before the insert would look the same in this test. It would fail when two threads ask at the same moment and both hear that nothing is there.</p></details></div>
<div><b class="lv">Hard</b>Failed events should be tried again by themselves, and given up after a few attempts.
<details class="sol"><summary>Solution</summary>[[sol-abandon]]<p>A job calls <code>resubmit</code> every 300 ms here, and once a minute in real life. The setting <code>abandon-after-attempts=3</code>, new in Modulith 2.2, gives the event up. In our run the row stands at 4 attempts, the first one and three more, so count on that when you choose the number. <code>ABANDONED</code> rows are not tried again, and the bean <code>AbandonedEventPublications</code> lists them. Raise an alarm when there is one. Without the limit an event that can never succeed would come back every minute for years, and each time it would write an error into the log, until nobody reads the log any more.</p></details></div>
</div>
''', kw=['lab', 'assignments', 'solutions', 'abandon-after-attempts', 'AbandonedEventPublications', 'sold out', 'idempotent listener', 'sync vs async listener', 'refactoring packages', 'exercise', '@EventListener vs @ApplicationModuleListener', 'halt', 'resubmit job']),
]

INFO = {'title': 'One house with good walls', 'panels': [
    panel([['e', '🧱'], ['t', 'verify()', {'b': 1, 'size': 12}]], 'The wall', 'Internal stays internal.', 'Only if the test runs.'),
    panel([['e', '🔔'], ['t', 'DishReady', {'b': 1, 'size': 12}]], 'The bell', 'An event turns the arrow round.', 'It belongs to the speaker.'),
    panel([['e', '📒'], ['t', 'event_publication', {'b': 1, 'size': 9}]], 'The book', 'It remembers what went wrong.', 'You have to try again.'),
    panel([['e', '🗃️'], ['t', 'own tables', {'b': 1, 'size': 11}]], 'The cupboard', 'Nobody reads your tables.', 'Then you can move out.')],
    'remember': 'Cut the program by subjects, let a test check the walls on each change, break circles with events that belong to the speaker, let the registry remember announcements and a job try them again, give each module its own tables, and make a service of it only when you can name the reason.'}

REAL = [
    ['🛍️', 'Shopify, September 2020', 'More than 2.8 million lines of Ruby in one program, divided into 37 components, with a tool that stops changes which break the walls. <a href="https://shopify.engineering/shopify-monolith">Under Deconstruction: The State of Shopify\'s Monolith</a>'],
    ['🔌', 'Segment, July 2018', 'More than 140 services went back into one program. Three engineers had spent most of their time on keeping them alive. The company names the drawbacks too. <a href="https://www.twilio.com/en-us/blog/developers/best-practices/goodbye-microservices">Goodbye Microservices</a>'],
    ['📖', 'The rules of verify()', 'No circles, no internal types, and only what is on the list if there is one. <a href="https://github.com/spring-projects/spring-modulith/blob/2.2.0/src/docs/antora/modules/ROOT/pages/verification.adoc">Spring Modulith 2.2.0, Verification</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome. This chapter puts walls into a program, so that it can grow without turning into a ball of mud.',
        'स्वागत है। यह chapter program के अंदर दीवारें बनाता है, ताकि वह बढ़े पर उलझे नहीं।', 'ಸ್ವಾಗತ. Program ಬೆಳೆದರೂ ಗೊಂದಲವಾಗದಂತೆ ಈ chapter ಗೋಡೆಗಳನ್ನು ಕಟ್ಟುತ್ತದೆ.', 'ସ୍ୱାଗତ। Program ବଢ଼ିଲେ ମଧ୍ୟ ଗୋଳମାଳ ନହେବା ପାଇଁ ଏହି chapter କାନ୍ଥ ତିଆରି କରେ।',
        'مرحبًا. هذا الفصل يبني جدرانًا داخل البرنامج لينمو دون فوضى.', 'Willkommen. Dieses Kapitel zieht Wände in ein Programm, damit es wachsen kann, ohne zu verklumpen.'),
    say('far', 'One or many', 'A call inside a program takes nanoseconds and cannot get lost. A call over the network takes milliseconds and can. Split only for a reason.',
        'Program के अंदर की call nanoseconds लेती है। Network की call milliseconds लेती है और खो सकती है। कारण हो तभी बाँटिए।', 'Program ಒಳಗಿನ call ಕ್ಷಣಾರ್ಧ. Network call ನಿಧಾನ ಮತ್ತು ಕಳೆದುಹೋಗಬಹುದು. ಕಾರಣವಿದ್ದರೆ ಮಾತ್ರ ಬೇರ್ಪಡಿಸಿ.', 'Program ଭିତରର call ଅତି ଦ୍ରୁତ। Network call ଧୀର ଏବଂ ହଜିପାରେ। କାରଣ ଥିଲେ ମାତ୍ର ଅଲଗା କରନ୍ତୁ।',
        'النداء داخل البرنامج يستغرق نانوثوانٍ ولا يضيع، وعبر الشبكة ميلي ثوانٍ وقد يضيع. لا تقسم إلا لسبب.', 'Ein Aufruf im Programm dauert Nanosekunden und geht nicht verloren, übers Netz schon. Teile nur mit Grund.'),
    say('wall', 'Walls', 'Each package below the main class is a module. What lies deeper is internal, and a test finds everybody who goes through the wall.',
        'Main class के नीचे का हर package एक module है। उससे गहरा सब internal है, और test दीवार तोड़ने वालों को पकड़ता है।', 'Main class ಕೆಳಗಿನ ಪ್ರತಿ package ಒಂದು module. ಅದಕ್ಕಿಂತ ಆಳದಲ್ಲಿರುವುದು internal.', 'Main class ତଳର ପ୍ରତି package ଗୋଟିଏ module। ତା ଠାରୁ ଗଭୀରରେ ଥିବା ସବୁ internal।',
        'كل حزمة تحت الصنف الرئيسي وحدة. وما هو أعمق داخلي، والاختبار يكشف من يخترق الجدار.', 'Jedes Paket unter der Hauptklasse ist ein Modul. Was tiefer liegt, ist intern, und ein Test findet jeden, der durch die Wand geht.'),
    say('circle', 'Circles', 'Modules in a circle are really one module. An event turns an arrow round, and it belongs to the module that speaks.',
        'घेरे में बँधे modules असल में एक ही module हैं। Event तीर को उलट देता है, और वह बोलने वाले module का होता है।', 'ವೃತ್ತದಲ್ಲಿರುವ modules ನಿಜವಾಗಿ ಒಂದೇ module. Event ಬಾಣವನ್ನು ತಿರುಗಿಸುತ್ತದೆ.', 'ବୃତ୍ତରେ ଥିବା modules ପ୍ରକୃତରେ ଗୋଟିଏ module। Event ତୀରକୁ ଓଲଟାଇ ଦିଏ।',
        'الوحدات في دائرة هي وحدة واحدة فعلًا. الحدث يعكس السهم، وهو ملك للوحدة المتكلمة.', 'Module im Kreis sind in Wahrheit eins. Ein Ereignis dreht den Pfeil um und gehört dem, der spricht.'),
    say('registry', 'Registry', 'The registry writes one row for each event and listener. It remembers failures and power cuts, but trying again is your job.',
        'Registry हर event और listener के लिए एक row लिखती है। वह विफलता याद रखती है, पर दोबारा कोशिश आपका काम है।', 'Registry ಪ್ರತಿ event ಮತ್ತು listener ಗೆ ಒಂದು row ಬರೆಯುತ್ತದೆ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸುವುದು ನಿಮ್ಮ ಕೆಲಸ.', 'Registry ପ୍ରତି event ଓ listener ପାଇଁ ଗୋଟିଏ row ଲେଖେ। ପୁଣି ଚେଷ୍ଟା କରିବା ଆପଣଙ୍କ କାମ।',
        'يكتب السجل صفًا لكل حدث ومستمع ويتذكر الفشل، لكن إعادة المحاولة مهمتك.', 'Das Register schreibt eine Zeile je Ereignis und Zuhörer. Es merkt sich Fehler, den neuen Versuch musst du anstoßen.'),
    say('rooms', 'Module tests', 'A module test starts one module only. The scenario publishes an event, commits, and waits for the answer.',
        'Module test सिर्फ़ एक module शुरू करता है। Scenario event भेजता है, commit करता है और जवाब का इंतज़ार करता है।', 'Module test ಒಂದೇ module ಅನ್ನು ಪ್ರಾರಂಭಿಸುತ್ತದೆ. Scenario event ಕಳುಹಿಸಿ ಉತ್ತರಕ್ಕೆ ಕಾಯುತ್ತದೆ.', 'Module test ଗୋଟିଏ module ଆରମ୍ଭ କରେ। Scenario event ପଠାଇ ଉତ୍ତର ଅପେକ୍ଷା କରେ।',
        'اختبار الوحدة يشغل وحدة واحدة فقط. ينشر السيناريو حدثًا ويثبته وينتظر الجواب.', 'Ein Modultest startet nur ein Modul. Das Szenario meldet ein Ereignis, bestätigt es und wartet auf die Antwort.'),
    say('tables', 'Own tables', 'verify does not see SQL. Give each module its own tables, and ask through the door or keep a small copy.',
        'verify SQL नहीं देखता। हर module को अपनी tables दीजिए, दरवाज़े से पूछिए या छोटी copy रखिए।', 'verify SQL ನೋಡುವುದಿಲ್ಲ. ಪ್ರತಿ module ಗೆ ತನ್ನದೇ tables ಕೊಡಿ.', 'verify SQL ଦେଖେ ନାହିଁ। ପ୍ରତି module କୁ ନିଜର tables ଦିଅନ୍ତୁ।',
        'verify لا يرى SQL. أعط كل وحدة جداولها، واسأل عبر الباب أو احتفظ بنسخة صغيرة.', 'verify sieht kein SQL. Gib jedem Modul eigene Tabellen, frage durch die Tür oder halte eine kleine Kopie.'),
    say('leave', 'Moving out', 'A module with its own door, events and tables can move out. Do it when you can name the reason, one module at a time.',
        'अपने दरवाज़े, events और tables वाला module अलग हो सकता है। कारण हो तब कीजिए, एक बार में एक।', 'ತನ್ನದೇ ಬಾಗಿಲು, events ಮತ್ತು tables ಇರುವ module ಹೊರಹೋಗಬಹುದು. ಕಾರಣವಿದ್ದರೆ ಮಾತ್ರ.', 'ନିଜ ଦ୍ୱାର, events ଓ tables ଥିବା module ବାହାରକୁ ଯାଇପାରେ। କାରଣ ଥିଲେ ମାତ୍ର।',
        'الوحدة ذات الباب والأحداث والجداول الخاصة يمكنها الانتقال. افعل ذلك لسبب واضح، وحدة بعد أخرى.', 'Ein Modul mit eigener Tür, Ereignissen und Tabellen kann ausziehen. Tu es nur mit Grund und eins nach dem anderen.'),
    say('lab', 'Lab', 'Put walls into your own program, break a circle, look into the registry, and then try the four assignments.',
        'अपने program में दीवारें बनाइए, घेरा तोड़िए, registry देखिए, फिर चार assignments कीजिए।', 'ನಿಮ್ಮ program ಗೆ ಗೋಡೆ ಕಟ್ಟಿ, ವೃತ್ತ ಮುರಿಯಿರಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'ନିଜ program ରେ କାନ୍ଥ ତିଆରି କରନ୍ତୁ, ବୃତ୍ତ ଭାଙ୍ଗନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'ابنِ جدرانًا في برنامجك واكسر دائرة وانظر في السجل، ثم جرّب التمارين الأربعة.', 'Zieh Wände in dein eigenes Programm, brich einen Kreis auf, sieh ins Register und löse die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'Your main class lies in com.example.house. Which package is a module by default?', ['com.example.house.kitchen', 'com.example.house.kitchen.internal', 'com.example', 'Every package with a @Service in it'], 0, 'Directly below the main class.', 'Only packages directly below count. internal belongs to the module kitchen. The annotations of the classes play no role.'),
    quiz('e', 'What does verify() do when a module uses an internal class of another one?', ['It throws an exception with a list of the places', 'It makes the class private', 'It starts the program without this module', 'It writes a warning and goes on'], 0, 'What did the test report?', 'The test turns red and names each place. Nothing in the code is changed, and nothing is started.'),
    quiz('e', 'What is @ApplicationModuleListener short for?', ['Async, after the commit, in a new transaction', 'A listener in the same transaction', 'A listener for events from Kafka', 'A listener that runs before the commit'], 0, 'Three annotations that you know.', 'In the same transaction you use the plain @EventListener. Kafka needs @KafkaListener or @Externalized.'),
    quiz('e', 'Who should own the class DishReady, if the kitchen announces it and the orders listen?', ['The kitchen', 'The orders', 'A shared package for all events', 'Both have a copy'], 0, 'Who speaks?', 'If the orders owned it, the kitchen would have to import from the orders, and the circle would be back. A shared package grows into a module on which everybody depends.'),
    quiz('m', 'A request calls four services one after the other, each up 99 percent of the time. How often does it work?', ['About 96 percent', '99 percent', '95 percent exactly', 'About 99.99 percent'], 0, '0.99 to the power of 4.', '0.99 × 0.99 × 0.99 × 0.99 = 0.9606. All four must be up at once. 99.99 would be the result if one of them were enough and there were two.'),
    quiz('m', 'verify() is green, and a change to a table of the orders breaks the till. How can this be?', ['The till reads the table with SQL, and verify() looks only at classes', 'verify() was called in the wrong package', 'The till is an open module', 'Tables are checked only at run time'], 0, 'What does the tool read?', 'It reads compiled classes. The name of a table in a string is invisible to it, also at run time.'),
    quiz('m', 'After a power cut a row in event_publication says PROCESSING. The program was restarted normally. What happens with it?', ['Nothing, until you do something', 'It is sent out again at once', 'It is deleted', 'It becomes FAILED after a minute'], 0, 'Remember Vada.', 'By default there is no republishing, and the limits for stuck work are 0, which means off. With staleness.processing it would become FAILED.'),
    quiz('m', 'The stock should be able to refuse an order. Which listener is right?', ['@EventListener', '@ApplicationModuleListener', '@TransactionalEventListener', '@Async with @EventListener'], 0, 'When must the no arrive?', 'Only a listener in the same transaction and the same thread can take the order back. The others run when it is already stored, or on another thread.'),
    quiz('m', 'A module test needs @MockitoBean for six classes of other modules. What does this tell you first?', ['The module depends on many others', 'The test is too small', 'Mockito is set up wrongly', 'The modules must become services'], 0, 'Each actor stands for something.', 'Each one is a direct dependency. With events or a better cut there would be fewer. As services the dependencies would still be there, with a network on top.'),
    quiz('h', 'Two copies of a program run. Which way of trying events again is safe?', ['A limit for stuck work and a job that resubmits failed ones', 'republish-outstanding-events-on-restart=true', 'A restart of both copies each night', 'Deleting rows with PROCESSING'], 0, 'What could the other copy be doing right now?', 'At a restart all open rows are sent again, also those on which the other copy is working. Deleting would lose events. Listeners should bear a double delivery in any case.'),
    quiz('h', 'You rename a field of an event while failed rows are waiting. What is the danger?', ['The stored JSON no longer fits the record', 'The commit of the orders fails', 'verify() reports a circle', 'The table gets a new column'], 0, 'What lies in the row?', 'The event is stored as text. Old rows still have the old name. Empty the registry first, or add the new field beside the old one.'),
    quiz('h', 'Two services are always released together and read the same tables. What do you have?', ['A distributed monolith', 'Two microservices', 'A modular monolith', 'Eventual consistency'], 0, 'Which costs do you pay, and what do you gain?', 'You pay for the network and get no independence. A modular monolith would be one program. Put the two together, or separate their data.'),
])

CALC = [
    calc('e', 'A call in the program takes 200 ns, one over HTTP 1.4 ms. How many times as long is the second?', '7000', '1 ms = 1,000,000 ns.', ['<span class="eq">1.4 ms = 1,400,000 ns</span>', '<span class="eq">1,400,000 / 200 = 7,000</span>']),
    calc('e', 'A page makes 12 calls to other services, one after the other, each 5 ms on the way. How many ms are lost on the way?', '60', 'Multiply.', ['<span class="eq">12 × 5 = 60 ms</span>']),
    calc('m', 'A chain needs 3 services, each up 99.5 percent of the time. In how many percent of the time is the chain up? Give two decimals.', '98.51', 'To the power of 3.', ['<span class="eq">0.995<sup>3</sup> = 0.985075</span>', 'About 98.51 percent.'], alt=['98.51%', '98.5']),
    calc('m', '20,000 orders a day, each with 4 listeners in the registry. Rows are kept for 7 days. How many rows are in the table?', '560000', 'One row for each event and listener.', ['<span class="eq">20,000 × 4 = 80,000 a day</span>', '<span class="eq">80,000 × 7 = 560,000</span>']),
    calc('m', 'Work counts as stuck after 3 minutes. The monitor looks once a minute, and the job that resubmits runs every 2 minutes. How many minutes can it take at most from the beginning of the listener to the second attempt?', '6', 'Add the worst case of each step.', ['<span class="eq">3 + 1 + 2 = 6</span>']),
    calc('h', 'Each service costs half a day of care a month. A team has 14 services, and 3 of them have a good reason to stay alone. How many days a month are saved if the other 11 become modules of one program that also costs half a day?', '5', 'How many are there before and after?', ['Before: <span class="eq">14 × 0.5 = 7 days</span>', 'After: <span class="eq">(3 + 1) × 0.5 = 2 days</span>', '<span class="eq">7 − 2 = 5 days</span>']),
]

T = {
    'slug': 'java-spring-modulith', 'title': 'One program with walls inside: Spring Modulith', 'short': 'Modular monolith', 'emoji': '🧱', 'module': MODULE, 'minutes': 110, 'added': '2026-12-25', 'spring': True,
    'lead': 'A program that grows needs walls, and a wall need not be a network. This chapter measures what the network costs, then builds walls inside of one program and lets a test guard them. You break circles with a bell, keep a book of announcements that survives a power cut, and find out when a part should really move into a house of its own.',
    'desc': 'The modular monolith with Spring Boot 4.2 and Spring Modulith 2.2: modules from packages, verify() with real violations, cycles and how events break them, named interfaces and allowed dependencies, the event publication registry on PostgreSQL after a crash, module tests with Scenario, tables that belong to one module, generated documentation, and the way to a service with @Externalized and Kafka. Every output comes from a real run.',
    'summary': 'Spring Modulith: modules and verify, cycles and events, the event publication registry, module tests, tables per module and when to extract a service, with a lab, assignments and solutions.',
    'keywords': ['Spring Modulith', 'modular monolith', 'ApplicationModules', 'verify', '@ApplicationModuleListener', 'event publication registry', '@ApplicationModuleTest', 'Scenario', 'circular dependency', '@NamedInterface', '@Externalized', 'microservices vs monolith'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
