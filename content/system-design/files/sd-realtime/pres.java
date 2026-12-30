// 6.2 Realtime: long polling, SSE, WebSockets and presence
// Program "pres" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" pres.java (Java 21 or newer).

// Who is online? Every device sends a sign of life each 10 seconds. Redis keeps the last one of each device.
import java.util.List;
import java.util.Map;
import redis.clients.jedis.RedisClient;

public class Main {
    static final int BEAT = 10, GRACE = 25;                 // a device may miss one beat and still counts as here
    static final String SWEEP = """
            -- remove devices that were silent too long, and tell which people have no device left
            local gone, dead = {}, redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
            for _, device in ipairs(dead) do
              redis.call('ZREM', KEYS[1], device)
              local person = string.match(device, '^[^/]+')
              if redis.call('HINCRBY', KEYS[2], person, -1) == 0 then
                redis.call('HDEL', KEYS[2], person)
                gone[#gone + 1] = person
              end
            end
            return gone
            """;

    record Silence(int from, int to) {                      // the seconds in which a device sends nothing
        boolean covers(int now) {
            return from <= now && now < to;
        }
    }

    static void beat(RedisClient redis, String device, int now) {
        if (redis.zadd("seen", now, device) == 1) {         // 1 when the device is new
            String person = device.split("/")[0];
            if (redis.hincrBy("devices", person, 1) == 1) {
                System.out.printf("%4d s  %s comes online with %s%n", now, person, device);
            }
        }
    }

    static void sweep(RedisClient redis, String script, int now) {
        var gone = (List<?>) redis.evalsha(script, List.of("seen", "devices"), List.of(String.valueOf(now - GRACE)));
        for (Object person : gone) System.out.printf("%4d s  %s goes offline%n", now, person);
    }

    public static void main(String[] args) {
        try (var redis = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))) {
            String script = redis.scriptLoad(SWEEP);
            var silent = Map.of("ben/phone", new Silence(20, 35), "asha/phone", new Silence(30, 999), "asha/laptop", new Silence(60, 999));
            for (int now = 0; now <= 120; now++) {          // we play two minutes, second by second
                if (now % BEAT == 0) {
                    for (String device : List.of("asha/phone", "asha/laptop", "ben/phone")) {
                        if (!silent.get(device).covers(now)) beat(redis, device, now);
                    }
                }
                if (now % 5 == 0) sweep(redis, script, now);
                if (now == 34) {
                    int last = redis.zscore("seen", "ben/phone").intValue();
                    System.out.println("  34 s  Ben is in a tunnel, last sign " + last + " s, still shown as online");
                }
            }
            System.out.println("online at the end: " + redis.hkeys("devices"));
        }
    }
}
