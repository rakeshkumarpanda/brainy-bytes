// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Sums with late and repeated clicks. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-sums.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Click(String id, int happened, int arrived) {}

// two maps from minute to clicks
record Result(Map<Integer, Integer> live, Map<Integer, Integer> late) {
    public String toString() { return ("(" + live + ", " + late + ")").replace("=", ": "); }
}

static Result sums(List<Click> clicks, int wait) {
    Map<Integer, Integer> live = new TreeMap<>(), late = new TreeMap<>();
    Set<String> seen = new HashSet<>();
    for (Click click : clicks) {
        if (!seen.add(click.id())) continue;             // add says false if the id was there already
        int minute = click.happened() / 60;
        var box = click.arrived() <= (minute + 1) * 60 + wait ? live : late;
        box.merge(minute, 1, Integer::sum);
    }
    return new Result(live, late);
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
        check("sums(List.of(new Click(\"a\", 5, 7), new Click(\"b\", 50, 66), new Click(\"b\", 50, 68), new Click(\"c\", 62, 63), new Click(\"d\", 58, 95)), 10)", "({0: 2, 1: 1}, {0: 1})", () -> sums(List.of(new Click("a", 5, 7), new Click("b", 50, 66), new Click("b", 50, 68), new Click("c", 62, 63), new Click("d", 58, 95)), 10));
        check("sums(List.of(new Click(\"a\", 59, 70), new Click(\"b\", 59, 71)), 10)", "({0: 1}, {0: 1})", () -> sums(List.of(new Click("a", 59, 70), new Click("b", 59, 71)), 10));
        check("sums(List.of(new Click(\"a\", 1, 200), new Click(\"a\", 1, 201)), 0)", "({}, {0: 1})", () -> sums(List.of(new Click("a", 1, 200), new Click("a", 1, 201)), 0));
        check("sums(List.of(), 10)", "({}, {})", () -> sums(List.of(), 10));
    }
}
