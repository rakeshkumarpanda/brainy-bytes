// 6.7 Resilience: when the neighbours are in trouble
// Program "budget" in Java, from the Brainy Bytes System Design subject.
// Run it with java budget.java (Java 21 or newer).

// One deadline for the whole journey. Every step looks at the time that is left. The clock is a number we move ourselves.
public class Main {
    static class TooLate extends Exception {
        TooLate(String name) { super(name); }
    }

    static int now = 0;

    /** takes: how long it lasts today. usual: how long it normally lasts. */
    static void call(String name, int takes, int deadline, int usual) throws TooLate {
        int left = deadline - now;
        if (left < usual) {
            System.out.printf("  %5d ms  %s: %d ms left, usually needs %d. Not even started%n", now, name, left, usual);
            throw new TooLate(name);
        }
        int spent = Math.min(takes, left);
        now += spent;
        if (takes > left) {
            System.out.printf("  %5d ms  %s: stopped after %d ms, the time is up%n", now, name, spent);
            throw new TooLate(name);
        }
        System.out.printf("  %5d ms  %s: done, %d ms left%n", now, name, deadline - now);
    }

    static String order(int stockMs, int paymentMs, int deadline) {
        now = 0;
        try {
            call("stock", stockMs, deadline, 100);
            call("payment", paymentMs, deadline, 400);
            call("save", 50, deadline, 50);
            return "order accepted";
        } catch (TooLate e) {
            return "sorry, please try again (" + e.getMessage() + ")";
        }
    }

    public static void main(String[] args) {
        for (int[] morning : new int[][] {{100, 400}, {700, 400}, {100, 5000}}) {
            System.out.println("stock takes " + morning[0] + " ms, payment " + morning[1] + " ms");
            System.out.println("  -> " + order(morning[0], morning[1], 1000));
        }
    }
}
