// 6.5 Multi-tenancy: many customers on one system
// Assignment: Fair turns with weights. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-turns.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
static List<Integer> serve(Map<String, List<Integer>> jobs, Map<String, Integer> weight, int n) {
    List<Integer> out = new ArrayList<>();
    Map<String, Integer> served = new HashMap<>();        // how many jobs of a tenant are done, so jobs stays as it is
    boolean more = true;
    while (more) {
        more = false;
        for (String tenant : new TreeSet<>(jobs.keySet())) {
            List<Integer> line = jobs.get(tenant);
            for (int i = 0; i < weight.getOrDefault(tenant, 1); i++) {
                int at = served.getOrDefault(tenant, 0);
                if (at >= line.size() || out.size() >= n) break;
                out.add(line.get(at));
                served.put(tenant, at + 1);
                more = true;
            }
        }
    }
    return out;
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
        check("serve(Map.of(\"w\", List.of(1, 2, 3, 4, 5), \"a\", List.of(10), \"b\", List.of(20, 21)), Map.of(), 99)", "[10, 20, 1, 21, 2, 3, 4, 5]", () -> serve(Map.of("w", List.of(1, 2, 3, 4, 5), "a", List.of(10), "b", List.of(20, 21)), Map.of(), 99));
        check("serve(Map.of(\"w\", List.of(1, 2, 3, 4, 5), \"a\", List.of(10, 11)), Map.of(\"w\", 3), 99)", "[10, 1, 2, 3, 11, 4, 5]", () -> serve(Map.of("w", List.of(1, 2, 3, 4, 5), "a", List.of(10, 11)), Map.of("w", 3), 99));
        check("serve(Map.of(\"w\", List.of(1, 2, 3, 4, 5), \"a\", List.of(10, 11)), Map.of(\"w\", 3), 4)", "[10, 1, 2, 3]", () -> serve(Map.of("w", List.of(1, 2, 3, 4, 5), "a", List.of(10, 11)), Map.of("w", 3), 4));
        check("serve(Map.of(\"a\", List.of(), \"b\", List.of(7)), Map.of(), 5)", "[7]", () -> serve(Map.of("a", List.of(), "b", List.of(7)), Map.of(), 5));
        check("serve(Map.of(), Map.of(), 5)", "[]", () -> serve(Map.of(), Map.of(), 5));
        check("serve(Map.of(\"a\", List.of(1, 2)), Map.of(), 0)", "[]", () -> serve(Map.of("a", List.of(1, 2)), Map.of(), 0));
    }
}
