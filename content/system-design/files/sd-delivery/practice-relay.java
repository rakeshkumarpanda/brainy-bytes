// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: The relay and its crashes. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with java practice-relay.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** Returns two lists: what is in the log, and what a reader with an inbox has handled. */
static List<List<Integer>> carry(List<Integer> notes, int batch, Set<Integer> crashes) {
    // your code here
    return List.of(List.of(), List.of());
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
        check("carry(List.of(1, 2, 3), 2, Set.of())", "[[1, 2, 3], [1, 2, 3]]", () -> carry(List.of(1, 2, 3), 2, Set.of()));
        check("carry(List.of(1, 2, 3), 2, Set.of(1))", "[[1, 2, 1, 2, 3], [1, 2, 3]]", () -> carry(List.of(1, 2, 3), 2, Set.of(1)));
        check("carry(List.of(1, 2, 3), 3, Set.of(1, 2))", "[[1, 2, 3, 1, 2, 3, 1, 2, 3], [1, 2, 3]]", () -> carry(List.of(1, 2, 3), 3, Set.of(1, 2)));
        check("carry(List.of(5, 6), 1, Set.of(2))", "[[5, 6, 6], [5, 6]]", () -> carry(List.of(5, 6), 1, Set.of(2)));
        check("carry(List.of(), 2, Set.of(1))", "[[], []]", () -> carry(List.of(), 2, Set.of(1)));
    }
}
