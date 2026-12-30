//@note The range(300) of the lesson text is random.nextInt(300) here. INFO comes back from Jedis as one long text, so a small method picks out the number of one line.
//@varies The random numbers of Java are others than those of Python, so a hit rate can differ by a few percent and the conclusion is the same. The error text begins with OOM, the code that Redis sends in front of the message.
// The same day of traffic against a real Redis with a memory limit, once for each eviction policy.
// 300 popular products are read all day. In between, a robot reads 6,000 other products once each.
import java.util.List;
import java.util.Random;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.exceptions.JedisDataException;
import redis.clients.jedis.params.SetParams;

public class Main {
    static final String VALUE = "x".repeat(1000);              // each product page is 1,000 bytes
    static RedisClient r;

    static long info(String section, String field) {
        return r.info(section).lines().filter(line -> line.startsWith(field + ":"))
                .mapToLong(line -> Long.parseLong(line.substring(field.length() + 1))).findFirst().orElseThrow();
    }

    static boolean read(String key) {
        if (r.get(key) != null) return true;
        //@ A miss stores the page. If memory is full, Redis evicts something by itself.
        r.set(key, VALUE, SetParams.setParams().ex(3600));
        return false;
    }

    static void oneDay(String policy) {
        var random = new Random(1);
        r.flushAll();
        r.configSet("maxmemory", "0");
        r.configSet("maxmemory-policy", policy);
        //@ The limit: what Redis uses now plus 700,000 bytes. This is room for a few hundred pages.
        r.configSet("maxmemory", String.valueOf(info("memory", "used_memory") + 700_000));
        //@ The morning: only people. The popular pages fill the cache and collect reads.
        for (int i = 0; i < 6000; i++) read("popular:" + random.nextInt(300));
        long before = info("stats", "evicted_keys");
        int hits = 0;
        for (int i = 0; i < 6000; i++) {
            //@ The robot arrives and people go on. Between two people there is always one page of the robot.
            read("robot:" + i);
            if (read("popular:" + random.nextInt(300))) hits++;
        }
        long evicted = info("stats", "evicted_keys") - before;
        System.out.printf("%-15s hit rate of people %3.0f%%   keys in memory about %d, evicted about %d%n",
                policy, 100.0 * hits / 6000, roundTo(r.dbSize(), 100), roundTo(evicted, 1000));
    }

    static long roundTo(long n, int step) {
        return Math.round((double) n / step) * step;
    }

    public static void main(String[] args) {
        r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        for (String policy : List.of("allkeys-lru", "allkeys-lfu", "allkeys-random")) oneDay(policy);

        r.configSet("maxmemory-policy", "allkeys-lfu");
        r.configSet("maxmemory", "0");
        r.flushAll();
        r.set("quiet", "some text");
        r.set("busy", "some text");
        for (int i = 0; i < 1000; i++) r.get("busy");
        //@ Redis shows the small counter of a key when an LFU policy is active.
        System.out.println("LFU counter after 0 reads: " + r.objectFreq("quiet")
                + " and after 1,000 reads: about " + roundTo(r.objectFreq("busy"), 10));

        r.configSet("maxmemory-policy", "noeviction");
        r.configSet("maxmemory", String.valueOf(info("memory", "used_memory") + 50_000));
        try {
            //@ With noeviction a full Redis refuses writes.
            for (int i = 0; i < 1000; i++) r.set("fill:" + i, VALUE);
        } catch (JedisDataException e) {
            System.out.println("noeviction: " + e.getMessage());
        }
        //@ Always reset such settings, other programs use the same server.
        r.configSet("maxmemory", "0");
        r.flushAll();
        r.close();
    }
}
