// 8.16 Mock interviews and the final exam
// Program "meter" in Java, from the Brainy Bytes System Design subject.
// Run it with java meter.java (Java 21 or newer).

// Usage of one customer in March, as it reaches the billing system. Each report has its own id.
import java.util.HashSet;
import java.util.List;

public class Main {
    /** used is the day of use and came the day of arrival. Day 32 is the 1st of April. */
    record Report(String id, int used, int calls, int came) {}

    static final List<Report> REPORTS = List.of(
            new Report("a1", 3, 4000, 3), new Report("a2", 9, 2500, 9), new Report("a2", 9, 2500, 9),        // a2 is sent twice after a timeout
            new Report("a3", 17, 6000, 17), new Report("a4", 30, 1500, 32),                                  // a4 was stuck for two days
            new Report("a5", 31, 3000, 31), new Report("a6", 12, 800, 41), new Report("a5", 31, 3000, 33));  // a6 comes from a server that was down
    static final int PRICE = 2;                                          // euros for 1,000 calls
    static final int REAL = 4000 + 2500 + 6000 + 1500 + 3000 + 800;

    record Rule(String name, int closes, boolean byId) {}

    record Bill(int march, int later) {}

    static Bill bill(List<Report> reports, int closes, boolean byId) {
        var seen = new HashSet<String>();
        int march = 0, later = 0;
        for (var r : reports) {
            boolean isNew = seen.add(r.id());
            if (byId && !isNew) continue;
            if (r.came() <= closes) march += r.calls();
            else later += r.calls();
        }
        return new Bill(march, later);
    }

    static double euros(int calls) {
        return calls * PRICE / 1000.0;
    }

    public static void main(String[] args) {
        for (var rule : List.of(new Rule("count each report", 31, false), new Rule("count each id once", 31, true),
                new Rule("and wait three days", 34, true))) {
            var b = bill(REPORTS, rule.closes(), rule.byId());
            System.out.printf("%-20s March %,6d calls, %5.2f euros, after closing %,5d, together %,6d%n",
                    rule.name(), b.march(), euros(b.march()), b.later(), b.march() + b.later());
        }
        System.out.printf("%-20s       %,6d calls, %5.2f euros%n", "really used", REAL, euros(REAL));
    }
}
