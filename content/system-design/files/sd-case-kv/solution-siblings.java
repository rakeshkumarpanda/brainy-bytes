// 8.11 Design a distributed key value store
// Assignment: Which versions survive. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-siblings.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Version(Set<String> seen, String value) {}

static List<String> survivors(List<Version> versions) {
    Set<Version> kept = new HashSet<>();                 // two equal records count once in a set
    for (Version v : versions) {
        boolean isOld = false;
        for (Version other : versions) {
            if (other.seen().containsAll(v.seen()) && other.seen().size() > v.seen().size()) isOld = true;
        }
        if (!isOld) kept.add(v);
    }
    return kept.stream().map(Version::value).sorted().toList();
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
        check("survivors(List.of(new Version(Set.of(\"C1\"), \"tea\"), new Version(Set.of(\"C1\", \"C2\"), \"tea milk\"), new Version(Set.of(\"C1\", \"C3\"), \"tea salt\")))", "[tea milk, tea salt]", () -> survivors(List.of(new Version(Set.of("C1"), "tea"), new Version(Set.of("C1", "C2"), "tea milk"), new Version(Set.of("C1", "C3"), "tea salt"))));
        check("survivors(List.of(new Version(Set.of(\"C1\", \"C2\"), \"tea milk\"), new Version(Set.of(\"C1\", \"C2\", \"C3\", \"C4\"), \"all\"), new Version(Set.of(\"C3\", \"C1\"), \"tea salt\")))", "[all]", () -> survivors(List.of(new Version(Set.of("C1", "C2"), "tea milk"), new Version(Set.of("C1", "C2", "C3", "C4"), "all"), new Version(Set.of("C3", "C1"), "tea salt"))));
        check("survivors(List.of(new Version(Set.of(\"A1\"), \"x\"), new Version(Set.of(\"A1\"), \"x\")))", "[x]", () -> survivors(List.of(new Version(Set.of("A1"), "x"), new Version(Set.of("A1"), "x"))));
        check("survivors(List.of(new Version(Set.of(\"A1\"), \"x\"), new Version(Set.of(\"B1\"), \"a\")))", "[a, x]", () -> survivors(List.of(new Version(Set.of("A1"), "x"), new Version(Set.of("B1"), "a"))));
        check("survivors(List.of())", "[]", () -> survivors(List.of()));
    }
}
