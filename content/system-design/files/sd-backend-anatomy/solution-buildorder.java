// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-buildorder.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> buildOrder(Map<String, List<String>> needs) {
    TreeSet<String> left = new TreeSet<>(needs.keySet());         // in alphabetical order
    for (List<String> parts : needs.values()) left.addAll(parts);
    List<String> done = new ArrayList<>();
    while (!left.isEmpty()) {
        String next = null;
        for (String part : left) {
            if (done.containsAll(needs.getOrDefault(part, List.of()))) {
                next = part;
                break;
            }
        }
        if (next == null) return null;
        done.add(next);
        left.remove(next);
    }
    return done;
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
        check("buildOrder(Map.of(\"service\", List.of(\"repo\", \"clock\"), \"repo\", List.of(\"pool\"), \"pool\", List.of(\"config\")))", "[clock, config, pool, repo, service]", () -> buildOrder(Map.of("service", List.of("repo", "clock"), "repo", List.of("pool"), "pool", List.of("config"))));
        check("buildOrder(Map.of(\"orders\", List.of(\"invoices\"), \"invoices\", List.of(\"orders\")))", "null", () -> buildOrder(Map.of("orders", List.of("invoices"), "invoices", List.of("orders"))));
        check("buildOrder(Map.of(\"web\", List.of(\"orders\"), \"admin\", List.of(\"orders\"), \"orders\", List.of()))", "[orders, admin, web]", () -> buildOrder(Map.of("web", List.of("orders"), "admin", List.of("orders"), "orders", List.of())));
        check("buildOrder(Map.of())", "[]", () -> buildOrder(Map.of()));
    }
}
