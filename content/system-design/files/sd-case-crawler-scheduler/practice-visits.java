// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-visits.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// one visit: the second and the site
record Visit(int second, String site) {
    public String toString() { return "(" + second + ", " + site + ")"; }
}

static List<Visit> visits(List<String> pages, int gap) {
    // your code here
    return List.of(new Visit(-1, "?"));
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
        check("visits(List.of(\"a\", \"a\", \"b\"), 5)", "[(0, a), (1, b), (5, a)]", () -> visits(List.of("a", "a", "b"), 5));
        check("visits(List.of(\"a\", \"a\", \"b\", \"b\", \"c\"), 3)", "[(0, a), (1, b), (2, c), (3, a), (4, b)]", () -> visits(List.of("a", "a", "b", "b", "c"), 3));
        check("visits(List.of(\"a\", \"a\"), 1)", "[(0, a), (1, a)]", () -> visits(List.of("a", "a"), 1));
        check("visits(List.of(), 5)", "[]", () -> visits(List.of(), 5));
    }
}
