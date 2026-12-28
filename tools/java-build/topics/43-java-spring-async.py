# Chapter 43: work that can wait. @Async and its pool, virtual threads and WebFlux under the same load, @Scheduled on one and on
# several copies, events before and after the commit, the outbox, a queue on PostgreSQL with skip locked, and Kafka in short.
# Checked in December 2026 with Boot 4.2.1, Framework 7.1.1, PostgreSQL 16 and Kafka 4.4.0. The Kafka example needs a broker,
# its address in SPRING_KAFKA, see SPRING.md. Every program runs while the page is built.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

S = 'src/main/java/com/example/shop/'
Y = 'src/main/resources/application.yaml'
SQL = 'src/main/resources/schema.sql'
WEB = ['spring-boot-starter-webmvc']
DB = ['spring-boot-starter-jdbc', 'org.postgresql:postgresql::runtime']
MAIN = app_main('com.example.shop', 'ShopApplication', '\nimport org.springframework.scheduling.annotation.EnableAsync;', '\n@EnableAsync')
SMAIN = app_main('com.example.shop', 'ShopApplication', '\nimport org.springframework.scheduling.annotation.EnableScheduling;', '\n@EnableScheduling')
PLAIN = app_main('com.example.shop', 'ShopApplication')
NAME = 'spring:\n  application:\n    name: shop\n'
PGY = NAME + '''  datasource:
    url: jdbc:postgresql://localhost:5432/shop
    username: app
    password: secret
  sql:
    init:
      mode: always
'''
MAIL = '''package com.example.shop;

import org.slf4j.*;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

@Component
public class Post {

    private static final Logger log = LoggerFactory.getLogger(Post.class);

    public void mail(String guest) {
        log.info("writing to {}", guest);
        try { Thread.sleep(1000); } catch (InterruptedException e) { throw new IllegalStateException("interrupted while writing to " + guest); }
        if (guest.isBlank()) throw new IllegalArgumentException("a mail without a guest");
        log.info("mail to {} is out", guest);
    }

    @Async
    public void mailLater(String guest) {
        mail(guest);
    }
}
'''
ORDC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final Post post;

    public ShopController(Post post) {
        this.post = post;
    }

    @PostMapping("/orders/wait")
    public String waiting(@RequestParam String guest) {
        post.mail(guest);
        return "order taken\\n";
    }

    @PostMapping("/orders/later")
    public String later(@RequestParam String guest) {
        post.mailLater(guest);
        return "order taken\\n";
    }
}
'''
T = lambda way, g: curl(f"-s -X POST -w '%{{time_total}} s' 'localhost:8080/orders/{way}?guest={g}'")
MANY = "for i in $(seq 1 20); do curl -s -o /dev/null -X POST \"localhost:8080/orders/later?guest=g$i\"; done"
SOUP = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    @GetMapping("/soup")
    public String soup() throws InterruptedException {
        Thread.sleep(1000);
        return "soup, served by " + Thread.currentThread();
    }
}
'''
FLUX = '''package com.example.shop;

import java.time.Duration;
import org.springframework.web.bind.annotation.*;
import reactor.core.publisher.Mono;

@RestController
public class ShopController {

    @GetMapping("/soup")
    public Mono<String> soup() {
        return Mono.delay(Duration.ofSeconds(1)).map(tick -> "soup, served by " + Thread.currentThread());
    }

    @GetMapping("/burnt")
    public Mono<String> burnt() throws InterruptedException {
        Thread.sleep(1000);
        return Mono.just("soup, served by " + Thread.currentThread());
    }
}
'''
LOAD = '''import java.net.URI;
import java.net.http.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

/** Sends n requests at the same moment and says how long it took until the last answer was there. */
public class Load {
    public static void main(String[] args) throws Exception {
        int n = Integer.parseInt(args[1]);
        var good = new AtomicInteger();
        var question = HttpRequest.newBuilder(URI.create(args[0])).build();
        try (var client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();
             var guests = Executors.newVirtualThreadPerTaskExecutor()) {
            long begin = System.nanoTime();
            for (int i = 0; i < n; i++) {
                guests.submit(() -> {
                    if (client.send(question, HttpResponse.BodyHandlers.ofString()).statusCode() == 200) good.incrementAndGet();
                    return null;
                });
            }
            guests.close();
            System.out.printf("%d guests, %d served, the last one after %.1f s%n", n, good.get(), (System.nanoTime() - begin) / 1e9);
        }
    }
}
'''
LD = lambda p, n: shell(f'java Load.java http://localhost:8080/{p} {n}')
JOBS = '''package com.example.shop;

import java.time.LocalTime;
import java.time.temporal.ChronoUnit;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class Jobs {

    private final long begin = System.nanoTime();

    @Scheduled(fixedRate = 1000)
    void lookAtTheOven() {
        say("oven");
    }

    @Scheduled(initialDelay = 1500, fixedDelay = 60_000)
    void countTheStock() throws InterruptedException {
        say("stock, begin");
        Thread.sleep(3000);
        say("stock, end");
    }

    private void say(String what) {
        System.out.printf("%4.1f s  %s%n", (System.nanoTime() - begin) / 1e9, what);
    }
}
'''.replace('import java.time.LocalTime;\nimport java.time.temporal.ChronoUnit;\n', '')
NIGHT = '''package com.example.shop;

import java.time.LocalDate;
import org.slf4j.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
public class NightJob {

    private static final Logger log = LoggerFactory.getLogger(NightJob.class);
    private final JdbcClient db;
    private final boolean careful;

    public NightJob(JdbcClient db, @Value("${shop.careful}") boolean careful) {
        this.db = db;
        this.careful = careful;
    }

    @Scheduled(cron = "${shop.night}", zone = "${shop.zone}")
    @Transactional
    public void bill() {
        if (careful) {
            int mine = db.sql("insert into job_run (job, day) values ('bill', ?) on conflict do nothing").param(LocalDate.now()).update();
            if (mine == 0) {
                log.info("somebody else has this night");
                return;
            }
        }
        db.sql("insert into bill (guest, rupees) values ('Asha', 240)").update();
        log.info("bill for Asha written");
    }
}
'''
NSQL = '''create table if not exists bill (id bigint generated always as identity primary key, guest text, rupees int);
create table if not exists job_run (job text, day date, primary key (job, day));
'''
CRON = '''import java.time.*;
import org.springframework.scheduling.support.CronExpression;
'''
EVS = '''package com.example.shop;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderDesk {

    public record OrderPlaced(String guest, int rupees) {}

    private final JdbcClient db;
    private final ApplicationEventPublisher events;

    public OrderDesk(JdbcClient db, ApplicationEventPublisher events) {
        this.db = db;
        this.events = events;
    }

    @Transactional
    public void place(String guest, int rupees) {
        db.sql("insert into orders (guest, rupees) values (?, ?)").params(guest, rupees).update();
        events.publishEvent(new OrderPlaced(guest, rupees));
        if (rupees > 10_000) throw new IllegalStateException("the card was refused");
    }
}
'''
EVL = '''package com.example.shop;

import org.slf4j.*;
import org.springframework.context.event.EventListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionalEventListener;

@Component
public class Listeners {

    private static final Logger log = LoggerFactory.getLogger(Listeners.class);

    @EventListener
    void atOnce(OrderDesk.OrderPlaced order) {
        log.info("at once: {} pays {}", order.guest(), order.rupees());
        if (order.guest().equals("Mallory")) throw new IllegalStateException("not on the list");
    }

    @TransactionalEventListener
    void afterTheCommit(OrderDesk.OrderPlaced order) {
        log.info("after the commit: mail to {}", order.guest());
        if (order.guest().equals("Zoe")) Runtime.getRuntime().halt(1);
    }
}
'''
EVC = '''package com.example.shop;

import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final OrderDesk desk;

    public ShopController(OrderDesk desk) {
        this.desk = desk;
    }

    @PostMapping("/orders")
    public ResponseEntity<String> place(@RequestParam String guest, @RequestParam int rupees) {
        try {
            desk.place(guest, rupees);
            return ResponseEntity.ok("taken");
        } catch (IllegalStateException e) {
            return ResponseEntity.status(HttpStatus.CONFLICT).body(e.getMessage());
        }
    }
}
'''
OSQL = 'create table if not exists orders (id bigint generated always as identity primary key, guest text not null, rupees int not null);\n'
Q = lambda s, **k: shell(f'psql -c "{s}"', **k)
PO = lambda g, r: curl(f"-s -X POST 'localhost:8080/orders?guest={g}&rupees={r}'")
B = {'pom.xml': pom('shop', WEB), S + 'ShopApplication.java': MAIN, Y: NAME}
PB = {'pom.xml': pom('shop', WEB + DB), S + 'ShopApplication.java': SMAIN, Y: PGY}

