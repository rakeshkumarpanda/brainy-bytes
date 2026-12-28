// 2.6 Rate limiting and load shedding
// Program "windows" in Java, from the Brainy Bytes System Design subject.
// Run it with java windows.java (Java 21 or newer).

// The same requests under three rules. The limit is 5 requests per 60 seconds.
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.function.IntPredicate;

public class Main {
    static final int LIMIT = 5, WINDOW = 60;

    static IntPredicate fixed() {
        Map<Integer, Integer> count = new HashMap<>();          // one number for each minute
        return t -> count.merge(t / WINDOW, 1, Integer::sum) <= LIMIT;
    }

    static IntPredicate log() {
        Deque<Integer> times = new ArrayDeque<>();              // one time for each request
        return t -> {
            while (!times.isEmpty() && times.peekFirst() <= t - WINDOW) times.pollFirst();     // forget what is older than 60 seconds
            if (times.size() >= LIMIT) return false;
            times.addLast(t);
            return true;
        };
    }

    static IntPredicate twoCounters() {
        Map<Integer, Integer> count = new HashMap<>();
        return t -> {
            int slot = t / WINDOW, inside = t % WINDOW;
            double share = (double) (WINDOW - inside) / WINDOW; // how much of the last minute still counts
            double estimate = count.getOrDefault(slot - 1, 0) * share + count.getOrDefault(slot, 0);
            if (estimate >= LIMIT) return false;
            count.merge(slot, 1, Integer::sum);
            return true;
        };
    }

    public static void main(String[] args) {
        int[] arrivals = {50, 52, 54, 56, 58, 61, 63, 65, 67, 69, 112, 118};       // seconds
        Map<String, IntPredicate> rules = new LinkedHashMap<>();
        rules.put("fixed", fixed());
        rules.put("log", log());
        rules.put("two_counters", twoCounters());

        System.out.print("second       ");
        for (int t : arrivals) System.out.printf(" %3d", t);
        System.out.println();
        rules.forEach((name, rule) -> {
            System.out.printf("%-13s", name);
            for (int t : arrivals) System.out.print(rule.test(t) ? "   +" : "   .");
            System.out.println();
        });
    }
}
