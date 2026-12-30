// 7.5 Several regions and disaster recovery
// Assignment: Choose the way back. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-plan.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Way(int backup, int reached) {
    @Override public String toString() { return "(" + backup + ", " + reached + ")"; }
}

static Way wayBack(List<Integer> backups, Integer gap, int mistake) {
    // your code here. gap is null if the log is complete
    return new Way(-1, -1);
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
        check("wayBack(List.of(0, 1440), null, 2000)", "(1440, 1999)", () -> wayBack(List.of(0, 1440), null, 2000));
        check("wayBack(List.of(0, 1440), 1700, 2000)", "(1440, 1700)", () -> wayBack(List.of(0, 1440), 1700, 2000));
        check("wayBack(List.of(0, 1440), 900, 2000)", "(1440, 1999)", () -> wayBack(List.of(0, 1440), 900, 2000));
        check("wayBack(List.of(0, 1440), null, 1440)", "(0, 1439)", () -> wayBack(List.of(0, 1440), null, 1440));
        check("wayBack(List.of(500), null, 300)", "null", () -> wayBack(List.of(500), null, 300));
    }
}
