//@note Every reader is a normal thread from a pool of 50. Virtual threads would fit as well, but in Java 21 they can block each other in the connection pool of Jedis, and the program stops there. An AtomicInteger counts the builds, because many threads add to it at once.
//@varies The methods have names in the style of Java. All numbers are the same.
// One popular page expires, and 50 readers want it in the same moment. Building the page takes 0.2 s.
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.atomic.AtomicInteger;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    static RedisClient r;
    static final AtomicInteger built = new AtomicInteger();
    //@ Delete the lock only if it still holds my own token.
    static final String UNLOCK = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0";

    static String buildPage() throws InterruptedException {
        built.incrementAndGet();
        //@ Stands for the slow query.
        Thread.sleep(200);
        return "front page";
    }

    static String naive() throws InterruptedException {
        String page = r.get("page");
        if (page == null) {
            //@ Without protection every reader who misses comes here.
            page = buildPage();
            r.set("page", page, SetParams.setParams().ex(60));
        }
        return page;
    }

    static String oneBuilder() throws InterruptedException {
        for (int i = 0; i < 100; i++) {
            String page = r.get("page");
            if (page != null) return page;
            String token = UUID.randomUUID().toString();
            //@ The lock. nx lets only one succeed, ex removes it if the builder dies.
            if (r.set("page:lock", token, SetParams.setParams().nx().ex(5)) != null) {
                page = buildPage();
                r.set("page", page, SetParams.setParams().ex(60));
                r.eval(UNLOCK, List.of("page:lock"), List.of(token));       // give back only our own lock
                return page;
            }
            //@ Everybody else sleeps for 20 ms and looks again.
            Thread.sleep(20);
        }
        throw new IllegalStateException("no page after 100 tries");
    }

    static String staleIsFine() throws InterruptedException {
        Map<String, String> page = r.hgetAll("page2");
        //@ The soft limit is stored next to the text.
        if (Long.parseLong(page.get("fresh_until")) > System.currentTimeMillis()) return page.get("text");
        if (r.set("page2:lock", "1", SetParams.setParams().nx().ex(5)) != null) {       // one reader renews it
            storePage2(buildPage(), 60_000);
        }
        //@ No waiting: the old page is good enough for these readers.
        return page.get("text");
    }

    static void storePage2(String text, long freshMs) {
        r.hset("page2", Map.of("text", text, "fresh_until", String.valueOf(System.currentTimeMillis() + freshMs)));
    }

    static void crowd(String name, Callable<String> reader) throws Exception {
        built.set(0);
        Callable<Boolean> visit = () -> {
            long start = System.nanoTime();
            if (!reader.call().equals("front page")) throw new IllegalStateException("wrong page");
            return System.nanoTime() - start < 150_000_000;                 // served in less than 0.15 s
        };
        int quick = 0;
        try (var people = Executors.newFixedThreadPool(50)) {
            List<Future<Boolean>> visits = new ArrayList<>();
            for (int i = 0; i < 50; i++) visits.add(people.submit(visit));
            for (var v : visits) if (v.get()) quick++;
        }
        System.out.printf("%-14s page built %2d times, readers served at once: %d%n", name, built.get(), quick);
    }

    public static void main(String[] args) throws Exception {
        r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        r.ping();
        crowd("naive", Main::naive);
        r.del("page");
        crowd("oneBuilder", Main::oneBuilder);
        storePage2("front page", -1000);                                    // it has just expired
        crowd("staleIsFine", Main::staleIsFine);
        r.close();
    }
}
