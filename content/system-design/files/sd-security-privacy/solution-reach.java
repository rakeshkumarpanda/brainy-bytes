// 7.8 Security and privacy architecture
// Assignment: What can a stolen part reach. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-reach.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> reach(Map<String, List<String>> rights, String start) {
    var seen = new TreeSet<>(Set.of(start));
    var todo = new ArrayDeque<>(List.of(start));
    while (!todo.isEmpty()) {
        for (String part : rights.getOrDefault(todo.pop(), List.of())) {
            if (seen.add(part)) todo.push(part);
        }
    }
    seen.remove(start);
    return List.copyOf(seen);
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
        check("reach(Map.of(\"web\", List.of(\"orders\"), \"orders\", List.of(\"db\", \"queue\"), \"queue\", List.of(), \"db\", List.of(), \"salaries\", List.of(\"db\")), \"web\")", "[db, orders, queue]", () -> reach(Map.of("web", List.of("orders"), "orders", List.of("db", "queue"), "queue", List.of(), "db", List.of(), "salaries", List.of("db")), "web"));
        check("reach(Map.of(\"web\", List.of(), \"orders\", List.of(\"db\"), \"db\", List.of()), \"web\")", "[]", () -> reach(Map.of("web", List.of(), "orders", List.of("db"), "db", List.of()), "web"));
        check("reach(Map.of(\"a\", List.of(\"b\"), \"b\", List.of(\"c\"), \"c\", List.of(\"a\")), \"a\")", "[b, c]", () -> reach(Map.of("a", List.of("b"), "b", List.of("c"), "c", List.of("a")), "a"));
        check("reach(Map.of(\"build\", List.of(\"registry\", \"secrets\"), \"secrets\", List.of(\"db\", \"payments\")), \"build\")", "[db, payments, registry, secrets]", () -> reach(Map.of("build", List.of("registry", "secrets"), "secrets", List.of("db", "payments")), "build"));
    }
}
