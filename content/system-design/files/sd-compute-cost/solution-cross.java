// 7.7 Compute, autoscaling and cost
// Assignment: Find the crossing point. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-cross.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** Returns null if there is no such number. Java has no default values, so the tests always pass minimum. */
static Integer crossing(double costPerMillion, double containerMonth, int atOnce, double seconds, int minimum) {
    for (int rate = 1; rate <= 10_000; rate++) {
        double function = rate * 3600.0 * 730 / 1e6 * costPerMillion;
        int count = Math.max(minimum, (int) Math.ceil(rate * seconds / atOnce));
        if (count * containerMonth < function) return rate;
    }
    return null;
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
        check("crossing(1.87, 36.04, 20, 0.1, 2)", "15", () -> crossing(1.87, 36.04, 20, 0.1, 2));
        check("crossing(16.87, 36.04, 20, 1.0, 2)", "2", () -> crossing(16.87, 36.04, 20, 1.0, 2));
        check("crossing(1.87, 36.04, 20, 0.1, 6)", "45", () -> crossing(1.87, 36.04, 20, 0.1, 6));
        check("crossing(0.10, 36.04, 1, 0.1, 2)", "null", () -> crossing(0.10, 36.04, 1, 0.1, 2));
    }
}
