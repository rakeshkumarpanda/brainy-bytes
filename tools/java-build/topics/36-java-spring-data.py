# Chapter 36: data. JdbcClient on real PostgreSQL, entities and repositories, the persistence context, N+1 and fetch
# plans, transactions and their traps, two writers at once, the connection pool, and a lab with solutions.
# Tried on Spring Boot 4.2.1 (Hibernate 7.4.18, Spring Data JPA 4.2.1, HikariCP 7.1.0, PostgreSQL 16) in December 2026.
# Every program runs at build time on a fresh database. Set SPRING_PG_PORT, see SPRING.md.
from kit import part, j, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

PK = 'com.example.shop'
SRC = 'src/main/java/com/example/shop/'
RES = 'src/main/resources/'
YML = RES + 'application.yaml'
SCHEMA = RES + 'schema.sql'
PGDEP = 'org.postgresql:postgresql::runtime'
POMJ = pom('shop', ['spring-boot-starter-jdbc', PGDEP])
POMP = pom('shop', ['spring-boot-starter-data-jpa', PGDEP])
POMW = pom('shop', ['spring-boot-starter-webmvc', 'spring-boot-starter-data-jpa', PGDEP])
MAIN = app_main(PK, 'ShopApplication')
CONN = '''spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/shop
    username: app
    password: ${DB_PASSWORD:secret}
  sql:
    init:
      mode: always
'''
JPAY = CONN + '''  jpa:
    open-in-view: false
    hibernate:
      ddl-auto: validate
logging:
  level:
    org.hibernate.SQL: debug
'''
JPAQ = JPAY.split('logging:')[0]
JAVA = lambda *names: [SRC + n + '.java' for n in names]
OUT = r'^(\d+\.|   |DEBUG)'

