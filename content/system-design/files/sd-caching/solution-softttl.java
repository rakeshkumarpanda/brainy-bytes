// 2.2 Caching patterns and failures
// Assignment: A copy with two limits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-softttl.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static String decide(Integer age, int soft, int hard, boolean lockFree, boolean dbOk) {
    if (age != null && age < soft) return "fresh";
    if (age != null && age < hard) return lockFree && dbOk ? "old and renew" : "old";
    if (!dbOk) return "error";
    return lockFree ? "build" : "wait";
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
        check("decide(10, 60, 600, true, true)", "fresh", () -> decide(10, 60, 600, true, true));
        check("decide(90, 60, 600, true, true)", "old and renew", () -> decide(90, 60, 600, true, true));
        check("decide(90, 60, 600, true, false)", "old", () -> decide(90, 60, 600, true, false));
        check("decide(null, 60, 600, false, true)", "wait", () -> decide(null, 60, 600, false, true));
        check("decide(700, 60, 600, true, false)", "error", () -> decide(700, 60, 600, true, false));
        check("decide(600, 60, 600, true, true)", "build", () -> decide(600, 60, 600, true, true));
    }
}
