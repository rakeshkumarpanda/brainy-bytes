// 1.4 Requirements, availability and scalability
// Assignment: What is left of the error budget. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-budgetfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Day(int total, int bad) {}

static double budgetLeft(double slo, List<Day> days) {
    long total = 0, bad = 0;
    for (Day day : days) {
        total += day.total();
        bad += day.bad();
    }
    if (total == 0) return 1;
    double budget = (1 - slo) * total;
    return Math.round((budget - bad) / budget * 1000) / 1000.0;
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
        check("budgetLeft(0.999, List.of(new Day(1000000, 300), new Day(1000000, 200)))", "0.75", () -> budgetLeft(0.999, List.of(new Day(1000000, 300), new Day(1000000, 200))));
        check("budgetLeft(0.999, List.of(new Day(1000, 3)))", "-2.0", () -> budgetLeft(0.999, List.of(new Day(1000, 3))));
        check("budgetLeft(0.99, List.of(new Day(500, 0), new Day(500, 5)))", "0.5", () -> budgetLeft(0.99, List.of(new Day(500, 0), new Day(500, 5))));
        check("budgetLeft(0.999, List.of())", "1.0", () -> budgetLeft(0.999, List.of()));
    }
}