DISH_SQL = '''drop table if exists dish cascade;

create table dish (
    id    bigint generated always as identity primary key,
    name  text    not null unique,
    price integer not null check (price >= 0),
    veg   boolean not null
);

insert into dish (name, price, veg) values
    ('Masala dosa', 120, true),
    ('Idli', 60, true),
    ('Chicken biryani', 260, false),
    ('Paneer tikka', 210, true);
'''
DISHREC = '''package com.example.shop;

public record Dish(long id, String name, int price, boolean veg) {}
'''
DISHES = '''package com.example.shop;

import java.util.List;
import java.util.Optional;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.jdbc.support.GeneratedKeyHolder;
import org.springframework.stereotype.Repository;

@Repository
public class Dishes {

    private final JdbcClient db;

    public Dishes(JdbcClient db) {
        this.db = db;
    }

    public List<Dish> cheaperThan(int limit) {
        return db.sql("select id, name, price, veg from dish where price < :limit order by price")
                .param("limit", limit)
                .query(Dish.class)
                .list();
    }

    public Optional<Dish> named(String name) {
        return db.sql("select id, name, price, veg from dish where name = :name")
                .param("name", name)
                .query(Dish.class)
                .optional();
    }

    public long add(String name, int price, boolean veg) {
        var key = new GeneratedKeyHolder();
        db.sql("insert into dish (name, price, veg) values (:name, :price, :veg)")
                .param("name", name).param("price", price).param("veg", veg)
                .update(key, "id");
        return key.getKeyAs(Long.class);
    }

    public int raisePrices(int rupees) {
        return db.sql("update dish set price = price + :rupees").param("rupees", rupees).update();
    }
}
'''
DEMO1 = '''package com.example.shop;

import org.springframework.boot.CommandLineRunner;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final Dishes dishes;

    public Demo(Dishes dishes) {
        this.dishes = dishes;
    }

    @Override
    public void run(String... args) {
        System.out.println("1. " + dishes.cheaperThan(200));
        System.out.println("2. " + dishes.named("Idli"));
        System.out.println("3. " + dishes.named("Pizza"));
        System.out.println("4. new id " + dishes.add("Vada", 40, true));
        System.out.println("5. rows changed: " + dishes.raisePrices(10));
        try {
            dishes.add("Idli", 65, true);
        } catch (DuplicateKeyException e) {
            System.out.println("6. " + e.getClass().getSimpleName() + ", caused by " + e.getCause().getMessage().lines().findFirst().orElse(""));
        }
        System.out.println("7. " + dishes.named("x' or '1'='1"));
    }
}
'''
B_JDBC = {'pom.xml': POMJ, YML: CONN, SCHEMA: DISH_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Dish.java': DISHREC, SRC + 'Dishes.java': DISHES, SRC + 'Demo.java': DEMO1}
UNSAFE = '''package com.example.shop;

import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final JdbcClient db;

    public Demo(JdbcClient db) {
        this.db = db;
    }

    @Override
    public void run(String... args) {
        String typed = "x' or '1'='1";
        String glued = "select name from dish where name = '" + typed + "'";
        System.out.println("1. the text that reaches the database: " + glued);
        System.out.println("2. glued: " + db.sql(glued).query(String.class).list());
        System.out.println("3. as a parameter: " + db.sql("select name from dish where name = :name").param("name", typed).query(String.class).list());
    }
}
'''
B_UNSAFE = {'pom.xml': POMJ, YML: CONN, SCHEMA: DISH_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Demo.java': UNSAFE}

# ---- JPA: one entity
DISHENT = '''package com.example.shop;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;

@Entity
public class Dish {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    private String name;
    private int price;
    private boolean veg;

    protected Dish() {}

    public Dish(String name, int price, boolean veg) {
        this.name = name;
        this.price = price;
        this.veg = veg;
    }

    public Long id() { return id; }
    public String name() { return name; }
    public int price() { return price; }

    public void changePrice(int price) {
        if (price < 0) throw new IllegalArgumentException("a price below zero");
        this.price = price;
    }

    @Override
    public String toString() { return name + " " + price; }
}
'''
DISHREPO = '''package com.example.shop;

import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface DishRepository extends JpaRepository<Dish, Long> {

    List<Dish> findByVegTrueAndPriceLessThanOrderByPrice(int limit);

    Optional<Dish> findByName(String name);

    @Query("select avg(d.price) from Dish d where d.veg = :veg")
    double averagePrice(boolean veg);
}
'''
DEMO2 = '''package com.example.shop;

import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final DishRepository dishes;

    public Demo(DishRepository dishes) {
        this.dishes = dishes;
    }

    @Override
    public void run(String... args) {
        System.out.println("1. cheap and vegetarian");
        System.out.println("   " + dishes.findByVegTrueAndPriceLessThanOrderByPrice(200));
        System.out.println("2. average price of the vegetarian dishes");
        System.out.println("   " + dishes.averagePrice(true));
        System.out.println("3. a new dish");
        Dish vada = new Dish("Vada", 40, true);
        System.out.println("   id before save: " + vada.id());
        dishes.save(vada);
        System.out.println("   id after save: " + vada.id());
        System.out.println("4. delete it again");
        dishes.deleteById(vada.id());
        System.out.println("   dishes left: " + dishes.count());
    }
}
'''
B_JPA = {'pom.xml': POMP, YML: JPAY, SCHEMA: DISH_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Dish.java': DISHENT, SRC + 'DishRepository.java': DISHREPO, SRC + 'Demo.java': DEMO2}

# ---- persistence context
PRICES = '''package com.example.shop;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Prices {

    private final DishRepository dishes;

    public Prices(DishRepository dishes) {
        this.dishes = dishes;
    }

    public void changeWithout(String name, int price) {
        Dish dish = dishes.findByName(name).orElseThrow();
        dish.changePrice(price);
    }

    @Transactional
    public void changeInside(String name, int price) {
        Dish dish = dishes.findByName(name).orElseThrow();
        dish.changePrice(price);
        System.out.println("   the method ends here");
    }

    @Transactional
    public void askTwice(long id) {
        Dish first = dishes.findById(id).orElseThrow();
        Dish second = dishes.findById(id).orElseThrow();
        System.out.println("   the same object? " + (first == second));
    }
}
'''
DEMO3 = '''package com.example.shop;

import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final Prices prices;
    private final JdbcClient db;

    public Demo(Prices prices, JdbcClient db) {
        this.prices = prices;
        this.db = db;
    }

    @Override
    public void run(String... args) {
        System.out.println("1. change the price without a transaction");
        prices.changeWithout("Idli", 75);
        System.out.println("   in the table: " + idli());
        System.out.println("2. the same change inside a transaction");
        prices.changeInside("Idli", 75);
        System.out.println("   in the table: " + idli());
        System.out.println("3. ask twice in one transaction");
        prices.askTwice(1);
    }

    private int idli() {
        return db.sql("select price from dish where name = 'Idli'").query(Integer.class).single();
    }
}
'''
B_CTX = {**B_JPA, SRC + 'Prices.java': PRICES, SRC + 'Demo.java': DEMO3}

# ---- orders and lines: N+1
ORD_SQL = '''drop table if exists orders, line;

create table orders (
    id    bigint generated always as identity primary key,
    guest text not null
);

create table line (
    id       bigint generated always as identity primary key,
    order_id bigint  not null references orders (id),
    dish     text    not null,
    quantity integer not null
);
create index line_order on line (order_id);

insert into orders (guest) select 'Guest ' || n from generate_series(1, 200) n;
insert into line (order_id, dish, quantity)
    select o.id, d.name, 1 + (o.id % 3) from orders o cross join (values ('Idli'), ('Vada'), ('Tea')) d (name);
'''
ORDENT = '''package com.example.shop;

import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.OneToMany;
import jakarta.persistence.Table;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "orders")
public class Order {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    private String guest;

    @OneToMany(mappedBy = "order")
    private List<Line> lines = new ArrayList<>();

    protected Order() {}

    public Long id() { return id; }
    public String guest() { return guest; }
    public List<Line> lines() { return lines; }

    public int items() {
        return lines.stream().mapToInt(Line::quantity).sum();
    }
}
'''
LINEENT = '''package com.example.shop;

import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.ManyToOne;

@Entity
public class Line {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    private Order order;

    private String dish;
    private int quantity;

    protected Line() {}

    public int quantity() { return quantity; }
}
'''
ORDREPO = '''package com.example.shop;

import java.util.List;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface OrderRepository extends JpaRepository<Order, Long> {

    record Row(String guest, long items) {}

    @EntityGraph(attributePaths = "lines")
    @Query("select o from Order o")
    List<Order> findAllWithLines();

    @Query("select o.guest, sum(l.quantity) from Order o join o.lines l group by o.id, o.guest")
    List<Row> summary();
}
'''
REPORT = '''package com.example.shop;

import java.util.function.IntSupplier;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Report {

    private final OrderRepository orders;

    public Report(OrderRepository orders) {
        this.orders = orders;
    }

    @Transactional(readOnly = true)
    public int lazy() {
        return orders.findAll().stream().mapToInt(Order::items).sum();
    }

    @Transactional(readOnly = true)
    public int together() {
        return orders.findAllWithLines().stream().mapToInt(Order::items).sum();
    }

    @Transactional(readOnly = true)
    public int summary() {
        return (int) orders.summary().stream().mapToLong(OrderRepository.Row::items).sum();
    }
}
'''
DEMO4 = '''package com.example.shop;

import jakarta.persistence.EntityManagerFactory;
import java.util.function.IntSupplier;
import org.hibernate.SessionFactory;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final Report report;
    private final SessionFactory sessions;

    public Demo(Report report, EntityManagerFactory factory) {
        this.report = report;
        this.sessions = factory.unwrap(SessionFactory.class);
    }

    @Override
    public void run(String... args) {
        for (int i = 0; i < 20; i++) {
            report.lazy();
            report.together();
            report.summary();
        }
        measure("lazy lines", report::lazy);
        measure("entity graph", report::together);
        measure("summary query", report::summary);
    }

    private void measure(String name, IntSupplier work) {
        var stats = sessions.getStatistics();
        stats.clear();
        long begin = System.nanoTime();
        int items = work.getAsInt();
        double ms = (System.nanoTime() - begin) / 1e6;
        System.out.printf("%-14s %d items, %3d statements, %3d objects, %5.1f ms%n",
                name, items, stats.getPrepareStatementCount(), stats.getEntityLoadCount(), ms);
    }
}
'''
STATY = JPAQ + '''    properties:
      hibernate.generate_statistics: true
logging:
  level:
    org.hibernate.engine.internal.StatisticalLoggingSessionEventListener: off
    org.hibernate.session.metrics: off
'''
BATCHY = STATY.replace('hibernate.generate_statistics: true\n', 'hibernate.generate_statistics: true\n      hibernate.default_batch_fetch_size: 50\n')
B_N1 = {'pom.xml': POMP, YML: STATY, SCHEMA: ORD_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Order.java': ORDENT, SRC + 'Line.java': LINEENT, SRC + 'OrderRepository.java': ORDREPO, SRC + 'Report.java': REPORT.replace('import java.util.function.IntSupplier;\n', ''), SRC + 'Demo.java': DEMO4}
CTRL = '''package com.example.shop;

import java.util.List;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class OrderController {

    record Answer(long id, String guest, int items) {}

    private final OrderRepository orders;

    public OrderController(OrderRepository orders) {
        this.orders = orders;
    }

    @GetMapping("/orders/{id}")
    public Answer one(@PathVariable long id) {
        Order order = orders.findById(id).orElseThrow();
        return new Answer(order.id(), order.guest(), order.items());
    }
}
'''
B_LAZY = {'pom.xml': POMW, YML: JPAY, SCHEMA: ORD_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Order.java': ORDENT, SRC + 'Line.java': LINEENT, SRC + 'OrderRepository.java': ORDREPO, SRC + 'OrderController.java': CTRL}

# ---- transactions
TX_SQL = '''drop table if exists stock, sale, note;

create table stock (item text primary key, left_over integer not null check (left_over >= 0));
create table sale (id bigint generated always as identity primary key, item text not null, quantity integer not null);
create table note (id bigint generated always as identity primary key, message text not null);

insert into stock values ('laddu', 10);
'''
SALES = '''package com.example.shop;

import java.io.IOException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Sales {

    private final JdbcClient db;

    public Sales(JdbcClient db) {
        this.db = db;
    }

    private void write(int quantity) {
        db.sql("insert into sale (item, quantity) values ('laddu', ?)").param(quantity).update();
        db.sql("update stock set left_over = left_over - ? where item = 'laddu'").param(quantity).update();
    }

    public void noTransaction(int quantity) {
        write(quantity);
    }

    @Transactional
    public void together(int quantity) {
        write(quantity);
    }

    @Transactional
    public void withReceipt(int quantity) throws IOException {
        write(quantity);
        throw new IOException("the printer has no paper");
    }

    @Transactional(rollbackFor = Exception.class)
    public void withReceiptOrNothing(int quantity) throws IOException {
        write(quantity);
        throw new IOException("the printer has no paper");
    }

    public void throughThis(int quantity) {
        this.together(quantity);
    }
}
'''
DEMO5 = '''package com.example.shop;

import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    interface Work {
        void run() throws Exception;
    }

    private final Sales sales;
    private final JdbcClient db;

    public Demo(Sales sales, JdbcClient db) {
        this.sales = sales;
        this.db = db;
    }

    @Override
    public void run(String... args) {
        attempt("1. sell 20 without a transaction", () -> sales.noTransaction(20));
        attempt("2. sell 20 in a transaction", () -> sales.together(20));
        attempt("3. sell 2, then an IOException", () -> sales.withReceipt(2));
        attempt("4. the same with rollbackFor", () -> sales.withReceiptOrNothing(2));
        attempt("5. sell 20 through this.together", () -> sales.throughThis(20));
    }

    private void attempt(String name, Work work) {
        db.sql("truncate sale").update();
        db.sql("update stock set left_over = 10").update();
        String result = "no exception";
        try {
            work.run();
        } catch (Exception e) {
            result = e.getClass().getSimpleName();
        }
        int sales = db.sql("select count(*) from sale").query(Integer.class).single();
        int left = db.sql("select left_over from stock").query(Integer.class).single();
        System.out.println(name + ": " + result);
        System.out.println("   sales written: " + sales + ", laddus left: " + left);
    }
}
'''
B_TX = {'pom.xml': POMJ, YML: CONN, SCHEMA: TX_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Sales.java': SALES, SRC + 'Demo.java': DEMO5}
JOURNAL = '''package com.example.shop;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Journal {

    private final JdbcClient db;

    public Journal(JdbcClient db) {
        this.db = db;
    }

    @Transactional
    public void joined(String message) {
        write(message);
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void separate(String message) {
        write(message);
    }

    private void write(String message) {
        db.sql("insert into note (message) values (?)").param(message).update();
        if (message.isBlank()) throw new IllegalArgumentException("an empty note");
    }
}
'''
CHECKOUT = '''package com.example.shop;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Checkout {

    private final JdbcClient db;
    private final Journal journal;

    public Checkout(JdbcClient db, Journal journal) {
        this.db = db;
        this.journal = journal;
    }

    @Transactional
    public void sell(boolean separate, String message) {
        db.sql("insert into sale (item, quantity) values ('laddu', 1)").update();
        try {
            if (separate) journal.separate(message); else journal.joined(message);
        } catch (IllegalArgumentException e) {
            System.out.println("   caught: " + e.getMessage() + ", the sale goes on");
        }
    }
}
'''
DEMO6 = DEMO5.replace('Sales sales', 'Checkout checkout').replace('this.sales = sales', 'this.checkout = checkout').replace('''        attempt("1. sell 20 without a transaction", () -> sales.noTransaction(20));
        attempt("2. sell 20 in a transaction", () -> sales.together(20));
        attempt("3. sell 2, then an IOException", () -> sales.withReceipt(2));
        attempt("4. the same with rollbackFor", () -> sales.withReceiptOrNothing(2));
        attempt("5. sell 20 through this.together", () -> sales.throughThis(20));
''', '''        attempt("1. the journal joins, and fails", () -> checkout.sell(false, ""));
        attempt("2. the journal has its own transaction, and fails", () -> checkout.sell(true, ""));
''').replace('''        db.sql("update stock set left_over = 10").update();
''', '').replace('''        int left = db.sql("select left_over from stock").query(Integer.class).single();
''', '').replace(''' + ", laddus left: " + left''', '')
B_PROP = {'pom.xml': POMJ, YML: CONN, SCHEMA: TX_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Journal.java': JOURNAL, SRC + 'Checkout.java': CHECKOUT, SRC + 'Demo.java': DEMO6}

# ---- two writers
SEAT_SQL = '''drop table if exists tour;

create table tour (
    id      bigint primary key,
    seats   integer not null check (seats >= 0),
    version integer not null default 0
);
insert into tour (id, seats) values (1, 10), (2, 10), (3, 10);
'''
TOUR = '''package com.example.shop;

import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Version;

@Entity
public class Tour {

    @Id
    private Long id;
    private int seats;

    @Version
    private int version;

    protected Tour() {}

    public int seats() { return seats; }

    public void take(int count) {
        if (count > seats) throw new IllegalStateException("only " + seats + " seats left");
        seats -= count;
    }
}
'''
TOURREPO = '''package com.example.shop;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;

public interface TourRepository extends JpaRepository<Tour, Long> {

    @Modifying
    @Query("update Tour t set t.seats = t.seats - :count where t.id = :id and t.seats >= :count")
    int take(long id, int count);
}
'''
BOOKING = '''package com.example.shop;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Booking {

    private final TourRepository tours;

    public Booking(TourRepository tours) {
        this.tours = tours;
    }

    @Transactional
    public void readThenWrite(long id, int count) {
        Tour tour = tours.findById(id).orElseThrow();
        pause();
        tour.take(count);
    }

    @Transactional
    public void inOneStep(long id, int count) {
        if (tours.take(id, count) == 0) throw new IllegalStateException("not enough seats");
    }

    static void pause() {
        try {
            Thread.sleep(200);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
'''
DEMO7 = '''package com.example.shop;

import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.stream.Stream;
import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final Booking booking;
    private final JdbcClient db;

    public Demo(Booking booking, JdbcClient db) {
        this.booking = booking;
        this.db = db;
    }

    @Override
    public void run(String... args) throws Exception {
        bothAtOnce("1. read, then write", 1, () -> booking.readThenWrite(1, 3));
        bothAtOnce("2. in one step", 2, () -> booking.inOneStep(2, 3));
    }

    private void bothAtOnce(String name, long id, Runnable work) throws Exception {
        Callable<String> guest = () -> {
            try {
                work.run();
                return "booked";
            } catch (RuntimeException e) {
                return e.getClass().getSimpleName();
            }
        };
        try (var pool = Executors.newFixedThreadPool(2)) {
            List<String> results = Stream.of(pool.submit(guest), pool.submit(guest)).map(f -> {
                try {
                    return f.get();
                } catch (Exception e) {
                    return e.toString();
                }
            }).sorted().toList();
            int seats = db.sql("select seats from tour where id = ?").param(id).query(Integer.class).single();
            System.out.println(name + ": " + results + ", seats left " + seats);
        }
    }
}
'''
B_RACE = {'pom.xml': POMP, YML: JPAQ, SCHEMA: SEAT_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Tour.java': TOUR, SRC + 'TourRepository.java': TOURREPO, SRC + 'Booking.java': BOOKING, SRC + 'Demo.java': DEMO7}
B_RACE0 = {**B_RACE, SRC + 'Tour.java': TOUR.replace('    @Version\n    private int version;\n\n', '').replace('import jakarta.persistence.Version;\n', '')}

# ---- the pool
SLOW = '''package com.example.shop;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class Payment {

    private final JdbcClient db;

    public Payment(JdbcClient db) {
        this.db = db;
    }

    @Transactional
    public void payInside(int guest) {
        db.sql("insert into sale (item, quantity) values ('laddu', ?)").param(guest).update();
        callTheBank();
    }

    public void payOutside(int guest) {
        callTheBank();
        db.sql("insert into sale (item, quantity) values ('laddu', ?)").param(guest).update();
    }

    private void callTheBank() {
        try {
            Thread.sleep(1500);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
'''
DEMO8 = '''package com.example.shop;

import java.util.concurrent.ConcurrentSkipListSet;
import java.util.concurrent.Executors;
import java.util.function.IntConsumer;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final Payment payment;

    public Demo(Payment payment) {
        this.payment = payment;
    }

    @Override
    public void run(String... args) {
        fiveGuests("1. bank call inside the transaction", payment::payInside);
        fiveGuests("2. bank call before the transaction", payment::payOutside);
    }

    private void fiveGuests(String name, IntConsumer pay) {
        var failures = new ConcurrentSkipListSet<String>();
        var paid = new java.util.concurrent.atomic.AtomicInteger();
        long begin = System.nanoTime();
        try (var pool = Executors.newFixedThreadPool(5)) {
            for (int i = 1; i <= 5; i++) {
                int guest = i;
                pool.submit(() -> {
                    try {
                        pay.accept(guest);
                        paid.incrementAndGet();
                    } catch (RuntimeException e) {
                        failures.add(e.getCause().getMessage().replaceAll("waiting=\\\\d+", "waiting=..."));
                    }
                });
            }
        }
        System.out.printf("%s: %d paid after %.1f s%n", name, paid.get(), (System.nanoTime() - begin) / 1e9);
        failures.forEach(f -> System.out.println("   " + f));
    }
}
'''
POOLY = CONN.replace('''  sql:''', '''    hikari:
      maximum-pool-size: 2
      connection-timeout: 1000
  sql:''')
B_POOL = {'pom.xml': POMJ, YML: POOLY, SCHEMA: TX_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Payment.java': SLOW, SRC + 'Demo.java': DEMO8}

RUN = lambda keep=OUT, **kw: start(wait_exit=True, keep=keep, **kw)

# ---- solutions
PAGEREPO = '''package com.example.shop;

import java.util.List;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

public interface OrderRepository extends JpaRepository<Order, Long> {

    @EntityGraph(attributePaths = "lines")
    @Query("select o from Order o order by o.id")
    List<Order> pageWithLines(Pageable page);

    @Query("select o.id from Order o order by o.id")
    List<Long> pageOfIds(Pageable page);

    @EntityGraph(attributePaths = "lines")
    @Query("select o from Order o where o.id in :ids order by o.id")
    List<Order> withLines(List<Long> ids);
}
'''
PAGEDEMO = '''package com.example.shop;

import org.springframework.boot.CommandLineRunner;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Component;

@Component
public class Demo implements CommandLineRunner {

    private final OrderRepository orders;

    public Demo(OrderRepository orders) {
        this.orders = orders;
    }

    @Override
    public void run(String... args) {
        var page = PageRequest.of(2, 5);
        System.out.println("1. page and lines in one query");
        System.out.println("   " + orders.pageWithLines(page).stream().map(Order::guest).toList());
        System.out.println("2. first the ids, then the lines");
        var ids = orders.pageOfIds(page);
        System.out.println("   " + orders.withLines(ids).stream().map(o -> o.guest() + ": " + o.items()).toList());
    }
}
'''
B_PAGE = {'pom.xml': POMP, YML: JPAY, SCHEMA: ORD_SQL, SRC + 'ShopApplication.java': MAIN, SRC + 'Order.java': ORDENT, SRC + 'Line.java': LINEENT, SRC + 'OrderRepository.java': PAGEREPO, SRC + 'Demo.java': PAGEDEMO}
RETRY = '''package com.example.shop;

import org.springframework.dao.OptimisticLockingFailureException;
import org.springframework.resilience.annotation.Retryable;
import org.springframework.stereotype.Service;

@Service
public class PatientBooking {

    private final Booking booking;

    public PatientBooking(Booking booking) {
        this.booking = booking;
    }

    @Retryable(includes = OptimisticLockingFailureException.class, maxRetries = 3, delay = 50, jitter = 25)
    public void book(long id, int count) {
        System.out.println("   an attempt to book " + count);
        booking.readThenWrite(id, count);
    }
}
'''
MAINR = app_main(PK, 'ShopApplication', '\nimport org.springframework.resilience.annotation.EnableResilientMethods;', '\n@EnableResilientMethods')
B_RETRY = {**B_RACE, SRC + 'ShopApplication.java': MAINR, SRC + 'PatientBooking.java': RETRY,
           SRC + 'Demo.java': DEMO7.replace('Booking booking', 'PatientBooking booking').replace('''        bothAtOnce("1. read, then write", 1, () -> booking.readThenWrite(1, 3));
        bothAtOnce("2. in one step", 2, () -> booking.inOneStep(2, 3));''', '''        bothAtOnce("both guests want 3 seats", 1, () -> booking.book(1, 3));''')}

# ---------- everything the page runs ----------
CODES = {
    'jdbc': boot(B_JDBC, [mvn(), RUN(), shell('psql -c "table dish"')], 'Plain SQL with JdbcClient, on a real PostgreSQL', keep=['pom.xml', YML, SCHEMA] + JAVA('Dish', 'Dishes', 'Demo'), pg='shop',
                 notes={'pom.xml': [('spring-boot-starter-jdbc', 'Brings Spring JDBC and the connection pool HikariCP.'), ('postgresql', 'The driver, the part that speaks the language of PostgreSQL. It is needed only when the program runs.')],
                        YML: [('url: jdbc:postgresql', 'Which database, on which machine.'), ('${DB_PASSWORD:secret}', 'From the environment, with a value for your own computer after the colon.'), ('mode: always', 'Run schema.sql at each start. Good for learning only, the next chapter does it properly.')],
                        SCHEMA: [('generated always as identity', 'The database hands out the numbers.'), ('not null unique', 'The last word on equal names.'), ('check (price >= 0)', 'No price below zero, whoever writes.')],
                        SRC + 'Dishes.java': [('private final JdbcClient db', 'Boot makes this bean as soon as there is a data source.'), ('where price < :limit', 'A named place. The value travels separately.'), ('.query(Dish.class)', 'Each row becomes a Dish, by the names of the columns.'), ('.optional()', 'For at most one row.'), ('.update(key, "id")', 'Changes rows and brings back the new id.')],
                        SRC + 'Demo.java': [('catch (DuplicateKeyException e)', 'Spring turns the error code of the database into an exception with a name.')]}),
    'unsafe': boot(B_UNSAFE, [mvn(), RUN()], 'The same text, glued in and passed as a value', keep=JAVA('Demo'), pg='shop',
                   notes={SRC + 'Demo.java': [('String typed', 'What a stranger wrote into the search box.'), ('String glued', 'The mistake. The text becomes part of the command.'), ('.param("name", typed)', 'The repair. The command is fixed before the value arrives.')]}),
    'jpa': boot(B_JPA, [mvn(), RUN()], 'An entity and a repository without a body', keep=[YML] + JAVA('Dish', 'DishRepository', 'Demo'), pg='shop',
                notes={YML: [('open-in-view: false', 'Explained in the part on lists.'), ('ddl-auto: validate', 'Compare the classes with the tables at the start, and change nothing.'), ('org.hibernate.SQL: debug', 'Print every statement that is sent.')],
                       SRC + 'Dish.java': [('@Entity', 'This class belongs to a table of the same name.'), ('@Id', 'The primary key.'), ('protected Dish() {}', 'Hibernate needs a constructor without parameters to build the object.'), ('public void changePrice', 'A method with a meaning and a check, instead of a setter for everything.')],
                       SRC + 'DishRepository.java': [('extends JpaRepository<Dish, Long>', 'Type of the entity and type of its key. save, findById, count and more come from here.'), ('findByVegTrueAndPriceLessThanOrderByPrice', 'The name is the query.'), ('@Query', 'For everything that would make a silly name.')]}),
    'ctx': boot(B_CTX, [mvn(), RUN()], 'A change without a save, twice', keep=JAVA('Prices', 'Demo'), pg='shop',
                notes={SRC + 'Prices.java': [('public void changeWithout', 'No transaction around it.'), ('@Transactional', 'The proxy from chapter 2 opens a transaction before the method and commits after it.'), ('dish.changePrice(price)', 'Nothing here mentions the database.')]}),
    'n1': boot(B_N1, [mvn(), RUN(r'^(lazy|entity|summary)')], 'Three ways to add up 200 orders', keep=[SCHEMA] + JAVA('Order', 'Line', 'OrderRepository', 'Report', 'Demo'), pg='shop',
               notes={SCHEMA: [('create index line_order', 'PostgreSQL makes no index for a foreign key by itself.'), ('generate_series(1, 200)', '200 orders, and 3 lines for each.')],
                      SRC + 'Order.java': [('@Table(name = "orders")', 'order is a reserved word in SQL.'), ('@OneToMany(mappedBy = "order")', 'The other side holds the column. This side is a view of it, and it is lazy by default.')],
                      SRC + 'Line.java': [('@ManyToOne(fetch = FetchType.LAZY)', 'Without this word the order would be loaded with every line.')],
                      SRC + 'OrderRepository.java': [('@EntityGraph(attributePaths = "lines")', 'For this query, bring the lines along.'), ('sum(l.quantity)', 'Let the database add.'), ('List<Row> summary()', 'Rows for reading, no entities.')],
                      SRC + 'Report.java': [('@Transactional(readOnly = true)', 'We only read. Hibernate can skip the comparison at the end.')],
                      SRC + 'Demo.java': [('i < 20', 'A warm up, so that the measurement does not count the start of the JVM.')]}),
    'n1b': boot({**B_N1, YML: BATCHY}, [mvn(), RUN(r'^(lazy|entity|summary)')], 'The same program with one more setting: default_batch_fetch_size: 50', keep=[], pg='shop'),
    'lazy': boot(B_LAZY, [mvn(), start(keep='Started'), curl('-i localhost:8080/orders/7', keep=r'^(HTTP|\{)'), log(keep=r'^(DEBUG|org\.hibernate\.Lazy)'), stop(keep='^$'),
                          start('--spring.jpa.open-in-view=true', keep='Started'), curl('-i localhost:8080/orders/7', keep=r'^(HTTP|\{)'), log(keep=r'^DEBUG'), stop(keep='^$')],
                 'Lines that are asked for too late', keep=JAVA('OrderController'), pg='shop',
                 notes={SRC + 'OrderController.java': [('orders.findById(id)', 'The repository opens a transaction and closes it again right here.'), ('order.items()', 'This walks over the lines, and they were never loaded.')]}),
    'tx': boot(B_TX, [mvn(), RUN()], 'Five sales that go wrong', keep=[SCHEMA] + JAVA('Sales', 'Demo'), pg='shop',
               notes={SCHEMA: [('check (left_over >= 0)', 'The database refuses to sell what is not there.')],
                      SRC + 'Sales.java': [('private void write', 'Two statements that belong together.'), ('throw new IOException', 'A checked exception, after the work is done.'), ('rollbackFor = Exception.class', 'Every exception means rollback.'), ('this.together(quantity)', 'The self call from chapter 2.')],
                      SRC + 'Demo.java': [('truncate sale', 'Each attempt begins with an empty list of sales and 10 laddus.')]}),
    'prop': boot(B_PROP, [mvn(), RUN()], 'A failed note inside a good sale', keep=JAVA('Journal', 'Checkout'), pg='shop',
                 notes={SRC + 'Journal.java': [('public void joined', 'The default. If a transaction is open, take part in it.'), ('Propagation.REQUIRES_NEW', 'Put the open one aside and begin another, on a second connection.')],
                        SRC + 'Checkout.java': [('catch (IllegalArgumentException e)', 'The sale should go on without the note.')]}),
    'race0': boot(B_RACE0, [mvn(), RUN()], 'Two guests take three seats each, ten seats are free', keep=JAVA('Tour', 'TourRepository', 'Booking', 'Demo'), pg='shop',
                  notes={SRC + 'Tour.java': [('seats -= count', 'Java calculates with the number it read.')],
                         SRC + 'TourRepository.java': [('@Modifying', 'This query changes rows. The result is how many.'), ('t.seats - :count', 'The database calculates with the number it has now.')],
                         SRC + 'Booking.java': [('pause()', 'A fifth of a second, so that the two guests surely overlap.'), ('tours.take(id, count) == 0', 'No row fitted the condition, so there were not enough seats.')]}),
    'race': boot(B_RACE, [mvn(), RUN()], 'The same program with a @Version field in Tour', keep=JAVA('Tour'), pg='shop',
                 notes={SRC + 'Tour.java': [('@Version', 'Hibernate raises this number with every change and checks it with every write.')]}),
    'pool': boot(B_POOL, [mvn(), RUN()], 'Five guests, two connections and a slow bank', keep=[YML] + JAVA('Payment', 'Demo'), pg='shop',
                 notes={YML: [('maximum-pool-size: 2', 'Very small, so that five guests are enough to see it. The default is 10.'), ('connection-timeout: 1000', 'How long a thread waits for a connection, in milliseconds. The default is 30 seconds.')],
                        SRC + 'Payment.java': [('callTheBank();', 'Inside the transaction. The connection is ours and does nothing.'), ('Thread.sleep(1500)', 'Stands in for a slow answer from another company.')]}),
    'sol-all': boot({**B_TX, SRC + 'ShopApplication.java': app_main(PK, 'ShopApplication', '\nimport org.springframework.transaction.annotation.EnableTransactionManagement;\nimport org.springframework.transaction.annotation.RollbackOn;', '\n@EnableTransactionManagement(rollbackOn = RollbackOn.ALL_EXCEPTIONS)')},
                    [mvn(), RUN()], 'One setting for the whole application', keep=JAVA('ShopApplication'), pg='shop'),
    'sol-page': boot(B_PAGE, [mvn(), RUN()], 'The third page of five orders, with their lines', keep=JAVA('OrderRepository', 'Demo'), pg='shop'),
    'sol-retry': boot(B_RETRY, [mvn(), RUN(r'^(both|   )')], 'Try again when somebody was faster', keep=JAVA('ShopApplication', 'PatientBooking'), pg='shop',
                      notes={SRC + 'PatientBooking.java': [('@Retryable', 'Part of Spring Framework 7. Up to 3 more attempts, with a pause of 50 milliseconds that varies by 25.'), ('booking.readThenWrite', 'A call to another bean, so every attempt gets a new transaction.')]}),
}

DG = {
    'floors': {'t': 'From a method call to the table and back', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['you', 20, 30, 190, 60, 'your service', {'c': 1, 'sub': 'dishes.findById(2)'}],
              ['repo', 250, 30, 190, 60, 'Spring Data', {'c': 2, 'sub': 'writes the repository'}],
              ['hib', 480, 30, 190, 60, 'Hibernate', {'c': 3, 'sub': 'objects to SQL'}],
              ['jdbc', 480, 230, 190, 60, 'JDBC', {'c': 4, 'sub': 'the plug of Java'}],
              ['client', 250, 230, 190, 60, 'JdbcClient', {'c': 2, 'sub': 'you write the SQL'}],
              ['pool', 700, 130, 180, 60, 'HikariCP', {'c': 5, 'sub': 'open connections'}],
              ['pg', 700, 230, 180, 70, 'PostgreSQL', {'c': 0, 'sh': 'db', 'sub': 'the table dish'}]],
        'e': [['you', 'repo', {'id': 'a'}], ['repo', 'hib', {'id': 'b'}], ['hib', 'jdbc', {'id': 'c'}], ['you', 'client', {'id': 'd'}], ['client', 'jdbc', {'id': 'e'}], ['jdbc', 'pool', {'id': 'f', 'bi': 1}], ['jdbc', 'pg', {'id': 'g', 'bi': 1}]],
        'st': [[['you'], 'Your service wants the dish with id 2. There are two ways down to the table.'],
               [['client', 'd'], 'The short way. You write the SQL, and JdbcClient fills in the values and turns rows into records.'],
               [['jdbc', 'e'], 'JdbcClient stands on JDBC, the part of Java that every database driver plugs into.'],
               [['repo', 'a'], 'The long way. You call a method of an interface, and Spring Data has written the body at the start.'],
               [['hib', 'b'], 'Hibernate knows which class belongs to which table and writes the SQL for you.'],
               [['jdbc', 'c'], 'It ends at the same JDBC. Below this point the two ways are one.'],
               [['pool', 'f'], 'JDBC needs an open connection. The pool lends one and takes it back afterwards.'],
               [['pg', 'g'], 'The database answers with rows. Whichever way you took, the table is the same, so both may be used in one application.']]},
}

PARTS = [
    part('store', '🗄️', 'Where the data stays when the program stops', '''
<p>A small restaurant keeps its bookings on a slate behind the bar. It is quick, everybody can see it, and at night somebody wipes it clean. For the wish of a guest at table 4 this is perfect. For a wedding in three months it is a disaster. So there is also a thick book in the office. Writing in it takes longer, only one person at a time can hold the pen, and in return the entry is still there after a power cut, a change of staff and a new coat of paint.</p>
<p>The bookings of the last chapter were on the slate. They lived in a map in memory, and with Ctrl+C they were gone. A <b>database</b> is the book. It is a separate program that keeps data on disk, answers questions about it and lets many others write at the same time without mixing up their lines. We use <b>PostgreSQL</b>. The picture of the book is good except in one point. A book does not mind what you write. A database can refuse, and we will be glad about it several times in this chapter.</p>
<h3>Get PostgreSQL and make an empty database</h3>
<p>On Windows, use the installer from <a href="https://www.postgresql.org/download/">postgresql.org</a> and remember the password it asks for. On macOS, run <code>brew install postgresql@18</code> and then <code>brew services start postgresql@18</code>. On Ubuntu or Debian, run <code>sudo apt install postgresql</code>. Then open <code>psql</code>, the command line of PostgreSQL. On Windows it is in the start menu, on macOS type <code>psql postgres</code>, on Linux <code>sudo -u postgres psql</code>. Two lines are enough.</p>
[[setup]]
<p>The first makes a user for our application, the second a database that belongs to it. An application should never use the user <code>postgres</code>, who may do everything. If somebody finds a hole in your program, he gets the rights of the user it works with.</p>
<h3>The line to the database costs time, so keep it open</h3>
<p>Java talks to databases through <b>JDBC</b>, a part of the JDK. Each database maker supplies a <b>driver</b> for it, a jar that knows the language of this one product. Before the first question, a connection has to be made. A network line is opened, the name and the password are checked, and PostgreSQL starts a process of its own for you. This takes some milliseconds, often longer than the question itself. If each request did it anew, most of the work would be greeting.</p>
<p>So the connections are made once and lent out. This is a <b>connection pool</b>, and Boot brings one named HikariCP. Your code borrows a connection, asks, and gives it back, like a shop that owns ten umbrellas for guests in the rain. You will hardly ever see it, until the day all ten are out. The last part before the lab is about that day.</p>
<p>The bean that hands out connections is called a <code>DataSource</code>. Boot creates it from three settings, address, user and password. Watch the two ways from your code down to the table before we take the first.</p>
<div class="viz" data-viz="flow" data-k="floors"></div>
<p>The short way needs SQL from you and little else. The long way writes most of the SQL itself and asks you to learn its habits. They meet at the same connection, so choosing one today does not shut out the other tomorrow.</p>
<h3>The short way: JdbcClient</h3>
<p>Older Java code for a single question had fifteen lines, and most of them opened and closed things. <code>JdbcClient</code> leaves only what matters: the SQL, the values and the shape of the answer. The next program reads cheap dishes, looks for one that exists and one that does not, adds a dish, raises all prices by 10 rupees and then tries to add a name twice. At the end we look into the table from outside with <code>psql</code>.</p>
[[jdbc]]
<p>Line 1 shows two records under 200 rupees, in the order of the price. Each row became a <code>Dish</code>, because the names of the columns match the names of the components. In lines 2 and 3 the answer is an <code>Optional</code>. Pizza does not exist, and this is no error, only an empty answer. Line 4 brings back the number 5, which the database chose. Line 5 says that 5 rows were changed, the four old ones and Vada. Such a number is worth a look. If you expected one row and get 5, there is a mistake in the condition.</p>
<p>Line 6 is the book that refuses. The table says that names are unique, and PostgreSQL said no. Spring recognised the error code and threw a <code>DuplicateKeyException</code>. With another database the code would be different and the exception the same, so your code can react to it. The table at the end shows every price raised by 10. Vada was added for 40 and stands at 50.</p>
<h3>A value is never a piece of the command</h3>
<p>In line 7 somebody looked for a strange name, <code>x' or '1'='1</code>, and got nothing. That was right. To see why it is worth a line, here is the same search written the way many beginners write it, by gluing texts together.</p>
[[unsafe]]
<p>Read the text in line 1. The quote after the x closes the name. What follows is no longer a name but part of the command, and it says or one equals one. This is true for each row, so the search for one dish returned the whole menu. The name for this is <b>SQL injection</b>. With another ending the stranger could have read other tables. In line 3 the command went to the database first, with an empty place in it. The value came afterwards and was only compared. It can contain any character and never becomes a command.</p>
<div class="scenario"><b>A real event</b><p>In October 2015 the British provider TalkTalk was attacked in this way through three old web pages. The data of 156,959 customers was read, and for 15,656 of them the bank details too. The data protection office wrote that known defences exist, and set a fine of 400,000 pounds. Two earlier attacks of the same kind that year had not been noticed. <a href="https://ico.org.uk/about-the-ico/media-centre/talktalk-cyber-attack-how-the-ico-investigation-unfolded">The report of the ICO</a></p></div>
<p>The rule has no exception. Values go into parameters. Only names of columns and tables cannot be parameters, and if a client may choose a column for sorting, compare the wish with a fixed list of your own names.</p>
<h3>When this is all you need</h3>
<p>SQL that you wrote yourself holds no surprises. You see each statement in the code, and a report with four joined tables is one text. The price is the handwork. A table with twenty columns needs them named in the insert, in the update and in the select, and when a column is added, you have to find all three. If your service has five tables and simple questions, stay with <code>JdbcClient</code> and be happy. If it has many objects that are loaded, changed and stored again, the other way begins to pay. It is a common belief that a serious project needs the long way. What it needs is to know which way it took and why.</p>
''', kw=['JdbcClient', 'JDBC', 'DataSource', 'HikariCP', 'connection pool', 'PostgreSQL install', 'psql', 'create role', 'application.yaml datasource', 'SQL injection', 'named parameter', 'GeneratedKeyHolder', 'DuplicateKeyException', 'schema.sql', 'TalkTalk 2015']),
    part('entities', '🧬', 'Entities and repositories: SQL that somebody else writes', '''
<p>In a hotel the guests do not make their own beds. You tell the housekeeper once how you like the room, and from then on you find it that way. You do not see each step, and most days you do not want to. But when a pillow is missing, it helps to know how the housekeeper works, at what hour she comes and what she takes for granted.</p>
<p><b>Hibernate</b> is such a housekeeper for rows. You describe once which class belongs to which table, and it writes the insert, the update and the select. The standard behind it is called <b>Jakarta Persistence</b>, and everybody still says JPA. A class that is tied to a table is an <b>entity</b>. In the picture you could go and make the bed yourself at any time. Here you can too, but the housekeeper keeps notes about the state of the room, and if you change something behind her back, her notes are wrong. The next part is about these notes.</p>
<h3>What has to be said, and what is guessed</h3>
<p>Between an object and a row there is a gap. An object has a type and methods and points to other objects. A row has columns and an id. To close the gap, somebody has to know that the class <code>Dish</code> means the table <code>dish</code>, which field is the key, and who hands out new keys. The rest can be guessed from the names. That is why the entity below has only a few annotations.</p>
<p>Look also at what is not there. There is no setter for each field. The price can be changed by <code>changePrice</code>, which refuses numbers below zero. An entity is still a class of yours, and it may protect itself. A record cannot be an entity, because Hibernate has to fill and change the fields of an object that already exists, and a record never changes.</p>
<h3>A repository without a body</h3>
<p>The second file is an interface with three methods and no code. At the start Spring Data finds it, creates an object that implements it and puts it into the container as a bean. For methods with a name such as <code>findByName</code> it takes the name apart into words and builds the query out of them. The program lets Hibernate print each statement, so you can compare the method with what was sent.</p>
[[jpa]]
<p>Under <b>1</b> you see the long method name again as SQL. <code>VegTrue</code> became <code>veg = true</code>, <code>PriceLessThan</code> became <code>price &lt; ?</code>, and <code>OrderByPrice</code> the end of the sentence. The question mark is a parameter, so injection is not possible here. If you misspell a field in the name, the application does not start and names the word it did not understand. That is much better than an error on Friday evening.</p>
<p>Under <b>2</b> the query is written by hand, but not in SQL. The language is JPQL. It speaks of the class <code>Dish</code> and its field <code>price</code>, not of tables. The average of 120, 60 and 210 is 390 divided by 3, which is 130. Under <b>3</b> the new dish has no id before <code>save</code> and the id 5 afterwards. The insert was sent at once, since the database hands out the number and Hibernate needs it to know the object from now on.</p>
<p>Under <b>4</b> there is a small surprise. We called <code>deleteById</code> and two statements were sent, a select and then the delete. Spring Data loads the entity first, because it may have rules or other objects that depend on it. For one dish this does not matter. For ten thousand dishes in a loop it means twenty thousand statements, and then a single <code>delete</code> with a condition is the right tool.</p>
<h3>Reading a method name, step by step</h3>
<p>Take <code>findByVegTrueAndPriceLessThanOrderByPrice(200)</code> and do the work of Spring Data by hand.</p>
<ol>
<li>Everything up to <code>By</code> says what kind of question it is. <code>find</code> means a select that returns entities.</li>
<li><code>And</code> separates the conditions. The first is <code>VegTrue</code>, a field and a fixed value, so it takes no argument.</li>
<li>The second is <code>PriceLessThan</code>, a field and a comparison. It takes the first argument, 200.</li>
<li><code>OrderByPrice</code> is the order. The table has three vegetarian dishes, for 120, 60 and 210. Two are under 200, and sorted they are Idli and Masala dosa.</li>
</ol>
<p>Two conditions are easy to read in this way. At three the names become hard to say aloud, and then <code>@Query</code> with a short method name is kinder to the next reader.</p>
<h3>Who owns the table</h3>
<p>Hibernate can create tables from your classes, with <code>ddl-auto: update</code>. It looks like magic in a demonstration and causes trouble later. It adds columns, but it does not know that a renamed field is the old column with a new name, so you get a second, empty column. Nobody reviews what it does, and it does it at the start of the program in production. We use <code>validate</code>. Hibernate compares, and if a column is missing, the application refuses to start. How tables really change is the whole next chapter.</p>
<h3>How the empty interface comes to life</h3>
<p>There is no trick in the compiler. When the container starts, Spring Data looks for interfaces that extend <code>JpaRepository</code>. For each it creates a proxy, an object that is made while the program runs and that answers for all methods of the interface. For <code>save</code> or <code>count</code> it passes the call to a ready made class with the name <code>SimpleJpaRepository</code>. For your own methods it has worked out the query during the start and only fills in the values. You have met the same technique in chapter 2, where a proxy measured the time. There it stood in front of an object, and here there is nothing behind it but a general helper.</p>
<p>This also explains when mistakes are found. A wrong field in a method name or in a JPQL query stops the start, because everything is worked out then. A wrong table in a query that you marked as native SQL is found only when it is sent.</p>
<h3>What you pay for the housekeeper</h3>
<p>The start takes longer, because all classes are read and compared. In memory each loaded row is an object, plus a copy. And the statements are no longer in front of your eyes. That last point is the real price, and the cure is cheap. Keep <code>org.hibernate.SQL</code> on debug on your own machine and read the output of each new method once. A method that looks like one question and sends two hundred is found in a minute on your screen, and in a month in production.</p>
<p>JPA is a poor fit for reports, for changes to many rows at once and for anything that is naturally one big SQL statement. A widespread belief says that JPA frees you from learning SQL. It frees you from typing it. You will understand its log, its speed and its mistakes only if you can read SQL.</p>
''', kw=['JPA', 'Jakarta Persistence', 'Hibernate', '@Entity', '@Id', '@GeneratedValue', 'JpaRepository', 'Spring Data JPA', 'derived query method', '@Query', 'JPQL', 'ddl-auto validate', 'record as entity', 'deleteById select', 'show SQL', 'org.hibernate.SQL']),
    part('context', '🪞', 'The working table: why a change is stored without a save', '''
<p>A restorer in a museum takes a painting out of the store. Before she begins, she makes a photo and pins it to the wall. Then she works for an hour. In the evening nobody asks her for a list of what she did. The curator holds the painting beside the photo, notes the differences in the catalogue and carries the painting back. If they look the same, nothing is noted.</p>
<p>Hibernate works like this curator, and most of what people find strange about JPA becomes simple once you see the photo. The room is called the <b>persistence context</b>. An object in it is <b>managed</b>. The photo is a copy of its values at the time of loading, and the comparison in the evening is called <b>dirty checking</b>. The picture is wrong in one respect. A museum photographs only the painting that is worked on. Hibernate copies everything it loads for changing, needed or not, and that costs memory.</p>
<h3>How long the room stays open</h3>
<p>A photo is of use only if somebody comes back in the evening. So we need a clear beginning and end. In Spring the persistence context lives as long as the <b>transaction</b>, and that is the time from entering a method with <code>@Transactional</code> until leaving it. For now, take a transaction as one closed piece of work on the database. A later part looks into it. If your method has no such annotation, each call of a repository opens a room of its own and closes it at once. The object that you get is then <b>detached</b>. It is a normal object that nobody watches.</p>
<h3>The same change twice</h3>
<p>The next program changes the price of Idli from 60 to 75 in two methods with the same two lines. Only the second has <code>@Transactional</code>. Then a third method asks for the dish with id 1 twice. Before you look at the output, decide which of the changes reaches the table. There is no call of <code>save</code> anywhere.</p>
[[ctx]]
<p>Under <b>1</b> there is a select and then nothing. The table still says 60. The price was changed in an object that nobody was watching, and at the end of the method it was thrown away. There was no error and no warning. This is one of the most confusing mistakes with JPA, because the code looks finished.</p>
<p>Under <b>2</b> the same two lines were enough. Look at the order. First the select, then our line that the method ends here, and only then the update. The curator came after the last line of the method. She found 75 beside 60 in the photo and wrote the update. All columns are in it, the name and veg too, because Hibernate prepares one sentence for each entity and uses it for every change.</p>
<p>Under <b>3</b> there is one select, although we asked twice. The second time the dish with id 1 was already in the room, and you got the same object. That is why the comparison with <code>==</code> says true. The room is also a small memory, called the <b>first level cache</b>. It protects you from having two versions of one dish in one piece of work.</p>
<h3>Go through it with your own price</h3>
<p>The animation shows the object, its copy and the row side by side. Play it once as it is. Then set the price to 60, the old value, and see what is written. At last switch the transaction off.</p>
<div class="viz" data-viz="jctx"></div>
<p>With 75 the comparison found a difference and an update followed. With 60 the object was touched but equal to its copy, so nothing was sent. And without a transaction there was no copy left to compare with. The rule fits into one sentence. Changes of managed objects are written, and changes of detached objects are lost.</p>
<h3>When the statements are sent</h3>
<p>Sending the collected changes is called a <b>flush</b>. It happens before the commit. It also happens before a query, if the query could be affected. Imagine you change a price and then ask for all dishes under 100. The answer would be wrong if the database did not know the new price yet. So Hibernate sends the update first. This has a consequence for debugging. A rule of the database that is broken by a change is reported where the flush happens, not where you made the change. If an exception appears at a harmless looking <code>find</code>, look at the lines above it.</p>
<h3>So what is save for</h3>
<p><code>save</code> has two jobs. A new object without an id is made managed, and it will be inserted. An object that has an id is brought back into the room. For this, Hibernate loads the row again, copies the values of your object onto it and returns the managed one. If the object is already managed, the call does nothing useful. You will see <code>save</code> at the end of many methods for this reason. It does no harm, but it suggests that a change without it would not count, and this belief leads to bugs in the other direction. Somebody changes a loaded entity only to calculate something, thinks that nothing is stored without <code>save</code>, and wonders about new values in the table. If you want to calculate, copy the numbers into variables or a record.</p>
<p>There is a second reason to be careful with <code>save</code> on an object that came from outside, for example built from the JSON of a request. If the client left out the field <code>veg</code>, your object has the default value false. <code>save</code> copies all fields onto the loaded row, the false too, and the dish loses its mark. Load the entity first and change only what the client was allowed to change.</p>
<h3>What it costs, and how to notice</h3>
<p>The copies double the memory for loaded objects, and the comparison goes through everything that is managed. For ten objects you will never notice. If a nightly job loads 500,000 rows in one transaction, the room holds a million things, and each flush looks at all of them. Such a job becomes slower from minute to minute. Work in packets of a few hundred rows with a transaction for each, or do the work with one SQL update. For methods that only read, write <code>@Transactional(readOnly = true)</code>. Spring then tells Hibernate that no evening comparison is needed, and also tells the driver that nothing will be written.</p>
''', kw=['persistence context', 'dirty checking', 'managed entity', 'detached entity', 'first level cache', 'flush', 'save not needed', 'EntityManager', 'change not saved', 'merge', '@Transactional readOnly', 'snapshot', 'batch job memory']),
    part('nplus', '🛒', 'One question that becomes two hundred', '''
<p>You cook for friends and need salt, rice and onions. You drive to the shop, buy the salt and drive home. Then you drive to the shop and buy the rice. Then the onions. Everything you bought was right, and each trip was quick. The evening is ruined all the same, because the time was spent on the road and not in the shop.</p>
<p>Nobody does this with a car. Programs do it all the time, because the trips are hidden behind a harmless method call. The shop is the database, the road is the network, and each statement is a trip. The place where the picture fails makes things worse. You would be tired after the third trip and stop. A program goes two hundred times without a complaint, and on your own computer, where the road is a few centimetres long, you do not notice either.</p>
<h3>A promise in the list</h3>
<p>Our orders have lines. If Hibernate always loaded the lines with an order, then the lines would bring the dishes, the dishes their suppliers, and one order would pull half the database into memory. So a list like <code>lines</code> is <b>lazy</b>. After loading an order, the list contains no lines. It contains the ability to fetch them when somebody looks. For one order this is ideal. In a loop over 200 orders it means that each round of the loop has to keep one promise.</p>
<p>That gives one statement for the orders and one more for each of the N orders. The name is <b>the N+1 problem</b>. In our case it is 1 + 200 = 201. The program below does the same sum in three ways and lets Hibernate count.</p>
[[n1]]
<p>All three found 1,203 items, so all three are correct. A test that checks only the result is green for each of them. The first line needed 201 statements. It loaded 800 objects, which are 200 orders and 600 lines. The second loaded the same 800 objects with one statement, and it was clearly faster. The third loaded no entity at all, let the database add, and was the fastest.</p>
<p>These times come from a database on the same machine, where a trip takes less than a tenth of a millisecond. That is the friendliest case. Work out what a normal data centre makes of it, where a trip takes about one millisecond. 201 trips are 201 milliseconds on the road, for one page and one user. If the database is in another city, 20 milliseconds away, it is 201 × 20 = 4,020 milliseconds. Four seconds, although no statement is slow. That is why it does not show up in a list of slow queries.</p>
<h3>Four ways to shop</h3>
<p>Try the numbers of your own system. Begin with the lazy way, then change the way of loading and compare the list at the end. Set the orders to 1 as well, and see that the problem disappears.</p>
<div class="viz" data-viz="jnplus"></div>
<p>With one order all four are nearly equal. The lazy way grows with the number of orders, and the others do not, or hardly. This is what makes N+1 so sly. In the test there are three orders, in the first month forty, and after a year the page that was always fast needs a second.</p>
<h3>The first repair: say what you need</h3>
<p>The method <code>findAllWithLines</code> carries <code>@EntityGraph(attributePaths = "lines")</code>. The word means a plan of what to bring along. Hibernate turns it into a join, and one statement brings orders and lines together. You could also write <code>left join fetch o.lines</code> in the query itself, which says the same. The plan belongs to this one method. Other callers who do not need the lines go on without them. That is better than changing the entity to eager loading, which would bring the lines along everywhere and for ever.</p>
<p>A join has a price too. An order with three lines comes back as three rows, and the name of the guest is in each of them. With two lists of 20 entries each in one plan, an order becomes 20 × 20 = 400 rows. So fetch one list by join, and not several.</p>
<h3>The second repair: one trip for many promises</h3>
<p>The setting <code>hibernate.default_batch_fetch_size: 50</code> leaves everything lazy, but when one promise is due, Hibernate keeps up to 50 of the same kind in one trip. Nothing in the code changes. This is the same program with that line added to the settings.</p>
[[n1b]]
<p>The first line went from 201 statements to 5. One for the orders, and 200 divided by 50 makes 4 more. This setting is a good safety net for a whole application, because it also catches the loops that nobody has found yet.</p>
<p>It is no free ticket, though. If you need the lines of only one order out of the 200, Hibernate still fetches the lines of up to 50, because it cannot know that you will stop. And the trips do not vanish, they become fewer. For a list with 5,000 orders there are still 1 + 100 of them.</p>
<h3>The third repair: do not load objects at all</h3>
<p>A page that shows a guest and a number does not need orders with a life of their own. It needs two columns. The query <code>summary</code> returns small records, called a <b>projection</b>. There is nothing to watch, to copy or to compare. For lists, tables and reports this is usually the best answer, and it is the least used, because people think that a repository must return entities.</p>
<p>To choose, ask what happens next. If you will change the objects, load entities with a plan. If you only show them, use a projection. And put the batch size into the settings either way.</p>
<h3>How you notice it before your users do</h3>
<p>Read the log of each new page once. The same statement again and again with another id is the signature. Better still, let a test count. The class <code>Statistics</code> from the program works in tests as well, and a line that expects at most 2 statements fails on the day somebody adds a harmless loop. In production, look for pages with many quick statements, not for slow statements. Chapter 9 shows how traces make that visible.</p>
''', kw=['N+1', 'N plus one select', 'lazy loading', 'FetchType.LAZY', 'eager loading', '@EntityGraph', 'join fetch', 'default_batch_fetch_size', 'projection', 'DTO projection', 'Hibernate statistics', 'round trip', 'latency', 'cartesian product', '@OneToMany', 'foreign key index']),
    part('shape', '📬', 'Too late to ask: lazy errors, open in view and pages', '''
<p>A friend is moving house and asks you to help. You say yes, and he gives you a voucher for a pizza afterwards. In the evening you go to the pizzeria with it and find the door closed. The voucher is real, the pizza was promised, but the kitchen is dark. The mistake was not the promise. The mistake was coming after closing time.</p>
<p>A lazy list is such a voucher, and the kitchen is the persistence context. As long as it is open, the list can be filled. After the transaction has ended, it cannot. The exception for this has a long name, <code>LazyInitializationException</code>, and it is probably the best known message of Hibernate. In one way the picture is too kind. The pizzeria opens again tomorrow. A closed context never opens again, and your object keeps its empty voucher for ever.</p>
<h3>The mistake as everybody makes it once</h3>
<p>The controller below loads an order by its id and returns the guest and the number of items. It has no transaction of its own. The first start uses the setting that we have had all along, <code>open-in-view: false</code>. Then the same jar is started with <code>true</code>.</p>
[[lazy]]
<p>In the first run the client got a 500. The log shows one select for the order, and then the exception with an exact address: the list <code>Order.lines</code> of the order with key 7, no session. The word <b>session</b> is the old name of Hibernate for the persistence context. The repository had opened a transaction for <code>findById</code> and had closed it before the controller asked for the lines.</p>
<p>In the second run the client got the answer, 6 items for Guest 7. The log has two statements, and the second one was sent while the controller was already calculating. Nothing in the code is different. The setting made the difference.</p>
<h3>Open in view: a kitchen that never closes</h3>
<p>The setting tells Spring to open the persistence context when the request arrives and to close it when the answer has been sent. It is on by default, and Boot writes a warning about it at the start if you have not chosen. It saves beginners from the exception. The price is hidden in three places.</p>
<p>First, every line of code can now talk to the database, even the one that writes the JSON. The N+1 of the last part can happen in a place where nobody looks for it. Second, the connection. Once the request has used one, it may stay borrowed until the answer is written. If you call another service in between, a connection waits with you. With ten connections, ten slow requests stop everybody. Third, you never learn what a page needs. The code works by accident.</p>
<p>So switch it off in new projects, on the first day. Then you see the exception early, on your own screen, and each one is a useful question: what does this page really need?</p>
<h3>Decide inside, carry the result out</h3>
<p>The repair is not to add <code>@Transactional</code> to the controller. That would only be open in view by hand. Put a service between the two. Its method is transactional, loads what is needed with an entity graph or a projection, and returns a record. Behind this line there are no entities and so no vouchers.</p>
<ol>
<li>The controller calls <code>orders.summaryOf(7)</code>.</li>
<li>The proxy opens the transaction and the context.</li>
<li>The method loads order 7 with its lines in one statement. The quantities are added up, 2 + 2 + 2 = 6.</li>
<li>It returns <code>new Answer(7, "Guest 7", 6)</code>, a record with three finished values.</li>
<li>The proxy commits, the context closes, the connection goes back to the pool.</li>
<li>The controller writes the JSON from the record. The database is no longer involved.</li>
</ol>
<p>There is one more reason for the record. If you return an entity from a controller, Jackson walks through all its getters and turns your table into the public promise of your service. An order that knows its lines, which know their order, even sends it round in a circle. Chapter 3 separated the inner type from the outer one for safety. Here you get the second benefit.</p>
<p>The record has a cost, and it is honest to name it. You write one more class for each kind of answer, and somebody has to copy the values. For a service with thirty answers this is an afternoon of dull work. In return each answer is a file that you can read, and a change of a table no longer changes what your clients see. Most teams find this a good trade after the first renamed column.</p>
<h3>Never bring everything: pages</h3>
<p><code>findAll()</code> is fine for a menu. For orders it is a time bomb that ticks slowly. Give the method a parameter of type <code>Pageable</code> and pass <code>PageRequest.of(2, 5)</code>, which means the third page with five entries, because pages are counted from zero. Always give an order as well. Without <code>order by</code>, a database may return rows in any sequence, and then an entry can appear on two pages or on none.</p>
<p>In old articles you will read that a page and a join of a list must never be combined. Hibernate then loaded the entire table and cut out the page in memory. Up to version 7.3 this was true. Since Hibernate 7.4, which Boot 4.2 uses, the limit is applied to the orders inside a subquery, as its <a href="https://docs.hibernate.org/orm/7.4/whats-new/">release notes</a> say. One of the assignments shows the statement. It is a good example of why you should run a claim before you repeat it.</p>
<p>Pages with a number have their own limit. To show page 10,000 the database must count off all the entries before it. If your clients scroll for a long time, let them ask for the entries after the last id they have seen, <code>where id &gt; :last order by id limit 50</code>. That takes the same time at each point of the list, as long as there is an index on the id.</p>
<h3>How you can tell that a service has the disease</h3>
<p>Look for entities as the return type of controller methods, for the warning about open in view in the start log, and for <code>FetchType.EAGER</code> on lists. The last is often the scar of somebody who met the exception and wanted it to go away. It went away, and each query has been bringing too much since then.</p>
''', kw=['LazyInitializationException', 'no session', 'open-in-view', 'OSIV', 'spring.jpa.open-in-view', 'DTO', 'entity in controller', 'Pageable', 'PageRequest', 'pagination', 'keyset pagination', 'HHH90003004', 'in memory pagination', 'FetchType.EAGER', 'service layer']),
    part('together', '🤝', 'All or nothing: what @Transactional promises, and what it does not', '''
<p>Two children swap marbles. Each holds out one hand and takes with the other, at the same moment. If one lets go first and the other runs away, there will be tears. Adults have the same problem with houses and money, and so they pay a notary. The notary makes sure that both things happen or neither. Nobody ever leaves his office with the house and the money.</p>
<p>In a database this office is a <b>transaction</b>. You open it, write several rows and then say <b>commit</b>, which makes all of them final, or <b>rollback</b>, which takes all of them back. Between opening and commit nobody else sees the half finished state. The notary has one weakness. He can undo only what is in his own files. If your method sent an email or charged a credit card, a rollback does not bring it back.</p>
<h3>Why half a job is worse than none</h3>
<p>Our shop has 10 laddus. A sale consists of two statements. One writes the sale into the list, the other lowers the stock. The table forbids a stock below zero. Somebody orders 20. The first statement works. The second is refused. Now there is a sale of 20 laddus that never existed, and the monthly report will count it. Nobody gets an error message in the evening. The numbers simply do not fit any more, and finding out why takes a day.</p>
<p>In Spring you write <code>@Transactional</code> on the method, and the proxy from chapter 2 does the rest. It takes a connection, begins, calls your method, and commits or rolls back when the method is finished. The connection is tied to the current thread, so each repository and each <code>JdbcClient</code> that you use in between works on the same one. Here are five attempts. Each begins with 10 laddus and an empty list.</p>
[[tx]]
<p>Attempt <b>1</b> is the accident from above. One sale was written and 10 laddus are left. Attempt <b>2</b> is the same with the annotation, and the sale is gone. Both callers got the same exception. The difference is only in the table.</p>
<p>Attempt <b>3</b> surprises nearly everybody. Both statements were fine, then an <code>IOException</code> was thrown because the printer had no paper. The method failed, and the changes were kept: one sale, 8 laddus left. Spring rolls back for a <code>RuntimeException</code> and for an <code>Error</code>. For a <b>checked exception</b>, one that Java forces you to declare with <code>throws</code>, it commits. The <a href="https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/rolling-back.html">documentation</a> says so plainly. The idea behind it is old. A checked exception was meant as a second kind of result, which the caller expects and handles. Most programmers do not expect it. Attempt <b>4</b> has <code>rollbackFor = Exception.class</code>, and nothing was kept.</p>
<p>Attempt <b>5</b> called <code>this.together(20)</code>, the method from attempt 2 with its annotation. The result is that of attempt 1. The call did not pass the proxy, so there was no transaction. You have now met this trap with validation and with timing. Here it costs money.</p>
<h3>Play the notary</h3>
<p>In the animation you choose how the method is called and how it ends. Try to find the two cases in which the caller sees an exception and the rows stay. Then look at the last kind of ending, an exception that is caught inside.</p>
<div class="viz" data-viz="jtx"></div>
<p>The two cases are the checked exception without <code>rollbackFor</code>, and any exception with a call from the same class. When the exception is caught inside the method, the proxy sees a normal return and commits. That may be what you want. It is wrong if the catch block was only written to keep the log quiet.</p>
<h3>A method that joins, and a method that wants its own</h3>
<p>What if a transactional method calls another one in a different bean? By default the second joins the first. There is one office and one commit. This is called propagation <code>REQUIRED</code>. It is what you want nearly always, but it has an odd consequence. In the next program a sale also writes a note. The note fails, and the sale catches the exception and goes on.</p>
[[prop]]
<p>In case <b>1</b> the exception was caught, the method returned normally, and at the end there was an <code>UnexpectedRollbackException</code> and no sale. The inner method had failed inside the common transaction, and its proxy marked it as spoiled. The outer method cannot save it any more. When it asks for the commit, Spring refuses and says so loudly, instead of pretending that all is well.</p>
<p>In case <b>2</b> the note had a transaction of its own, <code>REQUIRES_NEW</code>. It failed alone, and the sale stayed. That needs a second connection while the first is waiting. If ten requests hold one each and all want a second from a pool of ten, they wait for each other for ever, or until the time limit. So use it rarely, and never in a loop.</p>
<p>The common belief behind case 1 is that a caught exception never happened. For Java that is true. For the transaction it is not, because the proxy of the inner method saw the exception on its way out, before your catch block did. If the note may fail, let the journal catch its own mistakes inside, where no proxy is passed, or check the message before you start.</p>
<h3>What does not belong inside</h3>
<p>Keep a transaction short. It holds a connection and often locks on rows, and others wait for both. Calls to other services, emails and long calculations belong before or after it. How to send a message reliably together with a change is a topic of its own, the outbox. The chapter on idempotency and the outbox in System Design explains the idea, and chapter 12 of this module builds it with Spring.</p>
<p>And put the annotation on the service, where a whole piece of work is described. On a repository each statement would get its own office, and on a controller the office would stay open while the answer is written. If someone says that <code>@Transactional</code> makes code safe, ask against what. It makes several writes one. It does not stop two people from working on the same row at once, and that comes next.</p>
''', kw=['@Transactional', 'commit', 'rollback', 'checked exception commit', 'rollbackFor', 'self invocation', 'propagation', 'REQUIRED', 'REQUIRES_NEW', 'UnexpectedRollbackException', 'transaction manager', 'DataIntegrityViolationException', 'rollbackOn ALL_EXCEPTIONS', 'atomic', 'transaction boundary']),
    part('race', '🏁', 'Two people, one row: the update that disappears', '''
<p>Two colleagues share a shopping list on the fridge. It says 10 eggs. Both take a photo of it in the morning. At noon the first uses 3 eggs, looks at her photo, and writes 7 on the list. An hour later the second uses 3 eggs, looks at his photo, and also writes 7. The list says 7. In the fridge there are 4. Both did their sums correctly, and neither made a mistake that he could see.</p>
<p>In a program this is called a <b>lost update</b>. The photo is the object in memory, the list is the row. A transaction for each of them does not help. Both read, both write, both commit, and nothing is half done. The fridge tells the truth sooner or later, when somebody wants an egg. In a database nobody opens the fridge. The wrong number is the only number there is.</p>
<h3>See it happen</h3>
<p>A tour has 10 seats. Two guests take 3 each at the same moment. The service reads the tour, waits for a fifth of a second as if it had something to do, and lowers the number. For comparison a second method does the same in a single statement on another tour.</p>
[[race0]]
<p>In line 1 both guests got their booking, and 7 seats are left. Six seats were sold, so it should be 4. If this goes on, the bus will be too small. In line 2 the same two guests booked in the same way, and 4 are left. That is correct.</p>
<p>The pause makes the overlap certain, and that is its only purpose. Without it the gap would be perhaps two milliseconds. With one booking a minute you might never see the mistake. On the morning when a popular tour opens and fifty people press the button in one second, you will see it many times.</p>
<h3>The first cure: let the database calculate</h3>
<p>The good method sends <code>update tour set seats = seats - 3 where id = 2 and seats &gt;= 3</code>. The sum is done by the database, with the number that is in the row now, and the condition is part of the same sentence. The first update locks the row. The second has to wait, and when it may go on, PostgreSQL looks at the row again. It finds 7 and not 10. The method returns how many rows were changed. If it is 0, there were not enough seats, and you know it without having asked beforehand.</p>
<p>This is the best choice for counters, stock and money, because there is no moment between looking and writing. Its limit is that the whole rule has to fit into one sentence of SQL.</p>
<h3>The second cure: notice that somebody was faster</h3>
<p>Often there is a person in between. Somebody opens a form, thinks for three minutes and presses save. You cannot lock a row for three minutes. Instead you add a number to each row, a <b>version</b>. Whoever reads the row reads the version too. Whoever writes says: only if the version is still the one I saw. In JPA it is one field with <code>@Version</code>. The program is the same as before, with this field added.</p>
[[race]]
<p>Now only one of the two was booked in line 1. The other got an <code>ObjectOptimisticLockingFailureException</code>, and 7 seats are left, which is correct for 3 seats sold. Go through the moment of writing by hand.</p>
<ol>
<li>Both read: 10 seats, version 0.</li>
<li>The first writes <code>update tour set seats = 7, version = 1 where id = 1 and version = 0</code>. One row is changed.</li>
<li>The second writes the same sentence with <code>version = 0</code>. The row has version 1 by now. No row fits, and the database reports 0.</li>
<li>Hibernate expected 1 and got 0. It throws the exception, and the transaction is rolled back.</li>
</ol>
<p>The word <b>optimistic</b> means that nobody is locked out in advance. We hope that no one comes in between, and check at the end. The exception is not a defect. It is the news that the photo was old. For a machine the answer is to read again and try once more, which an assignment does in one line. For a person, answer with 409 and show the new state, because only he can decide what to do now.</p>
<h3>Change the numbers</h3>
<p>Play all three ways with the same wishes. Then let Asha want 6 and Ravi 6, so that only one of them can be served, and look at which way still tells the truth.</p>
<div class="viz" data-viz="jrace"></div>
<p>With 6 and 6 the simple way sold 12 seats out of 10, and the row says 4. With the version, one of them got an exception. With the single update, the second found 4 seats and was told that this is not enough. The last two are both correct. They differ in what the loser learns. Choose one of the two for each table, because an update query of your own does not raise the version by itself, and a form that waits for a new version would not notice it.</p>
<h3>A third way, and its price</h3>
<p>You can also lock the row when reading it, with <code>@Lock(LockModeType.PESSIMISTIC_WRITE)</code> on the repository method. PostgreSQL then gets <code>select ... for no key update</code> or a similar clause, and everybody else who wants this row has to wait. It is right when a conflict is likely and the work is short. It is expensive when the transaction does anything slow, since the waiting people hold connections too. And if two transactions take two rows in opposite order, each waits for the other. The database notices such a <b>deadlock</b> after a moment and stops one of them. Always lock in the same order, for example by id.</p>
<h3>How you would notice it in production</h3>
<p>A lost update leaves no trace in any log, so you have to look for its shadow. Compare two sources that must agree. The seats sold according to the bookings plus the seats left must give the size of the bus. A small query that runs every night and reports the tours where the sum is wrong finds the mistake on the first day. With versions there is something better to watch, the number of conflicts. A few in an hour are normal. If one of ten writes fails, too many people work on the same row, and one update or a different table design will serve them better.</p>
<h3>How to choose</h3>
<p>If the change is a sum with a condition, use one update. If a person or a longer calculation stands between reading and writing, use a version. If many want the same row and the work is quick but too complicated for one sentence, use a lock. A frequent belief is that a word like <code>synchronized</code> would do. It works in one running program. As soon as a second copy of your service runs, which is normal in production, each copy has its own lock and the database has none.</p>
''', kw=['lost update', 'race condition', '@Version', 'optimistic locking', 'ObjectOptimisticLockingFailureException', 'pessimistic locking', '@Lock', 'PESSIMISTIC_WRITE', '@Modifying', 'atomic update', 'deadlock', 'synchronized not enough', '409 Conflict', 'overselling', 'concurrency']),
    part('pool', '☂️', 'Ten umbrellas: the connection pool on a bad day', '''
<p>A café lends umbrellas to its guests. It has ten, and it is always enough, because people bring them back after five minutes. One day a guest takes an umbrella, meets a friend and talks to him for two hours, dry and happy, with the umbrella in his hand. Nine more do the same. At the door a queue forms. The café has not become smaller and there are not more guests. The umbrellas are just out for longer.</p>
<p>The umbrellas are database connections, and the friend is any slow thing that happens while a connection is borrowed. When a service stands still although the database has nothing to do, this is the first place to look. The picture fails at the end of the queue. A guest at the door would go home. Your requests stay, each with a thread and some memory, until a time limit ends it.</p>
<h3>Why the number of guests is not the point</h3>
<p>What counts is how many connections are out at the same time. There is a simple law for it, called <b>Little's law</b>. Multiply how many arrive in a second with how long each stays. If 50 requests a second need a connection for 10 milliseconds each, then 50 × 0.01 = 0.5 connections are out on average. A pool of ten is bored. Now each of these requests also waits for a bank, which takes 1.5 seconds, and keeps the connection in its hand. 50 × 1.5 = 75. No pool that you would want has 75. The arrival did not change. The holding time did. System Design explains this law in the chapter on numbers, and you will use it often.</p>
<h3>Five guests and two connections</h3>
<p>To see it with small numbers, we give the pool 2 connections and let each request wait at most one second for one. Five guests pay at the same moment, and the bank needs 1.5 seconds. First the call to the bank is inside the transaction, then it comes before.</p>
[[pool]]
<p>In case <b>1</b> two guests paid. The other three waited for a second and got an exception. A message that came twice is printed only once. Read it, because you will meet it in real life. The pool has a total of 2, both are active, none is idle. The database was asleep during all this time. Both connections were held by threads that were waiting for the bank.</p>
<p>In case <b>2</b> all five paid, and it took the same 1.5 seconds. The same pool, the same bank, the same database. Only the order of two lines is different. Each thread called the bank with empty hands and borrowed a connection for a few milliseconds at the end.</p>
<h3>Turn the screws yourself</h3>
<p>The animation calculates such a morning for your numbers. Give the pool 5 connections and see that case 1 works. Then take 10 guests. After that put the bank call before the transaction and find out how small the pool may get.</p>
<div class="viz" data-viz="jpool"></div>
<p>A larger pool moved the wall, and a few more guests found it again. Moving the slow call removed the wall. With the call outside, one single connection was enough for everybody, because each held it for only 10 milliseconds.</p>
<h3>Why not simply take a hundred</h3>
<p>It is the first idea of everybody, and it mostly makes things worse. A database has a few processor cores and a disk. If 100 connections work at the same time on 4 cores, 96 of them are waiting inside the database, and the switching between them costs time as well. The authors of HikariCP show on their <a href="https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing">page about pool sizes</a> a test by the Oracle performance group, in which a much smaller pool brought the response time from about 100 to about 2 milliseconds. They quote a rule of thumb from the PostgreSQL project: cores times two, plus the number of disks. For 4 cores and one disk that is 4 × 2 + 1 = 9.</p>
<p>Count all copies of your service together. PostgreSQL allows 100 connections if nobody changed it. Twelve copies with a pool of 10 want 120, and the last ones to start get an error. This is found out during a rollout, when old and new copies run side by side for a few minutes. A pool in front of the database, such as PgBouncer, helps when there are many copies.</p>
<p>Work out the café once more with numbers. The pool has 10 connections, and each request holds one for 20 milliseconds. One connection can then serve 1,000 / 20 = 50 requests a second, and ten can serve 500. If your service gets 200 a second, the pool is busy for 40 percent of the time. If the holding time grows to 60 milliseconds, because somebody added a loop with lazy lists, the limit falls to 166 requests a second. The same traffic no longer fits, the queue grows without end, and from outside it looks as if the database had suddenly become slow.</p>
<h3>Settings worth knowing</h3>
<p>There are three. <code>maximum-pool-size</code> is 10 by default, and that is fine to begin with. <code>connection-timeout</code> is 30 seconds, and this is too long for most services. A client that has waited for five seconds has usually left, and you go on working for nobody. Two or three seconds give a clear error and free the thread. <code>leak-detection-threshold</code> writes a warning with a stack trace if a connection is out for longer than the time you give. Switch it on when you look for the friend in the rain, for example with 5 seconds.</p>
<h3>Virtual threads do not help here</h3>
<p>In chapter 3 virtual threads took away the limit on waiting requests. That makes the pool more important. Before, 200 worker threads were the limit, and at most 200 could stand in the queue for a connection. Now ten thousand can. The pool is then the one narrow place, and you should decide how many may wait for it. Chapter 10 has a tool for that.</p>
<p>What you should watch in production are two numbers, how many connections are active and how many threads are waiting. The first may touch the limit for a moment. The second should be zero nearly always. If it is not, do not begin with the size of the pool. Begin with the longest time that somebody holds an umbrella.</p>
''', kw=['HikariCP', 'maximum-pool-size', 'connection-timeout', 'pool exhaustion', 'Connection is not available request timed out', 'long transaction', 'remote call in transaction', "Little's law", 'pool sizing', 'leak-detection-threshold', 'PgBouncer', 'max_connections', 'virtual threads and pool']),
    part('lab', '🧪', 'Hands on lab, assignments and solutions', '''
<p>In this lab the bookings of the last chapter move from the slate into the book. Plan about 60 minutes. You need JDK 25, curl and PostgreSQL. The first part of this chapter shows how to get PostgreSQL on Windows, macOS and Linux and how to create the user and the database.</p>
<div class="lab"><p><b>Lab: a shop that remembers.</b></p>
<ol>
<li>Generate a project at start.spring.io with Spring Web, Spring Data JPA and PostgreSQL Driver, artifact <code>shop</code>, Java 25. Copy the settings and <code>schema.sql</code> from the part on entities.</li>
<li>Start it with a wrong password in <code>DB_PASSWORD</code> and read the last lines of the error. Then use the right one.</li>
<li>Add <code>Dish</code> and <code>DishRepository</code>. Rename a field in the class to <code>cost</code> and start again. Read what <code>validate</code> tells you, then undo it.</li>
<li>Write a controller that lists dishes under a price, and one that changes a price. Let the service method be transactional and leave out <code>save</code>.</li>
<li>Remove the word <code>@Transactional</code> and look at the table with <code>psql</code>. Put it back.</li>
<li>Switch to the tables with orders and lines. Write a page with the guest and the number of items, and count the statements in the log.</li>
<li>Bring the number down to one, first with an entity graph and then with a projection.</li>
<li>Set the pool to 1 connection, add a sleep of 3 seconds to a transactional method, and call it from three terminals.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. The programs in the solutions were run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>Write the names of repository methods for these questions: all dishes that are not vegetarian, the three cheapest dishes, whether a dish with a certain name exists, how many dishes cost more than a certain price.
<details class="sol"><summary>Solution</summary><p><code>findByVegFalse()</code>, <code>findTop3ByOrderByPrice()</code>, <code>existsByName(String name)</code> and <code>countByPriceGreaterThan(int price)</code>. In the second the word <code>By</code> has no condition after it, but it must still be there. For the third it is tempting to load the dish and compare it with null. <code>exists</code> does not build an object and stops at the first row.</p></details></div>
<div><b class="lv">Medium</b>Your team wants every exception to mean rollback, in the whole application and without a word on each method. Repeat attempt 3 from the part on transactions with this setting.
<details class="sol"><summary>Solution</summary>[[sol-all]]<p>Attempt 3 now leaves no sale and all 10 laddus, just like attempt 4. The annotation on the main class changes the default for all transactional methods. Attempt 5 would still go wrong, because it never reaches the proxy. It is tempting to define an annotation of your own with <code>rollbackFor</code> instead. This works too, but sooner or later somebody writes the normal one out of habit.</p></details></div>
<div><b class="lv">Medium</b>Show the third page of five orders with the sum of their items. Do it once with an entity graph and a <code>Pageable</code> together, and once with two queries, first the ids and then the orders.
<details class="sol"><summary>Solution</summary>[[sol-page]]<p>In the first statement you see the subquery. The limit is applied to the orders inside it, and the lines are joined afterwards, so five orders come back with all their lines. With a Hibernate older than 7.4 the limit would be missing in the SQL and the page would be cut out in memory. The second way was the usual cure for this and still works everywhere. It would be wrong to put a limit on the joined rows by hand. Five rows are not five orders, they are one order and two thirds of the next.</p></details></div>
<div><b class="lv">Hard</b>Two guests book at the same moment, and with <code>@Version</code> one of them gets an exception. Let the program try again by itself. Explain why the retry must not be on the transactional method in the same class.
<details class="sol"><summary>Solution</summary>[[sol-retry]]<p>Three attempts were made for two guests. The loser of the first round read the tour again, saw 7 seats and version 1, and succeeded. Both are booked and 4 seats are left. The retry has to surround the transaction. Each attempt needs a fresh transaction, because the old one is spoiled and its context still holds the old photo. With both in different beans, the order is clear to every reader. A loop with <code>this.readThenWrite</code> in the same class would be tempting, and there would be no transaction at all. Retry only what is safe to repeat. If the method also sends an email, the guest gets two.</p></details></div>
<div><b class="lv">Hard</b>A page takes 900 milliseconds. The log shows 301 statements, none of which takes more than one millisecond. The database is in another building, 2 milliseconds away. Explain the 900 milliseconds, name the cause and say what you would do first.
<details class="sol"><summary>Solution</summary><p>Each statement is a trip of 2 milliseconds plus up to 1 millisecond of work, and 301 × 3 = 903. The number 301 is 1 + 300, so a list of 300 entries is loaded and a lazy relation is opened for each. The first step is to read the statement that repeats, because its table tells you which relation it is. Then give the query an entity graph, or a projection if the page only shows values. A faster disk or an index would be tempting. They could save at most the 301 milliseconds of work and leave the 602 on the road.</p></details></div>
</div>
<h3>What you take with you</h3>
<p>A value is never glued into a command. A managed object is written at the end of the transaction, and a detached one never. Count the statements of each new page. A transaction makes several writes one, but it does not protect you from a colleague with an old photo. And while you hold a connection, do nothing except talk to the database. In the next chapter the tables themselves change, while the program is running.</p>
''', kw=['data lab', 'assignments', 'solutions', 'exercise', '@Retryable', 'EnableResilientMethods', 'pagination with fetch join', 'existsBy', 'findTop3By', 'slow page']),
]
CODES['setup'] = show('''create role app login password 'secret';
create database shop owner app;''', 'Once, in psql', 'sql')

INFO = {'title': 'The book in the office', 'panels': [
    panel([['e', '🔎'], ['t', 'where name = :name', {'b': 1, 'size': 11}]], 'Values stay values', 'A parameter is never code.', 'Glued text is a hole.'),
    panel([['e', '🪞'], ['t', 'object = photo ?', {'b': 1, 'size': 12}]], 'The photo', 'Managed changes are written.', 'Detached ones are lost.'),
    panel([['e', '🛒'], ['t', '1 + 200 = 201 trips', {'b': 1, 'size': 10}]], 'Count the trips', 'Say what you need.', 'Plan, batch or projection.'),
    panel([['e', '🏁'], ['t', 'where version = 0', {'b': 1, 'size': 11}]], 'Two at once', 'One update, or a version.', 'A transaction is not enough.')],
    'remember': 'Values go into parameters. Changes of managed objects are stored at the commit without save, and changes of detached objects are lost. A lazy list in a loop costs one trip for each round. @Transactional commits after a checked exception unless you say otherwise, and a self call has no transaction. Hold a connection only while you talk to the database.'}

REAL = [
    ['🔓', 'TalkTalk, October 2015', 'Three old web pages glued text into SQL. The data of 156,959 customers was read, and the fine was 400,000 pounds. Two earlier attacks had gone unnoticed. <a href="https://ico.org.uk/about-the-ico/media-centre/talktalk-cyber-attack-how-the-ico-investigation-unfolded">ICO, how the investigation unfolded</a>'],
    ['☂️', 'A smaller pool, a faster answer', 'In a test by the Oracle performance group, shown by the authors of HikariCP, a much smaller pool brought the response time from about 100 to about 2 milliseconds. <a href="https://github.com/brettwooldridge/HikariCP/wiki/About-Pool-Sizing">About Pool Sizing</a>'],
    ['📄', 'Hibernate 7.4, 2026', 'A page together with a joined list was slow for many years, because the page was cut out in memory. Hibernate 7.4 puts the limit into a subquery. <a href="https://docs.hibernate.org/orm/7.4/whats-new/">What is new in 7.4</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to data. Your service gets a memory that survives the night.',
        'Data के अध्याय में स्वागत है। अब आपकी service की याददाश्त रात के बाद भी बनी रहेगी।',
        'Data ಅಧ್ಯಾಯಕ್ಕೆ ಸ್ವಾಗತ. ಈಗ ನಿಮ್ಮ service ಮಾಹಿತಿಯನ್ನು ನೆನಪಿಡುತ್ತದೆ.',
        'Data ଅଧ୍ୟାୟକୁ ସ୍ୱାଗତ। ଏବେ ଆପଣଙ୍କ service ତଥ୍ୟ ମନେ ରଖିବ।',
        'مرحبًا بك في فصل البيانات. ستحصل خدمتك على ذاكرة تبقى بعد إيقاف البرنامج.',
        'Willkommen bei den Daten. Dein Dienst bekommt ein Gedächtnis, das die Nacht übersteht.'),
    say('store', 'The book', 'A pool keeps connections open. JdbcClient sends your SQL, and values travel separately from the command.',
        'Pool connections को खुला रखता है। JdbcClient आपका SQL भेजता है, और values command से अलग जाती हैं।',
        'Pool connections ಅನ್ನು ತೆರೆದಿಡುತ್ತದೆ. Values ಬೇರೆಯಾಗಿ ಹೋಗುತ್ತವೆ.',
        'Pool connections କୁ ଖୋଲା ରଖେ। Values ଅଲଗା ଯାଏ।',
        'يبقي التجمع الاتصالات مفتوحة، ويرسل JdbcClient جملة SQL، وتسافر القيم منفصلة عن الأمر.',
        'Ein Pool hält Verbindungen offen. JdbcClient schickt dein SQL, und Werte reisen getrennt vom Befehl.'),
    say('entities', 'Entities', 'An entity is a class tied to a table. Spring Data writes the repository, and you should still read the SQL.',
        'Entity वह class है जो table से जुड़ी है। Repository Spring Data लिखता है, पर SQL ज़रूर पढ़िए।',
        'Entity ಒಂದು table ಗೆ ಸೇರಿದ class. SQL ಅನ್ನು ಓದಿ.',
        'Entity ଗୋଟିଏ table ସହ ଯୋଡ଼ା class। SQL ପଢ଼ନ୍ତୁ।',
        'الكيان صنف مرتبط بجدول. يكتب Spring Data المستودع، لكن اقرأ جمل SQL دائمًا.',
        'Eine Entity ist eine Klasse, die zu einer Tabelle gehört. Spring Data schreibt das Repository, lies trotzdem das SQL.'),
    say('context', 'The photo', 'Hibernate keeps a copy of each loaded object. At the end of the transaction it compares and writes the difference.',
        'Hibernate हर loaded object की एक copy रखता है। Transaction के अंत में वह तुलना करके फ़र्क लिखता है।',
        'Hibernate ಪ್ರತಿ object ನ copy ಇಡುತ್ತದೆ, ಕೊನೆಯಲ್ಲಿ ಹೋಲಿಸುತ್ತದೆ.',
        'Hibernate ପ୍ରତି object ର copy ରଖେ ଏବଂ ଶେଷରେ ତୁଳନା କରେ।',
        'يحتفظ Hibernate بنسخة من كل كائن محمّل، وفي نهاية المعاملة يقارن ويكتب الفرق.',
        'Hibernate behält eine Kopie jedes geladenen Objekts. Am Ende der Transaktion vergleicht es und schreibt den Unterschied.'),
    say('nplus', 'Too many trips', 'A lazy list in a loop costs one trip for each round. Say in the query what you need.',
        'Loop में lazy list हर बार एक चक्कर लगवाती है। Query में बताइए कि क्या चाहिए।',
        'Loop ನಲ್ಲಿ lazy list ಪ್ರತಿ ಬಾರಿ ಒಂದು query ಕಳುಹಿಸುತ್ತದೆ.',
        'Loop ରେ lazy list ପ୍ରତି ଥର ଗୋଟିଏ query ପଠାଏ।',
        'القائمة الكسولة داخل حلقة تكلف رحلة في كل دورة، فاذكر في الاستعلام ما تحتاجه.',
        'Eine lazy Liste in einer Schleife kostet eine Fahrt pro Runde. Sage in der Abfrage, was du brauchst.'),
    say('shape', 'Too late', 'A lazy list can be filled only while the transaction is open. Load inside, and carry a record out.',
        'Lazy list तभी भरती है जब transaction खुला हो। अंदर load कीजिए और record बाहर ले जाइए।',
        'Transaction ತೆರೆದಿರುವಾಗ load ಮಾಡಿ, record ಹೊರಗೆ ತನ್ನಿ.',
        'Transaction ଖୋଲା ଥିବାବେଳେ load କରନ୍ତୁ, record ବାହାରକୁ ନିଅନ୍ତୁ।',
        'لا يمكن ملء القائمة الكسولة إلا والمعاملة مفتوحة. حمّل في الداخل وأخرج سجلًا جاهزًا.',
        'Eine lazy Liste lässt sich nur bei offener Transaktion füllen. Lade innen und trage einen Record hinaus.'),
    say('together', 'All or nothing', 'A transaction makes several writes one. Watch out for checked exceptions and for calls to this.',
        'Transaction कई writes को एक बना देता है। Checked exceptions और this वाली calls से सावधान रहिए।',
        'Transaction ಹಲವು writes ಅನ್ನು ಒಂದಾಗಿಸುತ್ತದೆ. Checked exceptions ಬಗ್ಗೆ ಎಚ್ಚರ.',
        'Transaction ଅନେକ writes କୁ ଗୋଟିଏ କରେ। Checked exceptions ପ୍ରତି ସାବଧାନ।',
        'تجعل المعاملة عدة كتابات عملية واحدة. انتبه إلى الاستثناءات المفحوصة وإلى الاستدعاء عبر this.',
        'Eine Transaktion macht aus mehreren Schreibvorgängen einen. Achte auf geprüfte Exceptions und auf Aufrufe über this.'),
    say('race', 'Two at once', 'Two people with an old photo overwrite each other. Use one update with a condition, or a version.',
        'पुरानी photo वाले दो लोग एक दूसरे का लिखा मिटा देते हैं। एक शर्त वाला update या version लगाइए।',
        'ಒಂದು ಷರತ್ತಿನ update ಅಥವಾ version ಬಳಸಿ.',
        'ସର୍ତ୍ତ ଥିବା ଗୋଟିଏ update କିମ୍ବା version ବ୍ୟବହାର କରନ୍ତୁ।',
        'شخصان يحملان صورة قديمة يمحو أحدهما عمل الآخر. استخدم تحديثًا واحدًا بشرط أو رقم إصدار.',
        'Zwei Leute mit einem alten Foto überschreiben sich. Nimm ein Update mit Bedingung oder eine Version.'),
    say('pool', 'Umbrellas', 'Hold a connection only while you talk to the database. A slow call belongs outside the transaction.',
        'Connection तभी पकड़िए जब database से बात हो रही हो। धीमी call transaction के बाहर रखिए।',
        'ನಿಧಾನ call ಅನ್ನು transaction ಹೊರಗೆ ಇಡಿ.',
        'ଧୀର call କୁ transaction ବାହାରେ ରଖନ୍ତୁ।',
        'احتفظ بالاتصال فقط أثناء التحدث مع قاعدة البيانات، والاستدعاء البطيء مكانه خارج المعاملة.',
        'Halte eine Verbindung nur, solange du mit der Datenbank sprichst. Ein langsamer Aufruf gehört nach draußen.'),
    say('lab', 'Lab', 'Move the bookings into PostgreSQL, count the statements and empty the pool on purpose.',
        'Bookings को PostgreSQL में ले जाइए, statements गिनिए और pool को जान बूझकर खाली कीजिए।',
        'Bookings ಅನ್ನು PostgreSQL ಗೆ ತನ್ನಿ, statements ಎಣಿಸಿ.',
        'Bookings କୁ PostgreSQL କୁ ନିଅନ୍ତୁ, statements ଗଣନ୍ତୁ।',
        'انقل الحجوزات إلى PostgreSQL، وعدّ الجمل، وأفرغ التجمع عمدًا.',
        'Ziehe mit den Buchungen nach PostgreSQL um, zähle die Anweisungen und leere den Pool mit Absicht.'),
]

QUIZ = spread([
    quiz('e', 'Why does an application keep a pool of open connections?', ['Making a connection takes longer than many questions', 'A database allows only one connection', 'It keeps the data in memory', 'Java cannot open connections by itself'], 0, 'Think of the greeting at the door.', 'A line has to be opened, the password checked and a process started. The pool does it once and lends the result. It stores no data, and a database accepts many connections.'),
    quiz('e', 'How do you search safely for a name that a stranger typed?', ['Pass it as a parameter', 'Put it between quotes in the SQL text', 'Remove all quotes from it first', 'Allow only short names'], 0, 'The command must be finished before the value arrives.', 'With a parameter the value is only compared and can never become a command. Quotes around it are exactly what the attack closes. Removing characters breaks names such as O\'Brien and still misses other tricks.'),
    quiz('e', 'What does Spring Data do with findByName in an interface?', ['It writes the query and the implementation at the start', 'It looks for a method with this name in the entity', 'It loads all rows and compares them in Java', 'Nothing, you have to implement it'], 0, 'The name is the query.', 'The name is taken apart and becomes a select with a condition. If a word is unknown, the application does not start. No row is compared in Java.'),
    quiz('e', 'A repository returns 100 orders. For each order the code reads its lazy lines. How many statements are sent?', ['101', '1', '100', '2'], 0, 'One for the list, and then?', 'One statement brings the orders, and each list costs one more. That is 1 + 100. With an entity graph it would be 1, and that is what many people expect without asking for it.'),
    quiz('m', 'A method without @Transactional loads a dish and changes its price. There is no error, but the table shows the old price. Why?', ['The object is detached, so nobody compares it with its copy', 'The price has no setter', 'PostgreSQL is slow in writing', 'The row is locked'], 0, 'Who comes back in the evening?', 'The context was closed after the find. The change happened in a normal object that was thrown away. A locked row would make the program wait or fail, and a committed value is visible at once.'),
    quiz('m', 'A transactional method writes a row and then throws an IOException. What happens with the row by default?', ['It stays, because a checked exception commits', 'It is taken back, because every exception rolls back', 'It stays until the next restart', 'The caller decides'], 0, 'The printer had no paper.', 'Only a RuntimeException or an Error leads to a rollback unless you add rollbackFor or change the default. Most people expect the second answer, and that is what makes this so dangerous.'),
    quiz('m', 'What is the best cure for a LazyInitializationException in a controller?', ['Load what is needed in a transactional service and return a record', 'Switch on open-in-view', 'Make every relation eager', 'Catch the exception'], 0, 'Decide inside, carry the result out.', 'A record has no empty promises. Open in view hides the question and holds connections longer. Eager relations load too much in every other place.'),
    quiz('m', 'You only want to show 500 names with a sum. What fits best?', ['A projection, with the sum in SQL', 'Entities with all lines, summed in Java', 'findAll in a loop', 'Entities with open-in-view'], 0, 'Will the objects be changed?', 'Nothing is changed, so nothing has to be watched or copied. Entities would work and would load every line only to throw it away after the sum.'),
    quiz('h', 'Two requests read seats = 10 and each writes 10 - 3. Both are transactional. What is in the row?', ['7, one booking is lost', '4, the transaction protects it', '10, both are rolled back', 'It depends on the pool'], 0, 'Two photos of the same list.', 'Each transaction is complete in itself, and the second write replaces the first. The usual isolation level read committed does not prevent this. A version or one update with a calculation does.'),
    quiz('h', 'What does @Version add to the update statement?', ['A condition that the version is still the one that was read', 'A lock on the row while the form is open', 'A copy of the old row', 'A retry'], 0, 'Only if nobody was faster.', 'The condition fits no row if somebody wrote in between, and Hibernate throws an exception. Nobody is locked out in advance, and the retry is your decision.'),
    quiz('h', 'The inner method joins the transaction and throws. The outer one catches the exception and returns normally. What follows?', ['An UnexpectedRollbackException at the commit', 'A commit of the outer work', 'Only the inner work is taken back', 'A deadlock'], 0, 'One office, one commit.', 'The shared transaction was marked as spoiled when the exception passed the inner proxy. To take back only the inner part, it would need REQUIRES_NEW, and a second connection.'),
    quiz('h', 'The log says: Connection is not available, request timed out. The database is nearly idle. What do you check first?', ['What slow things happen while a connection is held', 'Whether the pool can be set to 500', 'Whether the disk is full', 'Whether the tables need an index'], 0, 'Who stands in the rain talking to a friend?', 'An idle database with an empty pool means that the holders are waiting for something else, often another service. A larger pool only moves the wall. A missing index would keep the database busy.'),
])

CALC = [
    calc('e', 'A list has 40 orders, and the lazy lines of each are read. How many statements are sent?', '41', 'One more than the orders.', ['<span class="eq">1 + 40 = 41</span>']),
    calc('e', 'The database is 5 ms away. How many ms do these 41 statements spend on the road?', '205', 'Each statement is one trip.', ['<span class="eq">41 × 5 = 205 ms</span>', 'With one statement it would be 5 ms.']),
    calc('m', 'You set the batch size to 50 and load 420 orders. How many statements are sent in all?', '10', 'Round up to whole packets.', ['<span class="eq">420 / 50 = 8.4</span>, so 9 packets', '<span class="eq">1 + 9 = 10</span>']),
    calc('m', 'An order has 12 lines and 5 payments. Both lists are joined in one statement. How many rows come back for this order?', '60', 'Every line with every payment.', ['<span class="eq">12 × 5 = 60</span>', 'Loaded one after the other it would be 12 + 5 = 17 rows.']),
    calc('m', '80 requests arrive each second and each holds a connection for 25 ms. How many connections are in use on average?', '2', "Little's law, with seconds.", ['<span class="eq">25 ms = 0.025 s</span>', '<span class="eq">80 × 0.025 = 2</span>']),
    calc('h', 'The same 80 requests a second now call another service inside the transaction, and hold the connection for 425 ms. How many connections are in use on average?', '34', 'Only the time has changed.', ['<span class="eq">80 × 0.425 = 34</span>', 'A pool of 10 is far too small, although the database has the same work as before.']),
    calc('h', 'PostgreSQL allows 100 connections and keeps 3 of them for administrators. Each copy of your service has a pool of 8. During a rollout old and new copies run at the same time, so twice as many as usual. How many copies may the service have normally?', '6', 'First how many pools fit, then half of it.', ['<span class="eq">100 − 3 = 97</span>', '<span class="eq">97 / 8 = 12.1</span>, so 12 pools fit', '<span class="eq">12 / 2 = 6</span>']),
]

T = {
    'slug': 'java-spring-data', 'title': 'Data with JdbcClient and JPA in Spring Boot', 'short': 'Data: JdbcClient and JPA', 'emoji': '🗄️', 'module': MODULE, 'minutes': 95, 'added': '2026-12-25', 'spring': True,
    'lead': 'A map in memory forgets everything at night. This chapter gives your service a real PostgreSQL, first with SQL that you write and then with SQL that Hibernate writes for you. You will see why a change is stored without a save, how one page sends two hundred questions, how a failed sale leaves half a sale behind, and how two guests can both get the last seat.',
    'desc': 'Spring Boot 4.2 with PostgreSQL: JdbcClient and SQL injection, JPA entities, Spring Data repositories and derived queries, the persistence context and dirty checking, N+1 with entity graphs, batch fetching and projections, LazyInitializationException and open-in-view, pagination in Hibernate 7.4, @Transactional rollback rules, self calls and propagation, lost updates, @Version, atomic updates and HikariCP pool exhaustion. Every output comes from a real run.',
    'summary': 'A connection pool, JdbcClient and safe parameters, entities and repositories, the persistence context, N+1 and four repairs, lazy errors and pages, the traps of @Transactional, lost updates with @Version and one step updates, and an exhausted pool, with a lab, assignments and solutions.',
    'keywords': ['Spring Data JPA', 'JdbcClient', 'Hibernate 7', 'PostgreSQL', '@Transactional', 'N+1', 'LazyInitializationException', 'open-in-view', '@Version', 'optimistic locking', 'HikariCP', 'SQL injection', 'persistence context', 'dirty checking', '@EntityGraph'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
