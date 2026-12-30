// 1.4 Requirements, availability and scalability
// Program "chain" in Java, from the Brainy Bytes System Design subject.
// Run it with java chain.java (Java 21 or newer).

// Availability of parts in a row, of copies side by side, and of copies that share a cause of failure.
public class Main {
    static final int HOURS = 365 * 24;

    static double inARow(double... parts) {
        double total = 1;
        for (double a : parts) total *= a;                      // every part must be up
        return total;
    }

    static double copies(double a, int n) {
        return 1 - Math.pow(1 - a, n);                          // down only when all n are down
    }

    static double copiesWithSharedCause(double a, int n, double shared) {
        double down = 1 - a;
        double common = down * shared;                          // this share of the failures hits all copies together
        double alone = down - common;
        return 1 - (common + Math.pow(alone, n));
    }

    static void show(String name, double a) {
        System.out.printf("%-34s %.4f%%   down %6.2f hours a year%n", name, a * 100, (1 - a) * HOURS);
    }

    public static void main(String[] args) {
        double one = 0.999, pair = copies(one, 2);
        show("one part", one);
        show("three parts in a row", inARow(one, one, one));
        show("three parts, two copies of each", inARow(pair, pair, pair));
        show("one part, two copies", pair);
        show("two copies, 10% shared failures", copiesWithSharedCause(one, 2, 0.10));
    }
}