TWO = """java -jar $JAR --server.port=0 "$@" > one.log & A=$!
java -jar $JAR --server.port=0 "$@" > two.log & B=$!
sleep 12; kill $A $B; wait
for f in one two; do echo "copy $f: $(grep -o 'bill for.*\\|somebody else.*' $f.log)"; done
""".replace('$JAR', 'target/shop-1.0.0.jar')
OUTN = "grep -c 'is out' .app.log; : > .app.log"
KILL = 'kill -9 $(pgrep -f "server.port=$SERVER_PORT"); sleep 0.5; grep -c \'is out\' .app.log'
DESK = """package com.example.shop;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class OrderDesk {

    private final JdbcClient db;

    public OrderDesk(JdbcClient db) {
        this.db = db;
    }

    @Transactional
    public void place(String guest, int rupees) {
        db.sql("insert into orders (guest, rupees) values (?, ?)").params(guest, rupees).update();
        db.sql("insert into outbox (text) values (?)").param("cook for " + guest).update();
        if (rupees > 10_000) throw new IllegalStateException("the card was refused");
    }
}
"""
RELAY = """package com.example.shop;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

@Component
public class Relay {

    record Letter(long id, String text) {}

    private final JdbcClient db;
    private final Kitchen kitchen;
    private final boolean crash;

    public Relay(JdbcClient db, Kitchen kitchen, @Value("${shop.crash:false}") boolean crash) {
        this.db = db;
        this.kitchen = kitchen;
        this.crash = crash;
    }

    @Scheduled(fixedDelay = 300)
    @Transactional
    public void carry() {
        var letters = db.sql("""+'\"\"\"'+"""
                select id, text from outbox where sent_at is null
                order by id limit 10 for update skip locked""\").query(Letter.class).list();
        for (var letter : letters) {
            kitchen.receive(letter.id(), letter.text());
            if (crash) Runtime.getRuntime().halt(1);
            db.sql("update outbox set sent_at = now() where id = ?").param(letter.id()).update();
        }
    }
}
""".replace('""\\"','\"\"\"')
KITCHEN = """package com.example.shop;

import org.slf4j.*;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.*;

@Service
public class Kitchen {

    private static final Logger log = LoggerFactory.getLogger(Kitchen.class);
    private final JdbcClient db;

    public Kitchen(JdbcClient db) {
        this.db = db;
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void receive(long id, String text) {
        int fresh = db.sql("insert into kitchen_seen (id) values (?) on conflict do nothing").param(id).update();
        if (fresh == 0) {
            log.info("letter {} again, thrown away", id);
            return;
        }
        db.sql("insert into kitchen_pot (text) values (?)").param(text).update();
        log.info("letter {}: {}", id, text);
    }
}
"""
OUTSQL = OSQL + """create table if not exists outbox (id bigint generated always as identity primary key, text text not null, sent_at timestamptz);
create index if not exists outbox_open on outbox (id) where sent_at is null;
create table if not exists kitchen_seen (id bigint primary key);
create table if not exists kitchen_pot (text text not null);
"""
JSQL = """create table if not exists job (
    id bigint generated always as identity primary key,
    text text not null,
    state text not null default 'new',
    attempts int not null default 0,
    run_at timestamptz not null default now(),
    error text);
create index if not exists job_due on job (run_at) where state = 'new';
"""
RACE = """package com.example.shop;

import java.util.concurrent.*;
import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

@Component
public class Race implements CommandLineRunner {

    private final JdbcClient db;
    private final TransactionTemplate tx;

    public Race(JdbcClient db, TransactionTemplate tx) {
        this.db = db;
        this.tx = tx;
    }

    @Override
    public void run(String... args) throws Exception {
        measure(1, "for update");
        measure(4, "for update");
        measure(4, "for update skip locked");
    }

    void measure(int workers, String lock) throws Exception {
        db.sql("truncate job").update();
        db.sql("insert into job (text) select 'plate ' || n from generate_series(1, 40) n").update();
        long begin = System.nanoTime();
        try (var pool = Executors.newFixedThreadPool(workers)) {
            for (int i = 0; i < workers; i++) pool.submit(() -> { while (Boolean.TRUE.equals(tx.execute(status -> one(lock)))) { } });
        }
        int twice = db.sql("select count(*) from job where attempts <> 1").query(Integer.class).single();
        System.out.printf("%d workers, %-22s  %.1f s, plates washed twice or never: %d%n", workers, lock, (System.nanoTime() - begin) / 1e9, twice);
    }

    boolean one(String lock) {
        var id = db.sql("select id from job where state = 'new' order by id limit 1 " + lock).query(Long.class).optional();
        if (id.isEmpty()) return false;
        try { Thread.sleep(100); } catch (InterruptedException e) { return false; }
        db.sql("update job set state = 'done', attempts = attempts + 1 where id = ?").param(id.get()).update();
        return true;
    }
}
"""
WORKER = """package com.example.shop;

import org.slf4j.*;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.support.TransactionTemplate;

@Component
public class Worker {

    record Job(long id, String text, int attempts) {}

    private static final Logger log = LoggerFactory.getLogger(Worker.class);
    private static final int MOST = 4;
    private final JdbcClient db;
    private final TransactionTemplate tx;
    private final Printer printer;

    public Worker(JdbcClient db, TransactionTemplate tx, Printer printer) {
        this.db = db;
        this.tx = tx;
        this.printer = printer;
    }

    @Scheduled(fixedDelay = 100)
    public void work() {
        while (Boolean.TRUE.equals(tx.execute(status -> one()))) { }
    }

    private boolean one() {
        var found = db.sql(\"\"\"
                select id, text, attempts from job where state = 'new' and run_at <= now()
                order by run_at limit 1 for update skip locked\"\"\").query(Job.class).optional();
        if (found.isEmpty()) return false;
        var job = found.get();
        int attempt = job.attempts() + 1;
        try {
            printer.print(job.text());
            db.sql("update job set state = 'done', attempts = ? where id = ?").params(attempt, job.id()).update();
            log.info("job {} done at attempt {}", job.id(), attempt);
        } catch (RuntimeException e) {
            boolean over = attempt >= MOST;
            double pause = 0.5 * Math.pow(2, attempt - 1);
            db.sql(\"\"\"
                    update job set state = ?, attempts = ?, error = ?, run_at = now() + ? * interval '1 second'
                    where id = ?\"\"\").params(over ? "dead" : "new", attempt, e.getMessage(), pause, job.id()).update();
            log.info("job {} failed at attempt {}, {}", job.id(), attempt, over ? "given up" : "again in " + pause + " s");
        }
        return true;
    }
}
"""
PRINTER = """package com.example.shop;

import org.springframework.stereotype.Component;

@Component
public class Printer {

    private int calls;

    public void print(String text) {
        if (text.contains("smudged")) throw new IllegalStateException("cannot read the order");
        if (text.contains("shy") && ++calls < 3) throw new IllegalStateException("out of paper");
    }
}
"""
KDESK = """package com.example.shop;

import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final KafkaTemplate<String, String> kafka;

    public ShopController(KafkaTemplate<String, String> kafka) {
        this.kafka = kafka;
    }

    @PostMapping("/tables/{table}/{what}")
    public String tell(@PathVariable String table, @PathVariable String what) throws Exception {
        var place = kafka.send("tables", table, what).get().getRecordMetadata();
        return "partition " + place.partition() + ", offset " + place.offset() + "\\n";
    }
}
""".replace('\\\\\\\\n','\\\\n')
KLIS = """package com.example.shop;

import org.apache.kafka.clients.admin.NewTopic;
import org.slf4j.*;
import org.springframework.context.annotation.*;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.config.TopicBuilder;
import org.springframework.messaging.handler.annotation.Header;
import org.springframework.kafka.support.KafkaHeaders;

@Configuration
public class Listeners {

    private static final Logger log = LoggerFactory.getLogger(Listeners.class);

    @Bean
    NewTopic tables() {
        return TopicBuilder.name("tables").partitions(3).build();
    }

    @KafkaListener(topics = "tables", groupId = "kitchen", concurrency = "3")
    void kitchen(String what, @Header(KafkaHeaders.RECEIVED_KEY) String table, @Header(KafkaHeaders.RECEIVED_PARTITION) int partition) {
        log.info("kitchen: table {} {} (partition {})", table, what, partition);
    }

    @KafkaListener(topics = "tables", groupId = "till")
    void till(String what, @Header(KafkaHeaders.RECEIVED_KEY) String table) {
        log.info("till: table {} {}", table, what);
    }
}
"""
KY = NAME + """  kafka:
    bootstrap-servers: localhost:9092
    consumer:
      auto-offset-reset: earliest
"""
KAF = __import__('os').environ.get('SPRING_KAFKA', 'localhost:8649')

