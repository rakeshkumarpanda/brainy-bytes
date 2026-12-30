// 8.4 Collaborative editing and offline sync
// Assignment: What to do with each file. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-plan.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// The tests want the files of the laptop first and then the others. A LinkedHashMap keeps the order in which you put things in.
static Map<String, String> plan(Map<String, Integer> agreed, Map<String, Integer> laptop, Map<String, Integer> server) {
    // your code here
    return Map.of("nothing", "?");
}

// writes the plan as text for the tests
static String show(Map<String, String> plan) {
    return plan.toString().replace("=", ": ");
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
        check("show(plan(Map.of(\"a\", 1), Map.of(\"a\", 1), Map.of(\"a\", 2)))", "{a: download}", () -> show(plan(Map.of("a", 1), Map.of("a", 1), Map.of("a", 2))));
        check("show(plan(Map.of(\"a\", 1, \"b\", 1), Map.of(\"a\", 1), Map.of(\"b\", 1)))", "{a: delete here, b: delete there}", () -> show(plan(Map.of("a", 1, "b", 1), Map.of("a", 1), Map.of("b", 1))));
        check("show(plan(Map.of(), Map.of(\"n\", 1), Map.of(\"m\", 1)))", "{n: upload, m: download}", () -> show(plan(Map.of(), Map.of("n", 1), Map.of("m", 1))));
        check("show(plan(Map.of(\"p\", 1), Map.of(\"p\", 2), Map.of(\"p\", 3)))", "{p: keep both}", () -> show(plan(Map.of("p", 1), Map.of("p", 2), Map.of("p", 3))));
        check("show(plan(Map.of(\"p\", 1, \"q\", 1), Map.of(\"p\", 2), Map.of(\"q\", 2)))", "{p: upload, q: download}", () -> show(plan(Map.of("p", 1, "q", 1), Map.of("p", 2), Map.of("q", 2))));
        check("show(plan(Map.of(\"s\", 1), Map.of(\"s\", 5), Map.of(\"s\", 5)))", "{}", () -> show(plan(Map.of("s", 1), Map.of("s", 5), Map.of("s", 5))));
    }
}
