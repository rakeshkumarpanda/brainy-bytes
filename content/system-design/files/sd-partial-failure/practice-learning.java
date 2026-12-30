// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-learning.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static long suspectAfter(List<Integer> gaps, double k, double floor) {
    // your code here
    return 0;
}

static List<Integer> alarms(List<Integer> arrivals, double k, double floor, int window) {
    // your code here
    return List.of();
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
        check("suspectAfter(List.of(1000, 1000, 1000), 4, 50)", "1200", () -> suspectAfter(List.of(1000, 1000, 1000), 4, 50));
        check("suspectAfter(List.of(900, 1100, 900, 1100), 3, 50)", "1300", () -> suspectAfter(List.of(900, 1100, 900, 1100), 3, 50));
        check("suspectAfter(List.of(500), 2, 0)", "500", () -> suspectAfter(List.of(500), 2, 0));
        check("alarms(List.of(0, 100, 200, 300, 400, 600, 700), 3, 10, 10)", "[600]", () -> alarms(List.of(0, 100, 200, 300, 400, 600, 700), 3, 10, 10));
        check("alarms(List.of(0, 100, 200, 300, 600, 900, 1200), 3, 10, 3)", "[600]", () -> alarms(List.of(0, 100, 200, 300, 600, 900, 1200), 3, 10, 3));
        check("alarms(List.of(0, 100, 500), 1, 1, 5)", "[]", () -> alarms(List.of(0, 100, 500), 1, 1, 5));
    }
}
