// 1.5 The design interview method
// Program "burst" in Java, from the Brainy Bytes System Design subject.
// Run it with java burst.java (Java 21 or newer).

// A burst of 20,000 scans a second for one minute meets workers that store fewer. The queue holds the rest.
public class Main {
    public static void main(String[] args) {
        int normal = 4_000, burstRate = 20_000, burstSeconds = 60;

        for (int workers : new int[] {4_000, 6_000, 10_000}) {
            int longest = (burstRate - workers) * burstSeconds;         // what flows in and does not flow out
            int spare = workers - normal;                               // what is left to empty the queue afterwards
            String end = spare > 0
                    ? String.format("empty after %.0f s", burstSeconds + (double) longest / spare)
                    : "never empty again";
            System.out.printf("workers store %,6d/s: up to %,7d waiting, the last one waits %3.0f s, %s%n",
                    workers, longest, (double) longest / workers, end);
        }
    }
}
