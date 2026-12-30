// 2.6 Rate limiting and load shedding
// Program "lua" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" lua.java (Java 21 or newer).

// A token bucket that all app servers share. The whole decision runs inside Redis.
import java.util.ArrayList;
import java.util.List;
import java.util.TreeSet;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import redis.clients.jedis.RedisClient;

public class Main {
    static final String URL = System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0");
    static final String TAKE = """
            local size, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
            local t = redis.call('TIME')
            local now = t[1] * 1000 + math.floor(t[2] / 1000)
            local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
            local tokens = tonumber(b[1]) or size
            local at = tonumber(b[2]) or now
            tokens = math.min(size, tokens + (now - at) * rate / 1000)
            local wait = 0
            if tokens >= 1 then
              tokens = tokens - 1
            else
              wait = math.ceil((1 - tokens) * 1000 / rate)
            end
            redis.call('HSET', KEYS[1], 'tokens', tokens, 'at', now)
            redis.call('PEXPIRE', KEYS[1], math.ceil(size * 1000 / rate))
            return {wait == 0 and 1 or 0, math.floor(tokens), wait}
            """;

    record Answer(boolean ok, long left, long waitMs) {}

    static class AppServer {
        final RedisClient redis = RedisClient.create(URL);
        final String take = redis.scriptLoad(TAKE);

        Answer ask(String customer) {
            return ask(customer, 20, 10);
        }

        Answer ask(String customer, int size, int rate) {
            var answer = (List<?>) redis.evalsha(take, List.of("limit:{" + customer + "}"), List.of("" + size, "" + rate));
            return new Answer(answer.get(0).equals(1L), (Long) answer.get(1), (Long) answer.get(2));
        }
    }

    static final List<AppServer> servers = List.of(new AppServer(), new AppServer(), new AppServer());

    // n requests of one customer, spread over the three servers, all at once
    static int rush(int n) throws InterruptedException, ExecutionException {
        int allowed = 0;
        var start = new CountDownLatch(1);
        try (var team = Executors.newFixedThreadPool(n)) {
            List<Future<Answer>> answers = new ArrayList<>();
            for (int i = 0; i < n; i++) {
                AppServer server = servers.get(i % 3);
                answers.add(team.submit(() -> {
                    start.await();
                    return server.ask("asha");
                }));
            }
            start.countDown();
            for (var answer : answers) {
                if (answer.get().ok()) allowed++;
            }
        }
        return allowed;
    }

    public static void main(String[] args) throws InterruptedException, ExecutionException {
        AppServer first = servers.getFirst();
        System.out.println("a rush of 60 requests: allowed " + rush(60));
        System.out.println("one more: " + (first.ask("asha").ok() ? "allowed" : "refused with a waiting time"));
        System.out.println("another customer: allowed, tokens left " + servers.get(1).ask("ben").left());
        Thread.sleep(1020);
        System.out.println("a second later, 60 again: allowed " + rush(60));
        System.out.println("keys in Redis: " + new TreeSet<>(first.redis.keys("*")) + "  life of the key at most " + 1000 * 20 / 10 + " ms");
        long start = System.nanoTime();
        for (int i = 0; i < 2000; i++) first.ask("user" + i % 100, 1000, 1000);
        double milliseconds = (System.nanoTime() - start) / 2000 / 1e6;
        System.out.println("one decision takes less than a millisecond: " + (milliseconds < 1));
        for (AppServer server : servers) server.redis.close();
    }
}
