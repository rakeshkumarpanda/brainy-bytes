//@note JedisPubSub calls onSubscribe when the subscription stands, so the program waits for this moment with a CountDownLatch before it loads the list. A ConcurrentHashMap is safe when the listening thread and the checks use it at the same time.
// Taking a right back: a version number for each user, pushed to every service, so that tokens stay checkable without questions.
import com.google.gson.Gson;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.util.Base64;
import java.util.HexFormat;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import redis.clients.jedis.JedisPubSub;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    record Claims(String sub, long ver, long exp) {}
    record News(String user, long ver) {}

    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
    static final Gson JSON = new Gson();
    static final int TTL = 600;

    static String seal(String body) throws GeneralSecurityException {
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec("only for this example".getBytes(), "HmacSHA256"));
        return HexFormat.of().formatHex(mac.doFinal(body.getBytes()));
    }

    static String token(String user, long now) throws GeneralSecurityException {                // made by the login server
        String version = r.get("ver:" + user);
        //@ The present version goes into the token when it is made.
        Claims claims = new Claims(user, version == null ? 1 : Long.parseLong(version), now + TTL);
        String body = Base64.getUrlEncoder().encodeToString(JSON.toJson(claims).getBytes());
        return body + "." + seal(body);
    }

    static void revoke(String user, long now) {
        r.set("ver:" + user, "1", SetParams.setParams().nx());
        long version = r.incr("ver:" + user);
        //@ For services that start later. After the end of the last old token the entry is no longer needed.
        r.zadd("revoked", now + TTL, user);                     // after that time all old tokens are dead anyway
        r.publish("revoked", JSON.toJson(new News(user, version)));
    }

    static class Service {
        private final Map<String, Long> least = new ConcurrentHashMap<>();

        Service(boolean listens) throws InterruptedException {
            if (!listens) return;
            var ready = new CountDownLatch(1);
            var bus = new JedisPubSub() {
                @Override public void onSubscribe(String channel, int count) { ready.countDown(); }

                @Override public void onMessage(String channel, String text) {
                    News news = JSON.fromJson(text, News.class);
                    //@ Messages can come twice or in the wrong order. The larger number wins.
                    least.merge(news.user(), news.ver(), Math::max);
                }
            };
            Thread.ofPlatform().daemon().start(() -> r.subscribe(bus, "revoked"));
            //@ The other way round, a message between loading and listening would be lost.
            ready.await();                                      // first listen, then load, so that nothing falls between
            for (String user : r.zrange("revoked", 0, -1)) {
                least.merge(user, Long.parseLong(r.get("ver:" + user)), Math::max);
            }
        }

        String check(String token, long now) throws GeneralSecurityException {
            int dot = token.lastIndexOf('.');
            String body = token.substring(0, dot), seal = token.substring(dot + 1);
            if (!MessageDigest.isEqual(seal.getBytes(), seal(body).getBytes())) return "401 seal";
            Claims c = JSON.fromJson(new String(Base64.getUrlDecoder().decode(body)), Claims.class);
            if (now >= c.exp()) return "401 too old";
            //@ The whole check: one look into a map.
            if (c.ver() < least.getOrDefault(c.sub(), 0L)) return "401 taken back";              // a look into local memory, no question over the network
            return "200";
        }
    }

    public static void main(String[] args) throws InterruptedException, GeneralSecurityException {
        Service deaf = new Service(false), orders = new Service(true);
        String asha = token("asha", 0), ben = token("ben", 0);
        System.out.println("minute 0   deaf: " + deaf.check(asha, 0) + " | listening: " + orders.check(asha, 0));
        revoke("asha", 60);
        Thread.sleep(200);
        System.out.println("minute 1   Asha is dismissed. deaf: " + deaf.check(asha, 61) + " | listening: " + orders.check(asha, 61) + " | ben: " + orders.check(ben, 61));
        Service late = new Service(true);
        System.out.println("a service that starts now: " + late.check(asha, 62));
        String fresh = token("asha", 120);
        System.out.println("minute 2   she is hired again, new token: " + orders.check(fresh, 121) + " | the old one: " + orders.check(asha, 121));
        System.out.println("minute 10  the old one is dead anyway. deaf: " + deaf.check(asha, 600));
        System.out.println("entries that can be forgotten at minute 12: " + r.zremrangeByScore("revoked", "-inf", "720"));
        System.exit(0);                                         // the listening threads never end by themselves
    }
}
