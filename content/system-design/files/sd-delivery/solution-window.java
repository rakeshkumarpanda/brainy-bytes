// 5.2 Idempotency, the outbox, CDC and exactly once
// Assignment: A memory that forgets in time. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with java solution-window.java (Java 21 or newer).

import java.util.*;
import java.util.function.*;
import java.util.stream.*;
import java.util.concurrent.Callable;

public class Main {
record Event(int minute, String id, int rupees) {}

static int total(List<Event> events, int window) {
    Map<String, Integer> counted = new HashMap<>();       // id -> minute in which it was counted
    int result = 0;
    for (Event e : events) {
        if (counted.containsKey(e.id()) && e.minute() - counted.get(e.id()) < window) continue;
        counted.put(e.id(), e.minute());
        result += e.rupees();
    }
    return result;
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
        check("total(List.of(new Event(0, \"a\", 10), new Event(1, \"a\", 10)), 5)", "10", () -> total(List.of(new Event(0, "a", 10), new Event(1, "a", 10)), 5));
        check("total(List.of(new Event(0, \"a\", 10), new Event(5, \"a\", 10)), 5)", "20", () -> total(List.of(new Event(0, "a", 10), new Event(5, "a", 10)), 5));
        check("total(List.of(new Event(0, \"a\", 10), new Event(4, \"a\", 10), new Event(6, \"a\", 10)), 5)", "20", () -> total(List.of(new Event(0, "a", 10), new Event(4, "a", 10), new Event(6, "a", 10)), 5));
        check("total(List.of(new Event(0, \"a\", 10), new Event(1, \"b\", 20), new Event(3, \"a\", 10), new Event(9, \"b\", 20), new Event(12, \"a\", 10), new Event(12, \"c\", 5)), 10)", "45", () -> total(List.of(new Event(0, "a", 10), new Event(1, "b", 20), new Event(3, "a", 10), new Event(9, "b", 20), new Event(12, "a", 10), new Event(12, "c", 5)), 10));
        check("total(List.of(new Event(0, \"a\", 10), new Event(1, \"b\", 20), new Event(3, \"a\", 10), new Event(9, \"b\", 20), new Event(12, \"a\", 10), new Event(12, \"c\", 5)), 20)", "35", () -> total(List.of(new Event(0, "a", 10), new Event(1, "b", 20), new Event(3, "a", 10), new Event(9, "b", 20), new Event(12, "a", 10), new Event(12, "c", 5)), 20));
        check("total(List.of(), 5)", "0", () -> total(List.of(), 5));
    }
}
