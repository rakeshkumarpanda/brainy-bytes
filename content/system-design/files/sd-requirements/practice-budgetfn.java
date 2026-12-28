// 1.4 Requirements, availability and scalability
// Assignment: What is left of the error budget. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-budgetfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Day(int total, int bad) {}

static double budgetLeft(double slo, List<Day> days) {
    // your code here. Math.round(x * 1000) / 1000.0 leaves 3 decimals
    return 0;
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