TRIO = """package com.example.shop;

import java.util.concurrent.CompletableFuture;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;

@Component
public class Suppliers {

    @Async
    public CompletableFuture<Integer> priceFrom(String supplier) {
        try { Thread.sleep(500); } catch (InterruptedException e) { throw new IllegalStateException(e); }
        if (supplier.equals("closed")) throw new IllegalStateException("closed today");
        return CompletableFuture.completedFuture(40 + supplier.length());
    }
}
"""
TRIC = """package com.example.shop;

import java.util.concurrent.TimeUnit;
import java.util.stream.Stream;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final Suppliers suppliers;

    public ShopController(Suppliers suppliers) {
        this.suppliers = suppliers;
    }

    @GetMapping("/cheapest")
    public String cheapest(@RequestParam String... from) {
        long begin = System.nanoTime();
        var asked = Stream.of(from).map(s -> suppliers.priceFrom(s).orTimeout(2, TimeUnit.SECONDS).exceptionally(e -> null)).toList();
        var best = asked.stream().map(f -> f.join()).filter(p -> p != null).min(Integer::compare);
        return best.map(p -> p + " rupees").orElse("nobody answers") + ", " + (System.nanoTime() - begin) / 1_000_000 + " ms";
    }
}
"""
FULLC = """package com.example.shop;

import org.springframework.core.task.TaskRejectedException;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final Post post;

    public ShopController(Post post) {
        this.post = post;
    }

    @PostMapping("/orders/later")
    public ResponseEntity<String> later(@RequestParam String guest) {
        try {
            post.mailLater(guest);
            return ResponseEntity.accepted().body("order taken");
        } catch (TaskRejectedException e) {
            return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).header("Retry-After", "2").body("too many letters, please try again");
        }
    }
}
"""
CLOCK = """package com.example.shop;

import java.time.*;
import org.springframework.boot.CommandLineRunner;
import org.springframework.scheduling.support.CronExpression;
import org.springframework.stereotype.Component;

@Component
public class NextNights implements CommandLineRunner {

    @Override
    public void run(String... args) {
        var night = CronExpression.parse("0 30 2 * * *");
        for (var day : new LocalDate[]{LocalDate.of(2027, 3, 27), LocalDate.of(2027, 10, 30)}) {
            var time = day.atTime(20, 0).atZone(ZoneId.of("Europe/Berlin"));
            System.out.println("after " + time);
            for (int i = 0; i < 3; i++) {
                time = night.next(time);
                System.out.println("   runs " + time);
            }
        }
    }
}
"""
LEASEW = """package com.example.shop;

import org.slf4j.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component
public class Worker {

    record Job(long id, String text, int attempts) {}

    private static final Logger log = LoggerFactory.getLogger(Worker.class);
    private final JdbcClient db;
    private final boolean crash;

    public Worker(JdbcClient db, @Value("${shop.crash:false}") boolean crash) {
        this.db = db;
        this.crash = crash;
    }

    @Scheduled(fixedDelay = 200)
    public void work() {
        var taken = db.sql(\"\"\"
                update job set attempts = attempts + 1, run_at = now() + interval '5 seconds'
                where id = (select id from job where state = 'new' and run_at <= now()
                            order by run_at limit 1 for update skip locked)
                returning id, text, attempts\"\"\").query(Job.class).optional();
        if (taken.isEmpty()) return;
        var job = taken.get();
        log.info("job {} taken, attempt {}", job.id(), job.attempts());
        if (crash) Runtime.getRuntime().halt(1);
        int mine = db.sql("update job set state = 'done' where id = ? and attempts = ? and state = 'new'").params(job.id(), job.attempts()).update();
        log.info("job {} {}", job.id(), mine == 1 ? "done" : "was taken over by somebody else");
    }
}
"""
NIGHTY = "$(date -d '+8 seconds' +'%-S %-M %-H') * * *"
TWICE = lambda c: shell(f'bash two.sh --shop.careful={c} "--shop.night={NIGHTY}" --shop.zone=UTC')
KP = lambda t, w: curl(f'-s -X POST localhost:8080/tables/{t}/{w}')
CODES = {
    'slow': boot({**B, S + 'Post.java': MAIL, S + 'ShopController.java': ORDC}, [mvn(), start(keep='Started'), T('wait', 'Asha'), T('later', 'Ravi'), shell('sleep 1.2', shown='sleep 1'), log(keep='Post'), T('later', '%20'), shell('sleep 1.2', shown='sleep 1'), log(keep='ERROR|^java'), stop(keep='^$')], 'One order that waits for the mail, and one that does not', keep=[S + 'Post.java', S + 'ShopController.java'],
        notes={S + 'Post.java': [('public void mail(', 'Takes a second, like a slow mail server.'), ('@Async', 'The caller goes on at once. Another thread does the work.')], S + 'ShopController.java': [('post.mail(guest)', 'The guest waits until the mail is out.'), ('post.mailLater(guest)', 'A call from another class, so it goes through the proxy.')]}),
    'lost': boot({**B, S + 'Post.java': MAIL, S + 'ShopController.java': ORDC}, [mvn(), start(keep='Started'), shell(MANY), stop(keep='^$'), shell(OUTN),
        start('--spring.threads.virtual.enabled=true', keep='Started'), shell(MANY), stop(keep='^$'), shell(OUTN),
        start('--spring.threads.virtual.enabled=true --spring.task.execution.shutdown.await-termination=true --spring.task.execution.shutdown.await-termination-period=20s', keep='Started'), shell(MANY), stop(keep='^$'), shell(OUTN),
        start(keep='Started'), shell(MANY + '; sleep 0.5'), shell('kill -9 $(pgrep -f "server.port=$SERVER_PORT"); sleep 0.5; ' + OUTN), stop(keep='^$')], 'Twenty mails, and then a stop', keep=[]),
    'soup': boot({'pom.xml': pom('shop', WEB), S + 'ShopApplication.java': PLAIN, Y: NAME, S + 'ShopController.java': SOUP, 'Load.java': LOAD}, [mvn(), start(keep='Started'), curl('-s localhost:8080/soup'), LD('soup', 1), LD('soup', 1000), stop(keep='^$'), start('--spring.threads.virtual.enabled=true', keep='Started'), curl('-s localhost:8080/soup'), LD('soup', 1000), LD('soup', 3000), stop(keep='^$')], 'A thousand guests want soup', keep=[S + 'ShopController.java', 'Load.java'],
        notes={S + 'ShopController.java': [('Thread.sleep(1000)', 'Stands for a question to a slow partner. The thread only waits.')], 'Load.java': [('newVirtualThreadPerTaskExecutor', 'One guest, one thread. They all begin together.'), ('statusCode() == 200', 'Count only the guests who really got something.')]}),
    'flux': boot({'pom.xml': pom('shop', ['spring-boot-starter-webflux']), S + 'ShopApplication.java': PLAIN, Y: NAME, S + 'ShopController.java': FLUX, 'Load.java': LOAD}, [mvn(), start(keep='Started'), curl('-s localhost:8080/soup'), LD('soup', 1000), LD('burnt', 40), stop(keep='^$')], 'The same soup with WebFlux', keep=[S + 'ShopController.java'],
        notes={S + 'ShopController.java': [('Mono.delay', 'A note that says: after one second go on here. No thread waits.'), ('Thread.sleep(1000)', 'The forbidden thing. It stops one of the few threads.')]}),
    'jobs': boot({'pom.xml': pom('shop', ['spring-boot-starter']), S + 'ShopApplication.java': SMAIN, Y: NAME, S + 'Jobs.java': JOBS}, [mvn(), start(keep='Started'), shell('sleep 6'), log(keep=' s  '), stop(keep='^$'), start('--spring.task.scheduling.pool.size=2', keep='Started'), shell('sleep 6'), log(keep=' s  '), stop(keep='^$')], 'Two jobs and one thread', keep=[S + 'ShopApplication.java', S + 'Jobs.java'],
        notes={S + 'ShopApplication.java': [('@EnableScheduling', 'Without it nothing is ever started, and nobody tells you.')], S + 'Jobs.java': [('fixedRate = 1000', 'Every second, counted from beginning to beginning.'), ('fixedDelay = 60_000', 'A minute of pause, counted from the end of the last run.'), ('Thread.sleep(3000)', 'The slow one.')]}),
    'night': boot({**PB, S + 'NightJob.java': NIGHT, SQL: NSQL, 'two.sh': TWO}, [mvn(), shell('psql -qf ' + SQL), TWICE('false'), Q('select * from bill'), TWICE('true'), Q('select * from bill'), Q('select * from job_run')], 'Two copies and one night', pg='shop', keep=[S + 'NightJob.java', SQL, 'two.sh'],
        notes={S + 'NightJob.java': [('@Scheduled(cron', 'The hour comes from the settings, so that we need not wait until night.'), ('on conflict do nothing', 'Only one insert with this job and this day can win.'), ('if (mine == 0)', 'No row was written, so somebody was faster.')], SQL: [('primary key (job, day)', 'This is the referee.')], 'two.sh': [('sleep 12', 'Both programs start, wait for the hour and work.')]}),
    'events': boot({'pom.xml': pom('shop', WEB + DB), S + 'ShopApplication.java': PLAIN, Y: PGY, SQL: OSQL, S + 'OrderDesk.java': EVS, S + 'Listeners.java': EVL, S + 'ShopController.java': EVC}, [mvn(), start(keep='Started'), PO('Asha', 240), PO('Mallory', 90), PO('Ravi', 20000), log(keep='Listeners'), PO('Zoe', 120), log(keep='Listeners'), Q('select * from orders'), stop(keep='^$')], 'Before and after the commit', pg='shop', keep=[S + 'OrderDesk.java', S + 'Listeners.java'],
        notes={S + 'OrderDesk.java': [('record OrderPlaced', 'The event is a plain record.'), ('events.publishEvent', 'Said into the room. The desk does not know who listens.'), ('throw new', 'After the announcement something goes wrong.')], S + 'Listeners.java': [('@EventListener', 'Runs at once, in the same thread and inside the same transaction.'), ('@TransactionalEventListener', 'Runs only when the order is really stored.'), ('halt(1)', 'Pull the plug at the worst moment.')]}),
    'outbox': boot({**PB, S + 'OrderDesk.java': DESK, S + 'Relay.java': RELAY, S + 'Kitchen.java': KITCHEN, S + 'ShopController.java': EVC, SQL: OUTSQL}, [mvn(), start('--shop.crash=true', keep='Started'), PO('Asha', 240), shell('sleep 1'), log(keep='Kitchen'), Q('select * from outbox'), stop(keep='^$', note='The program is already gone.'), start(keep='Started|Kitchen'), PO('Ravi', 20000), PO('Mina', 90), shell('sleep 1'), log(keep='Kitchen'), Q('select * from kitchen_pot'), Q('select id, text, sent_at is not null as sent from outbox'), stop(keep='^$')], 'A letter that survives the crash', pg='shop', keep=[SQL, S + 'OrderDesk.java', S + 'Relay.java', S + 'Kitchen.java'],
        notes={SQL: [('create table if not exists outbox', 'The tray for letters.'), ('where sent_at is null', 'A small index that holds only the open letters.'), ('kitchen_seen', 'The kitchen notes which numbers it has had.')], S + 'OrderDesk.java': [('insert into outbox', 'The same transaction as the order. Both or none.')], S + 'Relay.java': [('fixedDelay = 300', 'Look into the tray about three times a second.'), ('for update skip locked', 'If several copies carry letters, each takes different ones.'), ('kitchen.receive', 'First deliver.'), ('if (crash)', 'The worst moment: delivered, but not yet noted.'), ('set sent_at = now()', 'Then tick it off.')], S + 'Kitchen.java': [('REQUIRES_NEW', 'The kitchen is another house with a transaction of its own.'), ('on conflict do nothing', 'A number that is there already is not entered again.'), ('if (fresh == 0)', 'Seen before, so do nothing.')]}),
    'race': boot({'pom.xml': pom('shop', DB), S + 'ShopApplication.java': PLAIN, Y: PGY, SQL: JSQL, S + 'Race.java': RACE}, [mvn(), start(wait_exit=True, keep='workers,')], 'Forty plates, one worker or four', pg='shop', keep=[SQL, S + 'Race.java'],
        notes={SQL: [("state text not null default 'new'", 'new, done or dead.'), ('run_at timestamptz', 'Not before this moment.')], S + 'Race.java': [('measure(1, "for update")', 'One washer, to compare.'), ('tx.execute(status -> one(lock))', 'One plate is one transaction.'), ('limit 1 " + lock', 'Take the oldest plate and lock it.'), ('Thread.sleep(100)', 'Washing a plate takes a tenth of a second.')]}),
    'retry': boot({'pom.xml': pom('shop', DB), S + 'ShopApplication.java': SMAIN, Y: PGY, SQL: JSQL, S + 'Worker.java': WORKER, S + 'Printer.java': PRINTER}, [mvn(), start(keep='Started'), Q("insert into job (text) values ('plain order'), ('shy order'), ('smudged order')"), shell('sleep 5'), log(keep='Worker'), Q('select id, text, state, attempts, error from job order by id'), stop(keep='^$')], 'Jobs that fail', pg='shop', keep=[S + 'Worker.java', S + 'Printer.java'],
        notes={S + 'Worker.java': [('run_at <= now()', 'Only jobs whose time has come.'), ('printer.print(job.text())', 'The real work, while the row is locked.'), ('attempt >= MOST', 'Four attempts are enough.'), ('Math.pow(2, attempt - 1)', '0.5, 1, 2 seconds.'), ('over ? "dead" : "new"', 'Dead jobs stay in the table for a person to look at.')], S + 'Printer.java': [('"smudged"', 'This one can never work.'), ('++calls < 3', 'This one works at the third attempt.')]}),
    'kafka': boot({'pom.xml': pom('shop', WEB + ['spring-boot-starter-kafka']), S + 'ShopApplication.java': PLAIN, Y: KY, S + 'ShopController.java': KDESK, S + 'Listeners.java': KLIS}, [mvn(), start(keep='Started', env={'SPRING_KAFKA_BOOTSTRAP_SERVERS': KAF}, shown='java -jar target/shop-1.0.0.jar'), shell('sleep 3'), KP(7, 'orders'), KP(4, 'orders'), KP(7, 'cancels'), KP(9, 'orders'), KP(4, 'pays'), shell('sleep 1'), log(keep='shop.Listeners'), stop(keep='^$')], 'Three tables, two readers', keep=[Y, S + 'ShopController.java', S + 'Listeners.java'],
        notes={Y: [('earliest', 'A new group begins with the oldest message.')], S + 'ShopController.java': [('kafka.send("tables", table, what).get()', 'Topic, key, value. get() waits until the broker has it.')], S + 'Listeners.java': [('partitions(3)', 'The topic is created at the start if it is missing.'), ('groupId = "kitchen"', 'All with this name share the work.'), ('groupId = "till"', 'Another name gets everything once more.')]}),
    'sol-three': boot({**B, S + 'Suppliers.java': TRIO, S + 'ShopController.java': TRIC}, [mvn(), start(keep='Started'), curl("-s 'localhost:8080/cheapest?from=market,harbour,farm'"), curl("-s 'localhost:8080/cheapest?from=market,closed,farm'"), stop(keep='^$')], 'Three suppliers at the same time', keep=[S + 'Suppliers.java', S + 'ShopController.java']),
    'sol-full': boot({**B, S + 'Post.java': MAIL, S + 'ShopController.java': FULLC}, [mvn(), start('--spring.task.execution.pool.core-size=2 --spring.task.execution.pool.max-size=2 --spring.task.execution.pool.queue-capacity=3', keep='Started'), shell("for i in $(seq 1 7); do curl -s -w ' %{http_code}\\n' -X POST \"localhost:8080/orders/later?guest=g$i\"; done"), stop(keep='^$')], 'Two writers, three places in the queue', keep=[S + 'ShopController.java']),
    'sol-clock': boot({'pom.xml': pom('shop', ['spring-boot-starter']), S + 'ShopApplication.java': PLAIN, Y: NAME, S + 'NextNights.java': CLOCK}, [mvn(), start(wait_exit=True, keep='^after|^   runs')], 'When does the night job run', keep=[S + 'NextNights.java']),
    'sol-lease': boot({'pom.xml': pom('shop', DB), S + 'ShopApplication.java': SMAIN, Y: PGY, SQL: JSQL, S + 'Worker.java': LEASEW}, [mvn(), shell('psql -qf ' + SQL), Q("insert into job (text) values ('long order')"), start('--shop.crash=true', fail=True, wait_exit=True, keep='Worker'), start(keep='Started|Worker'), shell('sleep 6'), log(keep='Worker'), stop(keep='^$')], 'A job with a deadline', pg='shop', keep=[S + 'Worker.java']),
}

DG = {
    'path': {'t': 'From the order to the kitchen, through the tray', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['guest', 20, 30, 180, 60, 'guest', {'c': 1, 'sub': 'orders idli'}],
              ['desk', 250, 30, 180, 60, 'OrderDesk', {'c': 2, 'sub': 'one transaction'}],
              ['order', 480, 30, 180, 60, 'orders', {'c': 3, 'sub': 'the order'}],
              ['box', 480, 140, 180, 60, 'outbox', {'c': 3, 'sub': 'the letter, open'}],
              ['relay', 250, 240, 180, 60, 'Relay', {'c': 2, 'sub': 'looks every 300 ms'}],
              ['kit', 700, 240, 180, 60, 'Kitchen', {'c': 4, 'sub': 'another service'}],
              ['seen', 700, 140, 180, 60, 'kitchen_seen', {'c': 4, 'sub': 'numbers it has had'}]],
        'e': [['guest', 'desk', {'id': 'a'}], ['desk', 'order', {'id': 'b'}], ['desk', 'box', {'id': 'c'}], ['box', 'relay', {'id': 'd', 'l': 'open letters'}], ['relay', 'kit', {'id': 'e', 'l': 'deliver'}], ['kit', 'seen', {'id': 'f'}]],
        'st': [[['guest'], 'A guest sends an order.'],
               [['desk', 'a'], 'The desk begins one transaction.'],
               [['order', 'b'], 'It writes the order.'],
               [['box', 'c'], 'It writes the letter into the tray. The commit makes both valid in the same moment.'],
               [['relay', 'd'], 'A little later the relay finds an open letter. If the program was switched off in between, it finds it after the start.'],
               [['kit', 'e'], 'The relay delivers. If the kitchen is closed, the letter stays open and is tried again.'],
               [['seen', 'f'], 'The kitchen writes down the number, so that a letter that comes twice is cooked once. Then the relay ticks the letter off.']]},
}

