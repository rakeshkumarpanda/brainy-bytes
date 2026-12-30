// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Can this change go live?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-guard.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Contract(Map<String, Boolean> request, Map<String, String> answer) {}

static List<String> breaks(Contract before, Contract after) {
    Set<String> bad = new TreeSet<>();                  // keeps the names sorted and each name once
    after.request().forEach((field, needed) -> {
        if (needed && !before.request().getOrDefault(field, false)) bad.add(field);
    });
    before.answer().forEach((field, type) -> {
        if (!type.equals(after.answer().get(field))) bad.add(field);
    });
    return new ArrayList<>(bad);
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
        check("breaks(new Contract(Map.of(\"a\", true), Map.of(\"x\", \"int\")), new Contract(Map.of(\"a\", true), Map.of(\"x\", \"int\", \"y\", \"int\")))", "[]", () -> breaks(new Contract(Map.of("a", true), Map.of("x", "int")), new Contract(Map.of("a", true), Map.of("x", "int", "y", "int"))));
        check("breaks(new Contract(Map.of(\"a\", true), Map.of(\"x\", \"int\")), new Contract(Map.of(\"a\", true, \"b\", true, \"c\", false), Map.of(\"x\", \"text\")))", "[b, x]", () -> breaks(new Contract(Map.of("a", true), Map.of("x", "int")), new Contract(Map.of("a", true, "b", true, "c", false), Map.of("x", "text"))));
        check("breaks(new Contract(Map.of(\"a\", false), Map.of(\"x\", \"int\", \"z\", \"int\")), new Contract(Map.of(\"a\", true), Map.of(\"x\", \"int\")))", "[a, z]", () -> breaks(new Contract(Map.of("a", false), Map.of("x", "int", "z", "int")), new Contract(Map.of("a", true), Map.of("x", "int"))));
        check("breaks(new Contract(Map.of(\"a\", true), Map.of()), new Contract(Map.of(), Map.of()))", "[]", () -> breaks(new Contract(Map.of("a", true), Map.of()), new Contract(Map.of(), Map.of())));
        check("breaks(new Contract(Map.of(), Map.of(\"n\", \"int\")), new Contract(Map.of(\"n\", true), Map.of()))", "[n]", () -> breaks(new Contract(Map.of(), Map.of("n", "int")), new Contract(Map.of("n", true), Map.of())));
    }
}
