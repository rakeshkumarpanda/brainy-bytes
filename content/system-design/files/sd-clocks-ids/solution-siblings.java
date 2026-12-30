// 4.2 Time, order and unique ids
// Assignment: Throw away only what is really old. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-siblings.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Version(Map<String, Integer> clock, String value) {}

static String relation(Map<String, Integer> a, Map<String, Integer> b) {
    Set<String> names = new HashSet<>(a.keySet());
    names.addAll(b.keySet());
    boolean less = names.stream().allMatch(n -> a.getOrDefault(n, 0) <= b.getOrDefault(n, 0));
    boolean more = names.stream().allMatch(n -> a.getOrDefault(n, 0) >= b.getOrDefault(n, 0));
    if (less && more) return "equal";
    return less ? "before" : more ? "after" : "concurrent";
}

static List<String> keep(List<Version> versions) {
    List<String> good = new ArrayList<>();
    for (int i = 0; i < versions.size(); i++) {
        var clock = versions.get(i).clock();
        boolean older = versions.stream().anyMatch(v -> relation(clock, v.clock()).equals("before"));
        boolean twin = versions.subList(0, i).stream().anyMatch(v -> relation(clock, v.clock()).equals("equal"));
        if (!older && !twin) good.add(versions.get(i).value());
    }
    return good;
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
