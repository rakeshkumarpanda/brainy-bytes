// 2.1 Load balancers, proxies and gateways
// Program "modring" in Java, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with java modring.java (Java 21 or newer).

// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.TreeMap;
import java.util.stream.IntStream;

public class Main {
    static final long[] USERS = IntStream.range(0, 1000).mapToLong(i -> h("user-" + i)).toArray();

    static long h(String text) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(text.getBytes());
            return Integer.toUnsignedLong(ByteBuffer.wrap(digest).getInt());
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);      // every Java has SHA-256
        }
    }

    static int[] byModulo(int n) {
        return Arrays.stream(USERS).mapToInt(u -> (int) (u % n)).toArray();
    }

    static int[] byRing(int n, int points) {
        var ring = new TreeMap<Long, Integer>();
        for (int s = 0; s < n; s++) {
            for (int p = 0; p < points; p++) ring.put(h("server-" + s + "-" + p), s);
        }
        return Arrays.stream(USERS).mapToInt(u -> {
            var next = ring.higherEntry(u);
            return (next != null ? next : ring.firstEntry()).getValue();
        }).toArray();
    }

    static void report(String name, int[] before, int[] after) {
        long moved = IntStream.range(0, USERS.length).filter(i -> before[i] != after[i]).count();
        int[] sizes = new int[5];
        for (int server : after) sizes[server]++;
        System.out.printf("%-22s moved %3.0f%%   users per server %s%n", name, 100.0 * moved / USERS.length, Arrays.toString(sizes));
    }

    public static void main(String[] args) {
        report("hash modulo N", byModulo(4), byModulo(5));
        report("ring, 1 point each", byRing(4, 1), byRing(5, 1));
        report("ring, 100 points each", byRing(4, 100), byRing(5, 100));
    }
}
