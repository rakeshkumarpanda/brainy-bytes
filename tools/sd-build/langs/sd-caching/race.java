//@note Redis runs the script, not Java, so the script is the same text in every language. The method eval sends it together with the keys and the values.
// The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
// We play the unlucky order step by step on a real Redis, first without and then with a lease.
import java.util.List;
import java.util.UUID;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    // Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
    //@ A small script that runs inside Redis. Nothing else can happen between its lines.
    static final String SET_WITH_LEASE = """
            //@ Compare my token with the one that is stored.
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
            //@ The miss gives the reader a token. nx means: only if nobody else has one. ex(10) lets it die after 10 seconds.
            r.set("price:lease", token, SetParams.setParams().nx().ex(10));
        }
        //@ The reader has the old price in its hand now.
        int seen = databasePrice;
        System.out.println("reader: reads " + seen + " from the database and is then held up");
        databasePrice = 500;
        //@ The writer deletes the copy and also the token.
        r.del("price", "price:lease");
        System.out.println("writer: sets the price to 500 and deletes the copy");
        if (withLease) {
            //@ The reader tries to store what it has seen.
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
