// 7.1 Observability: seeing inside a running system
// Assignment: A percentile from buckets. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-quantile.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static Double quantile(double q, List<Integer> bounds, List<Integer> counts) {
    double rank = q * counts.get(counts.size() - 1);
    int low = 0, below = 0;
    for (int i = 0; i < counts.size(); i++) {
        int bound = bounds.get(i), n = counts.get(i);
        if (n >= rank && n > 0) {
            double value = low + (bound - low) * (rank - below) / (n - below);
            return Math.round(value * 10) / 10.0;
        }
        low = bound;
        below = n;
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
        check("quantile(0.99, List.of(25, 50, 100, 500, 1000), List.of(1178, 1180, 1180, 1180, 1200))", "700.0", () -> quantile(0.99, List.of(25, 50, 100, 500, 1000), List.of(1178, 1180, 1180, 1180, 1200)));
        check("quantile(0.5, List.of(100, 200), List.of(50, 100))", "100.0", () -> quantile(0.5, List.of(100, 200), List.of(50, 100)));
        check("quantile(0.75, List.of(100, 200), List.of(50, 100))", "150.0", () -> quantile(0.75, List.of(100, 200), List.of(50, 100)));
        check("quantile(0.5, List.of(100), List.of(0))", "null", () -> quantile(0.5, List.of(100), List.of(0)));
        check("quantile(0.1, List.of(10, 20), List.of(100, 100))", "1.0", () -> quantile(0.1, List.of(10, 20), List.of(100, 100)));
    }
}
