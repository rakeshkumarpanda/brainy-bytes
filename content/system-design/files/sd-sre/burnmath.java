// 7.2 SLOs, incidents and postmortems
// Program "burnmath" in Java, from the Brainy Bytes System Design subject.
// Run it with java burnmath.java (Java 21 or newer).

// Where 14.4 comes from, and how long each rule needs. All times are in hours.
import java.util.Comparator;
import java.util.List;

public class Main {
    static final int MONTH = 30 * 24;
    static final double BUDGET = 0.001;                       // the goal is 99.9 percent

    /** share: how much of the budget may be used in this window. */
    record Rule(String kind, int window, double share) {
        double rate() {
            return share * MONTH / window;
        }
    }

    record Alarm(String kind, double after) {}

    public static void main(String[] args) {
        var rules = List.of(new Rule("page", 1, 0.02), new Rule("page", 6, 0.05), new Rule("ticket", 72, 0.10));
        for (var r : rules) {
            System.out.printf("%-6s %3.0f%% of the budget in %2d h: burn rate %4.1f, error rate %.2f%%%n",
                    r.kind(), 100 * r.share(), r.window(), r.rate(), 100 * r.rate() * BUDGET);
        }

        System.out.println("errors   burn   empty after   first alarm");
        for (double errors : new double[] {1.0, 0.1, 0.02, 0.01, 0.003, 0.0005}) {
            double burn = errors / BUDGET;
            double empty = MONTH / burn;
            String alarm = rules.stream()
                    .filter(r -> burn >= r.rate())
                    .map(r -> new Alarm(r.kind(), r.window() * r.rate() / burn))
                    .min(Comparator.comparingDouble(Alarm::after))
                    .map(a -> String.format("%s after %6.1f min", a.kind(), a.after() * 60))
                    .orElse("never, and that is right");
            System.out.printf("%5.2f%%  %5.1f   %7.1f h    %s%n", 100 * errors, burn, empty, alarm);
        }
    }
}
