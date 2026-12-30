//@note A BitSet of the Java library holds the bits of the Bloom filter. The CopyManager of the Postgres driver sends the links with COPY. Collections.binarySearch finds the link that belongs to a random number, which is the work of random.choices with weights in Python.
//@varies The random numbers of Java are others than those of Python, so the counts differ a little and the conclusions are the same.
// The read path on a real Postgres and a real Redis: how many questions reach the database?
import java.io.IOException;
import java.io.StringReader;
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.BitSet;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.postgresql.PGConnection;
import redis.clients.jedis.RedisClient;
import redis.clients.jedis.params.SetParams;

public class Main {
    static final String LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
    static final Random random = new Random(4);
    //@ Ten bits for each link, as in the chapter on counting and checking at scale.
    static final int BITS = 10 * 5000;                          // a Bloom filter: ten bits for each link, seven marks
    static final BitSet bloom = new BitSet(BITS);

    static RedisClient cache;
    static PreparedStatement look;
    static int asked = 0;

    static String randomCode() {
        return random.ints(7, 0, 62).mapToObj(i -> LETTERS.substring(i, i + 1)).collect(Collectors.joining());
    }

    static int[] places(String code) {
        try {
            var hash = ByteBuffer.wrap(MessageDigest.getInstance("SHA-256").digest(code.getBytes()));
            int[] places = new int[7];
            for (int i = 0; i < 7; i++) places[i] = Integer.remainderUnsigned(hash.getInt(), BITS);
            return places;
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);                 // every Java has SHA-256
        }
    }

    static boolean mayExist(String code) {
        for (int p : places(code)) {
            if (!bloom.get(p)) return false;
        }
        return true;
    }

    static String find(String code) throws SQLException {
        asked++;
        look.setString(1, code);
        try (var row = look.executeQuery()) {
            return row.next() ? row.getString("target") : null;
        }
    }

    static String resolve(String code, boolean useBloom) throws SQLException {
        if (useBloom && !mayExist(code)) return null;           // surely never given out
        String known = cache.get("l:" + code);
        //@ We stored an empty text for a code that does not exist.
        if (known != null) return known.isEmpty() ? null : known;       // an empty text means: we know that it does not exist
        String target = find(code);
        //@ Real links stay for an hour, the answer no only for 30 seconds, because the code may be given out soon.
        cache.set("l:" + code, target != null ? target : "", SetParams.setParams().ex(target != null ? 3600 : 30));
        return target;
    }

    static void play(String name, List<String> clicks, boolean useBloom) throws SQLException {
        asked = 0;
        for (String code : clicks) resolve(code, useBloom);
        System.out.printf("%-44s %,6d clicks, %,5d questions to Postgres%n", name, clicks.size(), asked);
    }

    /** Chooses links by their place: place 1 is clicked twice as often as place 2. */
    static List<String> popular(List<String> codes, int n) {
        List<Double> upTo = new ArrayList<>();
        double sum = 0;
        //@ The link on place 1 is clicked twice as often as place 2 and ten times as often as place 10.
        for (int rank = 1; rank <= codes.size(); rank++) upTo.add(sum += 1.0 / rank);
        double all = sum;
        return Stream.generate(() -> {
            int at = Collections.binarySearch(upTo, random.nextDouble() * all);
            return codes.get(at >= 0 ? at : -at - 1);           // a negative answer says between which two sums the number lies
        }).limit(n).toList();
    }

    static void fill(Connection db, List<String> codes) throws SQLException, IOException {
        try (var s = db.createStatement()) {
            s.execute("CREATE TABLE link (code text PRIMARY KEY, target text NOT NULL)");
        }
        String rows = codes.stream().map(code -> code + "\thttps://example.com/" + code + "\n").collect(Collectors.joining());
        db.unwrap(PGConnection.class).getCopyAPI().copyIn("COPY link FROM STDIN", new StringReader(rows));
        for (String code : codes) {
            for (int p : places(code)) bloom.set(p);
        }
    }

    public static void main(String[] args) throws SQLException, IOException {
        try (var db = DriverManager.getConnection(System.getenv().getOrDefault("SD_PG_JDBC", "jdbc:postgresql://127.0.0.1:5432/postgres?user=postgres"));
             var redis = RedisClient.create(System.getenv().getOrDefault("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))) {
            List<String> codes = Stream.generate(Main::randomCode).distinct().limit(5000).toList();
            fill(db, codes);
            cache = redis;
            look = db.prepareStatement("SELECT target FROM link WHERE code = ?");

            List<String> people = popular(codes, 30_000);
            var top = new HashSet<>(codes.subList(0, 50));
            double share = 100.0 * people.stream().filter(top::contains).count() / people.size();
            System.out.printf("the 50 most popular of 5,000 links get %.0f%% of the clicks%n", share);
            play("people, cache empty at the start", people, false);
            play("the same people again, cache warm", people, false);
            play("a robot repeats one code that does not exist", Collections.nCopies(3000, "AAAAAAA"), false);
            List<String> robot = Stream.generate(Main::randomCode).limit(3000).toList();
            play("a robot tries 3,000 different codes", robot, false);
            cache.flushDB();
            play("the same robot, with a Bloom filter in front", robot, true);
        }
    }
}
