// 1.3 Latency numbers, percentiles and estimation
// Assignment: From users to peak requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-peakfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static long peakQps(long dau, long actionsEach, double peakFactor) {
    long perDay = dau * actionsEach;
    return Math.round(perDay / 86_400.0 * peakFactor);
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
        check("peakQps(50_000_000, 2, 3)", "3472", () -> peakQps(50_000_000, 2, 3));
        check("peakQps(86_400, 1, 1)", "1", () -> peakQps(86_400, 1, 1));
        check("peakQps(1_000_000, 10, 2)", "231", () -> peakQps(1_000_000, 10, 2));
        check("peakQps(200_000_000, 40, 3)", "277778", () -> peakQps(200_000_000, 40, 3));
    }
}
