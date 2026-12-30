// 7.5 Several regions and disaster recovery
// Assignment: Pull at the hidden strings. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-strings.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> brokenSteps(List<String> steps, Map<String, List<String>> needs, Set<String> dead) {
    return steps.stream().filter(step -> hit(step, needs, dead)).toList();
}

static boolean hit(String name, Map<String, List<String>> needs, Set<String> dead) {
    Set<String> seen = new HashSet<>();
    Deque<String> todo = new ArrayDeque<>(List.of(name));
    while (!todo.isEmpty()) {
        String x = todo.pop();
        if (dead.contains(x)) return true;
        if (seen.add(x)) todo.addAll(needs.getOrDefault(x, List.of()));     // add says true only the first time
    }
    return false;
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
