// 8.8 Design video streaming and file sync
// Assignment: The decision of a sync program. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-decide.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static Map<String, String> decide(Map<String, String> laptop, Map<String, String> base, Map<String, String> server) {
    // your code here. get gives null for a path that is not there. A TreeMap keeps the paths in order
    return Map.of();
}

// show writes the actions as text, so that the tests can print them
static String show(Map<String, String> actions) {
    return actions.toString().replace("=", ": ");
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
        check("show(decide(Map.of(\"a\", \"1\"), Map.of(\"a\", \"1\"), Map.of()))", "{a: delete on laptop}", () -> show(decide(Map.of("a", "1"), Map.of("a", "1"), Map.of())));
        check("show(decide(Map.of(\"a\", \"1\"), Map.of(), Map.of()))", "{a: up}", () -> show(decide(Map.of("a", "1"), Map.of(), Map.of())));
        check("show(decide(Map.of(\"a\", \"2\", \"b\", \"x\"), Map.of(\"a\", \"1\", \"b\", \"x\"), Map.of(\"a\", \"3\", \"b\", \"y\")))", "{a: conflict, b: down}", () -> show(decide(Map.of("a", "2", "b", "x"), Map.of("a", "1", "b", "x"), Map.of("a", "3", "b", "y"))));
        check("show(decide(Map.of(), Map.of(\"a\", \"1\", \"c\", \"1\"), Map.of(\"a\", \"2\", \"c\", \"1\")))", "{a: down, c: delete on server}", () -> show(decide(Map.of(), Map.of("a", "1", "c", "1"), Map.of("a", "2", "c", "1"))));
    }
}
