// 4.2 Time, order and unique ids
// Assignment: Throw away only what is really old. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-siblings.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Version(Map<String, Integer> clock, String value) {}

static String relation(Map<String, Integer> a, Map<String, Integer> b) {
    // your code here
    return "equal";
}

static List<String> keep(List<Version> versions) {
    // your code here
    return versions.stream().map(Version::value).toList();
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
        check("relation(Map.of(\"p\", 1), Map.of(\"p\", 2))", "before", () -> relation(Map.of("p", 1), Map.of("p", 2)));
        check("relation(Map.of(\"p\", 2), Map.of(\"p\", 1, \"l\", 1))", "concurrent", () -> relation(Map.of("p", 2), Map.of("p", 1, "l", 1)));
        check("relation(Map.of(\"p\", 1, \"l\", 0), Map.of(\"p\", 1))", "equal", () -> relation(Map.of("p", 1, "l", 0), Map.of("p", 1)));
        check("keep(List.of(new Version(Map.of(\"p\", 1), \"milk\"), new Version(Map.of(\"p\", 2), \"tea\"), new Version(Map.of(\"p\", 1, \"l\", 1), \"rice\")))", "[tea, rice]", () -> keep(List.of(new Version(Map.of("p", 1), "milk"), new Version(Map.of("p", 2), "tea"), new Version(Map.of("p", 1, "l", 1), "rice"))));
        check("keep(List.of(new Version(Map.of(\"p\", 2, \"l\", 1), \"all\"), new Version(Map.of(\"p\", 2), \"tea\"), new Version(Map.of(\"p\", 1, \"l\", 1), \"rice\")))", "[all]", () -> keep(List.of(new Version(Map.of("p", 2, "l", 1), "all"), new Version(Map.of("p", 2), "tea"), new Version(Map.of("p", 1, "l", 1), "rice"))));
        check("keep(List.of(new Version(Map.of(\"p\", 1), \"a\"), new Version(Map.of(\"p\", 1), \"b\")))", "[a]", () -> keep(List.of(new Version(Map.of("p", 1), "a"), new Version(Map.of("p", 1), "b"))));
    }
}
