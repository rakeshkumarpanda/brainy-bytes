// 7.7 Compute, autoscaling and cost
// Program "promise" in Java, from the Brainy Bytes System Design subject.
// Run it with java promise.java (Java 21 or newer).

// How many machines should we promise to pay for during a whole year?
// m7i.large, Linux, N. Virginia, read on 25 December 2026: price per hour without and with a promise of one year.
import java.util.stream.IntStream;

public class Main {
    static final double FULL = 0.1008, PROMISED = 0.06668;
    static final int[] NEED = {4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5};      // machines in use, for each two hours of a day

    static double day(int promise) {
        int extra = IntStream.of(NEED).map(n -> Math.max(0, n - promise)).sum();     // rented when needed
        return 2 * (12 * promise * PROMISED + extra * FULL);
    }

    public static void main(String[] args) {
        System.out.printf("a promised machine must work more than %.0f%% of the time%n", 100 * PROMISED / FULL);
        int best = 0;
        for (int k = 1; k < 13; k++) {
            if (day(k) < day(best)) best = k;
        }
        for (int k : new int[] {0, 3, 5, 7, 9, 12}) {
            double busy = IntStream.of(NEED).filter(n -> n >= k).count() / 12.0;
            System.out.printf("promise %2d: %6.2f per day, machine number %d works %.0f%% of the time%n", k, day(k), k, 100 * busy);
        }
        System.out.printf("best: %d machines, %.0f%% saved%n", best, 100 * (1 - day(best) / day(0)));
    }
}
