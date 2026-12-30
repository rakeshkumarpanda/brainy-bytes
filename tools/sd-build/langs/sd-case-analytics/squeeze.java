//@note Streams of numbers know sum, average and max. Python counts the boxes with bisect on a sorted list. Here a filter counts them directly, which is easier to read and fast enough for a thousand numbers.
// Sixty measurements of one server, one for each second. We keep one line for the minute. What survives?
import java.util.Arrays;
import java.util.stream.IntStream;

public class Main {
    static int[] repeat(int value, int times) {
        int[] all = new int[times];
        Arrays.fill(all, value);
        return all;
    }

    static int[] join(int[] a, int... b) {
        int[] all = Arrays.copyOf(a, a.length + b.length);
        System.arraycopy(b, 0, all, a.length, b.length);
        return all;
    }

    static double avg(int[] v) {
        return Arrays.stream(v).average().orElse(0);
    }

    static int p99(int[] v) {
        int[] sorted = v.clone();
        Arrays.sort(sorted);
        return sorted[(int) Math.ceil(v.length * 0.99) - 1];
    }

    static final int[] EDGES = {10, 25, 50, 100, 250, 500, 1000, 2500};

    static int[] boxes(int[] v) {                                 // how many are at most 10, at most 25, ...
        return Arrays.stream(EDGES).map(edge -> (int) Arrays.stream(v).filter(x -> x <= edge).count()).toArray();
    }

    public static void main(String[] args) {
        int[] times = join(repeat(20, 57), 900, 950, 980);        // milliseconds: three seconds of this minute were terrible
        System.out.printf("average: %.1f  largest: %d%n", avg(times), Arrays.stream(times).max().orElse(0));

        // Two servers with different load. The average of the averages is wrong, and so is the average of percentiles.
        int[] busy = join(repeat(100, 900), repeat(300, 100)), quiet = join(repeat(10, 9), 2000);
        int[] all = join(busy, quiet);
        System.out.printf("average of two averages: %.1f   true average: %.1f%n", (avg(busy) + avg(quiet)) / 2, avg(all));
        System.out.printf("average of two p99:      %.1f   true p99: %d%n", (p99(busy) + p99(quiet)) / 2.0, p99(all));

        // Counts in fixed boxes can be added, for any number of servers and minutes.
        int[] a = boxes(busy), b = boxes(quiet);
        int[] both = IntStream.range(0, EDGES.length).map(i -> a[i] + b[i]).toArray();
        double need = Math.ceil(both[both.length - 1] * 0.99);
        int box = 0;
        while (both[box] < need) box++;
        System.out.println("p99 from added boxes: at most " + EDGES[box] + " ms");
    }
}