PARTS = [
    part('later', '✉️', 'Please go on, I will write the letter later: @Async', '''
<p>You order at a counter. The woman behind it writes your order down, says thank you, and then takes out paper and a pen to write you a letter that confirms it. She licks the stamp, walks to the letter box and comes back. Only then she turns to you again and says that you may sit down. Behind you the line reaches to the street. Nothing she did was wrong. But you did not need the letter in order to sit down, and neither did the people behind you.</p>
<p>Many services work like her. A request comes in, the order is stored in some milliseconds, and then the program sends a mail, makes a PDF or tells three partners about it, while the guest looks at a turning wheel. The guest needs only the part that decides whether his order is accepted. The rest can happen after he has gone. The whole chapter is about this <i>after</i>. It starts with one annotation, and then we ask at each step what happens to the letter when something breaks.</p>
<h3>Two buttons, one second apart</h3>
<p>Our post office needs a second for a mail. The first address calls it directly. The second one calls a method with <code>@Async</code>. The main class carries <code>@EnableAsync</code>, which switches the annotation on.</p>
[[slow]]
<p>The first guest waited for 1.1 seconds, the second one for less than a hundredth. Look at the names in square brackets. The mail to Asha was written by <code>nio-8080-exec-1</code>, which is the thread that served her request. The mail to Ravi was written by <code>task-1</code>. This is another thread from another group, and the thread of the request was free again long before the mail was out.</p>
<p>You know the mechanism from caching and from transactions. The controller holds a <b>proxy</b>. When it calls <code>mailLater</code>, the proxy packs the call into a small task, puts it into the hands of an <b>executor</b> and returns at once. An executor is an object that owns threads and gives them work. So the old trap is here too. If <code>mailLater</code> were called by another method of the same class, there would be no proxy, no second thread and no warning. The guest would wait again.</p>
<h3>The error that nobody hears</h3>
<p>The last request in the output had an empty name. The post office threw an exception. The guest read <i>order taken</i> all the same, since he had left before it happened. There is nobody any more to whom the exception could fly. Spring writes one line into the log at the level ERROR, and that is all. If nobody reads the log, the mail is simply missing. The same is true for the return value. A method with <code>@Async</code> returns <code>void</code> or a <code>CompletableFuture</code>, which is a ticket for a result that comes later. The first assignment uses one.</p>
<h3>Eight desks and a queue without an end</h3>
<p>Boot makes an executor for you with the name <code>applicationTaskExecutor</code>. It has 8 threads and a queue in front of them. In the animation 20 letters arrive at the same moment. Guess first when the last one is out.</p>
<div class="viz" data-viz="jqpool"></div>
<p>With 8 desks and one second for each letter there are three rounds: 8, 8 and 4. So the last letter is out after 3 seconds. Then give the queue a limit of 5 and set max-size to 12. Now 8 letters are on the desks, 5 wait, 4 more threads are hired and 3 letters are refused. The order of these steps surprises most people. The pool hires more threads only when the queue is <i>full</i>. The queue of Boot has no limit, so it is never full, and a <code>max-size</code> that you set alone does nothing at all.</p>
<p>Let us calculate what an endless queue means. The mail server becomes slow and needs 10 seconds for each letter. Eight desks write 0.8 letters a second. Three orders a second come in. So 2.2 letters more lie in the queue after each second, and after an hour that is 2.2 × 3,600 = 7,920 letters. The guests notice nothing. The answer is as quick as ever, and all of these letters exist only in the memory of one process.</p>
<h3>Twenty letters and a stop</h3>
<p>What happens to the queue when the program ends decides whether you may use <code>@Async</code> for a certain job. We send 20 orders and stop the program at once, in four ways. The number below each run counts the mails that really went out.</p>
[[lost]]
<p>In the first run we stopped it in an orderly way, as every new release does. Spring stopped taking orders, let the desks work off the queue and ended after some seconds. All 20 letters are out. It does not wait for ever. The limit is <code>spring.lifecycle.timeout-per-shutdown-phase</code>, 30 seconds by default. When we set it to one second in a trial, 8 letters went out, 8 were interrupted in the middle, and 4 were never begun.</p>
<p>In the second run one setting was different, the one for virtual threads, which is the subject of the next part. Not one letter went out. With virtual threads Boot uses another executor, and that one waits for nobody unless you ask for it. The third run asks for it, and the letters are back. So if you switch on virtual threads in an existing program, set <code>await-termination</code> as well.</p>
<p>In the last run the process was killed with <code>kill -9</code>. This is how it looks when the machine loses its power, when the memory runs out, or when a platform loses its patience. There is no farewell. All 20 letters are gone, and all 20 guests have read <i>order taken</i>. No setting helps here, because the letters were never anywhere else than in memory.</p>
<h3>What it is good for</h3>
<p>Use <code>@Async</code> for work that may get lost: warming a cache, counting something, a picture preview that can be made again. Give the queue a limit, watch it with the metrics below <code>executor.</code> from chapter 9, and decide what the caller hears when it is full. A widespread belief is that <code>@Async</code> makes a program faster. The mail took just as long as before, and a second thread took part in it. Only the waiting of the guest became shorter, and a promise took its place. The rest of the chapter is about keeping that promise.</p>
''', kw=['@Async', '@EnableAsync', 'applicationTaskExecutor', 'ThreadPoolTaskExecutor', 'core-size', 'max-size', 'queue-capacity', 'TaskRejectedException', 'CompletableFuture', 'await-termination', 'timeout-per-shutdown-phase', 'SimpleAsyncUncaughtExceptionHandler', 'fire and forget', 'background task', 'lost tasks on shutdown']),

    part('virtual', '🥣', 'A thousand guests want soup: virtual threads and WebFlux', '''
<p>In a restaurant each guest gets a waiter of his own for the whole evening. While the soup is on the stove, the waiter stands beside the pot and looks at it. This works well with ten guests. With a thousand guests and 200 waiters, 800 people stand in the street, although in the kitchen 200 waiters do nothing but stand around. The house is not short of strength. It is short of waiters who are allowed to do something else in the meantime.</p>
<p>The waiter is a thread, and the soup is the answer of a database or a partner. A normal thread of Java is a thread of the operating system. It is called a <b>platform thread</b>. It needs its own piece of memory, and starting one takes effort, so Tomcat keeps at most 200 of them. In chapter 10 you saw how a slow partner uses them up. Two ways lead out of this, and we measure both.</p>
<h3>The house with 200 waiters</h3>
<p>The soup takes a second, and in this second nothing is calculated. The small program <code>Load</code> sends a number of requests at the same moment and waits for the last answer.</p>
[[soup]]
<p>One guest alone took 1.1 seconds. With 1,000 guests and platform threads the last one had his soup after 5.4 seconds. This fits the calculation. 1,000 guests divided by 200 waiters makes 5 rounds of one second, and some time is added for opening a thousand connections. Then the program was started again with <code>spring.threads.virtual.enabled=true</code>. The same thousand guests needed 2.4 seconds, and 3,000 guests needed 2.8. With platform threads 3,000 guests would need 15 rounds, so more than 15 seconds.</p>
<p>Not one line of the controller was changed. The answer says who served it. In the first run it is a thread with the name <code>http-nio-8080-exec-1</code>. In the second it is a <code>VirtualThread</code>, and behind the slash you read <code>ForkJoinPool-1-worker-1</code>. This is the whole secret. A <b>virtual thread</b> is an object of Java. When it has something to calculate, it is put onto a real thread, its carrier. When it waits, Java takes it down again and keeps it in memory, and the carrier takes the next one. There are about as many carriers as the machine has processor cores. The waiter puts the pot on the stove, sets an alarm clock and goes to the next table.</p>
<p>Play it through with your own numbers.</p>
<div class="viz" data-viz="jqwait"></div>
<h3>The other way: a note instead of a waiter</h3>
<p>Before virtual threads existed there was another answer, and it is still in use. A program can be written so that it never waits. It says: when the answer is there, please go on here. In Spring this is <b>WebFlux</b>. It uses a few threads, by default one for each core, and they never stand still. A method does not return a text but a <code>Mono&lt;String&gt;</code>, which is a plan for a text that comes later. This style is called <b>reactive</b>.</p>
[[flux]]
<p>1,000 guests were served after 1.7 seconds, and in all that time four threads did the work. This is the best number so far. But look at the second address. Somebody who came from the old world wrote <code>Thread.sleep(1000)</code> into the method, just as we did above. With only 40 guests the last one waited for 10 seconds. There are four waiters, each of them stands beside a pot, and 40 divided by 4 makes 10 rounds. The compiler said nothing. Any library that waits does the same, for example JDBC and with it JPA. A single such call hurts all guests of the service.</p>
<h3>Which one to take</h3>
<p>Both ways solve the same problem, that waiting costs a thread. With virtual threads you write code from top to bottom, with normal loops, normal exceptions and readable stack traces, and JDBC works. With WebFlux you write chains of plans, everything below must follow the same style, and errors are harder to read. On the other hand it can handle streams well, for example thousands of open connections that get a little message now and then, and it can slow down a sender that is too fast. For a new service with a database take Spring MVC with virtual threads. Stay with WebFlux where it already works, or where streams are the heart of the matter. Do not mix the two in one service.</p>
<h3>Calculate the number of places</h3>
<p>You do not need a crowd to run out of threads. It is enough that the requests come faster than they leave. The number of requests that are in the house at the same time is requests a second × seconds each one stays. With 150 requests a second and a stay of 0.3 seconds these are 45, and 200 threads are plenty. If the partner becomes slow and needs 2 seconds, there are 300 at the same time, and 200 threads are too few. With virtual threads 300 or 3,000 waiting requests are only objects in memory. So the change pays off for services that wait a lot. If your requests take 5 ms and never wait for anybody, you will measure no difference.</p>
<h3>What virtual threads do not do</h3>
<p>They do not make calculations faster. A picture that needs 2 seconds of a core needs them in every kind of thread, and four cores can calculate four pictures at a time. They only make waiting cheap.</p>
<p>They also take away a limit that you may have relied on without knowing it. With 200 platform threads at most 200 questions reached your partner at the same time. Now all 3,000 do. The database is protected by its connection pool, as you saw in chapter 5, and then the guests stand in line there. For everything else set a limit of your own with <code>@ConcurrencyLimit</code> from chapter 10.</p>
<p>And there was a trap with a name. If a virtual thread waited inside a <code>synchronized</code> block, it could not be taken down from its carrier. It was <b>pinned</b>. In July 2024 Netflix <a href="https://netflixtechblog.com/java-21-virtual-threads-dude-wheres-my-lock-3052540e231d">described</a> how services with Java 21 stopped answering for this reason. All carriers were held by pinned threads that waited for a lock, and the thread that could have released it got no carrier. Since JDK 24 this case is <a href="https://openjdk.org/jeps/491">repaired</a>, and we use JDK 25. On Java 21 look for it before you switch the setting on.</p>
''', kw=['virtual threads', 'spring.threads.virtual.enabled', 'platform thread', 'carrier thread', 'WebFlux', 'Mono', 'reactive', 'event loop', 'blocking call', 'pinning', 'pinned', 'JEP 491', 'Netflix virtual threads', 'server.tomcat.threads.max', 'Project Loom', 'MVC vs WebFlux', 'throughput']),

    part('clock', '⏰', 'Every night at half past two: @Scheduled', '''
<p>In a hotel somebody has to look at the oven every hour, count the towels each evening and write the bills at night. Nobody orders these things. The clock does. As long as one night porter works there, all goes well. He reads his list and does one thing after the other. It becomes interesting when counting the towels takes three hours, and when the hotel hires a second porter who has got the same list.</p>
<p>In Spring you put <code>@Scheduled</code> on a method without parameters, and <code>@EnableScheduling</code> on the main class. There are three ways to say when. <code>fixedRate</code> counts from beginning to beginning. <code>fixedDelay</code> counts the pause from the end of the last run. <code>cron</code> takes an expression with six fields: second, minute, hour, day of the month, month, day of the week. <code>0 30 2 * * *</code> is half past two each night, and <code>0 0 9 * * MON-FRI</code> is nine in the morning on working days.</p>
<h3>Two jobs and one porter</h3>
<p>The oven is to be looked at each second. The stock is counted once a minute, and that takes three seconds. The program prints how many seconds have passed.</p>
[[jobs]]
<p>In the first run the oven was looked at after 1.1 seconds. At 1.6 the counting began, and then nobody looked at the oven for three seconds. At 4.6, in the moment when the counting ended, three looks came at once. Boot gives the scheduler exactly one thread. All jobs of your program share it, also those of colleagues whom you have never met. <code>fixedRate</code> made up for the missed looks, because it had promised a certain number. This can be a surprise too. If a job writes to a partner every second and hangs for a minute, the partner gets 60 messages in one moment.</p>
<p>In the second run the pool has 2 threads, and the oven was on time each second. Walk through it slowly, and compare the two kinds as well.</p>
<div class="viz" data-viz="jqclock"></div>
<p>With a fixed delay the missed looks do not come back. For most jobs that is what you want, so <code>fixedDelay</code> is the better first choice. With this scheduler one and the same job never runs beside itself. If a run takes longer than its interval, the next one waits. With virtual threads this changes. Boot then takes another scheduler, which starts a new thread for each run. We tried a job of three seconds with a <code>fixedRate</code> of one second there, and after a while three counts ran side by side. Jobs with a fixed delay do not overlap there either, but all of them share one thread.</p>
<h3>Two porters and one list</h3>
<p>Your service runs in two copies, so that one can fail. Both contain the same class with the same annotation, and neither knows about the other. We start the program twice, and set the hour of the night job to a moment eight seconds in the future.</p>
[[night]]
<p>The first time each copy wrote a bill, and Asha would pay twice. Nobody made a mistake in the code. On the computer of the developer there was always one copy. The error came with the second copy, on the day when somebody wanted to make the service safer.</p>
<p>The second time there was a referee. Before the work each copy tries to write the row <i>bill, today</i> into the table <code>job_run</code>. The two columns together are the primary key, so the database accepts this row only once. <code>on conflict do nothing</code> means that the loser gets no error but the number 0. One copy got a 1 and wrote the bill. The other one said <i>somebody else has this night</i> and went home. In the table of bills only one row was added.</p>
<p>Follow what happens when both come at exactly the same time:</p>
<ol>
<li>Copy one inserts the row. Its transaction is still open.</li>
<li>Copy two inserts the same row. PostgreSQL sees that somebody else is about to write this key, and lets copy two wait.</li>
<li>Copy one writes the bill and commits. Row and bill become valid together.</li>
<li>Copy two wakes up, the key exists now, and its insert returns 0.</li>
</ol>
<p>And if copy one crashes in step 3, its transaction is taken back, with the row and with the bill. Copy two gets a 1 and does the work. This is why the note and the work belong into one transaction. If the work were a mail to the outside, this would not be enough, and you will see the reason in two parts.</p>
<p>There is a small library for this purpose, ShedLock, which keeps such a lock in a table with an end time. If you have many jobs, it is worth a look. For one or two jobs the row is enough, and it leaves a history. You can ask the table whether the job ran on Tuesday.</p>
<h3>The hour that does not exist</h3>
<p>Write the time zone into the annotation, as our job does. Without it the clock of the machine counts, and in the cloud this is usually UTC. A job for half past two in Kolkata would then run at eight in the morning. Countries with summer time have one more trap. In spring the clock jumps from two to three, and in this night half past two does not exist. In autumn it exists twice. One of the assignments shows what Spring does then. Put important jobs outside of the hours between one and three.</p>
<h3>A job that has died in silence</h3>
<p>If a job throws an exception, Spring writes it into the log and tries again at the next time. No guest complains, because no guest is there. So the most frequent failure of a night job is that nobody notices it for weeks. Turn the question around. Let each job write down when it was last successful, make a gauge from it, and raise an alarm when this moment is too long ago. Then it does not matter why the job did not run, whether it threw, hung, or was never started because somebody had removed <code>@EnableScheduling</code>. A common belief is that a scheduled job runs once at its time. It runs once in every copy, as often as the settings of each copy say, and it is up to you to make one out of it.</p>
''', kw=['@Scheduled', '@EnableScheduling', 'cron', 'CronExpression', 'fixedRate', 'fixedDelay', 'initialDelay', 'spring.task.scheduling.pool.size', 'ShedLock', 'several instances', 'duplicate job', 'time zone', 'daylight saving time', 'on conflict do nothing', 'night job', 'batch', 'dead man switch']),

    part('event', '📣', 'Say it into the room: events and the commit', '''
<p>In a small restaurant the cook calls <i>table four is ready</i>. He does not know who listens. The waiter takes the plate, the cashier opens the bill, and the apprentice gets a new cloth. If a musician is hired tomorrow who plays a song for each finished dish, the cook changes nothing. He goes on calling the same sentence.</p>
<p>In a program this call is an <b>event</b>, a small object that says what has happened, in the past tense. Without events the class for orders would have to know all the others: the mails, the bonus points, the statistics. Each new wish would be another line in it, and another reason why placing an order fails. Spring brings a loudspeaker for this, the <code>ApplicationEventPublisher</code>. Listeners are methods with <code>@EventListener</code>. Which event they get is decided by the type of their parameter.</p>
<h3>Two listeners at different moments</h3>
<p>The desk stores an order, announces it, and then finds out that amounts above 10,000 are refused. One listener has the annotation <code>@EventListener</code>. The other one has <code>@TransactionalEventListener</code>. We send four orders.</p>
[[events]]
<p>Asha's order went well, and both listeners spoke. Look at the names in brackets. Both ran in the thread of the request. This is the first surprise for many. An event in Spring is not sent anywhere. <code>publishEvent</code> is an ordinary call of a method which goes through the list of listeners one after the other and returns when the last one has finished. The guest waits for all of them.</p>
<p>With Mallory the first listener threw an exception. It flew through <code>publishEvent</code> into the desk, and the order was rolled back. The desk did not know the listener, and still he decided over the order. Sometimes you want exactly this, for a check that everybody must pass. For a mail you do not want it. In the table there is no row for Mallory.</p>
<p>With Ravi the first listener said that he pays 20,000. Then the card was refused, and the order was taken back. If the listener had sent a mail, Ravi would now have a confirmation for an order that does not exist. The second listener stayed silent. Spring had noted the event for him and waited for the end of the transaction. There was no commit, so the note was thrown away.</p>
<p>The gaps in the numbers of the table, 1 and then 4, belong to the two orders that were taken back. A number once given is not given again. This is normal.</p>
<h3>The plug at the worst moment</h3>
<p>Zoe is the interesting case. Her order was stored and committed. Then the listener began, and we pulled the plug. The guest got no answer. In the table her order is there. Whether the mail went out depends on a few milliseconds, and nobody will ever try again. After the restart no part of the program knows that something is missing.</p>
<p>Put the parts together yourself. Try all combinations of listener and accident, and note which ones end with <i>both or none</i>.</p>
<div class="viz" data-viz="jqcommit"></div>
<p>There is no choice that is right in all four cases. Before the commit you can have a mail without an order. After the commit you can have an order without a mail. This is not a weakness of Spring. The table and the mail server are two houses, and there is no moment in which both decide together. The next part finds a way out by asking for less.</p>
<h3>How often does it happen</h3>
<p>Take a shop with 50,000 orders a day, and a listener that needs 200 ms for the mail after each commit. The mail server is away for five minutes on one day. In five minutes about 50,000 / 288 = 174 orders come in, since a day has 288 times five minutes. All 174 are stored, and all 174 mails are missing. The log has 174 errors, and somebody has to find the guests by hand.</p>
<p>Now the plug. You release twice a week, and each time the process ends while on average 50,000 / 86,400 × 0.2 = 0.12 listeners are running. An orderly stop lets them finish. A hard one loses about one mail in eight stops. This is so rare that no test finds it, and often enough that the support will hear of it every few months. Errors of this kind are the unpleasant ones, because each of them looks like a single mistake of the guest.</p>
<h3>Three rules for the listener after the commit</h3>
<p>First, it works in the thread of the request, so a slow mail makes the guest wait. Put <code>@Async</code> on it as well, and it moves to another thread.</p>
<p>Second, the transaction is over when it runs. If it wants to write into a table, it needs a new one. Spring takes care that you do not forget it. A <code>@TransactionalEventListener</code> that also carries a plain <code>@Transactional</code> is refused at the start. You have to write <code>@Transactional(propagation = Propagation.REQUIRES_NEW)</code>, also when the listener is asynchronous.</p>
<p>Third, if somebody publishes the event outside of a transaction, the listener is <a href="https://github.com/spring-projects/spring-framework/blob/v7.1.1/framework-docs/modules/ROOT/pages/data-access/transaction/event.adoc">not called at all</a>, without a word. There is no commit that he could wait for. With <code>fallbackExecution = true</code> he is called at once in this case. This is a frequent reason for a mail that is never sent in a test.</p>
<h3>What belongs into an event</h3>
<p>Name it after something that has happened: <code>OrderPlaced</code>, <code>DishSoldOut</code>. A name like <code>SendMail</code> is a command, and then the desk knows again who listens. Take a record with a few plain values, the number of the order at least. Do not put a JPA entity into it. The listener may run in another thread, when the entity is already detached, or somebody may have changed it. And use events between parts of the program that should not know each other. Within one class they only make it harder to follow what happens. You click on <code>publishEvent</code> in the editor and do not get to the method that runs. The common belief that events make a program asynchronous by themselves is wrong, and the four orders above have shown it. They loosen who knows whom. When something runs is another question, and you decide it with the annotation.</p>
''', kw=['ApplicationEventPublisher', 'publishEvent', '@EventListener', '@TransactionalEventListener', 'AFTER_COMMIT', 'BEFORE_COMMIT', 'AFTER_ROLLBACK', 'fallbackExecution', 'REQUIRES_NEW', 'domain event', 'dual write', 'decoupling', 'synchronous events', 'lost event', 'observer pattern']),

    part('outbox', '📮', 'The tray for letters: the outbox', '''
<p>In a good office nobody runs to the post with a single letter. There is a tray for outgoing mail. Whoever finishes a file puts the letter into the tray and closes the file. Twice a day somebody empties the tray, takes the letters to the post and ticks them off in a book. If he falls ill, the letters lie there until tomorrow. If the house loses its power, they are still there. The file and the letter were finished in the same room by the same person, and that is why they always fit together.</p>
<p>This tray is called the <b>transactional outbox</b>. The idea is small. Two houses cannot decide together, but one house can decide about two sheets of paper. So we do not send the message. We write it into a table of our own database, in the same transaction as the order. Either both rows exist or none. Then a second part of the program, the <b>relay</b>, reads the table and delivers. If it fails, it tries again later, since the letter still lies there. The System Design chapter on messages tells the general story. Here we build it.</p>
<div class="viz" data-viz="flow" data-k="path"></div>
<h3>The three classes</h3>
<p>The desk writes two rows. The relay is a job with <code>@Scheduled</code>. The kitchen plays another service. For the sake of a short example it lives in the same program and the same database, but it has transactions of its own, as if it were far away. With the setting <code>shop.crash</code> the plug is pulled at the worst moment: the kitchen has got the letter, and the relay has not ticked it off yet.</p>
[[outbox]]
<p>Read the output from the top. Asha's order was taken. The kitchen got letter 1 and began to cook. Then the program died. The table shows letter 1 with an empty <code>sent_at</code>. Seen from the tray it was never delivered. From the kitchen it was. Exactly this state cannot be avoided, whatever you do.</p>
<p>After the start the relay found the open letter and delivered it once more. The kitchen looked into its list, saw the number 1, and wrote <i>letter 1 again, thrown away</i>. In the pot there is one dish for Asha. Then Ravi came with a card that was refused. His order and his letter were taken back together, so nobody cooked for him. The number 2 is missing in the table, and that is his. Mina's letter has the number 3 and went out normally. In the end both letters are ticked off.</p>
<h3>Once, at least once, at most once</h3>
<p>The relay first delivers and then ticks off. So a letter may arrive twice, but it never gets lost. This is called <b>at least once</b>. One could do it the other way round, first tick off and then deliver. Then a letter may get lost, but it never arrives twice. This is <b>at most once</b>. Try both orders and all moments of the crash.</p>
<div class="viz" data-viz="jqtray"></div>
<p>You have seen that no order of the two steps gives exactly one delivery in all cases. What gives one <i>dish</i> is the list of the kitchen. A receiver that can get the same message twice without doing harm is called <b>idempotent</b>. You met the same thought with payments in chapter 10. The number of the letter is the key, and the insert into <code>kitchen_seen</code> and the cooking are one transaction. If the number were noted before the cooking in a transaction of its own, a crash in between would mean that nobody cooks. So whoever promises you exactly once delivery means, when you ask, at least once with a receiver that sorts out the double ones.</p>
<h3>The small print</h3>
<p><b>Delay.</b> The relay looks every 300 ms, so a letter lies there for 150 ms on average. For mails and kitchens this does not matter. If it matters, PostgreSQL can ring a bell with <code>listen</code> and <code>notify</code>.</p>
<p><b>Order.</b> The letters are read by their number, but if two copies of the service carry letters, or if one letter fails and the next one does not, they can overtake each other. Write a letter so that this does no harm. Put the whole state into it, <i>the order is now cancelled</i>, and not only a step.</p>
<p>There is a subtle point about the numbers. They are given at the insert and become visible at the commit. Transaction A can get number 7 and take long, and B gets 8 and commits first. A relay that remembers <i>I have read up to 8</i> would never see the 7. Ours asks for all letters that are not ticked off, so it finds the 7 in the next round.</p>
<p><b>A long transaction.</b> Our relay holds its locks and one connection while it delivers. With up to ten letters and a partner that needs a second each, that is ten seconds. Give the call a short timeout, take fewer letters at a time, or use the deadline from the last assignment.</p>
<p><b>Tidying up.</b> Ticked off letters stay in the table. The index contains only the open ones, thanks to <code>where sent_at is null</code>, so the relay stays quick. Delete old letters once a day, and keep the list of the receiver longer than any letter can be on its way.</p>
<p><b>An alarm.</b> The one number to watch is the age of the oldest open letter. If it grows, somebody does not get his messages, whatever the reason may be.</p>
<h3>When you do not need it</h3>
<p>If the message may get lost, <code>@TransactionalEventListener</code> with <code>@Async</code> is enough. If the receiver uses the same database, do the work in the same transaction and save yourself the letter. In the next chapter you will meet Spring Modulith, which contains an outbox of this kind. It is still worth building one by hand first, since you will have to explain on some night why a letter is lying there. The wrong belief to get rid of is that a try and catch around the sending is enough. It helps against a partner who says no. It does not help against a plug that is pulled between two lines.</p>
''', kw=['transactional outbox', 'outbox pattern', 'relay', 'at least once', 'at most once', 'exactly once', 'idempotent consumer', 'deduplication', 'inbox pattern', 'dual write problem', 'partial index', 'listen notify', 'Debezium', 'message ordering', 'poison letter', 'kill -9', 'oldest unsent message']),

    part('queue', '🍽️', 'A pile of plates: a job queue in PostgreSQL', '''
<p>Behind the kitchen there is a pile of dirty plates. Whoever has time takes the top one, washes it and puts it into the cupboard. One washer is slow, so the house hires three more. In a badly run house they all grab the same plate. One holds it, and three stand behind him with a wet hand in the air and wait until he lets go. In a good house each one takes the next plate that nobody holds.</p>
<p>The outbox was a list of letters. The same table can hold any kind of work: make an invoice, resize a picture, ask a slow partner. One calls it a <b>job queue</b>. The web part puts a row in and answers at once. <b>Workers</b> take the rows out. The jobs survive a restart, they can be counted, and they are stored in the same transaction as the order they belong to. All of this comes from a database that you already have.</p>
<h3>Four washers, no quicker than one</h3>
<p>A worker reads the oldest open row, works, and marks it as done, all in one transaction. So that no second worker takes the same row, he locks it with <code>for update</code>. We wash 40 plates, each takes 100 ms.</p>
[[race]]
<p>One washer needed 4.2 seconds, which is 40 times 100 ms and a little for the database. Four washers with <code>for update</code> needed 4.2 seconds as well. The house pays four people and gets the work of one. No plate was washed twice, so the lock did its job. But all four asked for the oldest open row, and that was the same row for all of them. One got it, and three waited until his transaction was over. Then they all went for the next one.</p>
<p>With two more words, <code>skip locked</code>, the time fell to 1.0 seconds. The database now passes over rows that somebody holds, as if they were not there. Watch both, and look also at what happens without any lock.</p>
<div class="viz" data-viz="jqskip"></div>
<p>Without a lock all washers read the same plate as open, and each washes it. With invoices this means four invoices. The documentation of PostgreSQL <a href="https://www.postgresql.org/docs/16/sql-select.html">says</a> that with <code>skip locked</code> you get an inconsistent view of the data, so it is not for general use, and it names tables that work like a queue as the case where it fits. For a report that adds up all orders it would be wrong, since the locked ones would be missing from the sum.</p>
<h3>Jobs that fail</h3>
<p>A job may fail because the printer is out of paper, which passes, or because the order cannot be read, which never passes. The worker cannot know which it is. So he tries again, with a pause that grows each time, and gives up after four attempts.</p>
[[retry]]
<p>The plain order was done at once. The shy one failed twice, got a pause of 0.5 and then of 1 second, and worked at the third attempt. In between the worker did not sleep. He wrote the next time into <code>run_at</code> and took other jobs. The smudged order failed four times and got the state <code>dead</code>. It stays in the table with its last error, so that a person can look at it, repair the cause and set it back to <code>new</code> with one statement. In other systems the place for such jobs has a name of its own, <b>dead letter queue</b>.</p>
<p>Work out the pauses for yourself. After attempt 1 it is 0.5 × 2<sup>0</sup> = 0.5 seconds, after attempt 2 it is 0.5 × 2<sup>1</sup> = 1, after attempt 3 it is 0.5 × 2<sup>2</sup> = 2. Together the job was given 3.5 seconds. For a partner who is away for an hour this is far too short. With 10 attempts and a first pause of 10 seconds you get 10 × (2<sup>9</sup> − 1) = 5,110 seconds, about 85 minutes. Choose the numbers so that the usual failure of your partner fits in.</p>
<p>Without a last attempt one bad job would come back for ever. And without the pause it would be tried thousands of times a minute and keep the good ones waiting. Such a job is called a <b>poison message</b>.</p>
<h3>What happens inside when a worker dies</h3>
<p>While the job runs, the row is locked by an open transaction. If the process is killed, the connection breaks, the database rolls back and the lock is gone. The job is open again at once, and another worker takes it. You need no code for it. The number of attempts is taken back too, so a job that kills its worker each time would never become dead.</p>
<p>The price is that each running job holds a connection. With 4 jobs of 100 ms nobody notices. With 50 jobs that make a film for ten minutes, the pool is empty, and a transaction that is open for so long also keeps PostgreSQL from cleaning up old versions of rows. For long jobs one takes the row with a short transaction, writes a deadline into it, and works without any lock. If the deadline passes, the job counts as open again. The last assignment builds this.</p>
<h3>How far this carries you</h3>
<p>A queue in PostgreSQL is fine for some hundreds of jobs a second, and few shops have more. Each job writes its row at least twice, and dead versions of rows have to be cleaned up, so at some point the table becomes the busiest one of the house. Watch three numbers: how many jobs are open, how old the oldest due job is, and how many are dead.</p>
<p>A warning about growing queues comes from Slack. In 2017 the company <a href="https://slack.engineering/scaling-slacks-job-queue/">told</a> how its queue in Redis had filled up about a year before, because the jobs were held up by a slow database. The memory was full. Then no new jobs could be put in, and none could be taken out either, because taking one out needed a little memory too. Even when the database was well again, people had to repair the queue by hand. A queue does not make work disappear. It only moves it to later, and if more comes in than goes out, later never arrives.</p>
''', kw=['job queue', 'SKIP LOCKED', 'for update skip locked', 'worker', 'background jobs', 'retry', 'backoff', 'dead letter queue', 'poison message', 'visibility timeout', 'lease', 'run_at', 'PostgreSQL queue', 'Slack job queue', 'JobRunr', 'db-scheduler', 'row lock']),

    part('kafka', '📚', 'The big logbook: a short look at Kafka', '''
<p>On a ship there is a logbook. Whatever happens is written at the end, with a running number. Nobody tears out a page after reading it. The captain reads it in the evening and puts in his bookmark. The doctor reads the same book and has another bookmark. If a new officer comes aboard, he can begin at the first page. A queue is a pile that becomes smaller when somebody takes from it. A logbook is only ever written further.</p>
<p><a href="https://kafka.apache.org/44/">Apache Kafka</a> is such a logbook as a server of its own, called a <b>broker</b>. A book is called a <b>topic</b>. So that several can write and read at the same time, a topic is divided into <b>partitions</b>, a few books that lie side by side. A message has a <b>key</b> and a value. The key decides into which partition it goes, and in it the message gets a running number, the <b>offset</b>. Readers form <b>consumer groups</b>, and each group has its own bookmarks.</p>
<h3>Three tables, two groups</h3>
<p>We ran this program against a real broker of version 4.4.0. The key is the number of the table. The kitchen and the till are two groups.</p>
[[kafka]]
<p>Both messages of table 7 went to partition 0, with the offsets 0 and 1. Table 4 went to partition 1 and table 9 to partition 2. In the log each message appears twice, once for the kitchen and once for the till, because these are two groups. Within the kitchen there are three readers, one for each partition, which you can see from the thread names. <i>Table 7 orders</i> comes before <i>table 7 cancels</i>, and this is certain. Whether table 9 comes before or after table 4 is not certain, since these are different books.</p>
<p>That is the most important rule of Kafka in one sentence: the order holds within a partition, and the same key always goes to the same partition. So choose as the key whatever must stay in order, usually the number of the order or of the guest. The animation calculates with the same hash function as Kafka. Try the numbers of your own tables.</p>
<div class="viz" data-viz="jqpart"></div>
<p>Within a group each partition belongs to exactly one reader. With 3 partitions and 5 readers two stand around. So the number of partitions is the limit for how many can read side by side. You can add partitions later, but then the calculation has another divisor, and keys move to other partitions. Think about it at the beginning.</p>
<h3>What stays the same</h3>
<p>Kafka also delivers at least once, unless you take special measures within Kafka itself. A reader who crashes before he has moved his bookmark reads the last messages again. So the receiver must sort out double ones, just as our kitchen does. And Kafka is another house. If you write into your table and then send to Kafka, you have the same gap between the two lines as with the mail. The outbox stands in front of Kafka as well. The relay then calls <code>kafka.send(...)</code> instead of the kitchen.</p>
<p>By default a listener that throws an exception gets the message several times more, and then the error is logged and the message is passed over. For everything that matters set a <code>DefaultErrorHandler</code> with a <code>DeadLetterPublishingRecoverer</code>. It writes hopeless messages into a topic of their own.</p>
<h3>Table or logbook</h3>
<p>Take the table in PostgreSQL if one service has work that should be done once, if you have up to some hundreds of jobs a second, and if you want to see and repair single jobs with SQL. You need no further server, and the jobs are in the same transaction as your data.</p>
<p>Take Kafka if several services want to read the same events, if new ones should be able to read from the beginning, or if there are tens of thousands of messages a second. You pay with a cluster that somebody has to run, with partitions, bookmarks and versions of message formats. For a team with one service and one database it is almost always too early. RabbitMQ stands between the two. It is a server for queues in the old sense, with many ways of distributing messages.</p>
<p>A belief that has cost many teams a year is that one needs Kafka to be modern. A shop with 3 orders a second needs a table with an index. If it grows, the outbox stays the same, and only the relay gets another address to deliver to.</p>
''', kw=['Kafka', 'Apache Kafka', 'spring-kafka', 'spring-boot-starter-kafka', 'KafkaTemplate', '@KafkaListener', 'topic', 'partition', 'offset', 'consumer group', 'message key', 'ordering', 'broker', 'dead letter topic', 'DefaultErrorHandler', 'RabbitMQ', 'NewTopic', 'KRaft']),

    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab a letter becomes safe step by step. Plan two hours. You need the PostgreSQL from chapter 5. Kafka is only for the last step, and you may leave it out.</p>
<h3>Set up Kafka, if you like</h3>
<table><tr><th>System</th><th>Commands</th></tr>
<tr><td>Windows, macOS, Linux with Docker</td><td><code>docker run -p 9092:9092 apache/kafka:4.4.0</code></td></tr>
<tr><td>macOS, Linux without Docker</td><td>Get the archive from <a href="https://kafka.apache.org/community/downloads/">kafka.apache.org</a> and unpack it. Then <code>bin/kafka-storage.sh format --standalone -t $(bin/kafka-storage.sh random-uuid) -c config/server.properties</code> and <code>bin/kafka-server-start.sh config/server.properties</code></td></tr>
<tr><td>Windows without Docker</td><td>Open Ubuntu in WSL and follow the line above.</td></tr></table>
<div class="lab"><p><b>Lab: from a promise to a letter that arrives.</b></p>
<ol>
<li>Write a method that sleeps for a second and logs a mail. Call it from a controller, once directly and once with <code>@Async</code>. Measure both with <code>curl -w '%{time_total}'</code>.</li>
<li>Send 20 orders in a loop and kill the process with <code>kill -9</code>, on Windows with <code>taskkill /F /PID</code>. Count the mails.</li>
<li>Switch on virtual threads, send 20 orders and stop with Ctrl+C. Count again. Then add <code>await-termination</code>.</li>
<li>Create the table <code>outbox</code>. Write order and letter in one transaction, and let a relay with <code>@Scheduled</code> deliver them. Kill the process while letters are open, and start it again.</li>
<li>Pull the plug between delivering and ticking off, with <code>Runtime.getRuntime().halt(1)</code>. See the letter arrive twice. Then give the receiver a list of numbers.</li>
<li>Start a second copy with <code>--server.port=8081</code>. Watch that no letter is carried by both.</li>
<li>Let the receiver throw for one certain letter. Add attempts, a pause and the state <code>dead</code>.</li>
<li>Write a query for the age of the oldest open letter, and show it as a gauge.</li>
<li>If you have Kafka, let the relay send to a topic, with the number of the order as key.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. All four were built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Ask three suppliers for a price at the same time and show the lowest. Each needs 500 ms. If one is closed, the other two are enough.
<details class="sol"><summary>Solution</summary>[[sol-three]]<p>The three questions took 507 ms together and not 1,500. <code>toList()</code> matters. Streams are lazy, and without it each question would be asked only when somebody joins it, one after the other. <code>join</code> waits for each ticket, and since all run at the same time, the longest one decides. <code>exceptionally</code> turns an error into a missing price, and <code>orTimeout</code> does the same for a supplier who never answers. The tempting shape is to call <code>priceFrom(s).join()</code> inside the first <code>map</code>. It compiles, gives the same price, and takes 1.5 seconds.</p></details></div>
<div><b class="lv">Medium</b>Two people write letters, and three letters may wait. Whoever comes after that should hear at once that it does not work now.
<details class="sol"><summary>Solution</summary>[[sol-full]]<p>Seven orders came almost at the same moment. Two were on the desks, three waited, and two got a 503 with the header <code>Retry-After</code>. The refusal is an exception in the thread of the caller, so the controller can still answer honestly. The answer for the others is 202, which means <i>accepted, not yet done</i>. That fits better than 200. An endless queue would have said yes to all of them, and to the next 7,000 as well.</p></details></div>
<div><b class="lv">Medium</b>A job is to run at 02:30 in Berlin. Find out when it runs around 28 March 2027 and 31 October 2027, when the clocks are changed.
<details class="sol"><summary>Solution</summary>[[sol-clock]]<p>In the spring night there is no 02:30, so Spring passes over 28 March completely. The bill for this day is never written. In autumn 02:30 comes twice, and the job runs twice, once with the offset +02:00 and once with +01:00. The table <code>job_run</code> with the day in its key makes one out of the two. It cannot make one out of none. Take 04:00, or a zone without summer time such as UTC, and the question is gone.</p></details></div>
<div><b class="lv">Hard</b>A job takes ten minutes and must not hold a connection for so long. If the worker dies, another one should take over.
<details class="sol"><summary>Solution</summary>[[sol-lease]]<p>The worker takes the job with a single statement that is committed at once. It counts the attempt and moves <code>run_at</code> five seconds ahead. For others the job is not due until then. The first process was killed right after taking it. The second one saw nothing for some seconds, and when the deadline had passed, it took the job as attempt 2. The final <code>update</code> checks <code>attempts</code>. If a worker was only slow and somebody else has taken over, his number is old, he changes 0 rows and learns it. Both have worked, though, so the job itself must bear being done twice. Choose the deadline longer than the longest normal run, or move it ahead regularly while you work.</p></details></div>
</div>
''', kw=['lab', 'assignments', 'solutions', 'install Kafka', 'docker run apache/kafka', 'orTimeout', 'exceptionally', '202 Accepted', 'Retry-After', 'TaskRejectedException', 'lease', 'fencing', 'summer time', 'taskkill', 'exercise', 'returning']),
]

INFO = {'title': 'A letter that arrives', 'panels': [
    panel([['e', '✉️'], ['t', '@Async', {'b': 1, 'size': 12}]], 'The promise', 'The guest goes, the work comes later.', 'Lost when the plug is pulled.'),
    panel([['e', '⏰'], ['t', '@Scheduled', {'b': 1, 'size': 11}]], 'The clock', 'One thread for all jobs.', 'And once in every copy.'),
    panel([['e', '📮'], ['t', 'orders + outbox', {'b': 1, 'size': 10}]], 'The tray', 'Order and letter in one commit.', 'Deliver, then tick off.'),
    panel([['e', '🍽️'], ['t', 'skip locked', {'b': 1, 'size': 11}]], 'The pile', 'Each takes a free plate.', 'Four attempts, then dead.')],
    'remember': 'Use @Async only for work that may get lost, and give its queue a limit. Give jobs on the clock enough threads and a referee for several copies. Write what must arrive into a table in the same transaction, deliver it at least once, let the receiver sort out double letters by their number, and watch the age of the oldest open one.'}

REAL = [
    ['💬', 'Slack, about 2016', 'Jobs piled up behind a slow database until the Redis with the queue had no memory left. Then none could be put in, and none could be taken out. The company later put Kafka in front of it. <a href="https://slack.engineering/scaling-slacks-job-queue/">Scaling Slack\'s Job Queue, 6 December 2017</a>'],
    ['🎬', 'Netflix, July 2024', 'Services on Java 21 with virtual threads stopped answering. Threads that waited inside synchronized blocks held all carriers. JDK 24 removed this kind of pinning. <a href="https://netflixtechblog.com/java-21-virtual-threads-dude-wheres-my-lock-3052540e231d">Report by Netflix</a>, <a href="https://openjdk.org/jeps/491">JEP 491</a>'],
    ['🐘', 'Two words in PostgreSQL', 'The manual says that skip locked gives an inconsistent view and is meant for tables that several consumers use like a queue. <a href="https://www.postgresql.org/docs/16/sql-select.html">PostgreSQL 16, SELECT</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome. This chapter is about work that can wait, and about keeping the promise that it will be done.',
        'स्वागत है। यह chapter उस काम के बारे में है जो बाद में हो सकता है, और उस वादे को निभाने के बारे में।', 'ಸ್ವಾಗತ. ನಂತರ ಮಾಡಬಹುದಾದ ಕೆಲಸ ಮತ್ತು ಆ ಮಾತನ್ನು ಉಳಿಸಿಕೊಳ್ಳುವುದರ ಬಗ್ಗೆ ಈ chapter.', 'ସ୍ୱାଗତ। ପରେ ହୋଇପାରୁଥିବା କାମ ଏବଂ ସେହି ପ୍ରତିଶ୍ରୁତି ରଖିବା ବିଷୟରେ ଏହି chapter।',
        'مرحبًا. هذا الفصل عن العمل الذي يمكن أن ينتظر، وعن الوفاء بوعد إنجازه.', 'Willkommen. Es geht um Arbeit, die warten kann, und darum, das Versprechen auch zu halten.'),
    say('later', 'Async', 'With Async the caller goes on at once and another thread does the work. What waits in the queue exists only in memory.',
        'Async से caller तुरंत आगे बढ़ता है और दूसरा thread काम करता है। Queue में रखा काम सिर्फ़ memory में होता है।', 'Async ಇದ್ದರೆ caller ತಕ್ಷಣ ಮುಂದುವರಿಯುತ್ತಾನೆ. Queue ನಲ್ಲಿರುವುದು memory ಯಲ್ಲಿ ಮಾತ್ರ ಇರುತ್ತದೆ.', 'Async ରେ caller ତୁରନ୍ତ ଆଗକୁ ଯାଏ। Queue ରେ ଥିବା କାମ କେବଳ memory ରେ ଥାଏ।',
        'مع Async يواصل المنادي فورًا ويعمل خيط آخر. ما ينتظر في الطابور موجود في الذاكرة فقط.', 'Mit Async geht der Aufrufer sofort weiter, ein anderer Thread arbeitet. Was in der Schlange wartet, liegt nur im Speicher.'),
    say('virtual', 'Virtual threads', 'A virtual thread that waits occupies nobody. So thousands of guests can wait at the same time. Calculating does not become faster.',
        'इंतज़ार करता virtual thread किसी को नहीं रोकता, इसलिए हज़ारों guests साथ इंतज़ार कर सकते हैं। गणना तेज़ नहीं होती।', 'ಕಾಯುವ virtual thread ಯಾರನ್ನೂ ತಡೆಯುವುದಿಲ್ಲ. ಲೆಕ್ಕಾಚಾರ ವೇಗವಾಗುವುದಿಲ್ಲ.', 'ଅପେକ୍ଷା କରୁଥିବା virtual thread କାହାକୁ ଅଟକାଏ ନାହିଁ। ଗଣନା ଦ୍ରୁତ ହୁଏ ନାହିଁ।',
        'الخيط الافتراضي المنتظر لا يشغل أحدًا، فيمكن لآلاف الضيوف الانتظار معًا. الحساب لا يصبح أسرع.', 'Ein virtueller Thread, der wartet, belegt niemanden. Rechnen wird dadurch nicht schneller.'),
    say('clock', 'Scheduled', 'All jobs share one thread unless you change it, and every copy of the service runs them. Let the database decide who works.',
        'सभी jobs एक ही thread बाँटते हैं, और service की हर copy उन्हें चलाती है। कौन करेगा, यह database तय करे।', 'ಎಲ್ಲಾ jobs ಒಂದೇ thread ಹಂಚಿಕೊಳ್ಳುತ್ತವೆ, ಪ್ರತಿ copy ಅವನ್ನು ಓಡಿಸುತ್ತದೆ. ಯಾರು ಮಾಡಬೇಕೆಂದು database ನಿರ್ಧರಿಸಲಿ.', 'ସବୁ job ଗୋଟିଏ thread ବାଣ୍ଟନ୍ତି, ପ୍ରତି copy ସେଗୁଡ଼ିକୁ ଚଲାଏ। କିଏ କରିବ database ସ୍ଥିର କରୁ।',
        'كل المهام تتقاسم خيطًا واحدًا، وكل نسخة من الخدمة تشغلها. دع قاعدة البيانات تقرر من يعمل.', 'Alle Aufgaben teilen sich einen Thread, und jede Kopie führt sie aus. Lass die Datenbank entscheiden, wer arbeitet.'),
    say('event', 'Events', 'An event is a normal method call to all listeners. A listener for after the commit never speaks about an order that was taken back.',
        'Event सभी listeners को किया गया साधारण method call है। Commit के बाद वाला listener रद्द order के बारे में कभी नहीं बोलता।', 'Event ಎಂದರೆ ಎಲ್ಲಾ listeners ಗೆ ಸಾಮಾನ್ಯ method call. Commit ನಂತರದ listener ರದ್ದಾದ order ಬಗ್ಗೆ ಹೇಳುವುದಿಲ್ಲ.', 'Event ହେଉଛି ସବୁ listener କୁ ସାଧାରଣ method call। Commit ପରର listener ବାତିଲ order ବିଷୟରେ କହେ ନାହିଁ।',
        'الحدث نداء عادي لكل المستمعين. المستمع بعد التثبيت لا يتحدث أبدًا عن طلب أُلغي.', 'Ein Ereignis ist ein normaler Methodenaufruf an alle Zuhörer. Wer auf den Commit wartet, redet nie über eine zurückgenommene Bestellung.'),
    say('outbox', 'Outbox', 'Write the letter into a table in the same transaction as the order. Deliver it later, at least once, and let the receiver sort out double ones.',
        'Letter को order वाली transaction में ही table में लिखिए। बाद में कम से कम एक बार पहुँचाइए, और receiver दोहराव हटाए।', 'Order ನ transaction ನಲ್ಲೇ letter ಅನ್ನು table ಗೆ ಬರೆಯಿರಿ. ನಂತರ ಕನಿಷ್ಠ ಒಮ್ಮೆ ತಲುಪಿಸಿ.', 'Order ର ସେହି transaction ରେ letter କୁ table ରେ ଲେଖନ୍ତୁ। ପରେ ଅତି କମରେ ଥରେ ପହଞ୍ଚାନ୍ତୁ।',
        'اكتب الرسالة في جدول ضمن معاملة الطلب نفسها، ثم سلّمها مرة على الأقل، ودع المستقبل يستبعد المكرر.', 'Schreibe den Brief in derselben Transaktion in eine Tabelle. Liefere ihn später mindestens einmal, der Empfänger sortiert doppelte aus.'),
    say('queue', 'Queue', 'With skip locked each worker takes a row that nobody holds. Failed jobs get a growing pause and are given up after some attempts.',
        'skip locked से हर worker वह row लेता है जो किसी के पास नहीं। असफल job को बढ़ता विराम मिलता है और अंत में छोड़ दी जाती है।', 'skip locked ಇದ್ದರೆ ಪ್ರತಿ worker ಯಾರೂ ಹಿಡಿಯದ row ತೆಗೆದುಕೊಳ್ಳುತ್ತಾನೆ.', 'skip locked ରେ ପ୍ରତି worker କେହି ଧରି ନଥିବା row ନିଏ।',
        'مع skip locked يأخذ كل عامل صفًا لا يمسكه أحد. المهام الفاشلة تنتظر مدة متزايدة ثم تُترك.', 'Mit skip locked nimmt jeder Arbeiter eine freie Zeile. Gescheiterte Aufgaben warten immer länger und werden irgendwann aufgegeben.'),
    say('kafka', 'Kafka', 'Kafka is a logbook. The key chooses the partition, the order holds within a partition, and each group has its own bookmark.',
        'Kafka एक logbook है। Key partition चुनती है, क्रम partition के अंदर रहता है, और हर group का अपना bookmark है।', 'Kafka ಒಂದು logbook. Key partition ಆರಿಸುತ್ತದೆ, ಪ್ರತಿ group ಗೆ ತನ್ನದೇ bookmark.', 'Kafka ଗୋଟିଏ logbook। Key partition ବାଛେ, ପ୍ରତି group ର ନିଜ bookmark ଅଛି।',
        'كافكا دفتر سجل. المفتاح يختار القسم، والترتيب ثابت داخل القسم، ولكل مجموعة علامتها.', 'Kafka ist ein Logbuch. Der Schlüssel wählt die Partition, darin gilt die Reihenfolge, und jede Gruppe hat ihr Lesezeichen.'),
    say('lab', 'Lab', 'Make a letter safe step by step, pull the plug at the worst moments, and then try the four assignments.',
        'Letter को कदम दर कदम सुरक्षित बनाइए, बुरे से बुरे समय plug खींचिए, फिर चार assignments कीजिए।', 'Letter ಅನ್ನು ಹಂತ ಹಂತವಾಗಿ ಸುರಕ್ಷಿತಗೊಳಿಸಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'Letter କୁ ପାହାଚ ପାହାଚ କରି ସୁରକ୍ଷିତ କରନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'اجعل الرسالة آمنة خطوة بخطوة، وافصل القابس في أسوأ اللحظات، ثم جرّب التمارين الأربعة.', 'Mach einen Brief Schritt für Schritt sicher, zieh im schlimmsten Moment den Stecker und löse die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'A controller calls a method with @Async in another class. When does the guest get his answer?', ['At once, while another thread does the work', 'When the work is done', 'When the queue is empty', 'After 30 seconds at the latest'], 0, 'Which thread wrote the mail to Ravi?', 'The proxy hands the call to an executor and returns. The queue may still be full of work at that time. The 30 seconds belong to stopping the program.'),
    quiz('e', 'What does fixedDelay = 5000 mean?', ['5 seconds from the end of one run to the beginning of the next', '5 seconds from beginning to beginning', 'The job may take at most 5 seconds', 'The first run is after 5 seconds only'], 0, 'From where is it counted?', 'From beginning to beginning is fixedRate. There is no upper limit for a run, and the first run is set with initialDelay.'),
    quiz('e', 'In which thread does a plain @EventListener run?', ['In the thread that publishes the event', 'In a thread of the task executor', 'In the scheduler thread', 'In a new virtual thread'], 0, 'Look at the names in brackets.', 'publishEvent is an ordinary call. Another thread takes part only when the listener has @Async.'),
    quiz('e', 'Why are order and letter written in one transaction?', ['So that both exist or none', 'So that it is faster', 'So that the letter is delivered at once', 'So that no index is needed'], 0, 'Think of Ravi and his card.', 'Speed is not the point, and the letter even goes out a little later. The transaction guarantees that no order is without a letter and no letter without an order.'),
    quiz('m', 'core-size is 8, max-size is 50, and the queue has no limit. 100 tasks of a second arrive together. How many threads work?', ['8', '50', '100', '58'], 0, 'When does the pool hire more threads?', 'Only when the queue is full, and one without a limit is never full. The 50 looks good in the settings and has no effect.'),
    quiz('m', 'A service with WebFlux calls a slow JDBC query directly in a method. What happens under load?', ['The few threads stand still, and all guests wait', 'Only the guest with this query waits', 'Spring moves the query to another thread', 'The program does not compile'], 0, 'Remember the burnt soup.', 'There is one thread for each core, and each of them serves many guests. Neither the compiler nor Spring protects you from the waiting.'),
    quiz('m', 'A job with @Scheduled writes invoices. The service gets a second copy. What happens?', ['Each invoice is written twice', 'The copies take turns', 'The second copy fails at the start', 'Spring chooses one of them'], 0, 'Does one copy know the other?', 'The annotation only knows its own process. You need a referee that both can see, for example a row with a primary key.'),
    quiz('m', 'A @TransactionalEventListener is never called in one of your tests. The event is published. What is the most likely reason?', ['It was published without a transaction', 'The listener is too slow', 'The event is a record', 'Tests do not support events'], 0, 'What does the listener wait for?', 'Without a transaction there is no commit, and Spring drops the event silently. The same happens in a test that is rolled back at its end.'),
    quiz('m', 'Four workers use for update without skip locked on the oldest open row. What is the result?', ['Right, but no faster than one worker', 'Four times as fast', 'Each job is done four times', 'A deadlock'], 0, '4.2 seconds and 4.2 seconds.', 'All four want the same row and wait for each other. The lock prevents double work. For a deadlock two would have to hold what the other one wants.'),
    quiz('h', 'The relay delivers a letter and crashes before it ticks it off. The receiver keeps no list. What happens after the restart?', ['The letter is delivered again and the work is done twice', 'The letter is lost', 'The transaction takes the delivery back', 'The relay notices that it was delivered'], 0, 'What does the table know?', 'In the table the letter is open. The rollback covers only the own database and not the kitchen. A letter would be lost if it had been ticked off first.'),
    quiz('h', 'You switch on virtual threads in a service with @Async mails. After the next release some mails are missing. Why?', ['The new executor does not wait for running tasks at shutdown', 'Virtual threads cannot send mails', 'The pool became too small', 'Mails are sent in parallel and overwrite each other'], 0, 'Compare the first two of the four runs.', 'With platform threads the lifecycle waits up to 30 seconds. With virtual threads there is no pool, and nothing waits unless await-termination is set.'),
    quiz('h', 'A topic has 6 partitions. A group has 8 readers and falls behind. What helps?', ['More partitions, together with more readers', '4 more readers', 'A second group', 'A longer key'], 0, 'How many readers may one partition have in a group?', 'One. So 2 of the 8 readers already stand idle, and more of them would too. A second group would read everything once more. Remember that keys move when the number of partitions changes.'),
])

CALC = [
    calc('e', '40 tasks of 2 seconds each arrive together at a pool with 8 threads. After how many seconds is the last one done?', '10', 'How many rounds?', ['<span class="eq">40 / 8 = 5 rounds</span>', '<span class="eq">5 × 2 = 10 s</span>']),
    calc('e', '900 guests come at once. Each needs 2 seconds of waiting, and there are 200 platform threads. After how many seconds is the last one served, by calculation?', '10', 'Round up to whole rounds.', ['<span class="eq">900 / 200 = 4.5, so 5 rounds</span>', '<span class="eq">5 × 2 = 10 s</span>']),
    calc('m', '5 letters a second arrive. 8 threads write, and each letter takes 4 seconds. How many letters are in the queue after 10 minutes?', '1800', 'What comes in, and what goes out, in a second?', ['Out: <span class="eq">8 / 4 = 2 a second</span>', 'Growth: <span class="eq">5 − 2 = 3 a second</span>', '<span class="eq">3 × 600 = 1,800</span>']),
    calc('m', 'A job is tried again with pauses of 5, 10, 20, 40 ... seconds. There are 7 attempts at most. How many seconds of pause are there in all?', '315', 'Seven attempts have six pauses between them.', ['<span class="eq">5 + 10 + 20 + 40 + 80 + 160</span>', '<span class="eq">= 5 × (2<sup>6</sup> − 1) = 5 × 63 = 315 s</span>']),
    calc('m', 'A relay looks into the tray every 400 ms. How many ms does a letter wait on average until it is found?', '200', 'It can come at any moment between two looks.', ['Between 0 and 400 ms, all equally likely.', '<span class="eq">400 / 2 = 200 ms</span>']),
    calc('h', 'Jobs take 250 ms each, and a worker does one after the other. 90 jobs a second come in at the busiest time. How many workers with skip locked do you need at least so that the queue does not grow?', '23', 'How many jobs does one worker do in a second?', ['One worker: <span class="eq">1000 / 250 = 4 a second</span>', '<span class="eq">90 / 4 = 22.5</span>', 'So 23 workers. Take some more, since at 23 a queue that has built up shrinks very slowly.']),
]

T = {
    'slug': 'java-spring-async', 'title': 'Work that can wait: background tasks, jobs, events and queues', 'short': 'Async, jobs and events', 'emoji': '✉️', 'module': MODULE, 'minutes': 120, 'added': '2026-12-25', 'spring': True,
    'lead': 'The guest should not have to wait for a letter he did not ask for. Handing work to somebody else takes one annotation. Being sure that it is done is another matter. This chapter goes step by step from a promise in memory to a letter that arrives even when the plug is pulled, and it pulls the plug quite often.',
    'desc': 'Background work in Spring Boot 4.2: @Async and its executor, virtual threads and WebFlux measured under the same load, @Scheduled with several copies, events before and after the commit, the transactional outbox with an idempotent receiver, a job queue on PostgreSQL with FOR UPDATE SKIP LOCKED, retries and dead jobs, and a short look at Kafka. Every output comes from a real run.',
    'summary': '@Async, virtual threads and WebFlux, scheduled jobs, events and transactions, the outbox, a job queue on PostgreSQL and a short look at Kafka, with a lab, assignments and solutions.',
    'keywords': ['@Async', '@Scheduled', 'virtual threads', 'WebFlux', '@TransactionalEventListener', 'transactional outbox', 'SKIP LOCKED', 'job queue', 'Kafka', 'idempotent consumer', 'background jobs', 'dead letter queue'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
