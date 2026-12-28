// 8.15 Staff level design
// Program "buy" in Java, from the Brainy Bytes System Design subject.
// Run it with java buy.java (Java 21 or newer).

// Build or buy, as money over time. All inputs are assumptions of the example. Change them, that is what the program is for.
public class Main {
    static final int PERSON_MONTH = 9_000;                    // euros for one engineer and month, with everything around it

    // people for the first months, then a part of a person for ever
    static long[] build(int months, int people, int first, double care) {
        var sums = new long[months];
        for (int m = 1; m <= months; m++) {
            sums[m - 1] = Math.round(PERSON_MONTH * (people * Math.min(m, first) + care * Math.max(0, m - first)));
        }
        return sums;
    }

    // one person connects it, then a fee that grows with our use
    static long[] buy(int months, int fee, double growth, int connect) {
        double total = PERSON_MONTH * connect;
        var sums = new long[months];
        for (int m = 0; m < months; m++) {
            total += fee * Math.pow(1 + growth, m / 12);
            sums[m] = Math.round(total);
        }
        return sums;
    }

    /** The first month in which building is cheaper in total. */
    static String crossing(long[] a, long[] b) {
        for (int m = 0; m < a.length; m++) {
            if (a[m] < b[m]) return "" + (m + 1);
        }
        return "none";
    }

    public static void main(String[] args) {
        var made = build(60, 3, 6, 0.5);
        for (double growth : new double[] {0.0, 0.5, 1.0}) {
            var bought = buy(60, 4_000, growth, 1);
            System.out.printf("fee grows %3.0f%% a year: after 5 years built %,9d  bought %,9d  building wins from month %s%n",
                    100 * growth, made[59], bought[59], crossing(made, bought));
        }

        var late = build(60, 3, 9, 1.0);
        var bought = buy(60, 4_000, 0.5, 1);
        System.out.printf("built late and with a full person of care: %,d, building wins from month %s%n", late[59], crossing(late, bought));
    }
}
