// 5.2 Idempotency, the outbox, CDC and exactly once
// Program "threeways" in Java, from the Brainy Bytes System Design subject.
// Run it with java threeways.java (Java 21 or newer).

import java.util.HashSet;
import java.util.Random;
import java.util.Set;

public class Main {
    enum Way { SAVE_FIRST, WORK_FIRST, REMEMBER_IDS }

    record Result(int deliveries, int total) {}

    /** Each event is worth 10 rupees. The worker may crash between its two steps. */
    static Result run(Way way, int events, double crash, long seed) {
        Random random = new Random(seed);
        Set<Integer> seen = new HashSet<>();
        int total = 0, deliveries = 0;
        for (int event = 0; event < events; event++) {
            while (true) {                               // until the place behind this event is saved
                deliveries++;
                boolean crashed = random.nextDouble() < crash;
                if (way == Way.SAVE_FIRST) {
                    if (!crashed) total += 10;
                    break;                               // the place is saved, whatever happened to the work
                }
                if (way == Way.WORK_FIRST || !seen.contains(event)) {
                    total += 10;
                    seen.add(event);                     // in one transaction with the work
                }
                if (!crashed) break;
            }
        }
        return new Result(deliveries, total);
    }

    public static void main(String[] args) {
        String[] names = {"save the place first", "work first", "work first, remember ids"};
        for (Way way : Way.values()) {
            Result r = run(way, 1000, 0.05, 21);
            System.out.printf("%-25s %d deliveries  %6d rupees  off by %+d%n", names[way.ordinal()], r.deliveries(), r.total(), r.total() - 10_000);
        }
    }
}
