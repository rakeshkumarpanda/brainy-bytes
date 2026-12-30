// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Count with registers. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-registers.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> add(List<Integer> regs, String bits, int b) {
    // your code here
    return regs;
}

static List<Integer> merge(List<Integer> x, List<Integer> y) {
    // your code here
    return x;
}

static double estimate(List<Integer> regs, double alpha) {
    // your code here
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
        check("add(List.of(0, 0, 0, 0), \"10001\", 2)", "[0, 0, 3, 0]", () -> add(List.of(0, 0, 0, 0), "10001", 2));
        check("add(List.of(0, 0, 5, 0), \"10001\", 2)", "[0, 0, 5, 0]", () -> add(List.of(0, 0, 5, 0), "10001", 2));
        check("add(List.of(0, 0), \"0000\", 1)", "[4, 0]", () -> add(List.of(0, 0), "0000", 1));
        check("merge(List.of(1, 4, 0), List.of(2, 3, 0))", "[2, 4, 0]", () -> merge(List.of(1, 4, 0), List.of(2, 3, 0)));
        check("estimate(List.of(1, 0, 0, 2), 0.7)", "2.8", () -> estimate(List.of(1, 0, 0, 2), 0.7));
        check("estimate(List.of(3, 2, 4, 2), 0.5)", "11.6", () -> estimate(List.of(3, 2, 4, 2), 0.5));
        check("estimate(List.of(4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3), 0.673)", "113.0", () -> estimate(List.of(4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3), 0.673));
    }
}
