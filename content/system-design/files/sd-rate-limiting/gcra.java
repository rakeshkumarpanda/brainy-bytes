// 2.6 Rate limiting and load shedding
// Program "gcra" in Java, from the Brainy Bytes System Design subject.
// Run it with java gcra.java (Java 21 or newer).

// GCRA: the same decisions as a token bucket, with one number instead of two.
import java.util.Random;

public class Main {
    static final int STEP = 2000, SIZE = 4;                     // one request every 2,000 ms, and up to 4 at once

    static class Bucket {
        int tokens = SIZE * STEP, last = 0;                     // counted in ms, so that nothing is rounded

        boolean allow(int now) {
            tokens = Math.min(SIZE * STEP, tokens + now - last);
            last = now;
            boolean ok = tokens >= STEP;
            if (ok) tokens -= STEP;
            return ok;
        }
    }

    static class Gcra {
        int due = 0;                                            // when the next request would come at an even pace

        boolean allow(int now) {
            int start = Math.max(due, now);
            boolean ok = start - now <= (SIZE - 1) * STEP;      // how far ahead of the pace may somebody be
            if (ok) due = start + STEP;
            return ok;
        }
    }

    public static void main(String[] args) {
        Random random = new Random(8);
        Bucket bucket = new Bucket();
        Gcra gcra = new Gcra();
        int now = 0, yes = 0, same = 0;
        for (int i = 0; i < 100; i++) {
            now += random.nextInt(2600);
            boolean a = bucket.allow(now), b = gcra.allow(now);
            if (a) yes++;
            if (a == b) same++;
        }
        System.out.println("allowed " + yes + " of 100, equal decisions: " + same);
    }
}
