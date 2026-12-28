// 7.3 Changing code and settings safely
// Assignment: Judge the canary. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-judge.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Counts(int requests, int errors) {}

static String judge(Counts canary, Counts control, int enough) {
    if (canary.requests() < enough) return "wait";
    double expected = (double) canary.requests() * control.errors() / control.requests();
    double limit = Math.max(expected + 3 * Math.sqrt(expected), expected + 2);     // both limits must be passed
    return canary.errors() > limit ? "back" : "go on";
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
        check("judge(new Counts(100, 9), new Counts(2000, 10), 500)", "wait", () -> judge(new Counts(100, 9), new Counts(2000, 10), 500));
        check("judge(new Counts(1800, 20), new Counts(34200, 171), 500)", "back", () -> judge(new Counts(1800, 20), new Counts(34200, 171), 500));
        check("judge(new Counts(1800, 15), new Counts(34200, 171), 500)", "go on", () -> judge(new Counts(1800, 15), new Counts(34200, 171), 500));
        check("judge(new Counts(1000, 2), new Counts(20000, 0), 500)", "go on", () -> judge(new Counts(1000, 2), new Counts(20000, 0), 500));
        check("judge(new Counts(1000, 3), new Counts(20000, 0), 500)", "back", () -> judge(new Counts(1000, 3), new Counts(20000, 0), 500));
    }
}
