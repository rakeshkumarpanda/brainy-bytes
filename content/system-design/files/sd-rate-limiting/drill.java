// 2.6 Rate limiting and load shedding
// Program "drill" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" drill.java (Java 21 or newer).

// Two parts of the drill: fewer trips to Redis with small loans of tokens, and what happens when Redis is gone.
import java.util.List;
import java.util.stream.Stream;
import redis.clients.jedis.DefaultJedisClientConfig;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.exceptions.JedisException;

public class Main {
    static final int LIMIT = 1000;                              // requests per minute for one customer
    static RedisClient r;

    // An app server that borrows tokens in packets and spends them from its own memory.
    static class Server {
        final int packet;
        int mine = 0, trips = 0;

        Server(int packet) {
            this.packet = packet;
        }

        boolean allow(String customer) {
            if (mine == 0) {
                trips++;
                int taken = (int) r.incrBy("minute:" + packet + ":" + customer, packet);
                mine = Math.clamp(LIMIT - (taken - packet), 0, packet);
            }
            if (mine > 0) {
                mine--;
                return true;
            }
            return false;
        }
    }

    static String guarded(RedisClient redis, String customer) {
        try {
            return (redis.incr("minute:" + customer) <= LIMIT) + " decided by Redis";
        } catch (JedisException e) {
            return true + " let through, " + e.getClass().getSimpleName();      // fail open, and count it for the alarm
        }
    }

    public static void main(String[] args) {
        r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
        System.out.println("packet   allowed of 990   trips to Redis   tokens left unused in servers");
        for (int packet : new int[] {1, 10, 100}) {
            List<Server> fleet = Stream.generate(() -> new Server(packet)).limit(8).toList();
            int allowed = 0;
            for (int i = 0; i < 990; i++) {
                if (fleet.get(i % 8).allow("asha")) allowed++;
            }
            int trips = fleet.stream().mapToInt(s -> s.trips).sum(), left = fleet.stream().mapToInt(s -> s.mine).sum();
            System.out.printf("%6d %16d %16d %16d%n", packet, allowed, trips, left);
        }
        r.close();

        var impatient = DefaultJedisClientConfig.builder().connectionTimeoutMillis(50).socketTimeoutMillis(50).build();
        try (RedisClient gone = RedisClient.builder().hostAndPort("127.0.0.1", 1).clientConfig(impatient).build()) {
            long start = System.nanoTime();
            String answer = guarded(gone, "asha");
            double milliseconds = (System.nanoTime() - start) / 1e6;
            System.out.println("Redis is gone: " + answer + "   in less than 60 ms: " + (milliseconds < 60));
        }
    }
}
