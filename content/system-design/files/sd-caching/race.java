// 2.2 Caching patterns and failures
// Program "race" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" race.java (Java 21 or newer).

// The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
// We play the unlucky order step by step on a real Redis, first without and then with a lease.
import java.util.List;
import java.util.UUID;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    // Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
    static final String SET_WITH_LEASE = """
            if redis.call('GET', KEYS[2]) == ARGV[1] then
              redis.call('SET', KEYS[1], ARGV[2], 'EX', 60)
              redis.call('DEL', KEYS[2])
              return 1
            end
            return 0
            """;
    static RedisClient r;
    static int databasePrice = 450;

    static void play(boolean withLease) {
        r.del("price", "price:lease");
        databasePrice = 450;
        String token = UUID.randomUUID().toString();
        System.out.println("reader: looks in the cache and finds " + r.get("price"));
        if (withLease) {
            r.set("price:lease", token, SetParams.setParams().nx().ex(10));
        }
        int seen = databasePrice;
        System.out.println("reader: reads " + seen + " from the database and is then held up");
        databasePrice = 500;
        r.del("price", "price:lease");
        System.out.println("writer: sets the price to 500 and deletes the copy");
        if (withLease) {
            Object stored = r.eval(SET_WITH_LEASE, List.of("price", "price:lease"), List.of(token, String.valueOf(seen)));
            System.out.println("reader: wants to store " + seen + " -> "
                    + (stored.equals(1L) ? "stored" : "refused, the token is gone"));
        } else {
            r.set("price", String.valueOf(seen), SetParams.setParams().ex(60));
            System.out.println("reader: stores " + seen);
        }
        System.out.println("result: cache " + r.get("price") + " database " + databasePrice);
    }

    public static void main(String[] args) {
        r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        System.out.println("without a lease");
        play(false);
        System.out.println("with a lease");
        play(true);
        r.close();
    }
}
