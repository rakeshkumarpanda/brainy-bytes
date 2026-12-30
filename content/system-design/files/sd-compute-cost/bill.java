// 7.7 Compute, autoscaling and cost
// Program "bill" in Java, from the Brainy Bytes System Design subject.
// Run it with java bill.java (Java 21 or newer).

// The same work for one month, once as a function and once as containers.
// Prices of AWS for N. Virginia, read on 25 December 2026, in dollars. The free amounts are left out.
public class Main {
    static final double GB_SECOND = 0.0000166667;                     // function: one GB of memory for one second
    static final double PER_REQUEST = 0.20 / 1_000_000;               // function: every request
    static final double CORE_HOUR = 0.04048, GB_HOUR = 0.004445;      // container: one core, one GB, for one hour
    static final int HOURS = 730;                                     // an average month

    static double function(double rate, double seconds, double gb) {
        double requests = rate * 3600 * HOURS;
        return requests * (seconds * gb * GB_SECOND + PER_REQUEST);
    }

    record Containers(int count, double cost) {}

    static Containers containers(double rate, double seconds, int atOnce) {
        double busy = rate * seconds;                                 // Little's law: requests in work at the same moment
        int count = Math.max(2, (int) Math.ceil(busy / atOnce));
        return new Containers(count, count * (1 * CORE_HOUR + 2 * GB_HOUR) * HOURS);
    }

    public static void main(String[] args) {
        for (double rate : new double[] {0.1, 1, 10, 15, 100}) {
            double f = function(rate, 0.1, 1);
            var c = containers(rate, 0.1, 20);
            String shown = rate < 1 ? "" + rate : "" + (int) rate;
            System.out.printf("%5s per second: function %7.2f, %d containers %6.2f, cheaper: %s%n",
                    shown, f, c.count(), c.cost(), f < c.cost() ? "function" : "containers");
        }

        double alwaysBusy = 2 * GB_SECOND * 3600 * HOURS;             // a function with 2 GB that never rests
        double one = containers(0, 0, 1).cost() / 2;
        System.out.printf("2 GB, busy all month: function %.2f, one container %.2f%n", alwaysBusy, one);
        System.out.printf("equal when the function is busy %.0f%% of the time%n", 100 * one / alwaysBusy);
    }
}
