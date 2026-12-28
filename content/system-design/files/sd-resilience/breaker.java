// 6.7 Resilience: when the neighbours are in trouble
// Program "breaker" in Java, from the Brainy Bytes System Design subject.
// Run it with java breaker.java (Java 21 or newer).

// A circuit breaker. The clock is handed over, so that we can move it by hand.
import java.util.function.IntSupplier;
import java.util.function.Supplier;

public class Main {
    static class Refused extends RuntimeException {
        Refused(String text) { super(text); }
    }
    static class NoAnswer extends RuntimeException {
        NoAnswer(String text) { super(text); }
    }

    static class Breaker {
        private final IntSupplier clock;
        private final int limit;
        private final int rest;
        String state = "closed";
        private int failures = 0;
        private int opened = 0;

        Breaker(IntSupplier clock, int limit, int rest) {
            this.clock = clock;
            this.limit = limit;
            this.rest = rest;
        }

        <T> T call(Supplier<T> work) {
            if (state.equals("open")) {
                if (clock.getAsInt() < opened + rest) throw new Refused("not even tried");
                state = "half open";
            }
            T result;
            try {
                result = work.get();
            } catch (RuntimeException e) {
                failures++;
                if (state.equals("half open") || failures >= limit) {
                    state = "open";
                    opened = clock.getAsInt();
                }
                throw e;
            }
            state = "closed";
            failures = 0;
            return result;
        }
    }

    static int time = 0;
    static final int HEALTHY_FROM = 20;

    static String reviews() {
        if (time < HEALTHY_FROM) throw new NoAnswer("no answer after 1 s");
        return "5 stars";
    }

    public static void main(String[] args) {
        Breaker breaker = new Breaker(() -> time, 3, 10);
        int waited = 0;
        for (int second : new int[] {0, 2, 4, 6, 8, 13, 15, 16, 22, 24, 26}) {
            time = second;
            String answer;
            try {
                answer = breaker.call(Main::reviews);
            } catch (Refused e) {
                answer = "page without stars (" + e.getMessage() + ")";
            } catch (NoAnswer e) {
                waited++;
                answer = "page without stars (" + e.getMessage() + ")";
            }
            System.out.printf("second %2d  %-9s %s%n", second, breaker.state, answer);
        }
        System.out.println("customers who waited for nothing: " + waited);
    }
}
