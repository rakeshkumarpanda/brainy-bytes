// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: The relay and its crashes. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-relay.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
/** Returns two lists: what is in the log, and what a reader with an inbox has handled. */
static List<List<Integer>> carry(List<Integer> notes, int batch, Set<Integer> crashes) {
    List<Integer> log = new ArrayList<>();
    int first = 0;                                         // the notes before this place are deleted
    for (int round = 1; first < notes.size(); round++) {
        int end = Math.min(first + batch, notes.size());
        log.addAll(notes.subList(first, end));
        if (!crashes.contains(round)) first = end;
    }
    List<Integer> handled = new ArrayList<>();
    Set<Integer> inbox = new HashSet<>();
    for (int event : log) if (inbox.add(event)) handled.add(event);
    return List.of(log, handled);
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
