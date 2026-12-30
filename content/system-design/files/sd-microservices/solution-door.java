// 6.8 Monolith to microservices and back
// Assignment: Which program does the customer meet. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-door.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static String route(String path, int user, Map<String, Integer> plan) {
    return plan.keySet().stream()
        .filter(path::startsWith)
        .max(Comparator.comparing(String::length))
        .map(p -> user % 100 < plan.get(p) ? "new" : "old")
        .orElse("old");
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
        check("route(\"/price/7\", 105, Map.of(\"/price\", 10))", "new", () -> route("/price/7", 105, Map.of("/price", 10)));
        check("route(\"/price/7\", 110, Map.of(\"/price\", 10))", "old", () -> route("/price/7", 110, Map.of("/price", 10)));
        check("route(\"/price/students\", 5, Map.of(\"/price\", 100, \"/price/students\", 0))", "old", () -> route("/price/students", 5, Map.of("/price", 100, "/price/students", 0)));
        check("route(\"/basket\", 5, Map.of(\"/price\", 100))", "old", () -> route("/basket", 5, Map.of("/price", 100)));
        check("route(\"/basket\", 99, Map.of(\"/\", 100))", "new", () -> route("/basket", 99, Map.of("/", 100)));
    }
}
