// 1.2 Networking that changes designs
// Assignment: A caching resolver. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-resolver.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Lookup(int second, String name) {}

static int upstreamQueries(List<Lookup> lookups, int ttl) {
    // your code here
    return -1;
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
        check("upstreamQueries(List.of(new Lookup(0, \"a\"), new Lookup(1, \"a\"), new Lookup(3, \"b\"), new Lookup(4, \"a\"), new Lookup(6, \"a\"), new Lookup(7, \"b\"), new Lookup(12, \"a\")), 5)", "4", () -> upstreamQueries(List.of(new Lookup(0, "a"), new Lookup(1, "a"), new Lookup(3, "b"), new Lookup(4, "a"), new Lookup(6, "a"), new Lookup(7, "b"), new Lookup(12, "a")), 5));
        check("upstreamQueries(List.of(new Lookup(0, \"a\"), new Lookup(59, \"a\"), new Lookup(60, \"a\")), 60)", "2", () -> upstreamQueries(List.of(new Lookup(0, "a"), new Lookup(59, "a"), new Lookup(60, "a")), 60));
        check("upstreamQueries(List.of(), 30)", "0", () -> upstreamQueries(List.of(), 30));
        check("upstreamQueries(List.of(new Lookup(0, \"x\"), new Lookup(0, \"y\"), new Lookup(0, \"x\")), 1)", "2", () -> upstreamQueries(List.of(new Lookup(0, "x"), new Lookup(0, "y"), new Lookup(0, "x")), 1));
    }
}
