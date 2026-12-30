//@note The client is Jedis. Every command of Redis is a method with nearly the same name, for example HINCRBY is hincrBy. A key that is gone gives null.
// Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
import static redis.clients.jedis.params.ZRangeParams.zrangeParams;

import com.google.gson.Gson;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.ScanParams;
import redis.clients.jedis.params.SetParams;

public class Main {
    record Session(int user, String name) {}

    public static void main(String[] args) throws InterruptedException {
        try (var r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))) {
            // 1. A session: one key, one value, and a time to live
            //@ px sets the time to live in milliseconds. After that Redis removes the key by itself.
            r.set("session:ab12", new Gson().toJson(new Session(7, "Asha")), SetParams.setParams().px(300));
            System.out.println("session now:        " + r.get("session:ab12"));
            //@ Wait until the time is over, then ask again.
            Thread.sleep(400);
            System.out.println("after 0.4 seconds:  " + r.get("session:ab12"));

            // 2. A basket: a hash, so that one item can change without rewriting the others
            //@ A hash holds several fields under one key.
            r.hset("basket:7", Map.of("book:10", "1", "book:11", "2"));
            //@ Only this field changes, and Redis does it in one step, so two clicks cannot get in each other's way.
            r.hincrBy("basket:7", "book:10", 1);
            System.out.println("basket of user 7:   " + r.hgetAll("basket:7"));

            // 3. Best sellers: a sorted set keeps its members in order of their score
            //@ Add to the score of a member. The set stays sorted all the time.
            r.zincrby("sold:2026-12", 41, "Dune");
            r.zincrby("sold:2026-12", 17, "Emma");
            r.zincrby("sold:2026-12", 63, "The Hobbit");
            r.zincrby("sold:2026-12", 5, "Dune");
            System.out.println("top two:            " + r.zrangeWithScores("sold:2026-12", zrangeParams(0, 1).rev()));

            // 4. The question that this model cannot answer directly
            for (int u = 100; u < 1100; u++) r.hset("basket:" + u, Map.of("book:" + u % 40, "1"));
            Set<String> asked = new HashSet<>();         // a set, because a scan may show a key twice
            int found = 0;
            String cursor = ScanParams.SCAN_POINTER_START;
            do {
                //@ Walk through all keys that begin with basket, in portions. The cursor says where the next portion begins.
                var portion = r.scan(cursor, new ScanParams().match("basket:*").count(500));
                for (String key : portion.getResult()) {
                    if (asked.add(key) && r.hexists(key, "book:10")) found++;
                }
                cursor = portion.getCursor();
            } while (!cursor.equals(ScanParams.SCAN_POINTER_START));
            System.out.printf("who has book 10 in the basket? looked into %,d baskets to find %d%n", asked.size(), found);
        }
    }
}
