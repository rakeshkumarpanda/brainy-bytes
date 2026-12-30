// 1.3 Latency numbers, percentiles and estimation
// Program "pct" in Java, from the Brainy Bytes System Design subject.
// Run it with java pct.java (Java 21 or newer).

// Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
import java.util.Arrays;

public class Main {
    static int percentile(int[] values, int p) {
        // nearest rank: the smallest value that at least p percent of the values are at or below
        int[] ordered = values.clone();
        Arrays.sort(ordered);
        int rank = Math.max(1, (int) Math.ceil(p * ordered.length / 100.0));
        return ordered[rank - 1];
    }

    public static void main(String[] args) {
        int[] times = {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950};

        double mean = (double) Arrays.stream(times).sum() / times.length;
        System.out.printf("mean %.1f ms%n", mean);
        for (int p : new int[] {50, 90, 95, 99}) {
            System.out.printf("p%-3d %d ms%n", p, percentile(times, p));
        }
        System.out.println("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst");
    }
}
