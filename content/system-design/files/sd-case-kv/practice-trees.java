// 8.11 Design a distributed key value store
// Assignment: Compare two copies through a tree. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-trees.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Result(List<Integer> boxes, int compared) {
    public String toString() { return "(" + boxes + ", " + compared + ")"; }
}

static Result compare(List<String> a, List<String> b) {
    // your code here
    return new Result(List.of(), 0);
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
        check("compare(List.of(\"abcdefgh\".split(\"\")), List.of(\"abcdXfgh\".split(\"\")))", "([4], 7)", () -> compare(List.of("abcdefgh".split("")), List.of("abcdXfgh".split(""))));
        check("compare(List.of(\"abcdefgh\".split(\"\")), List.of(\"abcdefgh\".split(\"\")))", "([], 1)", () -> compare(List.of("abcdefgh".split("")), List.of("abcdefgh".split(""))));
        check("compare(List.of(\"abcd\".split(\"\")), List.of(\"Xbcd\".split(\"\")))", "([0], 5)", () -> compare(List.of("abcd".split("")), List.of("Xbcd".split(""))));
        check("compare(List.of(\"abcd\".split(\"\")), List.of(\"XbcY\".split(\"\")))", "([0, 3], 7)", () -> compare(List.of("abcd".split("")), List.of("XbcY".split(""))));
        check("compare(List.of(\"a\"), List.of(\"b\"))", "([0], 1)", () -> compare(List.of("a"), List.of("b")));
    }
}
