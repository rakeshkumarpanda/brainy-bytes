# Chapter 42: caching. @Cacheable and the proxy, keys, @CacheEvict and @CachePut with transactions, Caffeine, Redis with JSON
# and expiry, stampedes with sync, and what happens when Redis is away. Checked in December 2026 with Boot 4.2.1,
# Spring Data Redis 4 and redis-server 7.0.15. The Redis examples need SPRING_REDIS_PORT, see SPRING.md.
# Every program runs while the page is built.
from kit import part, show, say, quiz, calc, panel, boot, mvn, start, curl, log, stop, shell
from springkit import MODULE, pom, app_main, spread

S = 'src/main/java/com/example/shop/'
U = 'src/test/java/com/example/shop/'
Y = 'src/main/resources/application.yaml'
WEB = ['spring-boot-starter-webmvc', 'spring-boot-starter-cache']
POM = pom('shop', WEB)
CPOM = pom('shop', WEB + ['com.github.ben-manes.caffeine:caffeine', 'spring-boot-starter-actuator'])
RPOM = pom('shop', WEB + ['spring-boot-starter-data-redis'])
MAIN = app_main('com.example.shop', 'ShopApplication', '\nimport org.springframework.cache.annotation.EnableCaching;', '\n@EnableCaching')
NAME = 'spring:\n  application:\n    name: shop\n'
BOOK = '''package com.example.shop;

import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

@Service
public class PriceBook {

    public record Price(String dish, int rupees) {}

    @Cacheable("prices")
    public Price price(String dish) {
        System.out.println("working out the price of " + dish);
        try { Thread.sleep(500); } catch (InterruptedException e) { throw new IllegalStateException(e); }
        return new Price(dish, 40 + 10 * dish.length());
    }
}
'''
CTRL = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final PriceBook book;

    public ShopController(PriceBook book) {
        this.book = book;
    }

    @GetMapping("/prices/{dish}")
    public String price(@PathVariable String dish) {
        long begin = System.nanoTime();
        var price = book.price(dish);
        return price.rupees() + " rupees, " + (System.nanoTime() - begin) / 1_000_000 + " ms";
    }
}
'''
SELFB = BOOK.replace('''        return new Price(dish, 40 + 10 * dish.length());
    }
''', '''        return new Price(dish, 40 + 10 * dish.length());
    }

    public int total(String... dishes) {
        int sum = 0;
        for (String dish : dishes) sum += price(dish).rupees();
        return sum;
    }
''')
SELFC = CTRL.replace('''    @GetMapping("/prices/{dish}")''', '''    @GetMapping("/total")
    public String total() {
        long begin = System.nanoTime();
        int sum = book.total("Idli", "Idli", "Idli");
        return sum + " rupees, " + (System.nanoTime() - begin) / 1_000_000 + " ms";
    }

    @GetMapping("/prices/{dish}")''')
MIX = '''package com.example.shop;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

@Service
public class Desk {

    private final HttpServletRequest request;

    public Desk(HttpServletRequest request) {
        this.request = request;
    }

    @Cacheable("offers")
    public String offer(String dish) {
        return dish + ", with 20 percent off for " + request.getHeader("X-Guest");
    }

    @Cacheable("safe-offers")
    public String offer(String dish, String guest) {
        return dish + ", with 20 percent off for " + guest;
    }

    @Cacheable("dishes")
    public int price(String dish) {
        return 90;
    }

    @Cacheable("dishes")
    public String recipe(String dish) {
        return "rice, lentils, patience";
    }
}
'''
MIXC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final Desk desk;

    public ShopController(Desk desk) {
        this.desk = desk;
    }

    @GetMapping("/offers/{dish}")
    public String offer(@PathVariable String dish) {
        return desk.offer(dish);
    }

    @GetMapping("/safe-offers/{dish}")
    public String offer(@PathVariable String dish, @RequestHeader("X-Guest") String guest) {
        return desk.offer(dish, guest);
    }

    @GetMapping("/dishes/{dish}")
    public String both(@PathVariable String dish) {
        try {
            return desk.price(dish) + " rupees, " + desk.recipe(dish);
        } catch (ClassCastException e) {
            return "ClassCastException: a price came back where a recipe was expected";
        }
    }
}
'''
CHB = '''package com.example.shop;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.cache.annotation.*;
import org.springframework.stereotype.Service;

@Service
@CacheConfig(cacheNames = "prices")
public class PriceBook {

    private final Map<String, Integer> table = new ConcurrentHashMap<>(Map.of("Idli", 80, "Vada", 60));

    @Cacheable
    public Integer price(String dish) {
        System.out.println("reading the table for " + dish);
        return table.get(dish);
    }

    public void changeOnly(String dish, int rupees) {
        table.put(dish, rupees);
    }

    @CacheEvict(key = "#dish")
    public void changeAndForget(String dish, int rupees) {
        table.put(dish, rupees);
    }

    @CachePut(key = "#dish")
    public Integer changeAndRemember(String dish, int rupees) {
        table.put(dish, rupees);
        return rupees;
    }

    @CacheEvict(allEntries = true)
    public void forgetAll() {}
}
'''
CHC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final PriceBook book;

    public ShopController(PriceBook book) {
        this.book = book;
    }

    @GetMapping("/prices/{dish}")
    public Integer price(@PathVariable String dish) {
        return book.price(dish);
    }

    @PutMapping("/prices/{dish}/{way}/{rupees}")
    public void change(@PathVariable String dish, @PathVariable String way, @PathVariable int rupees) {
        switch (way) {
            case "only" -> book.changeOnly(dish, rupees);
            case "forget" -> book.changeAndForget(dish, rupees);
            default -> book.changeAndRemember(dish, rupees);
        }
    }
}
'''
CAFY = NAME + '''  cache:
    cache-names: prices
    caffeine:
      spec: maximumSize=2,expireAfterWrite=2s,recordStats
management:
  endpoints:
    web:
      exposure:
        include: metrics
'''
FASTB = BOOK.replace("        try { Thread.sleep(500); } catch (InterruptedException e) { throw new IllegalStateException(e); }\n", '')
JSON = '''package com.example.shop;

import org.springframework.boot.cache.autoconfigure.RedisCacheManagerBuilderCustomizer;
import org.springframework.context.annotation.*;
import org.springframework.data.redis.cache.RedisCacheConfiguration;
import org.springframework.data.redis.serializer.*;

@Configuration
public class CacheConfig {

    @Bean
    RedisCacheConfiguration asJson() {
        return RedisCacheConfiguration.defaultCacheConfig()
                .prefixCacheNameWith("shop:v1:")
                .entryTtl(java.time.Duration.ofMinutes(10))
                .serializeValuesWith(RedisSerializationContext.SerializationPair.fromSerializer(
                        new JacksonJsonRedisSerializer<>(PriceBook.Price.class)));
    }
}
'''.replace('import org.springframework.boot.cache.autoconfigure.RedisCacheManagerBuilderCustomizer;\n', '')
CROWDB = '''package com.example.shop;

import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

@Service
public class PriceBook {

    private final AtomicInteger work = new AtomicInteger();

    @Cacheable("plain")
    public int plain(String dish) {
        return calculate();
    }

    @Cacheable(cacheNames = "patient", sync = true)
    public int patient(String dish) {
        return calculate();
    }

    public int workedOut() {
        return work.getAndSet(0);
    }

    private int calculate() {
        work.incrementAndGet();
        try { Thread.sleep(300); } catch (InterruptedException e) { throw new IllegalStateException(e); }
        return 80;
    }
}
'''
CROWDR = '''package com.example.shop;

import java.util.concurrent.*;
import java.util.function.ToIntFunction;
import org.springframework.boot.CommandLineRunner;
import org.springframework.stereotype.Component;

@Component
public class Crowd implements CommandLineRunner {

    private final PriceBook book;

    public Crowd(PriceBook book) {
        this.book = book;
    }

    @Override
    public void run(String... args) throws Exception {
        send("plain  ", book::plain);
        send("patient", book::patient);
    }

    void send(String name, ToIntFunction<String> question) throws Exception {
        long begin = System.nanoTime();
        try (var guests = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 50; i++) guests.submit(() -> question.applyAsInt("Idli"));
        }
        System.out.printf("%s  50 guests at once, worked out %d times, all served after %d ms%n", name, book.workedOut(), (System.nanoTime() - begin) / 1_000_000);
    }
}
'''
CALM = '''package com.example.shop;

import org.springframework.cache.annotation.CachingConfigurer;
import org.springframework.cache.interceptor.*;
import org.springframework.context.annotation.Configuration;

@Configuration
public class CalmCache implements CachingConfigurer {

    @Override
    public CacheErrorHandler errorHandler() {
        return new LoggingCacheErrorHandler();
    }
}
'''
STRB = BOOK.replace('public record Price(String dish, int rupees) {}', 'public record Price(String dish, int rupees) implements java.io.Serializable {}')
UNLESS = '''package com.example.shop;

import java.util.concurrent.atomic.AtomicInteger;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

@Service
public class StockBook {

    private final AtomicInteger delivered = new AtomicInteger();

