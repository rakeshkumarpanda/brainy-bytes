// 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
// Program "login" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Put the jar files of redis.clients:jedis and org.bouncycastle:bcprov-jdk18on (from Maven Central, with the jars they need) into a folder lib.
// Run it with java -cp "lib/*" login.java (Java 21 or newer).

// A login that does not talk too much. Unknown names cost the same time, and guesses are counted for each account and address.
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import org.bouncycastle.crypto.generators.Argon2BytesGenerator;
import org.bouncycastle.crypto.params.Argon2Parameters;
import redis.clients.jedis.RedisClient;

public class Main {
    record Stored(byte[] salt, byte[] hash) {
        static Stored of(String password) {
            byte[] salt = new byte[16];
            new SecureRandom().nextBytes(salt);
            return new Stored(salt, argon2id(password, salt));
        }

        boolean verify(String password) { return MessageDigest.isEqual(hash, argon2id(password, salt)); }
    }

    record Answer(int status, String words) {
        @Override public String toString() { return status + " " + words; }
    }

    static final RedisClient r = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"));
    static final Map<String, Stored> users = Map.of("asha", Stored.of("tea-and-rain-7"));
    static final Stored NOBODY = Stored.of("a password that belongs to nobody");
    static final String SAME = "Name or password is wrong.";

    static byte[] argon2id(String password, byte[] salt) {
        var generator = new Argon2BytesGenerator();
        generator.init(new Argon2Parameters.Builder(Argon2Parameters.ARGON2_id).withSalt(salt)
                .withMemoryAsKB(19 * 1024).withIterations(2).withParallelism(1).build());
        byte[] result = new byte[32];
        generator.generateBytes(password.getBytes(), result);
        return result;
    }

    static int count(String key) {
        String n = r.get(key);
        return n == null ? 0 : Integer.parseInt(n);
    }

    static void failure(String key, int seconds) {
        if (r.incr(key) == 1) r.expire(key, seconds);           // the count forgets itself
    }

    static Answer login(String name, String password, String address) {
        String pair = "fail:" + name + ":" + address, from = "fail:from:" + address;
        if (count(pair) >= 5 || count(from) >= 20) return new Answer(429, "Too many tries. Please wait a few minutes.");
        Stored stored = users.getOrDefault(name, NOBODY);       // unknown names are checked against nobody's password
        boolean good = stored.verify(password) && users.containsKey(name);
        if (!good) {
            failure(pair, 900);
            failure(from, 900);
            return new Answer(401, SAME);
        }
        r.del(pair);
        return new Answer(200, "Welcome.");
    }

    static double time(String name) {
        long start = System.nanoTime();
        for (int i = 0; i < 5; i++) login(name, "wrong", "test-" + name + "-" + i);
        return System.nanoTime() - start;
    }

    public static void main(String[] args) {
        System.out.println("right password:    " + login("asha", "tea-and-rain-7", "203.0.113.5"));
        System.out.println("wrong password:    " + login("asha", "nope", "203.0.113.5"));
        System.out.println("unknown name:      " + login("zoe", "nope", "203.0.113.5"));
        double known = time("asha"), unknown = time("zoe");
        System.out.println("the times differ by less than half: " + (0.5 < known / unknown && known / unknown < 2));

        List<Integer> answers = new ArrayList<>();
        for (int i = 0; i < 7; i++) answers.add(login("asha", "guess " + i, "198.51.100.9").status());
        System.out.println("seven guesses from one address: " + answers);
        System.out.println("Asha herself, from her own home: " + login("asha", "tea-and-rain-7", "203.0.113.5"));

        answers.clear();
        for (int i = 0; i < 22; i++) answers.add(login("user" + i, "sunshine", "198.51.100.77").status());
        System.out.println("one password, 22 names, one address: " + Collections.frequency(answers, 401) + " refused, "
                + Collections.frequency(answers, 429) + " stopped");
        r.close();
    }
}
