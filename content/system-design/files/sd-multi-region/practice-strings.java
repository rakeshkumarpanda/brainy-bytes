// 7.5 Several regions and disaster recovery
// Assignment: Pull at the hidden strings. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-strings.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> brokenSteps(List<String> steps, Map<String, List<String>> needs, Set<String> dead) {
    // your code here
    return List.of("?");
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
        check("brokenSteps(List.of(\"login\", \"promote\", \"dns\"), Map.of(\"login\", List.of(\"idp\"), \"idp\", List.of(\"db-a\"), \"dns\", List.of(\"control\")), Set.of(\"db-a\"))", "[login]", () -> brokenSteps(List.of("login", "promote", "dns"), Map.of("login", List.of("idp"), "idp", List.of("db-a"), "dns", List.of("control")), Set.of("db-a")));
        check("brokenSteps(List.of(\"login\", \"promote\", \"dns\"), Map.of(\"login\", List.of(\"idp\"), \"idp\", List.of(\"db-a\"), \"dns\", List.of(\"control\")), Set.of(\"db-a\", \"control\"))", "[login, dns]", () -> brokenSteps(List.of("login", "promote", "dns"), Map.of("login", List.of("idp"), "idp", List.of("db-a"), "dns", List.of("control")), Set.of("db-a", "control")));
        check("brokenSteps(List.of(\"a\"), Map.of(\"a\", List.of(\"b\"), \"b\", List.of(\"a\")), Set.of(\"c\"))", "[]", () -> brokenSteps(List.of("a"), Map.of("a", List.of("b"), "b", List.of("a")), Set.of("c")));
        check("brokenSteps(List.of(\"a\", \"b\"), Map.of(), Set.of(\"b\"))", "[b]", () -> brokenSteps(List.of("a", "b"), Map.of(), Set.of("b")));
    }
}
