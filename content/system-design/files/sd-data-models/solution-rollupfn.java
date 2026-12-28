// 3.2 Choosing a data model
// Assignment: A rollup that can be summed again. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-rollupfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Point(int time, int value) {}
// toString writes a window as the tests print it
record Window(int count, int low, int high, int total) {
    public String toString() {
        return "(" + count + ", " + low + ", " + high + ", " + total + ")";
    }
}

static Map<Integer, Window> rollup(List<Point> points, int seconds) {
    Map<Integer, Window> windows = new HashMap<>();
    for (Point p : points) {
        int start = p.time() / seconds * seconds;
        Window w = windows.get(start);
        if (w == null) {
            windows.put(start, new Window(1, p.value(), p.value(), p.value()));
        } else {
            windows.put(start, new Window(w.count() + 1, Math.min(w.low(), p.value()),
                    Math.max(w.high(), p.value()), w.total() + p.value()));
        }
    }
    return windows;
}

// null for an empty map
static Double average(Map<Integer, Window> windows) {
    if (windows.isEmpty()) return null;
    double total = 0, count = 0;
    for (Window w : windows.values()) {
        total += w.total();
        count += w.count();
    }
    return Math.round(total / count * 100) / 100.0;
}

// writes the windows as text for the tests
static String show(Map<Integer, Window> windows) {
    return new TreeMap<>(windows).toString().replace("=", ": ");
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
        check("show(rollup(List.of(new Point(0, 10), new Point(30, 20), new Point(75, 60)), 60))", "{0: (2, 10, 20, 30), 60: (1, 60, 60, 60)}", () -> show(rollup(List.of(new Point(0, 10), new Point(30, 20), new Point(75, 60)), 60)));
        check("average(rollup(List.of(new Point(0, 10), new Point(30, 20), new Point(75, 60)), 60))", "30.0", () -> average(rollup(List.of(new Point(0, 10), new Point(30, 20), new Point(75, 60)), 60)));
        check("average(rollup(List.of(new Point(5, 1), new Point(6, 2), new Point(7, 3), new Point(100, 10)), 10))", "4.0", () -> average(rollup(List.of(new Point(5, 1), new Point(6, 2), new Point(7, 3), new Point(100, 10)), 10)));
        check("average(Map.of())", "null", () -> average(Map.of()));
    }
}
