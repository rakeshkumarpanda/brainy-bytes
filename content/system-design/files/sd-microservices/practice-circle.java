// 6.8 Monolith to microservices and back
// Assignment: Find the circle between modules. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-circle.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> circle(Map<String, List<String>> uses) {
    // uses.getOrDefault(name, List.of()) helps with a module that is not in uses.
    return List.of("your code here");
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
        check("circle(Map.of(\"orders\", List.of(\"catalogue\"), \"payment\", List.of(\"orders\"), \"catalogue\", List.of()))", "[]", () -> circle(Map.of("orders", List.of("catalogue"), "payment", List.of("orders"), "catalogue", List.of())));
        check("circle(Map.of(\"orders\", List.of(\"payment\"), \"payment\", List.of(\"orders\"), \"reports\", List.of(\"orders\")))", "[orders, payment]", () -> circle(Map.of("orders", List.of("payment"), "payment", List.of("orders"), "reports", List.of("orders"))));
        check("circle(Map.of(\"a\", List.of(\"b\"), \"b\", List.of(\"c\"), \"c\", List.of(\"a\"), \"d\", List.of(\"d\")))", "[a, b, c, d]", () -> circle(Map.of("a", List.of("b"), "b", List.of("c"), "c", List.of("a"), "d", List.of("d"))));
        check("circle(Map.of(\"a\", List.of(\"x\")))", "[]", () -> circle(Map.of("a", List.of("x"))));
    }
}
