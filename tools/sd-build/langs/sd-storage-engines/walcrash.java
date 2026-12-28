//@note Python stops a generator in the middle to play the power failure. Java has no generators. Here every step is a Runnable in a list, and the power fails after the first n of them.
// Two transfers between accounts, and a power failure at every possible moment.
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

public class Main {
    record Line(int tx, String page, int value) {}

    record Result(boolean ok, String now) {}

    // what the accounts a and b hold after 0, 1 and 2 transfers
    static final List<String> WANT = List.of("(5, 3)", "(4, 4)", "(1, 7)");
    static final String COMMIT = "COMMIT";

    static Result run(int crashAfter, boolean useLog) {
        Map<String, Integer> memory = new TreeMap<>(Map.of("a", 5, "b", 3));
        Map<String, Integer> disk = new TreeMap<>(memory);      // the pages in their places
        List<Line> log = new ArrayList<>();                     // log on disk
        List<Integer> answered = new ArrayList<>();             // what the customer was told

        List<Runnable> steps = new ArrayList<>();
        List<Map<String, Integer>> transfers = List.of(Map.of("a", 4, "b", 4), Map.of("a", 1, "b", 7));
        for (int i = 0; i < transfers.size(); i++) {
            int tx = i + 1;
            Map<String, Integer> change = transfers.get(i);
            for (String page : List.of("a", "b")) {
                steps.add(() -> log.add(new Line(tx, page, change.get(page))));
                steps.add(() -> memory.put(page, change.get(page)));
            }
            if (!useLog) {                                      // without a log the pages must go out before we answer
                for (String page : List.of("a", "b")) steps.add(() -> disk.put(page, memory.get(page)));
            }
            steps.add(() -> log.add(new Line(tx, COMMIT, 0)));
            steps.add(() -> answered.add(tx));
        }
        for (String page : List.of("a", "b")) {                 // with a log the pages may go out much later
            steps.add(() -> disk.put(page, memory.get(page)));
        }

        for (int n = 0; n < Math.min(crashAfter, steps.size()); n++) steps.get(n).run();
        // the power fails, memory is lost
        if (useLog) {
            Set<Integer> done = new HashSet<>();
            for (Line line : log) if (line.page().equals(COMMIT)) done.add(line.tx());
            for (Line line : log) {                             // recovery: repeat what was committed
                if (done.contains(line.tx()) && !line.page().equals(COMMIT)) disk.put(line.page(), line.value());
            }
        }
        String now = "(" + disk.get("a") + ", " + disk.get("b") + ")";
        // no transfer is half done, and nothing is lost that was confirmed
        return new Result(WANT.indexOf(now) >= answered.size(), now);
    }

    public static void main(String[] args) {
        for (boolean useLog : new boolean[] {false, true}) {
            List<String> bad = new ArrayList<>();
            for (int n = 1; n <= 16; n++) {
                Result result = run(n, useLog);
                if (!result.ok()) bad.add("(" + n + ", " + result.now() + ")");
            }
            System.out.println((useLog ? "with log: " : "no log:   ") + bad.size() + " of 16 moments are bad " + bad);
        }
    }
}
