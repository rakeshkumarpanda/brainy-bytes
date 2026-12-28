//@note The dead Redis is reached with a client of its own that has short timeouts. Jedis does not retry by itself.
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
                //@ Take a whole packet in one step.
                int taken = (int) r.incrBy("minute:" + packet + ":" + customer, packet);
                //@ Near the limit only a part of the packet is really free.
                mine = Math.clamp(LIMIT - (taken - packet), 0, packet);
            }
            //@ The normal case: no network at all.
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
            //@ Any error of the limiter lets the request pass.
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

        //@ A Redis that does not exist, with a short timeout and no retries.
        var impatient = DefaultJedisClientConfig.builder().connectionTimeoutMillis(50).socketTimeoutMillis(50).build();
        try (RedisClient gone = RedisClient.builder().hostAndPort("127.0.0.1", 1).clientConfig(impatient).build()) {
            long start = System.nanoTime();
            String answer = guarded(gone, "asha");
            double milliseconds = (System.nanoTime() - start) / 1e6;
            System.out.println("Redis is gone: " + answer + "   in less than 60 ms: " + (milliseconds < 60));
        }
    }
}
