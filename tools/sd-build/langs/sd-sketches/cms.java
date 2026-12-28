//@note The hash of 64 bits is a few lines of its own, so the program needs no package. Random numbers with weights are made with the sums of all weights and Arrays.binarySearch.
//@varies The hash function and the random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
import java.util.Arrays;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

public class Main {
    static final long SEED = 1;

    /** A hash of 64 bits: FNV-1a, and then the bits are mixed once more. Every seed gives another hash function. */
    static long hash(String text) {
        long h = 0xcbf29ce484222325L ^ SEED;
        for (int i = 0; i < text.length(); i++) h = (h ^ text.charAt(i)) * 0x100000001b3L;
        h = (h ^ h >>> 33) * 0xff51afd7ed558ccdL;
        h = (h ^ h >>> 33) * 0xc4ceb9fe1a85ec53L;
        return h ^ h >>> 33;
    }

    static class CountMin {
        final int w, d;
        final int[][] rows;

        CountMin(double share, double chance) {
            w = (int) Math.ceil(Math.E / share);
            d = (int) Math.ceil(Math.log(1 / chance));
            rows = new int[d][w];
        }

        int place(long hash, int row) {
            long a = hash >>> 32, b = hash & 0xffffffffL | 1;
            return (int) ((a + row * b) % w);
        }

        /** Count the key and return the new estimate. */
        int add(String key) {
            long h = hash(key);
            int estimate = Integer.MAX_VALUE;
            for (int i = 0; i < d; i++) estimate = Math.min(estimate, ++rows[i][place(h, i)]);
            return estimate;
        }

        int count(String key) {
            long h = hash(key);
            int estimate = Integer.MAX_VALUE;
            for (int i = 0; i < d; i++) estimate = Math.min(estimate, rows[i][place(h, i)]);
            return estimate;
        }
    }

    /** The names with the largest counts. */
    static List<String> largest(Map<String, Integer> counts, int n) {
        return counts.keySet().stream().sorted(Comparator.comparing(key -> -counts.get(key))).limit(n).toList();
    }

    public static void main(String[] args) {
        // 200,000 views of 50,000 videos. Video number i is chosen with the weight 1 / (i + 1).
        Random random = new Random(1);
        double[] sums = new double[50_000];             // the sum of all weights up to each video
        double sum = 0;
        for (int i = 0; i < sums.length; i++) {
            sum += 1.0 / (i + 1);
            sums[i] = sum;
        }

        CountMin sketch = new CountMin(0.001, 0.01);
        Map<String, Integer> truth = new LinkedHashMap<>(), top = new HashMap<>();
        for (int i = 0; i < 200_000; i++) {
            int at = Arrays.binarySearch(sums, random.nextDouble() * sum);
            String key = "video" + (at < 0 ? -at - 1 : at);     // not found: the place where it would stand
            truth.merge(key, 1, Integer::sum);
            int n = sketch.add(key);
            if (top.containsKey(key) || top.size() < 10) {
                top.put(key, n);
                continue;
            }
            String smallest = null;
            for (String name : top.keySet()) {
                if (smallest == null || top.get(name) < top.get(smallest)) smallest = name;
            }
            if (n > top.get(smallest)) {                // push out the smallest of the ten
                top.remove(smallest);
                top.put(key, n);
            }
        }

        System.out.printf("%d rows of %d: %,d counters for %,d different videos%n", sketch.d, sketch.w, sketch.d * sketch.w, truth.size());
        for (String key : largest(top, 5)) {
            System.out.printf("  %-8s sketch %,6d  truth %,6d%n", key, top.get(key), truth.get(key));
        }
        System.out.println("of the ten real favourites it found " + largest(truth, 10).stream().filter(top::containsKey).count());
        long total = 0, most = 0, within = 0;
        boolean tooLow = false;
        String rare = null;
        for (String key : truth.keySet()) {
            int error = sketch.count(key) - truth.get(key);
            total += error;
            most = Math.max(most, error);
            if (error <= 200) within++;
            if (error < 0) tooLow = true;
            if (rare == null && truth.get(key) == 1) rare = key;
        }
        System.out.printf("never too low: %b, average surplus %.1f, largest %d%n", !tooLow, (double) total / truth.size(), most);
        System.out.printf("promised: at most 200 too much in 99%% of the cases. kept for %.3f%%%n", 100.0 * within / truth.size());
        System.out.println("a video that was seen once: the sketch says " + sketch.count(rare));
    }
}
