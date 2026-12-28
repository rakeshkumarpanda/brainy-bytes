//@note A TreeMap keeps its keys in order, so it is the ring. Its method higherEntry finds the next point clockwise, which is the work of bisect in the Python version.
// 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Arrays;
import java.util.TreeMap;
import java.util.stream.IntStream;

public class Main {
    static final long[] USERS = IntStream.range(0, 1000).mapToLong(i -> h("user-" + i)).toArray();

    //@ A hash: the same text always gives the same number, and it looks random. The first 4 bytes are enough.
    static long h(String text) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(text.getBytes());
            return Integer.toUnsignedLong(ByteBuffer.wrap(digest).getInt());
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);      // every Java has SHA-256
        }
    }

    static int[] byModulo(int n) {
        //@ The simple rule: the remainder after dividing by the number of servers.
        return Arrays.stream(USERS).mapToInt(u -> (int) (u % n)).toArray();
    }

    static int[] byRing(int n, int points) {
        var ring = new TreeMap<Long, Integer>();
        for (int s = 0; s < n; s++) {
            //@ Each server gets several points on the ring under different names.
            for (int p = 0; p < points; p++) ring.put(h("server-" + s + "-" + p), s);
        }
        return Arrays.stream(USERS).mapToInt(u -> {
            //@ higherEntry finds the next point clockwise. If there is none, we jump over the top of the ring to the first point.
            var next = ring.higherEntry(u);
            return (next != null ? next : ring.firstEntry()).getValue();
        }).toArray();
    }

    static void report(String name, int[] before, int[] after) {
        //@ Compare the server of each user before and after the change.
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
