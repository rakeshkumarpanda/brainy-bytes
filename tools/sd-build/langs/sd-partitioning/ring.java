//@note A TreeMap is a sorted map, so it is the ring: tailMap gives everything clockwise from a place, and what stands before the key comes after it. No list and no bisect is needed. The last four bytes of the md5 are the remainder of the division by 2 to the power of 32.
import java.nio.ByteBuffer;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.TreeSet;
import java.util.stream.IntStream;

public class Main {
    static long h(String text) {
        try {
            //@ The hash must be the same on every machine and after every restart.
            byte[] sum = MessageDigest.getInstance("MD5").digest(text.getBytes());
            return Integer.toUnsignedLong(ByteBuffer.wrap(sum).getInt(12));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);     // every Java has MD5
        }
    }

    static class Ring {
        final TreeMap<Long, String> ring = new TreeMap<>();

        Ring(List<String> nodes, int points) {
            for (String node : nodes) {
                //@ Each machine appears as often as it has points.
                for (int i = 0; i < points; i++) ring.put(h(node + "/" + i), node);
            }
        }

        /** Walk clockwise from the key and take the first different machines. */
        List<String> owners(String key, int copies) {
            long place = h(key);
            List<String> found = new ArrayList<>();
            //@ First the part behind the key, then over the top of the circle and on from the beginning.
            for (Collection<String> part : List.of(ring.tailMap(place, false).values(), ring.headMap(place, true).values())) {
                for (String node : part) {
                    if (found.size() == copies) return found;
                    //@ Copies must be on different machines, so further places of the same one are skipped.
                    if (!found.contains(node)) found.add(node);
                }
            }
            return found;
        }

        String owner(String key) {
            return owners(key, 1).getFirst();
        }
    }

    public static void main(String[] args) {
        List<String> keys = IntStream.range(0, 20_000).mapToObj(i -> "user:" + i).toList();
        List<String> old = List.of("n1", "n2", "n3", "n4", "n5"), larger = List.of("n1", "n2", "n3", "n4", "n5", "n6");
        long moved = keys.stream().filter(k -> h(k) % 5 != h(k) % 6).count();
        System.out.printf("hash modulo:      %5.1f%% of the keys move%n", 100.0 * moved / keys.size());
        for (int points : new int[] {1, 16, 256}) {
            Ring a = new Ring(old, points), b = new Ring(larger, points);
            Map<String, Integer> load = new TreeMap<>();
            TreeSet<String> givers = new TreeSet<>(), takers = new TreeSet<>();
            int gone = 0;
            for (String key : keys) {
                String before = a.owner(key), after = b.owner(key);
                load.merge(before, 1, Integer::sum);
                if (!before.equals(after)) {
                    gone++;
                    givers.add(before);
                    takers.add(after);
                }
            }
            int fullest = load.values().stream().max(Integer::compare).orElseThrow();
            System.out.printf("%3d points each:  %5.1f%% move, all of them to n6: %b, fullest / average = %.2f, given by %d machines%n",
                    points, 100.0 * gone / keys.size(), takers.equals(new TreeSet<>(List.of("n6"))), fullest / (keys.size() / 5.0), givers.size());
        }

        Ring ring = new Ring(old, 256);
        System.out.println("three copies of user:7 are on " + ring.owners("user:7", 3));
        Ring without = new Ring(List.of("n1", "n3", "n4", "n5"), 256);
        Map<String, Integer> heirs = new TreeMap<>();
        for (String key : keys) {
            if (ring.owner(key).equals("n2")) heirs.merge(without.owner(key), 1, Integer::sum);
        }
        System.out.println("n2 fails, its keys go to " + heirs);
    }
}
