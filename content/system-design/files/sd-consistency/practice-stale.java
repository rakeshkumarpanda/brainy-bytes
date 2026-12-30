// 4.3 Consistency: what readers may expect
// Assignment: Find the reads that came too late. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-stale.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Op(String kind, int version, int start, int end) {}

static List<Integer> violations(List<Op> history) {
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
        check("violations(List.of(new Op(\"write\", 1, 0, 6), new Op(\"read\", 1, 2, 4), new Op(\"read\", 0, 5, 8)))", "[5]", () -> violations(List.of(new Op("write", 1, 0, 6), new Op("read", 1, 2, 4), new Op("read", 0, 5, 8))));
        check("violations(List.of(new Op(\"write\", 1, 0, 6), new Op(\"read\", 1, 2, 4), new Op(\"read\", 0, 3, 8)))", "[]", () -> violations(List.of(new Op("write", 1, 0, 6), new Op("read", 1, 2, 4), new Op("read", 0, 3, 8))));
        check("violations(List.of(new Op(\"write\", 1, 0, 2), new Op(\"read\", 0, 3, 4), new Op(\"write\", 2, 5, 9), new Op(\"read\", 1, 6, 7)))", "[3]", () -> violations(List.of(new Op("write", 1, 0, 2), new Op("read", 0, 3, 4), new Op("write", 2, 5, 9), new Op("read", 1, 6, 7))));
        check("violations(List.of(new Op(\"read\", 1, 0, 1), new Op(\"write\", 1, 2, 3)))", "[0]", () -> violations(List.of(new Op("read", 1, 0, 1), new Op("write", 1, 2, 3))));
        check("violations(List.of(new Op(\"write\", 1, 0, 2), new Op(\"write\", 2, 3, 9), new Op(\"read\", 2, 4, 5), new Op(\"read\", 1, 6, 7), new Op(\"read\", 1, 8, 10)))", "[6, 8]", () -> violations(List.of(new Op("write", 1, 0, 2), new Op("write", 2, 3, 9), new Op("read", 2, 4, 5), new Op("read", 1, 6, 7), new Op("read", 1, 8, 10))));
    }
}
