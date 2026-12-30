// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "late" in Java, from the Brainy Bytes System Design subject.
// Run it with java late.java (Java 21 or newer).

// Clicks of one ad: when it happened and when it reached us, in seconds. Minutes are closed, late clicks go aside.
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

public class Main {
    static final int WAIT = 15;                                  // seconds that we wait after the end of a minute

    record Click(int happened, int arrived) {}

    record Late(int minute, int arrived) {
        @Override
        public String toString() {
            return "(" + minute + ", " + arrived + ")";
        }
    }

    static String show(Map<Integer, Integer> counts) {
        return counts.toString().replace("=", ": ");
    }

    public static void main(String[] args) {
        List<Click> clicks = new ArrayList<>(List.of(new Click(5, 6), new Click(31, 33), new Click(58, 61), new Click(64, 65),
                new Click(55, 72), new Click(90, 91), new Click(40, 200), new Click(130, 131), new Click(118, 140)));
        clicks.sort(Comparator.comparing(Click::arrived));

        Map<Integer, Integer> live = new TreeMap<>();            // minute -> clicks
        List<Late> late = new ArrayList<>();
        for (Click click : clicks) {
            int minute = click.happened() / 60;
            if (click.arrived() <= (minute + 1) * 60 + WAIT) {
                live.merge(minute, 1, Integer::sum);             // the minute was still open
            } else {
                late.add(new Late(minute, click.arrived()));
            }
        }
        System.out.println("shown on the screen: " + show(live));
        System.out.println("came too late:       " + late);

        Map<Integer, Integer> bill = new TreeMap<>(live);
        for (Late click : late) {                                // the nightly count reads everything again
            bill.merge(click.minute(), 1, Integer::sum);
        }
        System.out.println("on the bill:         " + show(bill));
        Map<Integer, Integer> correction = new TreeMap<>();
        bill.forEach((minute, count) -> {
            int missing = count - live.getOrDefault(minute, 0);
            if (missing != 0) correction.put(minute, missing);
        });
        System.out.println("correction:          " + show(correction));
    }
}
