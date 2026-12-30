// 7.2 SLOs, incidents and postmortems
// Assignment: Does it ring?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-ring.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// The tests build their lists with this: n minutes with the share a, then m minutes with the share b.
static List<Double> minutes(int n, double a, int m, double b) {
    List<Double> all = new ArrayList<>(Collections.nCopies(n, a));
    all.addAll(Collections.nCopies(m, b));
    return all;
}

static Boolean rings(List<Double> errors, double slo, int longWindow, int shortWindow, double limit) {
    // your code here. long and short are words of Java itself, so the two windows have longer names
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
        check("rings(minutes(50, 0.0, 10, 1.0), 0.999, 60, 5, 14.4)", "true", () -> rings(minutes(50, 0.0, 10, 1.0), 0.999, 60, 5, 14.4));
        check("rings(minutes(10, 1.0, 5, 0.0), 0.999, 60, 5, 14.4)", "false", () -> rings(minutes(10, 1.0, 5, 0.0), 0.999, 60, 5, 14.4));
        check("rings(Collections.nCopies(30, 0.02), 0.999, 60, 5, 14.4)", "false", () -> rings(Collections.nCopies(30, 0.02), 0.999, 60, 5, 14.4));
        check("rings(Collections.nCopies(44, 0.02), 0.999, 60, 5, 14.4)", "true", () -> rings(Collections.nCopies(44, 0.02), 0.999, 60, 5, 14.4));
        check("rings(Collections.nCopies(60, 0.02), 0.99, 60, 5, 14.4)", "false", () -> rings(Collections.nCopies(60, 0.02), 0.99, 60, 5, 14.4));
    }
}
