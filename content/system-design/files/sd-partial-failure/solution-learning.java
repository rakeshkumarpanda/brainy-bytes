// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-learning.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static long suspectAfter(List<Integer> gaps, double k, double floor) {
    double sum = 0, squares = 0;
    for (int g : gaps) sum += g;
    double mean = sum / gaps.size();
    for (int g : gaps) squares += (g - mean) * (g - mean);
    double spread = Math.sqrt(squares / gaps.size());
    return Math.round(mean + k * Math.max(spread, floor));
}

static List<Integer> alarms(List<Integer> arrivals, double k, double floor, int window) {
    List<Integer> gaps = new ArrayList<>(), found = new ArrayList<>();
    for (int i = 1; i < arrivals.size(); i++) {
        int gap = arrivals.get(i) - arrivals.get(i - 1);
        List<Integer> last = gaps.subList(Math.max(0, gaps.size() - window), gaps.size());
        if (gaps.size() >= 3 && gap > suspectAfter(last, k, floor)) found.add(arrivals.get(i));
        gaps.add(gap);
    }
    return found;
}

    static void check(String call, String want, Callable<Object> test) {
        try {
            String got = String.valueOf(test.call());
            System.out.println(got.equals(want) ? "PASS " + call : "FAIL " + call + " should give " + want + ", it gave " + got);
        } catch (Throwable problem) {
            System.out.println("FAIL " + call + " stopped with " + problem);
        }
    }

    public static void main(String[] args) {
        check("suspectAfter(List.of(1000, 1000, 1000), 4, 50)", "1200", () -> suspectAfter(List.of(1000, 1000, 1000), 4, 50));
        check("suspectAfter(List.of(900, 1100, 900, 1100), 3, 50)", "1300", () -> suspectAfter(List.of(900, 1100, 900, 1100), 3, 50));
        check("suspectAfter(List.of(500), 2, 0)", "500", () -> suspectAfter(List.of(500), 2, 0));
        check("alarms(List.of(0, 100, 200, 300, 400, 600, 700), 3, 10, 10)", "[600]", () -> alarms(List.of(0, 100, 200, 300, 400, 600, 700), 3, 10, 10));
        check("alarms(List.of(0, 100, 200, 300, 600, 900, 1200), 3, 10, 3)", "[600]", () -> alarms(List.of(0, 100, 200, 300, 600, 900, 1200), 3, 10, 3));
        check("alarms(List.of(0, 100, 500), 1, 1, 5)", "[]", () -> alarms(List.of(0, 100, 500), 1, 1, 5));
    }
}
