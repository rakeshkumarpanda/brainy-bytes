// 8.16 Mock interviews and the final exam
// Assignment: The first bad version. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-firstbad.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Answer(int version, int calls) {
    public String toString() {
        return "(" + version + ", " + calls + ")";
    }
}

static Answer firstBad(int n, IntPredicate isBad) {
    // your code here. isBad.test(5) asks about version 5
    return new Answer(0, 0);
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
        check("firstBad(8, v -> v >= 6)", "(6, 3)", () -> firstBad(8, v -> v >= 6));
        check("firstBad(1000, v -> v >= 731)", "(731, 10)", () -> firstBad(1000, v -> v >= 731));
        check("firstBad(8, v -> false)", "(0, 3)", () -> firstBad(8, v -> false));
        check("firstBad(8, v -> true)", "(1, 4)", () -> firstBad(8, v -> true));
        check("firstBad(1, v -> true)", "(1, 1)", () -> firstBad(1, v -> true));
    }
}
