// 1.3 Latency numbers, percentiles and estimation
// Assignment: Nearest rank percentile. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-pctfn.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static int percentile(int[] values, int p) {
    int[] ordered = values.clone();
    Arrays.sort(ordered);
    int rank = Math.max(1, (int) Math.ceil(p * ordered.length / 100.0));
    return ordered[rank - 1];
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
        check("percentile(new int[] {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50)", "13", () -> percentile(new int[] {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 50));
        check("percentile(new int[] {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95)", "480", () -> percentile(new int[] {12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950}, 95));
        check("percentile(new int[] {5, 1, 3}, 99)", "5", () -> percentile(new int[] {5, 1, 3}, 99));
        check("percentile(new int[] {7, 9}, 0)", "7", () -> percentile(new int[] {7, 9}, 0));
    }
}
