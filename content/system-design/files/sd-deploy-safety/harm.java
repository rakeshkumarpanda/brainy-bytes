// 7.3 Changing code and settings safely
// Program "harm" in Java, from the Brainy Bytes System Design subject.
// Run it with java harm.java (Java 21 or newer).

// How many bad answers does one faulty release cause? Only three numbers matter.
public class Main {
    static final int PER_SECOND = 1000;            // requests of the whole shop
    static final double BROKEN = 0.10;             // the fault hits one request in ten

    static double bad(double share, int minutes) {
        return PER_SECOND * 60 * minutes * share * BROKEN;
    }

    public static void main(String[] args) {
        System.out.printf("everybody at once, noticed and undone in 30 min: %,9.0f%n", bad(1.00, 30));
        System.out.printf("everybody at once, noticed and undone in 5 min : %,9.0f%n", bad(1.00, 5));
        System.out.printf("5 percent first,   noticed and undone in 30 min: %,9.0f%n", bad(0.05, 30));
        System.out.printf("5 percent first,   noticed and undone in 5 min : %,9.0f%n", bad(0.05, 5));

        System.out.println("changes  chance that all are fine  pairs that may be the reason");
        for (int changes : new int[] {1, 3, 10, 30}) {
            double fine = Math.pow(0.98, changes);           // we assume that 2 percent of all changes are faulty
            System.out.printf("%7d  %23.0f%%  %28d%n", changes, 100 * fine, changes * (changes - 1) / 2);
        }
    }
}
