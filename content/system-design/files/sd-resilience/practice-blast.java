// 6.7 Resilience: when the neighbours are in trouble
// Assignment: Who goes down with him. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-blast.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** The three lists of the result. */
record Blast(List<String> down, List<String> part, List<String> fine) {
    public String toString() { return "{down: " + down + ", part: " + part + ", fine: " + fine + "}"; }
}

static Blast blast(Map<String, List<Integer>> hands, String bad) {
    // your code here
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
        check("blast(Map.of(\"a\", List.of(1, 4), \"b\", List.of(1, 2), \"c\", List.of(4, 1), \"d\", List.of(5, 6)), \"a\")", "{down: [c], part: [b], fine: [d]}", () -> blast(Map.of("a", List.of(1, 4), "b", List.of(1, 2), "c", List.of(4, 1), "d", List.of(5, 6)), "a"));
        check("blast(Map.of(\"a\", List.of(1, 2), \"b\", List.of(1, 2), \"c\", List.of(3, 4), \"d\", List.of(3, 4)), \"c\")", "{down: [d], part: [], fine: [a, b]}", () -> blast(Map.of("a", List.of(1, 2), "b", List.of(1, 2), "c", List.of(3, 4), "d", List.of(3, 4)), "c"));
        check("blast(Map.of(\"a\", List.of(1)), \"a\")", "{down: [], part: [], fine: []}", () -> blast(Map.of("a", List.of(1)), "a"));
    }
}
