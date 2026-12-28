//@note A rule is an IntPredicate, a function that gets a minute and says true or false. A LinkedHashMap keeps the rules in the order in which they were added.
//@varies The random numbers are others than those of Python, so the sixty hiccups lie at other minutes. The seed is chosen so that the counts are the same as in the text.
// Thirty days of a shop, minute by minute, and four ways to raise an alarm. The goal is 99.9 percent.
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Random;
import java.util.function.IntPredicate;
import java.util.stream.Collectors;

public class Main {
    static final int MINUTES = 30 * 24 * 60, PER_MINUTE = 1000;
    static final double BUDGET = 0.001;
    static final double[] total = new double[MINUTES + 1];

    record Trouble(String name, int start, int length, double share) {}
    record Alarm(int start, int end) {}

    //@ With a running total, each window is one subtraction.
    static double burn(int minute, int window) {                       // how many times too fast, over the last window
        int from = Math.max(0, minute + 1 - window);
        return (total[minute + 1] - total[from]) / (window * PER_MINUTE) / BUDGET;
    }

    //@ The rule of the two people at the bathtub.
    static boolean pair(int minute, int longer, int shorter, double limit) {      // both windows must agree
        return burn(minute, longer) >= limit && burn(minute, shorter) >= limit;
    }

    static List<Alarm> alarms(IntPredicate rule) {
        var alarms = new ArrayList<Alarm>();
        int start = -1;                                                // -1: no alarm is ringing
        for (int m = 0; m < MINUTES; m++) {
            boolean now = rule.test(m);
            if (now && start < 0) start = m;
            if (!now && start >= 0) {
                alarms.add(new Alarm(start, m));
                start = -1;
            }
        }
        if (start >= 0) alarms.add(new Alarm(start, MINUTES));
        return alarms;
    }

    static String cell(Trouble t, List<Alarm> alarms) {
        int end = t.start() + t.length();
        return alarms.stream()
                .filter(a -> t.start() <= a.start() && a.start() < end)
                .findFirst()
                .map(a -> String.format("%4d min, +%4d", a.start() - t.start() + 1, Math.max(0, a.end() - end)))
                .orElse("missed");
    }

    public static void main(String[] args) {
        var random = new Random(12);
        double[] rate = new double[MINUTES];
        Arrays.fill(rate, 0.0002);                                     // the usual share of failures
        //@ Toast: short, harmless and frequent.
        for (int i = 0; i < 60; i++) {                                 // sixty short hiccups that heal by themselves
            rate[random.nextInt(MINUTES)] = 0.03;
        }
        //@ Start, length in minutes and share of failures.
        var troubles = List.of(new Trouble("outage", 10_000, 10, 1.0),
                new Trouble("bad release", 20_000, 90, 0.02), new Trouble("slow leak", 30_000, 4000, 0.0025));
        for (var t : troubles) Arrays.fill(rate, t.start(), t.start() + t.length(), t.share());

        for (int m = 0; m < MINUTES; m++) total[m + 1] = total[m] + rate[m] * PER_MINUTE;
        double spent = total[MINUTES] / (MINUTES * PER_MINUTE * BUDGET);
        System.out.printf("budget used in the month: %.0f%%%n", 100 * spent);

        var rules = new LinkedHashMap<String, IntPredicate>();
        rules.put("5 min over the goal", m -> burn(m, 5) >= 1);
        rules.put("36 h over the goal ", m -> burn(m, 36 * 60) >= 1);
        rules.put("1 h at 14.4        ", m -> burn(m, 60) >= 14.4);
        //@ The first two rows of the table in the Workbook.
        rules.put("two pairs that page", m -> pair(m, 60, 5, 14.4) || pair(m, 360, 30, 6));
        //@ The third row, which writes a ticket.
        rules.put("3 day pair, ticket ", m -> pair(m, 4320, 360, 1));

        System.out.println("rule                 alarms  false   " + troubles.stream()
                .map(t -> String.format("%17s", t.name())).collect(Collectors.joining("   ")));
        rules.forEach((name, rule) -> {
            var alarms = alarms(rule);
            long wrong = alarms.stream().filter(a -> troubles.stream().noneMatch(
                    t -> t.start() <= a.start() && a.start() < t.start() + t.length() + 60)).count();
            String cells = troubles.stream()
                    .map(t -> String.format("%17s", cell(t, alarms))).collect(Collectors.joining("   "));
            System.out.printf("%s  %5d  %5d   %s%n", name, alarms.size(), wrong, cells);
        });
    }
}
