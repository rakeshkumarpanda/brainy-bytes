// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-visits.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
// one visit: the second and the site
record Visit(int second, String site) {
    public String toString() { return "(" + second + ", " + site + ")"; }
}

static List<Visit> visits(List<String> pages, int gap) {
    List<String> left = new ArrayList<>(pages);
    List<Visit> out = new ArrayList<>();
    Map<String, Integer> rested = new HashMap<>();
    int now = 0;
    while (!left.isEmpty()) {
        int best = 0, at = Integer.MAX_VALUE;
        for (int i = 0; i < left.size(); i++) {
            int start = Math.max(now, rested.getOrDefault(left.get(i), 0));      // the second at which it could begin
            if (start < at) {                                                    // among equals the older page stays
                best = i;
                at = start;
            }
        }
        String site = left.remove(best);
        out.add(new Visit(at, site));
        rested.put(site, at + gap);
        now = at + 1;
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
        check("visits(List.of(\"a\", \"a\", \"b\"), 5)", "[(0, a), (1, b), (5, a)]", () -> visits(List.of("a", "a", "b"), 5));
        check("visits(List.of(\"a\", \"a\", \"b\", \"b\", \"c\"), 3)", "[(0, a), (1, b), (2, c), (3, a), (4, b)]", () -> visits(List.of("a", "a", "b", "b", "c"), 3));
        check("visits(List.of(\"a\", \"a\"), 1)", "[(0, a), (1, a)]", () -> visits(List.of("a", "a"), 1));
        check("visits(List.of(), 5)", "[]", () -> visits(List.of(), 5));
    }
}
