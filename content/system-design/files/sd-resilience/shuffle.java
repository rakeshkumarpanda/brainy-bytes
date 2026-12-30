// 6.7 Resilience: when the neighbours are in trouble
// Program "shuffle" in Java, from the Brainy Bytes System Design subject.
// Run it with java shuffle.java (Java 21 or newer).

// Shuffle sharding: how many hands are there, and how much do two hands share?
import java.util.stream.Collectors;
import java.util.stream.IntStream;

public class Main {
    static long comb(int n, int k) {
        long hands = 1;
        for (int i = 1; i <= k; i++) hands = hands * (n - k + i) / i;
        return hands;
    }

    /** Chance that another random hand shares exactly k servers with mine. */
    static double overlap(int servers, int hand, int k) {
        return (double) comb(hand, k) * comb(servers - hand, hand - k) / comb(servers, hand);
    }

    public static void main(String[] args) {
        for (int[] plan : new int[][] {{8, 2}, {20, 4}, {100, 5}, {2048, 4}}) {
            int servers = plan[0], hand = plan[1];
            System.out.printf("%d servers, %d for each customer: %,d hands%n", servers, hand, comb(servers, hand));
            String chances = IntStream.range(0, 3).mapToObj(k -> "%.2f%%".formatted(100 * overlap(servers, hand, k))).collect(Collectors.joining("  "));
            System.out.printf("   shares 0, 1, 2 ... with me: %s  all: 1 in %,d%n", chances, comb(servers, hand));
        }
        int customers = 1000;
        System.out.println("one bad customer among " + customers + " on 8 servers takes down with him");
        System.out.println("   everybody on all servers: " + (customers - 1));
        System.out.println("   four fixed pairs        : " + Math.round((customers - 1) / 4.0));
        System.out.println("   hands of two            : about " + Math.round((customers - 1.0) / comb(8, 2)));
    }
}