    @Cacheable(cacheNames = "stock", unless = "#result == 0")
    public int left(String dish) {
        int left = 6 * delivered.getAndIncrement();
        System.out.println("asking the supplier for " + dish + ", he has " + left);
        return left;
    }
}
'''
UNLC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final StockBook book;

    public ShopController(StockBook book) {
        this.book = book;
    }

    @GetMapping("/stock/{dish}")
    public int left(@PathVariable String dish) {
        return book.left(dish);
    }
}
'''
CTEST = '''package com.example.shop;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.cache.CacheManager;
import org.springframework.cache.annotation.EnableCaching;
import org.springframework.cache.concurrent.ConcurrentMapCacheManager;
import org.springframework.context.annotation.*;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.context.junit.jupiter.SpringJUnitConfig;

@SpringJUnitConfig
class PriceBookTest {

    @Configuration
    @EnableCaching
    @Import(PriceBook.class)
    static class Small {
        @Bean CacheManager caches() { return new ConcurrentMapCacheManager(); }
    }

    @Autowired PriceBook book;
    @Autowired CacheManager caches;
    @MockitoBean PriceTable table;

    @BeforeEach
    void forget() {
        caches.getCache("prices").clear();
    }

    @Test
    void the_second_question_does_not_reach_the_table() {
        when(table.find("Idli")).thenReturn(80);
        assertThat(book.price("Idli")).isEqualTo(80);
        assertThat(book.price("Idli")).isEqualTo(80);
        verify(table, times(1)).find("Idli");
    }

    @Test
    void after_a_change_the_table_is_asked_again() {
        when(table.find("Idli")).thenReturn(80, 90);
        book.price("Idli");
        book.change("Idli", 90);
        assertThat(book.price("Idli")).isEqualTo(90);
    }
}
'''
TABLE = '''package com.example.shop;

public interface PriceTable {
    int find(String dish);
    void save(String dish, int rupees);
}
'''
TBOOK = '''package com.example.shop;

import org.springframework.cache.annotation.*;
import org.springframework.stereotype.Service;

@Service
public class PriceBook {

    private final PriceTable table;

    public PriceBook(PriceTable table) {
        this.table = table;
    }

    @Cacheable("prices")
    public int price(String dish) {
        return table.find(dish);
    }

    @CacheEvict(cacheNames = "prices", key = "#dish")
    public void change(String dish, int rupees) {
        table.save(dish, rupees);
    }
}
'''
SPREAD = '''package com.example.shop;

import java.time.Duration;
import java.util.concurrent.ThreadLocalRandom;
import org.springframework.boot.cache.autoconfigure.RedisCacheManagerBuilderCustomizer;
import org.springframework.context.annotation.*;
import org.springframework.data.redis.cache.*;

@Configuration
public class CacheConfig {

    @Bean
    RedisCacheManagerBuilderCustomizer lifetimes() {
        return caches -> caches
                .withCacheConfiguration("prices", RedisCacheConfiguration.defaultCacheConfig()
                        .entryTtl((key, value) -> Duration.ofSeconds(ThreadLocalRandom.current().nextLong(540, 661))))
                .withCacheConfiguration("offers", RedisCacheConfiguration.defaultCacheConfig().entryTtl(Duration.ofSeconds(30)));
    }
}
'''
TWOB = '''package com.example.shop;

import org.springframework.cache.annotation.Cacheable;
import org.springframework.stereotype.Service;

@Service
public class PriceBook {

    @Cacheable("prices")
    public Integer price(String dish) {
        return 40 + 10 * dish.length();
    }

    @Cacheable("offers")
    public String offer(String dish) {
        return dish + ", 20 percent off";
    }
}
'''
TWOC = '''package com.example.shop;

import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final PriceBook book;

    public ShopController(PriceBook book) {
        this.book = book;
    }

    @GetMapping("/fill")
    public String fill() {
        for (String dish : new String[]{"Idli", "Vada", "Dosa", "Upma", "Pongal"}) book.price(dish);
        book.offer("Idli");
        return "filled";
    }
}
'''
GHOST = '''package com.example.shop;

import org.springframework.cache.annotation.*;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

@Service
public class PriceBook {

    private final JdbcClient db;

    public PriceBook(JdbcClient db) {
        this.db = db;
    }

    @Cacheable("prices")
    public Integer price(String dish) {
        return db.sql("select rupees from price where dish = ?").param(dish).query(Integer.class).single();
    }

    @CachePut(cacheNames = "prices", key = "#dish")
    public Integer change(String dish, int rupees) {
        db.sql("update price set rupees = ? where dish = ?").params(rupees, dish).update();
        return rupees;
    }
}
'''
MENU = '''package com.example.shop;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class NewMenu {

    private final PriceBook book;

    public NewMenu(PriceBook book) {
        this.book = book;
    }

    @Transactional
    public void introduce() {
        book.change("Idli", 95);
        throw new IllegalStateException("the printer for the menu is broken");
    }
}
'''
GC = '''package com.example.shop;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.web.bind.annotation.*;

@RestController
public class ShopController {

    private final PriceBook book;
    private final NewMenu menu;
    private final JdbcClient db;

    public ShopController(PriceBook book, NewMenu menu, JdbcClient db) {
        this.book = book;
        this.menu = menu;
        this.db = db;
    }

    @PostMapping("/menu")
    public String menu() {
        try {
            menu.introduce();
            return "done";
        } catch (IllegalStateException e) {
            return e.getMessage();
        }
    }

    @GetMapping("/idli")
    public String idli() {
        return "guest sees " + book.price("Idli") + ", table says " + db.sql("select rupees from price where dish = 'Idli'").query(Integer.class).single();
    }
}
'''
AWARE = '''package com.example.shop;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.CacheManager;
import org.springframework.cache.concurrent.ConcurrentMapCacheManager;
import org.springframework.cache.transaction.TransactionAwareCacheManagerProxy;
import org.springframework.context.annotation.*;

@Configuration
public class CacheConfig {

    @Bean
    CacheManager caches(@Value("${shop.wait-for-commit:false}") boolean wait) {
        var caches = new ConcurrentMapCacheManager();
        return wait ? new TransactionAwareCacheManagerProxy(caches) : caches;
    }
}
'''
B = {'pom.xml': POM, S + 'ShopApplication.java': MAIN, Y: NAME}
P = lambda d: curl(f'-s localhost:8080/prices/{d}')
HANG = "for i in 1 2; do curl -s -o /dev/null -w '%{http_code} after %{time_total} s\\n' localhost:8080/prices/Idli; done"
CODES = {
    'first': boot({**B, S + 'PriceBook.java': BOOK, S + 'ShopController.java': CTRL}, [mvn(), start(keep='Started'), P('Idli'), P('Idli'), P('Vada'), log(keep='^working'), stop(keep='^$')], 'A price that takes half a second', keep=[S + 'PriceBook.java', S + 'ShopApplication.java'],
        notes={S + 'PriceBook.java': [('@Cacheable("prices")', 'Look into the cache with the name prices first. Run the method only if nothing is there.'), ('working out', 'So that we can see when the method really runs.'), ('Thread.sleep(500)', 'Stands for a slow question to somebody else.')], S + 'ShopApplication.java': [('@EnableCaching', 'Switches the annotations on. Without it they do nothing, and nobody tells you.')]}),
    'self': boot({**B, S + 'PriceBook.java': SELFB, S + 'ShopController.java': SELFC}, [mvn(), start(keep='Started'), curl('-s localhost:8080/total'), log(keep='^working'), stop(keep='^$')], 'The same price three times, from inside', keep=[]),
    'keys': boot({**B, S + 'Desk.java': MIX, S + 'ShopController.java': MIXC}, [mvn(), start(keep='Started'), curl("-s -H 'X-Guest: Asha' localhost:8080/offers/Idli"), curl("-s -H 'X-Guest: Ravi' localhost:8080/offers/Idli"), curl("-s -H 'X-Guest: Asha' localhost:8080/safe-offers/Idli"), curl("-s -H 'X-Guest: Ravi' localhost:8080/safe-offers/Idli"), curl('-s localhost:8080/dishes/Idli'), stop(keep='^$')],
        'Two ways to get somebody else\'s answer', keep=[S + 'Desk.java'],
        notes={S + 'Desk.java': [('String offer(String dish) {', 'The key is the dish. The method also uses the guest, and the cache does not know it.'), ('String offer(String dish, String guest)', 'Both are parameters, so both are part of the key.'), ('int price(String dish)', 'Key Idli in the cache dishes.'), ('String recipe(String dish)', 'Key Idli in the same cache.')]}),
    'change': boot({**B, S + 'PriceBook.java': CHB, S + 'ShopController.java': CHC}, [mvn(), start(keep='Started'), P('Idli'), curl('-s -X PUT localhost:8080/prices/Idli/only/85'), P('Idli'), curl('-s -X PUT localhost:8080/prices/Idli/forget/90'), P('Idli'), curl('-s -X PUT localhost:8080/prices/Idli/remember/95'), P('Idli'), log(keep='^reading'), stop(keep='^$')],
        'Three ways to change a price', keep=[S + 'PriceBook.java'],
        notes={S + 'PriceBook.java': [('@CacheConfig', 'The name of the cache for the whole class.'), ('public void changeOnly', 'The table changes, the cache does not know.'), ('@CacheEvict(key = "#dish")', 'After the method the entry is thrown away. The method has two parameters, so the key must be named.'), ('@CachePut(key = "#dish")', 'The method always runs, and its result goes into the cache.'), ('allEntries = true', 'Empty the whole cache.')]}),
    'ghost': boot({'pom.xml': pom('shop', WEB + ['spring-boot-starter-jdbc', 'org.postgresql:postgresql::runtime']), S + 'ShopApplication.java': MAIN, S + 'PriceBook.java': GHOST, S + 'NewMenu.java': MENU, S + 'ShopController.java': GC, S + 'CacheConfig.java': AWARE,
        Y: '''spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/shop
    username: app
    password: secret
  sql:
    init:
      mode: always
''', 'src/main/resources/schema.sql': "drop table if exists price;\ncreate table price (dish text primary key, rupees int not null);\ninsert into price values ('Idli', 80);\n"},
        [mvn(), start(keep='Started'), curl('-s -X POST localhost:8080/menu'), curl('-s localhost:8080/idli'), stop(keep='^$'), start('--shop.wait-for-commit=true', keep='Started'), curl('-s -X POST localhost:8080/menu'), curl('-s localhost:8080/idli'), stop(keep='^$')], 'A price that never existed', keep=[S + 'PriceBook.java', S + 'NewMenu.java', S + 'CacheConfig.java'], pg='shop',
        notes={S + 'NewMenu.java': [('book.change("Idli", 95)', 'The table is changed inside our transaction. The cache is changed at once.'), ('throw new', 'Everything in the table is taken back.')], S + 'CacheConfig.java': [('new TransactionAwareCacheManagerProxy', 'Keep changes to the cache back until the transaction is committed. If it is rolled back, forget them.')]}),
    'caffeine': boot({'pom.xml': CPOM, S + 'ShopApplication.java': MAIN, Y: CAFY, S + 'PriceBook.java': FASTB, S + 'ShopController.java': CTRL},
        [mvn(), start(keep='Started'), P('Idli'), P('Idli'), shell('for d in Vada Dosa Upma; do curl -s localhost:8080/prices/$d > /dev/null; done; sleep 0.3'), shell("curl -s localhost:8080/actuator/metrics/cache.size | jq '.measurements[0].value'"), shell('sleep 2.2'), P('Upma'), log(keep='^working'),
         shell("curl -s 'localhost:8080/actuator/metrics/cache.gets?tag=result:hit' | jq '.measurements[0].value'"), shell("curl -s 'localhost:8080/actuator/metrics/cache.gets?tag=result:miss' | jq '.measurements[0].value'"), stop(keep='^$')], 'A small cache that forgets', keep=[Y]),
    'jdk': boot({'pom.xml': RPOM, S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': BOOK, S + 'ShopController.java': CTRL}, [mvn(), start(keep='Started'), curl('-s localhost:8080/prices/Idli'), log(keep='with root cause|^java.io.NotSer'), stop(keep='^$')], 'The first try with Redis', keep=[], redis=True),
    'serial': boot({'pom.xml': RPOM, S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': STRB, S + 'ShopController.java': CTRL}, [mvn(), start(keep='Started'), P('Idli'), shell('redis-cli --no-raw get prices::Idli | cut -c1-150'), shell('redis-cli ttl prices::Idli'), stop(keep='^$')], 'The second try, with implements Serializable', keep=[], redis=True),
    'redis': boot({'pom.xml': RPOM, S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': BOOK, S + 'ShopController.java': CTRL, S + 'CacheConfig.java': JSON},
        [mvn(), start(keep='Started'), P('Idli'), P('Idli'), shell("redis-cli keys '*'"), shell("redis-cli get shop:v1:prices::Idli"), shell('redis-cli ttl shop:v1:prices::Idli'), stop(keep='^$'), start(keep='Started'), P('Idli'), log(keep='^working'), stop(keep='^$')], 'The board on the wall', keep=[S + 'CacheConfig.java'], redis=True,
        notes={S + 'CacheConfig.java': [('RedisCacheConfiguration asJson', 'A bean of this type replaces the settings below spring.cache.redis.'), ('prefixCacheNameWith', 'Other programs use the same Redis. The version helps when the record changes.'), ('entryTtl', 'Every entry disappears after ten minutes.'), ('JacksonJsonRedisSerializer', 'Write the values as JSON, and read them back as this record.')]}),
    'crowd': boot({'pom.xml': pom('shop', ['spring-boot-starter-cache']), S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': CROWDB, S + 'Crowd.java': CROWDR}, [mvn(), start(wait_exit=True, keep='guests at once')], 'Fifty guests ask in the same moment', keep=[S + 'PriceBook.java'],
        notes={S + 'PriceBook.java': [('@Cacheable("plain")', 'Everybody who finds nothing starts to work.'), ('sync = true', 'The first one works, the others with the same key wait for him.')]}),
    'down': boot({'pom.xml': RPOM, S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': BOOK, S + 'ShopController.java': CTRL, S + 'CacheConfig.java': JSON},
        [mvn(), start(keep='Started'), P('Idli'), shell('redis-cli client pause 4000 all'), shell(HANG), stop(keep='^$'), shell('redis-cli client unpause'), start('--spring.data.redis.timeout=200ms', keep='Started'), shell('redis-cli client pause 4000 all'), shell(HANG), log(keep='^[a-z].*Timeout.*Exception'), stop(keep='^$'), shell('redis-cli client unpause')], 'Redis stops answering for four seconds', keep=[], redis=True),
    'calm': boot({'pom.xml': RPOM, S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': BOOK, S + 'ShopController.java': CTRL, S + 'CacheConfig.java': JSON, S + 'CalmCache.java': CALM},
        [mvn(), start('--spring.data.redis.timeout=200ms', keep='Started'), P('Idli'), shell('redis-cli client pause 4000 all'), shell(HANG), log(keep='WARN'), stop(keep='^$'), shell('redis-cli client unpause')], 'The shop works without the board', keep=[S + 'CalmCache.java'], redis=True),
    'sol-unless': boot({**B, S + 'StockBook.java': UNLESS, S + 'ShopController.java': UNLC}, [mvn(), start(keep='Started'), curl('-s localhost:8080/stock/Idli'), curl('-s localhost:8080/stock/Idli'), curl('-s localhost:8080/stock/Idli'), log(keep='^asking'), stop(keep='^$')], 'Do not remember a zero', keep=[S + 'StockBook.java']),
    'sol-test': boot({'pom.xml': pom('shop', WEB + ['org.springframework.boot:spring-boot-starter-webmvc-test::test']), S + 'ShopApplication.java': MAIN, S + 'PriceTable.java': TABLE, S + 'PriceBook.java': TBOOK, U + 'PriceBookTest.java': CTEST}, [mvn('test', keep=r'^\[(?:INFO|ERROR)\] Tests run:.* -- in ')], 'Does the cache really work', keep=[S + 'PriceBook.java', U + 'PriceBookTest.java']),
    'sol-spread': boot({'pom.xml': RPOM, S + 'ShopApplication.java': MAIN, Y: NAME, S + 'PriceBook.java': TWOB, S + 'ShopController.java': TWOC, S + 'CacheConfig.java': SPREAD}, [mvn(), start(keep='Started'), curl('-s localhost:8080/fill'), shell('for k in $(redis-cli --scan | sort); do echo "$k $(redis-cli ttl $k)"; done'), stop(keep='^$')], 'Two lifetimes, and none of them exact', keep=[S + 'CacheConfig.java'], redis=True),
}

DG = {
    'lookup': {'t': 'A question on its way through two memories', 'w': 900, 'h': 330, 'mw': 540,
        'n': [['guest', 20, 30, 180, 60, 'guest', {'c': 1, 'sub': 'price of idli'}],
              ['own', 250, 30, 180, 60, 'own memory', {'c': 2, 'sub': 'Caffeine, 30 seconds'}],
              ['redis', 480, 30, 180, 60, 'Redis', {'c': 3, 'sub': 'for all copies, 10 min'}],
              ['table', 710, 30, 170, 60, 'table', {'c': 4, 'sub': 'the truth'}],
              ['put2', 480, 190, 180, 60, 'keep a copy', {'c': 3, 'sub': 'for all copies'}],
              ['put1', 250, 190, 180, 60, 'keep a copy', {'c': 2, 'sub': 'for this copy'}],
              ['ans', 20, 190, 180, 60, 'answer', {'c': 1, 'sub': '80 rupees'}]],
        'e': [['guest', 'own', {'id': 'a'}], ['own', 'redis', {'id': 'b', 'l': 'miss'}], ['redis', 'table', {'id': 'c', 'l': 'miss'}], ['table', 'put2', {'id': 'd'}], ['put2', 'put1', {'id': 'e'}], ['put1', 'ans', {'id': 'f'}]],
        'st': [[['guest'], 'A guest asks for the price of idli.'],
               [['own', 'a'], 'The service looks into its own memory first. This takes less than a thousandth of a millisecond.'],
               [['redis', 'b'], 'Nothing there. The next place is Redis, a journey through the network of about a millisecond.'],
               [['table', 'c'], 'Nothing there either, so the table has to work. Only the table knows the truth.'],
               [['put2', 'd'], 'On the way back a copy stays in Redis. The other copies of the service will find it.'],
               [['put1', 'e'], 'A second copy stays in the own memory, for a shorter time.'],
               [['ans', 'f'], 'The guest has his answer. The next one who asks here gets it from the first place.']]},
}

PARTS = [
    part('first', '🗒️', 'Remember the answer: @Cacheable', '''
<p>A guest asks the waiter what the fish costs today. The waiter does not know, walks to the kitchen, asks the cook and comes back. Two minutes later the next guest asks the same thing. A new waiter walks again. An experienced one has written the price on his pad and answers at once. The pad is small and the prices may change, so he has to think about what he writes down and when he crosses it out. But he has saved most of his way.</p>
<p>A <b>cache</b> is such a pad. It keeps the result of slow work so that the next one who asks gets it quickly. If the answer is there, one speaks of a <b>hit</b>, otherwise of a <b>miss</b>. When caching is worth it at all and which kinds exist is told in the System Design chapter on caching, which you can read beside this one. Here we look at what Spring does for you, and at the places where people get hurt.</p>
<h3>One line above the method</h3>
<p>Our price book takes half a second for a price, because it asks somebody else. You put <code>@Cacheable</code> on the method and name a cache. On the main class <code>@EnableCaching</code> switches everything on. The starter is called <code>spring-boot-starter-cache</code>.</p>
[[first]]
<p>The first question for idli took about 500 ms and the second practically none. The log has only one line for idli. The method did not run faster the second time, it did not run at all. Vada is another question, so it needed its own 500 ms.</p>
<p>You know from <code>@Transactional</code> how this works. The controller does not hold your object but a <b>proxy</b> in front of it. When it calls <code>price("Idli")</code>, the proxy forms a <b>key</b> from the parameters, here simply the text Idli. It looks into the cache with the name <code>prices</code>. If there is an entry, it returns it. If not, it calls your method, stores the result and returns it.</p>
<h3>From inside the pad is not there</h3>
<p>Since the proxy does the work, the well known trap exists here as well. We add a method <code>total</code> to the price book, which calls <code>price("Idli")</code> three times in the same class.</p>
[[self]]
<p>It took one and a half seconds, and the price was worked out three times. A call within the class goes straight to your object and never passes the proxy. No warning appears. If a cache seems to do nothing, look at this first, and then at whether <code>@EnableCaching</code> is there. The remedy is the same as for transactions in chapter 5. Move the slow method into a class of its own.</p>
<h3>Play the waiter</h3>
<p>So far our cache keeps everything for ever. A real one has a limited number of places, and its entries have a lifetime. In the animation it has two places. Before you press Play, go through the seven questions on paper and write down which ones are hits.</p>
<div class="viz" data-viz="jlhit"></div>
<p>There were only two hits in seven questions. Dosa took the place of vada, and vada was asked for right afterwards. The entry for idli was too old at the end. Now give it three places and a lifetime of ten seconds. The rate goes up to four of seven. This is the whole craft of caching in a small picture: enough places, a lifetime that fits, and guests who repeat themselves.</p>
<h3>Work out the gain by hand</h3>
<p>Take a menu page that shows 20 prices, and each price takes 500 ms to work out.</p>
<ol>
<li>Without a cache one page takes 20 × 500 ms = 10 seconds. Nobody waits that long.</li>
<li>With a cache the first guest of the day still pays these 10 seconds. All 20 questions are misses.</li>
<li>The second guest pays almost nothing, since all 20 are hits.</li>
<li>If 1,000 guests come in a day and an entry lives for the whole day, the method runs 20 times instead of 20,000 times.</li>
</ol>
<p>The second line is the one that people forget. The cache has made the shop fast for 999 guests, and for one it is as bad as before. If that one is your boss in the morning, you will hear about it. Either the work itself has to become quicker, or the program asks for the 20 prices once at its start, before the first guest comes. This is called <b>warming</b> the cache.</p>
<h3>What Spring uses as a pad</h3>
<p>Spring itself does not store anything. It has an interface, the <code>CacheManager</code>, and behind it can stand different things. If you add no further library, Boot takes a simple map in the memory of your program. It is good for trying things out and unsuitable for a service that runs for weeks, because it has no limit and never forgets. If Caffeine is on the classpath, Boot takes it, and with the starter for Redis it takes Redis. Your annotations stay the same in all cases. With <code>spring.cache.type: none</code> you switch the storing off, which helps when you want to find out whether an error comes from the cache.</p>
<h3>What is worth remembering</h3>
<p>Calculate before you add the annotation. If a price is asked for 100 times a minute and changes once a day, nearly every guest can be served from memory. If each guest asks for his own order, once, then every question is a miss, and the cache only makes it slower. And if a query is slow because an index is missing, repair the query first. A cache would hide the problem for all guests except the first one, and after each restart it would be back. A common belief is that a cache makes a method faster. The method is as slow as before. It is called less often, and some guest always pays the full price.</p>
''', kw=['@Cacheable', '@EnableCaching', 'spring-boot-starter-cache', 'CacheManager', 'cache hit', 'cache miss', 'self invocation', 'proxy', 'ConcurrentMapCacheManager', 'spring.cache.type', 'hit rate', 'LRU', 'cache abstraction']),

    part('keys', '🔑', 'The key decides who gets what', '''
<p>In a cloakroom you hand in your coat and get a number. When you come back, you show the number and get what hangs there. The person behind the counter does not look at your face. If two coats hang under the same number, somebody goes home in the wrong one. He may not even notice until he puts his hand into the pocket and finds the keys to a stranger's flat.</p>
<p>The key of a cache is this number. It is the only thing the cache looks at. By default Spring takes the parameters of the method. With one parameter it is the parameter itself, with several it is all of them together, and without any it is one fixed key. The name of the method is not part of it. From this simple rule follow two mistakes, and one of them can end in the newspaper.</p>
<h3>Two mistakes in one class</h3>
<p>The first method <code>offer</code> takes the dish as a parameter and reads the name of the guest from the request. The second one takes both as parameters. Then there are two methods that share a cache with the name <code>dishes</code>.</p>
[[keys]]
<p>Asha asked first and got her offer. Then Ravi asked for the same dish and read <i>with 20 percent off for Asha</i>. The key was only <code>Idli</code>, so the cache had an answer for him. The method was never asked, so it could not notice that somebody else stood there. With the second form each of them got his own offer, since the guest was now part of the key.</p>
<p>The last answer shows the other mistake. <code>price("Idli")</code> stored the number 90 in the cache <code>dishes</code>. Then <code>recipe("Idli")</code> looked into the same cache with the same key, found the 90 and could not turn it into a text. This one at least is loud. If both methods had returned a text, the guest would have read a price where the recipe should be. Give each method a cache of its own, and this cannot happen.</p>
<h3>It happened to a big shop</h3>
<p>On 25 December 2015 the shop of the games platform Steam showed people the pages of strangers for about an hour and a half. During an attack that flooded the shop with requests, a new configuration for a cache in front of the shop had been put in place. It also stored pages of customers who were logged in. According to the <a href="https://store.steampowered.com/news/19852">company</a> the pages of about 34,000 people could have been seen by others, some with mail address, billing address and the last two digits of a credit card. Nobody had broken in. The pad had simply kept the wrong things under too short a number.</p>
<p>Find out for yourself which parts a key needs. The answers in the animation depend on the dish, the guest and the language.</p>
<div class="viz" data-viz="jlkey"></div>
<h3>Follow two guests by hand</h3>
<p>Asha asks for idli in English, and then Ravi asks for idli in German. The key is only the dish and the guest.</p>
<ol>
<li>Asha's key is (Idli, Asha). It is new, so the method runs, and the English text is stored.</li>
<li>Ravi's key is (Idli, Ravi). It is new as well, and the German text is stored. So far everything is right.</li>
<li>Asha changes the language of her page to German and asks again. Her key is (Idli, Asha), as before.</li>
<li>The entry is there. She gets the English text, although her page is German now.</li>
</ol>
<p>With two testers who never change the language this mistake would not have been found. A key that is too small does not fail for everybody. It fails for those who come second and are a little different, and they usually think that they did something wrong.</p>
<h3>A test for every key</h3>
<p>Before you put <code>@Cacheable</code> on a method, read its body line by line and write down everything that can change the result. Typical things that are forgotten:</p>
<ol>
<li>the logged in person and his roles, which come from the <code>SecurityContext</code> and not from a parameter</li>
<li>the language, which comes from the request</li>
<li>the customer, if your program serves several companies from one database</li>
<li>today's date, for a method with <code>LocalDate.now()</code> inside</li>
<li>the page number and the order of sorting</li>
</ol>
<p>Whatever is on your list must become a parameter. This is better than a complicated expression in the annotation. The method becomes honest, and it is easier to test. If you find that the guest is on the list, stop and think again. Data of single people have few hits, and a mistake with them is a leak. It is often the best decision not to cache them at all.</p>
<h3>Choosing the key yourself</h3>
<p>Sometimes the default takes too much. A method <code>price(String dish, Logger log)</code> would have the logger in its key. With <code>key = "#dish"</code> you choose the parameters by name. The text is in the expression language of Spring, and you can go into an object, as in <code>key = "#order.customerId"</code>. Two further attributes decide whether anything happens at all. <code>condition = "#dish.length() &lt; 30"</code> is checked before the call and decides whether the cache is used. <code>unless = "#result == null"</code> is checked afterwards and decides whether the result is stored. One of the assignments uses it.</p>
<p>A key that consists of an object needs correct <code>equals</code> and <code>hashCode</code>. Records have them. A class without them makes a new key for each object. Then there is never a hit, and the cache grows with every request, which is a slow leak. A key made from free text that guests type in grows without an end too. An attacker could fill your memory with a million invented names. A limited number of places protects you, and it comes in the part after next.</p>
<h3>The object in the cache is shared</h3>
<p>One more thing concerns caches in your own memory. They do not store a copy. They store your object. If the method returns a list and one of the callers sorts it or removes something, it is changed for everybody who asks afterwards. Return records and <code>List.copyOf(...)</code> from cached methods. The mistake is hard to find, since it depends on who came first. With Redis it does not occur, because there everything is turned into text, and that has other surprises.</p>
''', kw=['cache key', 'key generator', 'SimpleKey', 'key = "#dish"', 'condition', 'unless', 'SpEL', 'data leak', 'Steam 2015', 'SecurityContext', 'tenant', 'ClassCastException', 'mutable cached object', 'List.copyOf', 'cache per method']),

    part('change', '🧽', 'When the truth changes: evict, put and the commit', '''
<p>At noon the cook decides that the fish costs more today. He tells the cashier, who changes the list. But the waiter still has the old price on his pad and goes on telling it to the guests. At the till there is a quarrel. Somebody should have told the waiter to cross out his line. This sounds easy, and in a small house it is. In a large one it becomes the hardest part of the whole subject.</p>
<p>An old answer in a cache is called <b>stale</b>. There are two ways to deal with it. You can remove or replace the entry when the truth changes. Or you can give each entry a lifetime, so that the mistake ends by itself. We begin with the first way.</p>
<h3>Forget or replace</h3>
<p><code>@CacheEvict</code> throws an entry away after the method has run. <code>@CachePut</code> always runs the method and stores its result under the key. The price book has a small table in memory, and three ways to change a price.</p>
[[change]]
<p>Go through it with the log beside you. The first question read the table and stored 80. Then the price was changed to 85 without a word to the cache, and the guest still got 80. This is the quarrel at the till. After <code>changeAndForget</code> the next question read the table again and got 90. After <code>changeAndRemember</code> the guest got 95, and the log has no third line, because the new value was already there.</p>
<p>Of the two, forgetting is safer. The next reader fetches the truth, whatever it is by then. With replacing two changes at the same moment may arrive in the wrong order, and the older one stays. Use <code>@CachePut</code> only if the method returns exactly what the reading method would return. A method that changes a price and returns a boolean would put <code>true</code> where the price belongs.</p>
<p>Mind the keys here too. The changing method has two parameters, so its default key would be both of them together, and it would throw away an entry that does not exist. That is why <code>key = "#dish"</code> is written there. If you leave it out, no error appears and nothing is removed.</p>
<h3>A price that never existed</h3>
<p>A new menu is introduced in one transaction. In it the price of idli is set to 95. Then the printer fails, an exception flies, and the database takes everything back. The price book uses <code>@CachePut</code>.</p>
[[ghost]]
<p>In the first run the guests see 95 and the table says 80. The database can take back its own changes, but it knows nothing about the cache. The price 95 was never valid for a single moment, and it will be shown until somebody notices. In the second run the cache manager is wrapped into a <code>TransactionAwareCacheManagerProxy</code>. It collects the changes to the cache and carries them out only after the commit. The transaction failed, so they were dropped. For Redis the builder of the cache manager has the switch <code>transactionAware()</code>. Turn it on in every project with a database, since it is off by default.</p>
<h3>The guest in between</h3>
<p>Waiting for the commit helps with a second problem as well. Suppose the entry is thrown away first and the commit comes a few milliseconds later. In between a guest asks.</p>
<div class="viz" data-viz="jlrace"></div>
<p>The guest found no entry, read the old price from the table, since the new one was not yet visible, and stored it again. After the commit the table said 90 and the cache 80. Choose <i>after the commit</i>, and this case is repaired. Then try the guest who read the table before and stores his value late. It goes wrong in every order. This gap is tiny, but with a million questions a day tiny things happen. It cannot be closed with annotations. What helps is the second way, a lifetime.</p>
<h3>How long may an answer live</h3>
<p>The <b>time to live</b>, short TTL, is the lifetime of an entry. It is the promise that no answer is older than this. For the choice ask somebody who knows the business and not the technology: how old may a price be before it hurts? The answer is rarely <i>not at all</i>. Then see what it brings.</p>
<div class="viz" data-viz="jlttl"></div>
<p>With 120 questions a minute and a lifetime of a minute 99.2 percent are hits. If you double the lifetime, it is 99.6. The gain is hardly worth mentioning, and the answers may be twice as old. Even five seconds would give 90.9 percent. So begin with a short lifetime. Many people take an hour because it is a round number, and then build a complicated machine that throws entries away early.</p>
<h3>Where the change comes from</h3>
<p>An annotation only sees changes that go through your method. If a colleague corrects a price with SQL, or if another service writes into the table, your cache does not learn about it. The migrations from chapter 11 of your own project belong to this too. That is one more reason for a lifetime. And if a method changes many things at once, <code>@CacheEvict(allEntries = true)</code> empties the whole cache. This is crude and right. Right after it all guests are misses, and we will deal with that soon. A common belief is that a good design keeps cache and table always equal. It cannot, as you have just seen. It decides how long they may differ, and writes this number down.</p>
'''.replace(' The migrations from chapter 11 of your own project belong to this too.', ' A migration from chapter 6 that changes prices is another example.'), kw=['@CacheEvict', '@CachePut', '@CacheConfig', 'allEntries', 'stale data', 'TTL', 'time to live', 'TransactionAwareCacheManagerProxy', 'transactionAware', 'cache invalidation', 'race condition', 'rollback', 'beforeInvocation', 'commit']),

    part('caffeine', '☕', 'A pad with few pages: Caffeine', '''
<p>The pad of the waiter has twenty lines. When it is full, he crosses out something that nobody has asked for in a long time. And each morning he starts with a new page. A waiter who never crosses anything out would soon carry a pile of paper and search in it longer than it takes to walk to the kitchen.</p>
<p>The simple map that Boot uses without a library is such a pile. It has no limit. If your key is a search text and guests type a million different ones, a million entries stay in the memory until the program dies. So the first real step is a cache with a limit and a lifetime. The usual choice for the memory of a single program is the library <b>Caffeine</b>. You add <code>com.github.ben-manes.caffeine:caffeine</code> to the pom. Boot knows its version and switches over by itself.</p>
<h3>Three words of configuration</h3>
<p>The settings are one line of text, the <code>spec</code>. We choose tiny values so that you can watch them work. There is room for two entries, they live for two seconds after they were written, and the cache counts its hits. The method no longer sleeps here, so the times in the answers do not matter.</p>
[[caffeine]]
<p>Follow the sequence. Idli was asked for twice, a miss and a hit. Then came vada, dosa and upma, three misses. Four different dishes had been stored by then, but the size is 2. The limit works. After a pause of more than two seconds upma was asked for again. The log shows that it was worked out a second time, since its entry was too old. At the end the numbers are 1 hit and 5 misses. Count the lines in the log. There are five.</p>
<p>These numbers come from Actuator, which you know from chapter 9. They need two things. The word <code>recordStats</code> tells Caffeine to count at all, and the name of the cache has to stand below <code>cache-names</code>, because Boot connects only those caches that exist at the start. If you forget one of them, the metric is missing or stays at zero.</p>
<h3>The number that tells you whether it is worth it</h3>
<p>The <b>hit rate</b> is hits divided by all questions. Here it is 1 / 6, about 17 percent, which is miserable and was our intention. Whether a value is good depends on what a miss costs. Say a hit takes 0 ms, a miss 500 ms, and the rate is 80 percent. The average guest then waits 0.8 × 0 + 0.2 × 500 = 100 ms. At 90 percent it is 50 ms, and at 99 percent 5 ms. The step from 90 to 99 is as valuable as it looks small, since it divides the load on the table by ten.</p>
<p>Put the rate on the same board as the times of your service. If it falls after a release, somebody has changed a key. If it is below 20 percent for weeks, take the cache out. It costs memory and adds a way to be wrong, and it gives nothing back.</p>
<h3>How large, and which lifetime</h3>
<p>Calculate the size in memory and not in entries. A price with its key may take 200 bytes, so 10,000 of them take 2 MB, which is nothing. A page of a menu as text has 50 KB, and 10,000 of those take 500 MB, which is more than many programs have. If you do not know, take a small number and look at the hit rate. The most popular tenth of the keys usually receives most of the questions, so a small cache already catches a lot.</p>
<p>Caffeine has two kinds of lifetime. <code>expireAfterWrite</code> counts from the moment of storing. It keeps the promise from the last part, no answer is older than this. <code>expireAfterAccess</code> starts again with each question. A popular price would then never expire, although it changed long ago. For answers from a table use the first one. The second one is for things that cannot become wrong, such as a prepared pattern.</p>
<p>What Caffeine throws out when it is full is chosen with more care than in our animation. It keeps an estimate of how often each key was asked for in the recent past. A single visitor who leafs through the whole catalogue once does not push out the favourites of the day. The decision also happens a moment later in the background, which is why our example waited for 0.3 seconds before it looked at the size.</p>
<h3>Each copy has its own pad</h3>
<p>The entries lie in the memory of one process. If three copies of your service run, there are three pads. Each has its own misses, so the table gets up to three questions instead of one. That is bearable. The other effect is worse. If the price is changed through copy 1, <code>@CacheEvict</code> throws the entry away in copy 1. Copies 2 and 3 know nothing about it. A guest who reloads the page may see 90, then 80, then 90 again, depending on where he lands.</p>
<p>There are three answers to this. The lifetime can be so short that nobody minds, a few seconds for example. The copies can tell each other about changes, with a message through Redis or a queue, and this has to be built and watched. Or all copies share one pad, and this is the next part. For things that hardly ever change, such as the list of countries or the settings of a branch, the first answer is enough, and a cache in the own memory is the fastest there is. No network is involved, nothing has to be turned into text, and it cannot be away. It is a common belief that a real system needs Redis for caching. Many need Caffeine with ten seconds.</p>
''', kw=['Caffeine', 'maximumSize', 'expireAfterWrite', 'expireAfterAccess', 'recordStats', 'spring.cache.caffeine.spec', 'cache-names', 'cache.gets', 'hit rate', 'local cache', 'eviction', 'memory leak', 'cache per instance', 'Micrometer cache metrics']),

    part('redis', '🧱', 'One board for all: Redis as the cache', '''
<p>The restaurant has grown, and five waiters work there. Each had his own pad, and they often told the guests different prices. Now a board hangs beside the kitchen door. Whoever fetches a price writes it there, and everybody can read it. It takes a few steps to get to the board, more than a look at the pad. In return there is one price for all of them, and a waiter who starts in the evening finds a full board.</p>
<p><b>Redis</b> is a program of its own that keeps pairs of keys and values in memory and answers over the network, in the same building in well under a millisecond. What else it can do is told in the System Design course. For us it is the board. How to install it is in the lab. In this chapter version 7 runs on the usual port 6379.</p>
<h3>Two starts that go wrong first</h3>
<p>Replace Caffeine with <code>spring-boot-starter-data-redis</code>, and the same annotations use Redis. Nothing in the price book changes. This is the price of idli with the class from the first part.</p>
[[jdk]]
<p>A 500, and the reason is in the log: a value of the type <code>Price</code> cannot be serialized. <b>Serialization</b> means turning an object into bytes that can travel. In your own memory the object could stay as it was. Redis is another program, so the object has to be packed. By default Spring uses the old mechanism of Java for this, and it only packs classes that say <code>implements Serializable</code>. The quick repair is to add this, and most people do.</p>
[[serial]]
<p>Now it works, and you should still not leave it like this. Look at what lies in Redis. It is a chain of codes with the full name of the class in the middle. No other program can read it. If you rename the class or move it to another package, the new version cannot unpack what the old one has stored, and every hit becomes an error. The last line is a warning as well. <code>-1</code> means that this key has no lifetime. It would stay in Redis for ever. That is the default, and nobody is told.</p>
<h3>JSON, a lifetime and a name</h3>
<p>One bean settles all three. The values are written as JSON, each entry lives for ten minutes, and the keys begin with the name of our program and a version.</p>
[[redis]]
<p>This one you can read. The key consists of the prefix, the name of the cache, two colons and the key from the parameters. The value is plain JSON, without the name of a class. <code>ttl</code> says how many seconds are left. The first questions of each start were slow, because the connection to Redis is opened at the first use. But look at the last answer after the restart. The log has no line <i>working out</i> for it. The program was new, and the board was still full. This is the great difference to Caffeine. A new version starts warm, and a second copy would find the price as well.</p>
<p>The version in the prefix is for the day when the record changes. A new field with a new meaning would be missing in the old entries. If you write <code>shop:v2:</code>, the new program does not see the old entries, and while old and new copies run side by side each has its own. The old ones disappear by themselves, since they have a lifetime.</p>
<h3>One type for each cache</h3>
<p>The serializer in our bean is made for <code>Price</code> and nothing else. A second cache with another type needs its own configuration. There is a general one, <code>GenericJacksonJsonRedisSerializer</code>, which can write the name of the class into the JSON and later create this class. It is convenient, and it has a history. If an attacker can write into Redis, he chooses which class your program creates, and gaps of this kind have been used to take over servers. If you use it, limit the allowed packages. Better, name the type for each cache, as we did. Never leave a Redis open to the internet, and give it a password.</p>
<h3>Writes happen later</h3>
<p>With the client library Lettuce, which Boot uses, the program does not wait until Redis has confirmed that an entry was stored or removed. The <a href="https://docs.spring.io/spring-data/redis/reference/4.2/redis/redis-cache.html">documentation</a> says it clearly: a lookup right after a change may still find the old entry, even on the same thread. In a normal page nobody will notice. In a test that changes a price and reads it in the next line, it can lead to a red result now and then. With <code>immediateWrites()</code> on the cache writer your program waits for each write to finish. <code>@CacheEvict(beforeInvocation = true)</code> always waits.</p>
<h3>Two memories in a row</h3>
<p>Large services combine both kinds. A question goes through the own memory first, then to Redis and only then to the table.</p>
<div class="viz" data-viz="flow" data-k="lookup"></div>
<p>Spring has no annotation for this. One writes a small class for it, or puts one method with <code>@Cacheable</code> for Caffeine in front of another one for Redis. Do it only when the way to Redis itself has become the problem, for example with a hundred lookups for one page. Each further place is one more in which an old price can hide. An answer can be as old as both lifetimes together. Here that is ten and a half minutes.</p>
<h3>Redis is not your database</h3>
<p>If the memory is full, Redis either refuses new entries or throws old ones away, depending on the setting <code>maxmemory-policy</code>. For a cache choose <code>allkeys-lru</code> or <code>allkeys-lfu</code> and set <code>maxmemory</code>. And do not put things into the same Redis that must not get lost, such as sessions or a queue. Whoever empties the cache would throw them away. A common belief is that Redis is always faster than the database. A question by primary key takes about a millisecond in PostgreSQL too. Redis is worth it when the answer is expensive to make, and not because of its name.</p>
''', kw=['Redis cache', 'spring-boot-starter-data-redis', 'RedisCacheConfiguration', 'entryTtl', 'JacksonJsonRedisSerializer', 'GenericJacksonJsonRedisSerializer', 'Serializable', 'JDK serialization', 'redis-cli', 'ttl -1', 'key prefix', 'cache version', 'immediateWrites', 'two level cache', 'maxmemory-policy', 'deserialization attack', 'RedisCacheManager']),

    part('crowd', '🏃', 'Everybody at once: the stampede', '''
<p>It is half past twelve, and the board is wiped clean. In the same second fifty guests want to know the price of the thali. Five waiters look at the empty board, and all five run to the kitchen with the same question. The cook answers five times and does not get to cook. If the waiters talked to each other, one of them would go and the others would wait beside the board for half a minute.</p>
<p>When a popular entry disappears, all who ask for it in the next moment are misses. They all start the same expensive work at the same time. This is called a <b>cache stampede</b>. The nasty thing is that it hits just those entries that are asked for the most, and at a time when the most people are there. A service that has run well with 99 percent hits for weeks can go down in one second.</p>
<h3>Fifty guests, one price</h3>
<p>Two methods do the same work of 300 ms. One has a plain <code>@Cacheable</code>, the other one has <code>sync = true</code>. Fifty guests ask both of them in the same moment.</p>
[[crowd]]
<p>With the plain annotation the price was worked out 50 times. All of the guests looked, found nothing and started. Everybody was served after about 300 ms, so nobody complained, because our work was only a sleep. With a real table the 50 questions would have stood in each other's way. With <code>sync = true</code> it was worked out once. The first one took a lock for this key, and the other 49 waited for his result. They were served at the same time as before, and 49 times the work was saved.</p>
<p>It is not the default, because a lock costs a little with each miss, and with <code>sync</code> some other features are not available. It allows only one cache for the method, and <code>unless</code> cannot be used with it. For expensive answers that many people ask for it is the right choice.</p>
<h3>How many meet the empty place</h3>
<p>Calculate it by hand. 200 guests a second ask for the price, and the work takes 500 ms. Until the first one has finished, 200 × 0.5 = 100 guests have arrived. All of them meet an empty place. Without a lock the table gets 100 questions for one answer.</p>
<div class="viz" data-viz="jlcrowd"></div>
<p>Then switch on <code>sync</code>. The number falls to 3 and not to 1, because there are three copies of the service. The lock lies in the memory of each process. Three questions are harmless, and so nobody should build more here. If you have 300 copies or an answer that takes a minute, you need a lock in Redis itself. The locking cache writer of Spring is not made for it. It locks a whole cache and not a single key.</p>
<h3>When all expire together</h3>
<p>There is a second form. After a start a program loads 10,000 prices in a few seconds, all with a lifetime of ten minutes. Ten minutes later they all expire within a few seconds, and ten minutes after that again. The table sees a wave at regular intervals. <code>sync</code> does not help, since these are 10,000 different keys. The remedy is to make the lifetimes a little different. Instead of 600 seconds take a random number between 540 and 660. You know this idea as jitter from chapter 10. In Spring Data Redis <code>entryTtl</code> accepts a function that is asked for each entry, and one of the assignments builds it.</p>
<h3>The day on which the repair was the problem</h3>
<p>On 23 September 2010 Facebook was down for about two and a half hours. The <a href="https://engineering.fb.com/2010/09/23/uncategorized/more-details-on-today-s-outage/">report of the company</a> reads like a lesson about this chapter. A program checked configuration values in the cache, and when it found an invalid one, it fetched the right one from the database. Then somebody stored a value that was invalid in the database itself. Now every client saw an invalid value and asked the database, which was quickly flooded with hundreds of thousands of queries a second. It got worse. When a query failed, the clients took this for an invalid value as well and deleted the entry in the cache. So even when the original mistake was repaired, the questions kept coming. In the end the only way out was to stop all traffic to the database, and that meant switching off the site.</p>
<p>Two rules follow from it. An error is not an answer, so an error must never delete or replace a good entry. And every cache needs a way to be filled again slowly after it was empty.</p>
<h3>Remembering that there is nothing</h3>
<p>A guest asks for a dish that does not exist. The method returns null. If this is not stored, each question for it reaches the table, and somebody who asks for a million invented dishes has found a way around your cache. Spring stores null by default, also in Redis. This protects the table, and it has a flip side. If the dish is added to the menu a second later, guests hear <i>does not exist</i> until the lifetime ends, unless the method that adds it throws the entry away. So store the nothing, but only for a short time, and let <code>@CacheEvict</code> stand on the creating method too. People often forget it there, because at first sight nothing is changed. It is new.</p>
<p>A cache with invented keys can also be filled up on purpose. A limit on the size protects the memory, and a rule for the input, such as a number instead of a free text, keeps most of it out. A frequent misunderstanding about stampedes is that a longer lifetime solves them. It makes them rarer, and the one that comes is just as large.</p>
''', kw=['cache stampede', 'thundering herd', 'sync = true', 'TTL jitter', 'null values', 'negative caching', 'cache penetration', 'cache avalanche', 'Facebook 2010', 'lock per key', 'locking cache writer', 'cold start', 'cache warming', 'randomised expiry']),

    part('down', '🩹', 'When the board falls off the wall', '''
<p>One evening the board falls down and breaks. A sensible waiter goes back to walking to the kitchen. It is slower, and the guests notice, but they eat. Another one stands before the empty wall and waits until somebody hangs up a new board. He would wait for an hour. Behind him the guests go hungry, although the kitchen is working and all prices are known.</p>
<p>A cache is an addition. All it knows can be found elsewhere. So one would expect that a program goes on working without it. In the default setting it does not. You have built a new part into your service, and when it fails, your service fails.</p>
<h3>Redis holds its breath</h3>
<p>With <code>client pause</code> one can make Redis stop answering for a while. The connections stay open, and nothing comes back. This is how a machine looks from outside when it is overloaded. We do it twice, once with the default settings and once with a timeout of 200 ms.</p>
[[down]]
<p>In the first run the guest waited for the whole four seconds until Redis breathed again, and the next one was served normally. If the pause had been longer, he would have waited longer. We tried it for this chapter with a pause of 70 seconds. The request ended after 60 seconds with a 500. This is the default of the client library Lettuce, and Boot does not set a value of its own. In chapter 10 you calculated what a wait of 60 seconds does to 200 threads.</p>
<p>In the second run the guests waited only for some tenths of a second. That is much better for the threads and no better for the guests. They got a 500. The price of idli was no secret, the price book could have worked it out in half a second. But the error of the cache flew through the program like any other exception.</p>
<h3>Log it and go on</h3>
<p>Spring asks a <code>CacheErrorHandler</code> what to do with such errors. The default one throws them on. Another one is included that only writes a warning. You choose it by implementing <code>CachingConfigurer</code>.</p>
[[calm]]
<p>Both guests got their price now, with status 200, after about 0.7 seconds. This is the timeout of 200 ms and the work of 500 ms. In the log stands a warning for each failed lookup. The shop is slower, and it is open. Both settings belong together. Without the short timeout the handler would only come into play after a minute. Without the handler the short timeout would only bring errors sooner.</p>
<h3>Choose the timeout by hand</h3>
<p>A normal answer of Redis takes about 1 ms. The work behind it takes 500 ms. If the timeout is 200 ms, a guest in bad times waits 700 instead of 500. With 50 ms he waits 550. A value between 50 and 200 ms is sensible here. Below that, a short breath of the garbage collection in your own program would already count as a failure. Set <code>spring.data.redis.connect-timeout</code> as well, for the case that the machine is gone completely.</p>
<h3>Can the table bear it</h3>
<p>Now the question that is asked too rarely. With 95 percent hits the table sees one of twenty questions. When Redis is away, it sees all of them, twenty times as many as yesterday. Put your own numbers into the animation. Then switch on <i>log and go on</i> and set the timeout to 100.</p>
<div class="viz" data-viz="jldown"></div>
<p>The table can do 300 questions a second and gets 1,000. So the calm handler has moved the failure from the cache to the database, and there it hits everything, also the orders. A cache of this kind is no longer an addition. The shop depends on it, and one should know this before the evening on which it matters. There are several remedies. A small Caffeine in front of Redis catches the most popular keys. A <code>@ConcurrencyLimit</code> from chapter 10 on the reading method lets only as many through as the table can bear, and the rest get a clear 503. Or you run Redis with a second machine that takes over. Try the case once on purpose, in a quiet hour. Stop Redis and look at what happens.</p>
<p>There is also a middle way for guests who only want to look. If the price cannot be worked out at the moment, show the page without it and write <i>please ask us for the price</i>. A page with one gap is far better than an error page. Decide such things together with the people who run the shop, and do it before the evening comes. In the middle of a failure nobody has the calm for it.</p>
<h3>The forgotten eviction</h3>
<p>Ignoring errors has one more consequence. Suppose the price is changed while Redis is away. <code>@CacheEvict</code> fails, the handler writes a warning, and the change is saved in the table. When Redis comes back, it still has the old entry. Nobody will throw it away any more. Once again the lifetime is what ends the mistake. It is the safety net under everything in this chapter, so never store an entry without one.</p>
<h3>Finding out whether the cache is to blame</h3>
<p>When a guest reports a wrong price, go through these steps.</p>
<ol>
<li>Read the price in the table. If it is wrong there, the cache is innocent.</li>
<li>Read the entry with <code>redis-cli get</code> and its remaining time with <code>ttl</code>. Compare it with the table.</li>
<li>If it is old, look for the change. Did it go through a method with <code>@CacheEvict</code>, with the right key, and was the transaction committed?</li>
<li>Throw away this one entry with <code>redis-cli del</code> and see whether the wrong value comes back. If it does, somebody stores it anew.</li>
</ol>
<p>Do not use <code>redis-cli keys '*'</code> on a large Redis in production. It goes through all keys in one piece, and nobody else is served in the meantime. <code>redis-cli --scan --pattern 'shop:v1:prices::*'</code> does the same in small steps. A widespread belief is that a cache can be added at the end to make a slow system fast. It can. But it brings keys, lifetimes, evictions, a further server and all the cases of this chapter. Look first whether an index would do.</p>
''', kw=['CacheErrorHandler', 'LoggingCacheErrorHandler', 'CachingConfigurer', 'spring.data.redis.timeout', 'Lettuce timeout', 'RedisCommandTimeoutException', 'Redis down', 'client pause', 'graceful degradation', 'connect-timeout', 'redis-cli scan', 'keys command', 'cache dependency', 'debugging stale cache']),

    part('lab', '🧫', 'Hands on lab, assignments and solutions', '''
<p>In this lab your service gets a pad and then a board, and you break both of them. Plan about an hour and a half. The first half needs nothing new. For the second half you need Redis.</p>
<h3>Set up Redis</h3>
<table><tr><th>System</th><th>Commands</th></tr>
<tr><td>Windows</td><td>Redis has no version of its own for Windows. Use the Linux in WSL: <code>wsl --install</code>, restart, and then follow the line for Ubuntu. With Docker Desktop <code>docker run --rm -p 6379:6379 redis:7</code> works as well.</td></tr>
<tr><td>macOS</td><td><code>brew install redis</code>, then <code>brew services start redis</code></td></tr>
<tr><td>Debian, Ubuntu</td><td><code>sudo apt install redis-server</code>, then <code>sudo systemctl start redis-server</code>. In WSL without systemd: <code>sudo service redis-server start</code></td></tr></table>
<p>Check it with <code>redis-cli ping</code>. The answer is <code>PONG</code>. The server listens only on your own machine at first, and it should stay like this.</p>
<div class="lab"><p><b>Lab: a pad, a board and a broken wall.</b></p>
<ol>
<li>Find the slowest read in your project, or write one that sleeps for half a second. Print a line in it. Add <code>spring-boot-starter-cache</code>, <code>@EnableCaching</code> and <code>@Cacheable</code>, and call it twice.</li>
<li>Write down everything that changes its result. Is all of it a parameter?</li>
<li>Write a method that changes the value, first without any annotation. Watch the old answer. Then add <code>@CacheEvict</code> with the right key.</li>
<li>Add Caffeine with <code>maximumSize=100,expireAfterWrite=10s,recordStats</code>. Look at the hits and misses below <code>/actuator/metrics/cache.gets</code>.</li>
<li>Replace Caffeine with <code>spring-boot-starter-data-redis</code>. Write the bean for JSON and lifetime. Look at your entry with <code>redis-cli get</code> and <code>ttl</code>.</li>
<li>Restart your program and call it once. Did the method run?</li>
<li>Run <code>redis-cli client pause 10000 all</code> and call the address. Then set <code>spring.data.redis.timeout=100ms</code>, add the calm error handler and repeat it.</li>
<li>Calculate how many questions a second your table would get without the cache.</li>
</ol></div>
<h3>Assignments</h3>
<p>Try each one before you open its solution. All four were built and run for this page.</p>
<div class="assign">
<div><b class="lv">Easy</b>The stock of a dish is cached. When it is zero, the guests should not be told so for minutes, because a delivery may arrive at any moment. All other numbers may be remembered.
<details class="sol"><summary>Solution</summary>[[sol-unless]]<p>The first question got 0 and was not stored. The second one asked the supplier again and got 6, and the third was served from the cache. <code>unless</code> is checked after the call, so it can use <code>#result</code>. With <code>condition</code> this would not work, since it is checked before there is a result. Think of the price. While a dish is sold out, every question goes to the supplier, and just then many people ask. A short lifetime for the zero would be a middle way.</p></details></div>
<div><b class="lv">Medium</b>Prove with a test that the second question does not reach the table, and that a change is seen at once. The test should need neither Redis nor a database.
<details class="sol"><summary>Solution</summary>[[sol-test]]<p>The annotations work only through the proxy, so a test with <code>new PriceBook(table)</code> would test nothing. The small configuration starts just enough of Spring: caching, one simple cache manager and the class. The table is played by Mockito, and <code>verify</code> counts the questions. The cache is emptied before each test, because the container is shared by all tests of the class and entries would survive. Remove <code>key = "#dish"</code> from <code>change</code>, and the second test turns red. This is the most frequent mistake, and now somebody watches for it.</p></details></div>
<div><b class="lv">Medium</b>Prices may be ten minutes old, offers only half a minute. Set both lifetimes in one program with Redis.
<details class="sol"><summary>Solution</summary>[[sol-spread]]<p>A <code>RedisCacheManagerBuilderCustomizer</code> gets the builder from Boot and adds a configuration for each cache by name. The entry for offers shows about 30 seconds. This program solves the next assignment too, so look at the other lines only after you have thought about it. A cache whose name is not listed uses the general settings. If you mistype a name here, the lifetime is the general one, which is <i>for ever</i> unless you set <code>spring.cache.redis.time-to-live</code>.</p></details></div>
<div><b class="lv">Hard</b>At each start all prices are loaded at once. Ten minutes later the database groans, and ten minutes after that again. Repair it with one line, and say why <code>sync = true</code> does not help.
<details class="sol"><summary>Solution</summary><p>Look at the program of the last solution again. For the prices <code>entryTtl</code> got a function instead of a fixed time. It is asked for each entry and returns a random number from 540 to 660 seconds. In the output each of the five prices has another remaining time. The wave of a few seconds is spread over two minutes. With 10,000 prices this makes about 83 a second instead of thousands. After some rounds they are spread evenly. <code>sync</code> makes guests with the same key wait for each other. Here every key expires once, and they are all different, so nobody has anybody to wait for. The average lifetime is still 600 seconds, so the hit rate stays the same.</p></details></div>
</div>
''', kw=['lab', 'assignments', 'solutions', 'install Redis', 'WSL', 'brew install redis', 'redis-server', 'unless result', 'test caching', 'ConcurrentMapCacheManager', 'RedisCacheManagerBuilderCustomizer', 'TtlFunction', 'exercise', 'redis-cli ping']),
]

INFO = {'title': 'A pad, a board and a safety net', 'panels': [
    panel([['e', '🗒️'], ['t', '@Cacheable("prices")', {'b': 1, 'size': 10}]], 'The pad', 'A hit does not run the method.', 'Only through the proxy.'),
    panel([['e', '🔑'], ['t', 'price(dish, guest)', {'b': 1, 'size': 10}]], 'The number', 'All that changes the answer.', 'One cache for each method.'),
    panel([['e', '🧽'], ['t', '@CacheEvict + TTL', {'b': 1, 'size': 10}]], 'The sponge', 'After the commit.', 'The lifetime catches the rest.'),
    panel([['e', '🩹'], ['t', 'timeout: 100ms', {'b': 1, 'size': 11}]], 'The broken wall', 'Log it and ask the table.', 'Know what the table can bear.')],
    'remember': 'Cache only what many people ask for and what may be a little old, make everything that changes the answer a parameter, throw entries away after the commit, give every entry a lifetime with a little chance in it, let one guest work while the others wait, and make sure that the shop opens without the cache.'}

REAL = [
    ['🎮', 'Steam, 25 December 2015', 'A cache configuration that was put in place during an attack also stored pages of logged in customers. Requests of about 34,000 people were affected, and others could see parts of their data. <a href="https://store.steampowered.com/news/19852">Statement by Valve</a>'],
    ['🌊', 'Facebook, 23 September 2010', 'A wrong value made all clients leave the cache and ask the database at once, with hundreds of thousands of queries a second. The site had to be switched off to stop them. <a href="https://engineering.fb.com/2010/09/23/uncategorized/more-details-on-today-s-outage/">Report by Facebook</a>'],
    ['🧱', 'Defaults of the Redis cache', 'No lifetime, null is stored, values in the format of Java serialization, not tied to transactions. The project lists them itself, and you should change at least the first, the third and the fourth. <a href="https://docs.spring.io/spring-data/redis/reference/4.2/redis/redis-cache.html">Spring Data Redis, Redis Cache</a>'],
]

SAY = [
    say('top', 'Welcome', 'Welcome. Your service learns to remember answers, and to forget them again at the right moment.',
        'स्वागत है। आपकी service जवाब याद रखना सीखेगी, और सही समय पर भूलना भी।', 'ಸ್ವಾಗತ. ನಿಮ್ಮ service ಉತ್ತರಗಳನ್ನು ನೆನಪಿಡಲು ಮತ್ತು ಸರಿಯಾದ ಸಮಯಕ್ಕೆ ಮರೆಯಲು ಕಲಿಯುತ್ತದೆ.', 'ସ୍ୱାଗତ। ଆପଣଙ୍କ service ଉତ୍ତର ମନେ ରଖିବ ଏବଂ ଠିକ୍ ସମୟରେ ଭୁଲିବ।',
        'مرحبًا. ستتعلم خدمتك أن تتذكر الإجابات وأن تنساها في اللحظة المناسبة.', 'Willkommen. Dein Dienst lernt, sich Antworten zu merken und sie rechtzeitig wieder zu vergessen.'),
    say('first', 'Cacheable', 'With Cacheable the method runs only on a miss. The proxy looks into the cache first, so calls from the same class skip it.',
        'Cacheable से method केवल miss पर चलता है। उसी class के अंदर की call cache को छोड़ देती है।', 'Cacheable ಇದ್ದರೆ method miss ಆದಾಗ ಮಾತ್ರ ಓಡುತ್ತದೆ. ಅದೇ class ಒಳಗಿನ call cache ಅನ್ನು ಬಿಟ್ಟುಬಿಡುತ್ತದೆ.', 'Cacheable ରେ method କେବଳ miss ହେଲେ ଚାଲେ। ସେହି class ଭିତରର call cache କୁ ଛାଡ଼ିଦିଏ।',
        'مع Cacheable يعمل التابع فقط عند عدم وجود الإجابة. النداء من داخل الصنف نفسه يتجاوز الذاكرة.', 'Mit Cacheable läuft die Methode nur bei einem Fehlgriff. Aufrufe aus derselben Klasse gehen am Cache vorbei.'),
    say('keys', 'Keys', 'The cache looks only at the key. Everything that changes the answer, such as the guest or the language, must be a parameter.',
        'Cache सिर्फ़ key देखता है। जवाब बदलने वाली हर चीज़, जैसे guest या भाषा, parameter होनी चाहिए।', 'Cache ಕೇವಲ key ನೋಡುತ್ತದೆ. ಉತ್ತರ ಬದಲಿಸುವ ಎಲ್ಲವೂ parameter ಆಗಿರಬೇಕು.', 'Cache କେବଳ key ଦେଖେ। ଉତ୍ତର ବଦଳାଉଥିବା ସବୁ ଜିନିଷ parameter ହେବା ଦରକାର।',
        'تنظر الذاكرة إلى المفتاح فقط. كل ما يغير الإجابة، كالضيف أو اللغة، يجب أن يكون معاملًا.', 'Der Cache sieht nur den Schlüssel. Alles, was die Antwort ändert, muss ein Parameter sein.'),
    say('change', 'Changes', 'Throw the entry away after the commit, and give every entry a lifetime for the cases that slip through.',
        'Commit के बाद entry हटाइए, और बची हुई गलतियों के लिए हर entry को lifetime दीजिए।', 'Commit ನಂತರ entry ತೆಗೆದುಹಾಕಿ, ಮತ್ತು ಪ್ರತಿ entry ಗೆ lifetime ಕೊಡಿ.', 'Commit ପରେ entry ହଟାନ୍ତୁ, ଏବଂ ପ୍ରତି entry କୁ lifetime ଦିଅନ୍ତୁ।',
        'احذف القيمة بعد تثبيت المعاملة، وأعط كل قيمة عمرًا للحالات التي تفلت.', 'Wirf den Eintrag nach dem Commit weg und gib jedem Eintrag eine Lebensdauer.'),
    say('caffeine', 'Caffeine', 'Caffeine is a small and very fast cache in the memory of one process, with a size, a lifetime and a hit rate.',
        'Caffeine एक process की memory में छोटा और बहुत तेज़ cache है, size, lifetime और hit rate के साथ।', 'Caffeine ಒಂದು process ನ memory ಯಲ್ಲಿರುವ ಸಣ್ಣ, ವೇಗದ cache.', 'Caffeine ଗୋଟିଏ process ର memory ରେ ଥିବା ଛୋଟ ଓ ଦ୍ରୁତ cache।',
        'Caffeine ذاكرة صغيرة وسريعة جدًا داخل عملية واحدة، لها حجم وعمر ونسبة إصابة.', 'Caffeine ist ein kleiner, sehr schneller Cache im Speicher eines Prozesses, mit Größe, Lebensdauer und Trefferquote.'),
    say('redis', 'Redis', 'Redis is one board for all copies. Write the values as JSON, give them a lifetime and put a version into the key.',
        'Redis सभी copies के लिए एक board है। Value JSON में लिखिए, lifetime दीजिए, key में version रखिए।', 'Redis ಎಲ್ಲಾ copies ಗೆ ಒಂದೇ ಫಲಕ. JSON, lifetime ಮತ್ತು version ಬಳಸಿ.', 'Redis ସବୁ copy ପାଇଁ ଗୋଟିଏ ଫଳକ। JSON, lifetime ଓ version ବ୍ୟବହାର କରନ୍ତୁ।',
        'Redis لوح واحد لكل النسخ. اكتب القيم بصيغة JSON وأعطها عمرًا وضع إصدارًا في المفتاح.', 'Redis ist eine Tafel für alle Kopien. Schreibe JSON, gib eine Lebensdauer und setze eine Version in den Schlüssel.'),
    say('crowd', 'Stampede', 'When a popular entry expires, everybody starts the same work. With sync, one guest works and the others wait for him.',
        'लोकप्रिय entry खत्म होते ही सब वही काम शुरू करते हैं। sync से एक काम करता है, बाकी इंतज़ार करते हैं।', 'ಜನಪ್ರಿಯ entry ಮುಗಿದಾಗ ಎಲ್ಲರೂ ಅದೇ ಕೆಲಸ ಶುರು ಮಾಡುತ್ತಾರೆ. sync ಇದ್ದರೆ ಒಬ್ಬರು ಮಾತ್ರ.', 'ଲୋକପ୍ରିୟ entry ସରିଲେ ସମସ୍ତେ ସେହି କାମ ଆରମ୍ଭ କରନ୍ତି। sync ରେ ଜଣେ କରେ, ଅନ୍ୟମାନେ ଅପେକ୍ଷା କରନ୍ତି।',
        'عندما تنتهي قيمة شائعة يبدأ الجميع العمل نفسه. مع sync يعمل واحد وينتظره الباقون.', 'Läuft ein beliebter Eintrag ab, beginnen alle dieselbe Arbeit. Mit sync arbeitet einer, die anderen warten.'),
    say('down', 'Cache away', 'Give Redis a short timeout, log its errors and ask the table. And find out beforehand whether the table can bear it.',
        'Redis को छोटा timeout दीजिए, error log कीजिए और table से पूछिए। पहले जाँचिए कि table सह पाएगी या नहीं।', 'Redis ಗೆ ಸಣ್ಣ timeout ಕೊಡಿ, error ಅನ್ನು log ಮಾಡಿ, table ಅನ್ನು ಕೇಳಿ.', 'Redis କୁ ଛୋଟ timeout ଦିଅନ୍ତୁ, error log କରନ୍ତୁ, table କୁ ପଚାରନ୍ତୁ।',
        'أعط Redis مهلة قصيرة وسجل أخطاءه واسأل الجدول، وتأكد مسبقًا أن الجدول يتحمل.', 'Gib Redis einen kurzen Timeout, protokolliere Fehler und frage die Tabelle. Prüfe vorher, ob sie das aushält.'),
    say('lab', 'Lab', 'Build a pad and a board, break both of them, and then try the four assignments.',
        'पहले छोटा cache, फिर Redis बनाइए, दोनों को तोड़िए, फिर चार assignments कीजिए।', 'ಎರಡೂ cache ನಿರ್ಮಿಸಿ, ಮುರಿದು ನೋಡಿ, ನಂತರ ನಾಲ್ಕು assignments.', 'ଦୁଇଟି cache ତିଆରି କରନ୍ତୁ, ଭାଙ୍ଗି ଦେଖନ୍ତୁ, ପରେ ଚାରିଟି assignment।',
        'ابنِ الدفتر واللوح واكسرهما، ثم جرّب التمارين الأربعة.', 'Baue Block und Tafel, mach beide kaputt und probiere dann die vier Aufgaben.'),
]

QUIZ = spread([
    quiz('e', 'A method with @Cacheable is called a second time with the same argument. What runs?', ['Only the proxy, which returns the stored result', 'The method, but faster', 'The method, and the results are compared', 'Nothing, the caller gets null'], 0, 'Look at the lines in the log.', 'On a hit the method is not called at all. It does not become faster, and nobody compares anything.'),
    quiz('e', 'What does @CacheEvict do?', ['It removes an entry after the method has run', 'It stores the result of the method', 'It stops the method from running', 'It sets the lifetime of an entry'], 0, 'Evict means to throw out.', '@CachePut stores the result. @Cacheable can keep a method from running. The lifetime belongs into the configuration of the cache.'),
    quiz('e', 'redis-cli ttl for a key says -1. What does it mean?', ['The entry has no lifetime and stays', 'The entry expires in a second', 'The key does not exist', 'The entry has just expired'], 0, 'The second try with Redis.', 'This is the default of Spring, so set a lifetime. For a key that does not exist the answer is -2.'),
    quiz('e', 'Which cache still has its entries after a restart of your program?', ['Redis', 'Caffeine', 'The simple map', 'All of them'], 0, 'Where do the entries lie?', 'Caffeine and the map lie in the memory of the process and disappear with it. Redis is a program of its own.'),
    quiz('m', 'A cached method reads the logged in user from the SecurityContext. Its only parameter is the dish. What happens?', ['Users can get the answers of other users', 'Each user has his own entry', 'Spring reports an error at the start', 'Nothing is stored'], 0, 'What is the key?', 'The key is the dish alone. Spring cannot see what the method reads inside, so there is no error, and there is no separate entry either.'),
    quiz('m', 'change(String dish, int rupees) has @CacheEvict("prices") without a key. price(String dish) has @Cacheable("prices"). What happens on a change?', ['The old price stays, because the keys differ', 'The entry of the dish is removed', 'The whole cache is emptied', 'The start fails'], 0, 'What is the default key with two parameters?', 'It is made from both, dish and rupees, and no entry has this key. Nothing is removed and nothing is reported. The whole cache is emptied only with allEntries.'),
    quiz('m', 'Inside a transaction @CachePut stores 95. Then the transaction is rolled back. What does the cache hold with the default settings?', ['95', 'The old value', 'Nothing', 'Both values'], 0, 'Does the database know the cache?', 'The rollback concerns only the table. With a cache manager that waits for the commit the change would have been dropped.'),
    quiz('m', 'Three copies run, each with sync = true and Redis. A popular entry expires. How often is it worked out at most?', ['3 times', 'Once', '50 times', 'Never, sync keeps the entry'], 0, 'Where does the lock live?', 'The lock is in the memory of each process, so each copy lets one through. That is harmless. sync does not extend a lifetime.'),
    quiz('m', 'Which lifetime keeps the promise that no price is older than five minutes?', ['expireAfterWrite=5m', 'expireAfterAccess=5m', 'maximumSize=5', 'Both kinds of lifetime'], 0, 'From when does the clock count?', 'After each access the second clock starts again, so a popular price would never expire. The size says nothing about age.'),
    quiz('h', 'Redis hangs. The calm error handler is set, but no timeout. What does a guest see?', ['He waits up to 60 seconds and then gets the price', 'He gets the price at once', 'He gets a 500 at once', 'He gets an old price'], 0, 'When does the handler learn about the error?', 'Only when the client gives up, and that takes 60 seconds by default. In this time the thread is taken, so soon all guests wait.'),
    quiz('h', 'You throw the entry away after the commit. Can the cache still become wrong?', ['Yes, a reader who read the old value before may store it afterwards', 'No, this order is safe', 'Only with Caffeine', 'Only if the transaction fails'], 0, 'Try the late guest in the animation.', 'The gap is small and exists with every cache. If the transaction fails, nothing changes and nothing is wrong. A lifetime limits the damage.'),
    quiz('h', 'All 20,000 entries were stored within 5 seconds with a lifetime of 10 minutes. What helps against the wave every ten minutes?', ['A lifetime with a random part', 'sync = true', 'A lifetime of 20 minutes', 'A larger cache'], 0, 'Are these the same keys or different ones?', 'sync works for one key, and here each key is asked for on its own. A longer lifetime makes the wave rarer and leaves it as high. The size has nothing to do with it.'),
])

CALC = [
    calc('e', 'A cache had 450 hits and 50 misses. What is the hit rate in percent?', '90', 'Hits divided by all questions.', ['<span class="eq">450 + 50 = 500</span>', '<span class="eq">450 / 500 = 0.9 = 90 percent</span>']),
    calc('e', 'A hit takes 1 ms, a miss 201 ms. The hit rate is 90 percent. How many ms does a question take on average?', '21', 'Weigh both times with their shares.', ['<span class="eq">0.9 × 1 = 0.9</span>', '<span class="eq">0.1 × 201 = 20.1</span>', '<span class="eq">0.9 + 20.1 = 21 ms</span>']),
    calc('m', 'One price is asked for 40 times a minute. The lifetime is 30 seconds. About how many percent are hits, if you use hits = questions in the lifetime, and one miss before them? Round to a whole number.', '95', 'How many questions come in 30 seconds?', ['<span class="eq">40 × 30 / 60 = 20 hits after one miss</span>', '<span class="eq">20 / 21 = 0.952</span>', 'About 95 percent.']),
    calc('m', '300 guests a second ask for a value whose entry has just expired. The work takes 400 ms, there is no lock. How many do the work?', '120', 'Guests a second × seconds of the work.', ['<span class="eq">300 × 0.4 = 120</span>']),
    calc('m', 'An entry takes 2,500 bytes with its key. You want to spend at most 50 MB on the cache. Take 1 MB = 1,000,000 bytes. What is the largest maximumSize?', '20000', 'Divide the memory by the size of an entry.', ['<span class="eq">50,000,000 / 2,500 = 20,000</span>']),
    calc('h', 'A shop has 800 questions a second and a hit rate of 97 percent. Redis fails, and all questions go to the table. How many times as many as before does the table get? Round to a whole number.', '33', 'How many did it get before?', ['Before: <span class="eq">800 × 0.03 = 24 a second</span>', 'Now: 800', '<span class="eq">800 / 24 = 33.3</span>', 'About 33 times as many.']),
    calc('h', 'Entries live 20 seconds in the own memory and 5 minutes in Redis. The own memory is filled from Redis. How many seconds old can an answer be at most, if nothing is thrown away?', '320', 'What is the worst moment to copy an entry from Redis?', ['The copy is taken just before the entry in Redis expires, so it is already 300 seconds old.', 'Then it lives for 20 more seconds.', '<span class="eq">300 + 20 = 320 s</span>']),
]

T = {
    'slug': 'java-spring-cache', 'title': 'Caching: remember the answer, and forget it in time', 'short': 'Caching', 'emoji': '🗒️', 'module': MODULE, 'minutes': 110, 'added': '2026-12-25', 'spring': True,
    'lead': 'The fastest question is the one that nobody has to answer again. With one line your service remembers what it has worked out. The line is easy, and the rest of the chapter is about what comes after it: whose answer it was, when it stops being true, what happens when everybody asks at once, and how the shop stays open when the memory itself is gone.',
    'desc': 'Caching in Spring Boot 4.2: @Cacheable, @CacheEvict and @CachePut, keys and data leaks, evictions after the commit, Caffeine with size, lifetime and hit rate, Redis with JSON values and a TTL, cache stampedes with sync and jitter, and a service that survives when Redis is away. Every output comes from a real run, with a real Redis.',
    'summary': 'The cache annotations of Spring, keys, stale data and transactions, Caffeine, Redis, stampedes and failures of the cache, with a lab, assignments and solutions.',
    'keywords': ['@Cacheable', '@CacheEvict', '@CachePut', 'Spring Cache', 'Caffeine', 'Redis cache', 'TTL', 'cache stampede', 'cache invalidation', 'hit rate', 'RedisCacheConfiguration', 'CacheErrorHandler'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
