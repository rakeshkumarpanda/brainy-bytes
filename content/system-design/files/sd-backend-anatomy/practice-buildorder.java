// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-buildorder.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<String> buildOrder(Map<String, List<String>> needs) {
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
        check("buildOrder(Map.of(\"service\", List.of(\"repo\", \"clock\"), \"repo\", List.of(\"pool\"), \"pool\", List.of(\"config\")))", "[clock, config, pool, repo, service]", () -> buildOrder(Map.of("service", List.of("repo", "clock"), "repo", List.of("pool"), "pool", List.of("config"))));
        check("buildOrder(Map.of(\"orders\", List.of(\"invoices\"), \"invoices\", List.of(\"orders\")))", "null", () -> buildOrder(Map.of("orders", List.of("invoices"), "invoices", List.of("orders"))));
        check("buildOrder(Map.of(\"web\", List.of(\"orders\"), \"admin\", List.of(\"orders\"), \"orders\", List.of()))", "[orders, admin, web]", () -> buildOrder(Map.of("web", List.of("orders"), "admin", List.of("orders"), "orders", List.of())));
        check("buildOrder(Map.of())", "[]", () -> buildOrder(Map.of()));
    }
}
